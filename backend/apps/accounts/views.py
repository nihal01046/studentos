import logging
from django.contrib.auth import login, logout, update_session_auth_hash
from django.middleware.csrf import get_token
from django.utils import timezone
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import generics, permissions, serializers, status
from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from apps.accounts.models import User
from apps.accounts.serializers import (
    AccountDeleteSerializer,
    LoginSerializer,
    PasswordChangeSerializer,
    PasswordForgotSerializer,
    PasswordResetSerializer,
    RegisterSerializer,
    ResendVerificationSerializer,
    UserMeSerializer,
    VerifiedTokenObtainPairSerializer,
    VerifiedTokenRefreshSerializer,
    VerifyEmailSerializer,
)
from apps.accounts.emails import (
    send_password_reset_email,
    send_verification_email,
)
from apps.accounts.services import (
    create_email_verification_token,
    create_password_reset_token,
    reset_password_with_token,
    revoke_user_sessions,
    verify_email_with_token,
)
from apps.common.throttles import (
    LoginRateThrottle,
    PasswordResetThrottle,
    RegisterRateThrottle,
)


logger = logging.getLogger(__name__)


class EmailDeliveryUnavailable(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = "Unable to send verification email right now. Please try again later."
    default_code = "service_unavailable"


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]
    throttle_classes = [RegisterRateThrottle]

    @extend_schema(
        operation_id="auth_register",
        responses={201: UserMeSerializer},
    )
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        raw_token = create_email_verification_token(user)
        email_sent = True
        try:
            send_verification_email(user, raw_token)
        except Exception:
            email_sent = False
            logger.exception("Failed to send verification email during registration for user %s", user.id)

        headers = self.get_success_headers(serializer.data)
        message = (
            f"Registration successful. We sent a verification link to {user.email}. Please verify your email before signing in."
            if email_sent
            else (
                f"Registration successful for {user.email}, but we could not send the verification email right now. "
                "Please request a verification email again before signing in."
            )
        )
        return Response(
            {
                "user": UserMeSerializer(user).data,
                "email_sent": email_sent,
                "_message": message,
            },
            status=status.HTTP_201_CREATED,
            headers=headers,
        )


class VerifyEmailView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(
        operation_id="auth_verify_email",
        request=VerifyEmailSerializer,
        responses={200: UserMeSerializer},
    )
    def post(self, request):
        serializer = VerifyEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        token = serializer.validated_data["token"]
        success, message, user = verify_email_with_token(token)

        if not success:
            raise serializers.ValidationError({"token": [message]})

        return Response(
            {
                "user": UserMeSerializer(user).data if user else None,
                "_message": message,
            },
            status=status.HTTP_200_OK,
        )


class ResendVerificationView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [PasswordResetThrottle]

    @extend_schema(
        operation_id="auth_resend_verification",
        request=ResendVerificationSerializer,
        responses={200: inline_serializer("ResendResponse", fields={"_message": serializers.CharField()})},
    )
    def post(self, request):
        serializer = ResendVerificationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"].strip().lower()
        user = User.objects.filter(email=email, is_active=True).first()

        if user and not user.is_email_verified:
            raw_token = create_email_verification_token(user)
            try:
                send_verification_email(user, raw_token)
            except Exception as exc:
                logger.exception("Failed to resend verification email for user %s", user.id)
                raise EmailDeliveryUnavailable() from exc

        return Response(
            {"_message": "If your account exists and is unverified, a new verification link has been sent."},
            status=status.HTTP_200_OK,
        )


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [LoginRateThrottle]

    @extend_schema(
        operation_id="auth_login",
        request=LoginSerializer,
        responses={200: UserMeSerializer},
    )
    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data["user"]
        login(request, user)

        user.last_login_at = timezone.now()
        x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if x_forwarded_for:
            user.last_login_ip = x_forwarded_for.split(",")[0].strip()
        else:
            user.last_login_ip = request.META.get("REMOTE_ADDR")
        user.save(update_fields=["last_login_at", "last_login_ip"])

        return Response(
            {
                "user": UserMeSerializer(user).data,
                "_message": "Login successful.",
            },
            status=status.HTTP_200_OK,
        )


