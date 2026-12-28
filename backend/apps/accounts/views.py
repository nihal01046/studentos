from django.contrib.auth import login, logout, update_session_auth_hash
from django.middleware.csrf import get_token
from django.utils import timezone
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import generics, permissions, serializers, status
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
        send_verification_email(user, raw_token)

        headers = self.get_success_headers(serializer.data)
        return Response(
            {
                "user": UserMeSerializer(user).data,
                "_message": "Registration successful. Please check your email to verify your account.",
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
            send_verification_email(user, raw_token)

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
