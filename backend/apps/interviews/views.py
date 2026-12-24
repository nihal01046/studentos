from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import APIException, NotFound, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema

from apps.careers.selectors import get_primary_goal
from apps.interviews.judge import (
    JudgeUnavailableError,
    SubmissionValidationError,
    evaluate_dsa_submission,
)
from apps.interviews.models import (
    DSAPracticeProblem,
    DSASubmission,
    InterviewMessage,
    InterviewSession,
    MentorConversation,
    MentorMessage,
)
from apps.interviews.rubrics import (
    evaluate_interview_session,
    generate_grounded_mentor_advice,
)
from apps.interviews.serializers import (
    DSAPracticeProblemSerializer,
    DSASubmissionInputSerializer,
    DSASubmissionSerializer,
    InterviewMessageInputSerializer,
    InterviewMessageSerializer,
    InterviewSessionSerializer,
    InterviewSessionStartSerializer,
    MentorChatInputSerializer,
)
from apps.students.models import StudentProfile


class JudgeServiceUnavailable(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = "Judge unavailable."
    default_code = "service_unavailable"


def _get_student_profile(user) -> StudentProfile:
    profile = StudentProfile.objects.filter(user=user, deleted_at__isnull=True).first()
    if not profile:
        raise NotFound("Student profile not found.")
    return profile


class InterviewSessionListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="interviews_list",
        responses={200: InterviewSessionSerializer(many=True)},
        summary="List student's interview sessions",
    )
    def get(self, request):
        profile = _get_student_profile(request.user)
        sessions = InterviewSession.objects.filter(profile=profile, deleted_at__isnull=True).prefetch_related("messages")
        return Response(InterviewSessionSerializer(sessions, many=True).data)

    @extend_schema(
        operation_id="interviews_create",
        request=InterviewSessionStartSerializer,
        responses={201: InterviewSessionSerializer},
        summary="Start a new interactive interview session with initial question",
    )
    def post(self, request):
        profile = _get_student_profile(request.user)
        serializer = InterviewSessionStartSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        intrv_type = serializer.validated_data.get("interview_type", "technical")
        goal = get_primary_goal(profile)
        role = goal.role if goal else None
        role_name = role.title if role else "General Software Engineering"

        session = InterviewSession.objects.create(
            profile=profile,
            role=role,
            title=f"Mock Interview: {role_name} ({intrv_type.replace('_', ' ').capitalize()})",
            interview_type=intrv_type,
            status="in_progress",
        )

        # Initial interviewer prompt tailored to interview type
        if intrv_type == "technical":
            prompt = (
                f"Hello! Welcome to your technical interview for the {role_name} role. "
                "Let's start with system architecture: Could you describe how you would design a REST API backend "
                "that needs to handle 10,000 requests per minute with low latency? What database and caching trade-offs would you make?"
            )
        elif intrv_type == "dsa":
            prompt = (
                "Welcome to your coding and algorithms interview. "
                "Suppose you are given an array of integers representing HTTP response times. "
                "How would you find the top K longest request durations in optimal time complexity?"
            )
        else:
            prompt = (
                f"Welcome! Tell me about a challenging technical project you built for {role_name}. "
                "What was the most difficult architectural bug or bottleneck you encountered, and how did you resolve it?"
            )

        InterviewMessage.objects.create(
            session=session,
            role="interviewer",
            content=prompt,
        )

        return Response(InterviewSessionSerializer(session).data, status=status.HTTP_201_CREATED)


class InterviewSessionDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="interviews_detail",
        responses={200: InterviewSessionSerializer},
        summary="Get interview session dialogue and scores",
    )
    def get(self, request, pk):
        profile = _get_student_profile(request.user)
        session = get_object_or_404(
            InterviewSession.objects.prefetch_related("messages"),
            pk=pk,
            profile=profile,
            deleted_at__isnull=True,
        )
        return Response(InterviewSessionSerializer(session).data)


class InterviewMessageCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="interviews_message_create",
        request=InterviewMessageInputSerializer,
        summary="Send candidate reply and receive interviewer follow-up",
    )
    def post(self, request, pk):
        profile = _get_student_profile(request.user)
        session = get_object_or_404(InterviewSession, pk=pk, profile=profile, deleted_at__isnull=True)

        serializer = InterviewMessageInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user_content = serializer.validated_data["content"]

        # Record candidate response
        InterviewMessage.objects.create(
            session=session,
            role="candidate",
            content=user_content,
        )

        # Generate follow-up interviewer question based on context
        msg_count = session.messages.filter(role="candidate").count()
        if msg_count == 1:
            reply = (
                "Great explanation. How would you handle database concurrency and prevent race conditions "
                "if two users attempt to update the same record simultaneously?"
            )
        elif msg_count == 2:
            reply = (
                "Good points on locking. Now regarding reliability: How would you monitor service health "
                "and ensure high availability if one of your database replicas fails?"
            )
        else:
            reply = (
                "Thank you for the comprehensive answers! We have covered architecture, concurrency, and reliability. "
                "You can now submit this session for your detailed rubric evaluation report."
            )

        interviewer_msg = InterviewMessage.objects.create(
            session=session,
            role="interviewer",
            content=reply,
        )

        data = InterviewMessageSerializer(interviewer_msg).data
        data["mode"] = "deterministic"
        data["mode_notice"] = (
            "Deterministic structured follow-up mode (no external LLM configured). "
            "Scoring uses deterministic 60% technical depth / 40% communication clarity weights."
        )
        return Response(data, status=status.HTTP_201_CREATED)


class InterviewEvaluateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="interviews_evaluate",
        summary="Complete interview and generate deterministic rubric evaluation score",
    )
    def post(self, request, pk):
        profile = _get_student_profile(request.user)
        session = get_object_or_404(InterviewSession, pk=pk, profile=profile, deleted_at__isnull=True)

        results = evaluate_interview_session(session)

        session.overall_score = results["overall_score"]
        session.technical_score = results["technical_score"]
        session.communication_score = results["communication_score"]
        session.rubric_feedback = results
        session.status = "completed"
        session.save()

        return Response(results, status=status.HTTP_200_OK)


class DSAPracticeListView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="dsa_problems_list",
        responses={200: DSAPracticeProblemSerializer(many=True)},
        summary="List curated DSA coding problems",
    )
    def get(self, request):
        problems = DSAPracticeProblem.objects.all().order_by("difficulty", "title")
        return Response(DSAPracticeProblemSerializer(problems, many=True).data)


class DSASubmissionCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="dsa_submission_create",
        request=DSASubmissionInputSerializer,
        responses={201: DSASubmissionSerializer},
        summary="Submit solution to a DSA coding problem",
    )
    def post(self, request):
        profile = _get_student_profile(request.user)
        serializer = DSASubmissionInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        problem = get_object_or_404(DSAPracticeProblem, id=serializer.validated_data["problem_id"])
        code = serializer.validated_data["code"]
        language = serializer.validated_data.get("language", "python")

        try:
            verdict = evaluate_dsa_submission(problem, code=code, language=language)
        except SubmissionValidationError as exc:
            raise ValidationError({"code": [str(exc)]})
        except JudgeUnavailableError as exc:
            raise JudgeServiceUnavailable(detail=str(exc))

        sub = DSASubmission.objects.create(
            profile=profile,
            problem=problem,
            code=code,
            language=language,
            status=verdict["status"],
            passed=verdict["passed"],
            runtime_ms=verdict["runtime_ms"],
            stdout=verdict["stdout"],
            stderr=verdict["stderr"],
            test_results=verdict["test_results"],
        )

        return Response(DSASubmissionSerializer(sub).data, status=status.HTTP_201_CREATED)


class MentorChatView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="mentor_chat_post",
        request=MentorChatInputSerializer,
        summary="Ask career mentor question and receive answer grounded in verified gaps & readiness numbers",
    )
    def post(self, request):
        profile = _get_student_profile(request.user)
        serializer = MentorChatInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        query = serializer.validated_data["message"]
        advice_data = generate_grounded_mentor_advice(profile, query)

        return Response(advice_data, status=status.HTTP_200_OK)
