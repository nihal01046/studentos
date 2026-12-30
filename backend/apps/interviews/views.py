from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import APIException, NotFound, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema

from apps.careers.models import JobRoleSkill
from apps.careers.selectors import get_primary_goal
from apps.interviews.analyzer import (
    build_initial_interview_prompt,
    generate_dynamic_followup,
)
from apps.interviews.judge import (
    JudgeUnavailableError,
    SubmissionValidationError,
    evaluate_dsa_submission,
)
from apps.interviews.llm_client import (
    generate_llm_interview_followup,
    generate_llm_mentor_response,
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
    MentorMessageSerializer,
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
        role_skills = (
            list(
                JobRoleSkill.objects.filter(role=role)
                .select_related("skill")
                .order_by("-weight")
                .values_list("skill__name", flat=True)[:5]
            )
            if role
            else []
        )

        session = InterviewSession.objects.create(
            profile=profile,
            role=role,
            title=f"Mock Interview: {role_name} ({intrv_type.replace('_', ' ').capitalize()})",
            interview_type=intrv_type,
            status="in_progress",
        )

        prompt = build_initial_interview_prompt(
            interview_type=intrv_type,
            role_name=role_name,
            role_skills=role_skills,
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
        prior_messages = list(
            session.messages.order_by("created_at").values("role", "content")
        )
        role_skills = (
            list(
                JobRoleSkill.objects.filter(role=session.role)
                .select_related("skill")
                .values_list("skill__name", flat=True)
            )
            if session.role
            else []
        )
        role_name = session.role.title if session.role else "General Software Engineering"

        # Record candidate response
        InterviewMessage.objects.create(
            session=session,
            role="candidate",
            content=user_content,
        )

        followup = generate_dynamic_followup(
            user_content=user_content,
            interview_type=session.interview_type,
            role_name=role_name,
            role_skill_names=role_skills,
            transcript_messages=prior_messages,
        )

        llm_reply = generate_llm_interview_followup(
            user_content=user_content,
            interview_type=session.interview_type,
            role_name=role_name,
            analysis=followup["analysis"],
            role_skill_names=role_skills,
            transcript_messages=prior_messages,
        )
        reply_text = llm_reply or followup["reply"]

        interviewer_msg = InterviewMessage.objects.create(
            session=session,
            role="interviewer",
            content=reply_text,
        )

        data = InterviewMessageSerializer(interviewer_msg).data
        data["mode"] = "llm_grounded" if llm_reply else "deterministic"
        data["analysis"] = followup["analysis"]
        data["mode_notice"] = (
            "LLM-assisted grounded follow-up (60/40 numeric rubric remains purely deterministic)."
            if llm_reply
            else (
                "Input-analyzing interviewer mode: follow-ups inspect your answer concepts, trade-offs, "
                "and missing dimensions (60% technical depth / 40% communication clarity)."
            )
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
        operation_id="mentor_chat_history_get",
        summary="Fetch persisted mentor chat history for the current student",
    )
    def get(self, request):
        profile = _get_student_profile(request.user)
        conv = (
            MentorConversation.objects.filter(profile=profile)
            .order_by("-created_at")
            .first()
        )
        if not conv:
            return Response({"conversation_id": None, "messages": []}, status=status.HTTP_200_OK)
        messages = conv.messages.order_by("created_at")
        return Response(
            {
                "conversation_id": str(conv.id),
                "messages": MentorMessageSerializer(messages, many=True).data,
            },
            status=status.HTTP_200_OK,
        )

    @extend_schema(
        operation_id="mentor_chat_post",
        request=MentorChatInputSerializer,
        summary="Analyze student input and return grounded career advice saved to conversation history",
    )
    def post(self, request):
        profile = _get_student_profile(request.user)
        serializer = MentorChatInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        query = serializer.validated_data["message"]
        advice_data = generate_grounded_mentor_advice(profile, query)

        llm_advice = generate_llm_mentor_response(
            query=query,
            grounded_advice=advice_data["advice"],
            citations=advice_data["citations"],
        )
        if llm_advice:
            advice_data = {
                **advice_data,
                "advice": llm_advice,
                "mode": "llm_grounded",
                "mode_notice": "Grounded LLM phrasing constrained strictly to your verified GO StudentOS records.",
            }

        conv = (
            MentorConversation.objects.filter(profile=profile)
            .order_by("-created_at")
            .first()
        )
        if not conv:
            conv = MentorConversation.objects.create(profile=profile)

        MentorMessage.objects.create(
            conversation=conv,
            sender="student",
            message=query,
        )
        MentorMessage.objects.create(
            conversation=conv,
            sender="mentor",
            message=advice_data["advice"],
            citations=advice_data["citations"],
        )

        return Response(advice_data, status=status.HTTP_200_OK)

    @extend_schema(
        operation_id="mentor_chat_clear",
        summary="Clear persisted mentor conversation history to start a new thread",
    )
    def delete(self, request):
        profile = _get_student_profile(request.user)
        MentorConversation.objects.filter(profile=profile).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
