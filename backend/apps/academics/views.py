from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema

from apps.academics.models import Assignment, Exam, Subject
from apps.academics.planner import generate_exam_revision_plan, get_upcoming_deadlines
from apps.academics.serializers import (
    AssignmentSerializer,
    ExamSerializer,
    SubjectSerializer,
)
from apps.students.models import StudentProfile


def _get_student_profile(user) -> StudentProfile:
    profile = StudentProfile.objects.filter(user=user, deleted_at__isnull=True).first()
    if not profile:
        raise NotFound("Student profile not found.")
    return profile


class SubjectListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="academics_subjects_list",
        responses={200: SubjectSerializer(many=True)},
        summary="List student's academic subjects",
    )
    def get(self, request):
        profile = _get_student_profile(request.user)
        subjects = Subject.objects.filter(profile=profile, deleted_at__isnull=True).prefetch_related("units")
        return Response(SubjectSerializer(subjects, many=True).data)

    @extend_schema(
        operation_id="academics_subjects_create",
        request=SubjectSerializer,
        responses={201: SubjectSerializer},
        summary="Create an academic subject",
    )
    def post(self, request):
        profile = _get_student_profile(request.user)
        serializer = SubjectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        subject = serializer.save(profile=profile)
        return Response(SubjectSerializer(subject).data, status=status.HTTP_201_CREATED)


class SubjectDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get_object(self, user, pk):
        profile = _get_student_profile(user)
        return get_object_or_404(Subject, pk=pk, profile=profile, deleted_at__isnull=True)

    @extend_schema(
        operation_id="academics_subject_detail",
        responses={200: SubjectSerializer},
        summary="Get subject detail",
    )
    def get(self, request, pk):
        subject = self.get_object(request.user, pk)
        return Response(SubjectSerializer(subject).data)

    @extend_schema(
        operation_id="academics_subject_delete",
        summary="Soft delete a subject",
    )
    def delete(self, request, pk):
        subject = self.get_object(request.user, pk)
        subject.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AssignmentListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="academics_assignments_list",
        responses={200: AssignmentSerializer(many=True)},
        summary="List upcoming assignments",
    )
    def get(self, request):
        profile = _get_student_profile(request.user)
        assignments = Assignment.objects.filter(
            subject__profile=profile,
            deleted_at__isnull=True,
        ).select_related("subject").order_by("due_date")
        return Response(AssignmentSerializer(assignments, many=True).data)

    @extend_schema(
        operation_id="academics_assignments_create",
        request=AssignmentSerializer,
        responses={201: AssignmentSerializer},
        summary="Add an assignment",
    )
    def post(self, request):
        profile = _get_student_profile(request.user)
        serializer = AssignmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        subject_id = serializer.validated_data.pop("subject_id")
        subject = get_object_or_404(Subject, id=subject_id, profile=profile, deleted_at__isnull=True)

        assignment = Assignment.objects.create(subject=subject, **serializer.validated_data)
        return Response(AssignmentSerializer(assignment).data, status=status.HTTP_201_CREATED)


class ExamListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="academics_exams_list",
        responses={200: ExamSerializer(many=True)},
        summary="List exams",
    )
    def get(self, request):
        profile = _get_student_profile(request.user)
        exams = Exam.objects.filter(
            subject__profile=profile,
            deleted_at__isnull=True,
        ).select_related("subject").order_by("exam_date")
        return Response(ExamSerializer(exams, many=True).data)

    @extend_schema(
        operation_id="academics_exams_create",
        request=ExamSerializer,
        responses={201: ExamSerializer},
        summary="Add an exam",
    )
    def post(self, request):
        profile = _get_student_profile(request.user)
        serializer = ExamSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        subject_id = serializer.validated_data.pop("subject_id")
        subject = get_object_or_404(Subject, id=subject_id, profile=profile, deleted_at__isnull=True)

        exam = Exam.objects.create(subject=subject, **serializer.validated_data)
        return Response(ExamSerializer(exam).data, status=status.HTTP_201_CREATED)


class UpcomingDeadlinesView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="academics_deadlines_get",
        summary="Get sorted upcoming academic deadlines (assignments and exams)",
    )
    def get(self, request):
        profile = _get_student_profile(request.user)
        deadlines = get_upcoming_deadlines(profile)
        return Response(deadlines)


class ExamPlanView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="academics_exam_plan_get",
        summary="Generate deterministic revision schedule for an exam",
    )
    def get(self, request, pk):
        profile = _get_student_profile(request.user)
        try:
            plan = generate_exam_revision_plan(pk, profile)
        except ValueError as e:
            raise NotFound(str(e))
        return Response(plan)