class VerifiedTokenObtainPairView(TokenObtainPairView):
    serializer_class = VerifiedTokenObtainPairSerializer
    throttle_classes = [LoginRateThrottle]


class VerifiedTokenRefreshView(TokenRefreshView):
    serializer_class = VerifiedTokenRefreshSerializer


class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        operation_id="auth_logout",
        request=None,
        responses={200: inline_serializer("LogoutResponse", fields={"_message": serializers.CharField()})},
    )
    def post(self, request):
        logout(request)
        return Response(
            {"_message": "Logged out successfully."},
            status=status.HTTP_200_OK,
        )


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = UserMeSerializer
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(operation_id="auth_me_retrieve")
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(operation_id="auth_me_partial_update")
    def patch(self, request, *args, **kwargs):
        return super().patch(request, *args, **kwargs)

    @extend_schema(operation_id="auth_me_update")
    def put(self, request, *args, **kwargs):
        return super().put(request, *args, **kwargs)

    def get_object(self):
        return self.request.user


class PasswordForgotView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [PasswordResetThrottle]

    @extend_schema(
        operation_id="auth_password_forgot",
        request=PasswordForgotSerializer,
        responses={202: inline_serializer("ForgotResponse", fields={"_message": serializers.CharField()})},
    )
    def post(self, request):
        serializer = PasswordForgotSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"].strip().lower()
        user = User.objects.filter(email=email, is_active=True).first()

        if user:
            raw_token = create_password_reset_token(user)
            send_password_reset_email(user, raw_token)

        return Response(
            {"_message": "If an account exists with this email, a password reset link has been sent."},
            status=status.HTTP_202_ACCEPTED,
        )


class PasswordResetView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(
        operation_id="auth_password_reset",
        request=PasswordResetSerializer,
        responses={200: inline_serializer("ResetResponse", fields={"_message": serializers.CharField()})},
    )
    def post(self, request):
        serializer = PasswordResetSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        token = serializer.validated_data["token"]
        new_password = serializer.validated_data["new_password"]

        success, message, _ = reset_password_with_token(token, new_password)
        if not success:
            raise serializers.ValidationError({"token": [message]})

        return Response(
            {"_message": message},
            status=status.HTTP_200_OK,
        )


class PasswordChangeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        operation_id="auth_password_change",
        request=PasswordChangeSerializer,
        responses={200: inline_serializer("ChangeResponse", fields={"_message": serializers.CharField()})},
    )
    def post(self, request):
        serializer = PasswordChangeSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)

        user = request.user
        new_password = serializer.validated_data["new_password"]
        user.set_password(new_password)
        user.save(update_fields=["password"])

        update_session_auth_hash(request, user)

        current_session_key = request.session.session_key
        revoke_user_sessions(user, keep_session_key=current_session_key)

        return Response(
            {"_message": "Password changed successfully. All other sessions have been signed out."},
            status=status.HTTP_200_OK,
        )


class AccountDeleteView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        operation_id="auth_account_delete",
        request=AccountDeleteSerializer,
        responses={200: inline_serializer("DeleteResponse", fields={"_message": serializers.CharField()})},
    )
    def delete(self, request):
        serializer = AccountDeleteSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)

        user = request.user

        from apps.github_portfolio.social_views import remove_link

        remove_link(user)
        user.anonymize_and_delete()
        revoke_user_sessions(user)
        logout(request)

        return Response(
            {"_message": "Your account has been deleted and personal data anonymised."},
            status=status.HTTP_200_OK,
        )


class CsrfTokenView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(
        operation_id="auth_csrf_token",
        responses={200: inline_serializer("CsrfResponse", fields={"csrfToken": serializers.CharField()})},
    )
    def get(self, request):
        token = get_token(request)
        return Response(
            {"csrfToken": token},
            status=status.HTTP_200_OK,
        )


class DataExportView(APIView):
    """
    DPDP Right-to-Access endpoint returning a structured export of all personal
    and academic/career records owned by the authenticated user.
    Never exposes password hashes or raw authentication tokens.
    """

    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        operation_id="auth_data_export",
        summary="Export all personal, academic, career, and consent data for the current user",
    )
    def get(self, request):
        from apps.academics.models import Assignment, Exam, Subject
        from apps.analytics.models import DailyRollup, StudentStreak
        from apps.careers.models import CareerGoal, ReadinessSnapshot, StudentSkill
        from apps.github_portfolio.models import GitHubProfile, GitHubRepository
        from apps.github_portfolio.social_models import ConsentRecord, LinkedProfile
        from apps.institutional.models import DriveApplication
        from apps.interviews.models import (
            DSASubmission,
            InterviewSession,
            MentorConversation,
        )
        from apps.resumes.models import Resume
        from apps.roadmap.models import Roadmap
        from apps.students.models import StudentProfile

        u = request.user
        profile = StudentProfile.objects.filter(user=u, deleted_at__isnull=True).select_related("college").first()

        export_payload = {
            "schema_version": "1.0",
            "exported_at": timezone.now().isoformat(),
            "account": {
                "id": str(u.id),
                "email": u.email,
                "first_name": u.first_name,
                "last_name": u.last_name,
                "phone_number": u.phone_number,
                "role": u.role,
                "plan": u.plan,
                "is_email_verified": u.is_email_verified,
                "email_verified_at": u.email_verified_at.isoformat() if u.email_verified_at else None,
                "created_at": u.created_at.isoformat() if u.created_at else None,
            },
            "profile": None,
            "skills": [],
            "career_goals": [],
            "readiness_snapshots": [],
            "roadmaps": [],
            "academics": {"subjects": [], "assignments": [], "exams": []},
            "resumes": [],
            "interviews": [],
            "dsa_submissions": [],
            "mentor_conversations": [],
            "github_portfolio": None,
            "linked_accounts": [
                {
                    "provider": lp.provider,
                    "data": lp.data,
                    "updated_at": lp.updated_at.isoformat() if lp.updated_at else None,
                }
                for lp in LinkedProfile.objects.filter(user=u).order_by("provider")
            ],
            "consent_records": [
                {
                    "provider": cr.provider,
                    "notice_version": cr.notice_version,
                    "given_at": cr.given_at.isoformat() if cr.given_at else None,
                    "withdrawn_at": cr.withdrawn_at.isoformat() if cr.withdrawn_at else None,
                }
                for cr in ConsentRecord.objects.filter(user=u).order_by("-given_at")
            ],
            "drive_applications": [],
            "analytics": {"streak": None, "daily_rollups": []},
        }

        if profile:
            export_payload["profile"] = {
                "id": str(profile.id),
                "college": profile.college.name if profile.college else profile.college_name_override or None,
                "course": profile.course,
                "branch": profile.branch,
                "current_year": profile.current_year,
                "current_semester": profile.current_semester,
                "graduation_year": profile.graduation_year,
                "state": profile.state,
                "city": profile.city,
                "timezone": profile.timezone,
                "target_job_role_title": profile.target_job_role_title,
                "target_salary_min": str(profile.target_salary_min) if profile.target_salary_min is not None else None,
                "target_salary_max": str(profile.target_salary_max) if profile.target_salary_max is not None else None,
                "currency": profile.currency,
                "preferred_work_mode": profile.preferred_work_mode,
                "preferred_locations": profile.preferred_locations,
                "daily_study_minutes": profile.daily_study_minutes,
                "github_username": profile.github_username,
                "linkedin_url": profile.linkedin_url,
                "onboarding_step": profile.onboarding_step,
                "onboarding_completed": profile.onboarding_completed,
            }

            export_payload["skills"] = [
                {
                    "name": ss.skill.name,
                    "slug": ss.skill.slug,
                    "category": ss.skill.category,
                    "level": ss.level,
                    "provenance": ss.provenance,
                    "evidence": ss.evidence,
                    "last_used_at": ss.last_used_at.isoformat() if ss.last_used_at else None,
                }
                for ss in StudentSkill.objects.filter(profile=profile, deleted_at__isnull=True).select_related("skill")
            ]

            export_payload["career_goals"] = [
                {
                    "role_slug": cg.role.slug,
                    "role_title": cg.role.title,
                    "is_primary": cg.is_primary,
                    "target_date": cg.target_date.isoformat() if cg.target_date else None,
                    "notes": cg.notes,
                }
                for cg in CareerGoal.objects.filter(profile=profile).select_related("role")
            ]

            export_payload["readiness_snapshots"] = [
                {
                    "snapshot_date": snap.snapshot_date.isoformat(),
                    "score": snap.score,
                    "confidence": snap.confidence,
                    "weights_version": snap.weights_version,
                    "components": snap.components,
                }
                for snap in ReadinessSnapshot.objects.filter(profile=profile).order_by("-snapshot_date")
            ]

            roadmaps_out = []
            for rm in (
                Roadmap.objects.filter(profile=profile, deleted_at__isnull=True)
                .select_related("role")
                .prefetch_related("milestones__tasks")
            ):
                roadmaps_out.append(
                    {
                        "id": str(rm.id),
                        "title": rm.title,
                        "role": rm.role.title if rm.role else None,
                        "is_active": rm.is_active,
                        "milestones": [
                            {
                                "title": m.title,
                                "order": m.order,
                                "target_level": m.target_level,
                                "status": m.status,
                                "tasks": [
                                    {
                                        "title": t.title,
                                        "skill_slug": t.skill_slug,
                                        "status": t.status,
                                        "estimated_minutes": t.estimated_minutes,
                                        "completed_at": t.completed_at.isoformat() if t.completed_at else None,
                                    }
                                    for t in m.tasks.all().order_by("order")
                                ],
                            }
                            for m in rm.milestones.all().order_by("order")
                        ],
                    }
                )
            export_payload["roadmaps"] = roadmaps_out

            export_payload["academics"] = {
                "subjects": [
                    {
                        "name": s.name,
                        "code": s.code,
                        "semester": s.semester,
                        "credits": s.credits,
                    }
                    for s in Subject.objects.filter(profile=profile, deleted_at__isnull=True)
                ],
                "assignments": [
                    {
                        "title": a.title,
                        "subject": a.subject.name,
                        "due_date": a.due_date.isoformat(),
                        "status": a.status,
                        "max_marks": a.max_marks,
                        "marks_obtained": a.marks_obtained,
                    }
                    for a in Assignment.objects.filter(subject__profile=profile, deleted_at__isnull=True).select_related("subject")
                ],
                "exams": [
                    {
                        "title": ex.title,
                        "subject": ex.subject.name,
                        "exam_date": ex.exam_date.isoformat(),
                        "weight_percentage": ex.weight_percentage,
                        "target_marks": ex.target_marks,
                        "marks_obtained": ex.marks_obtained,
                    }
                    for ex in Exam.objects.filter(subject__profile=profile, deleted_at__isnull=True).select_related("subject")
                ],
            }

            export_payload["resumes"] = [
                {
                    "id": str(r.id),
                    "title": r.title,
                    "is_primary": r.is_primary,
                    "ats_score": r.ats_score,
                    "sections": r.sections,
                    "raw_content": r.raw_content,
                    "updated_at": r.updated_at.isoformat() if r.updated_at else None,
                }
                for r in Resume.objects.filter(profile=profile, deleted_at__isnull=True)
            ]

            export_payload["interviews"] = [
                {
                    "id": str(iv.id),
                    "title": iv.title,
                    "interview_type": iv.interview_type,
                    "status": iv.status,
                    "overall_score": iv.overall_score,
                    "technical_score": iv.technical_score,
                    "communication_score": iv.communication_score,
                    "messages": [
                        {
                            "role": m.role,
                            "content": m.content,
                            "created_at": m.created_at.isoformat(),
                        }
                        for m in iv.messages.all().order_by("created_at")
                    ],
                }
                for iv in InterviewSession.objects.filter(profile=profile, deleted_at__isnull=True).prefetch_related("messages")
            ]

            export_payload["dsa_submissions"] = [
                {
                    "problem": sub.problem.title,
                    "language": sub.language,
                    "status": sub.status,
                    "passed": sub.passed,
                    "runtime_ms": sub.runtime_ms,
                    "created_at": sub.created_at.isoformat() if sub.created_at else None,
                }
                for sub in DSASubmission.objects.filter(profile=profile).select_related("problem")
            ]

            export_payload["mentor_conversations"] = [
                {
                    "id": str(mc.id),
                    "messages": [
                        {
                            "sender": mm.sender,
                            "message": mm.message,
                            "citations": mm.citations,
                            "created_at": mm.created_at.isoformat() if mm.created_at else None,
                        }
                        for mm in mc.messages.all().order_by("created_at")
                    ],
                }
                for mc in MentorConversation.objects.filter(profile=profile).prefetch_related("messages")
            ]

            gh_prof = GitHubProfile.objects.filter(student=profile, deleted_at__isnull=True).first()
            if gh_prof:
                export_payload["github_portfolio"] = {
                    "username": gh_prof.username,
                    "profile_url": gh_prof.profile_url,
                    "public_repos_count": gh_prof.public_repos_count,
                    "total_stars_count": gh_prof.total_stars_count,
                    "top_languages": gh_prof.top_languages,
                    "overall_relevance_score": str(gh_prof.overall_relevance_score),
                    "repositories": [
                        {
                            "name": repo.name,
                            "full_name": repo.full_name,
                            "language": repo.language,
                            "stars_count": repo.stars_count,
                            "role_relevance_score": str(repo.role_relevance_score),
                            "is_featured": repo.is_featured,
                        }
                        for repo in GitHubRepository.objects.filter(github_profile=gh_prof, deleted_at__isnull=True)
                    ],
                }

            export_payload["drive_applications"] = [
                {
                    "company_name": da.drive.company_name,
                    "role_title": da.drive.role_title,
                    "drive_date": da.drive.drive_date.isoformat(),
                    "status": da.status,
                    "notes": da.notes,
                }
                for da in DriveApplication.objects.filter(student=profile, deleted_at__isnull=True).select_related("drive")
            ]

            streak = StudentStreak.objects.filter(student=profile).first()
            export_payload["analytics"] = {
                "streak": {
                    "current_streak": streak.current_streak,
                    "longest_streak": streak.longest_streak,
                    "total_active_days": streak.total_active_days,
                    "last_active_date": streak.last_active_date.isoformat() if streak.last_active_date else None,
                }
                if streak
                else None,
                "daily_rollups": [
                    {
                        "date": dr.date.isoformat(),
                        "minutes_studied": dr.minutes_studied,
                        "tasks_completed": dr.tasks_completed,
                        "dsa_problems_solved": dr.dsa_problems_solved,
                        "interviews_completed": dr.interviews_completed,
                        "readiness_score": str(dr.readiness_score) if dr.readiness_score is not None else None,
                    }
                    for dr in DailyRollup.objects.filter(student=profile, deleted_at__isnull=True).order_by("-date")
                ],
            }

        return Response(export_payload, status=status.HTTP_200_OK)
