from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework_simplejwt.serializers import (
    TokenObtainPairSerializer,
    TokenRefreshSerializer,
)
from rest_framework_simplejwt.settings import api_settings as jwt_settings
from apps.accounts.models import User


def ensure_email_verified(user) -> None:
    """Reject sign-in or token issuance until the user's email address is verified."""
    if not getattr(user, "is_email_verified", False):
        raise serializers.ValidationError({"detail": "Please verify your email before signing in."})


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ("id", "email", "password", "password_confirm", "first_name", "last_name")
        read_only_fields = ("id",)

    def validate_email(self, value):
        normalized = value.strip().lower()
        if User.objects.filter(email=normalized).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return normalized

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError({"password_confirm": ["Passwords do not match."]})
        try:
            validate_password(attrs["password"])
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)})
        return attrs

    def create(self, validated_data):
        validated_data.pop("password_confirm")
        password = validated_data.pop("password")
        return User.objects.create_user(password=password, **validated_data)


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        email = attrs.get("email", "").strip().lower()
        password = attrs.get("password")

        user = authenticate(email=email, password=password)
        if not user:
            # Generic error message to prevent user enumeration
            raise serializers.ValidationError({"detail": "Invalid email or password."})

        if not user.is_active:
            raise serializers.ValidationError({"detail": "This account is inactive or has been deleted."})

        ensure_email_verified(user)

        attrs["user"] = user
        return attrs


class VerifiedTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Issues JWT token pairs only after verifying credentials and email verification status."""

    def validate(self, attrs):
        if self.username_field in attrs and isinstance(attrs[self.username_field], str):
            attrs[self.username_field] = attrs[self.username_field].strip().lower()
        data = super().validate(attrs)
        ensure_email_verified(self.user)
        return data


class VerifiedTokenRefreshSerializer(TokenRefreshSerializer):
    """Refreshes JWT access tokens only when the user remains active and email-verified."""

    def validate(self, attrs):
        data = super().validate(attrs)
        refresh = self.token_class(attrs["refresh"])
        user_id = refresh.payload.get(jwt_settings.USER_ID_CLAIM)
        if user_id:
            user = User.objects.filter(**{jwt_settings.USER_ID_FIELD: user_id}).first()
            if user is not None:
                ensure_email_verified(user)
        return data


class UserMeSerializer(serializers.ModelSerializer):
    """
    Serializer for the current user's details.
    Role, plan, is_staff, and is_superuser are strictly read-only.
    """

    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "first_name",
            "last_name",
            "phone_number",
            "role",
            "plan",
            "is_staff",
            "is_email_verified",
            "created_at",
            "last_login_at",
        )
        read_only_fields = (
            "id",
            "email",
            "role",
            "plan",
            "is_staff",
            "is_email_verified",
            "created_at",
            "last_login_at",
        )

    def update(self, instance, validated_data):
        # Explicitly ensure role and plan cannot be updated even if passed
        validated_data.pop("role", None)
        validated_data.pop("plan", None)
        validated_data.pop("is_staff", None)
        validated_data.pop("is_superuser", None)
        validated_data.pop("email", None)
        return super().update(instance, validated_data)


class VerifyEmailSerializer(serializers.Serializer):
    token = serializers.CharField(required=True)


class ResendVerificationSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)


class PasswordForgotSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)


class PasswordResetSerializer(serializers.Serializer):
    token = serializers.CharField(required=True)
    new_password = serializers.CharField(write_only=True, min_length=8)
    new_password_confirm = serializers.CharField(write_only=True)

    def validate(self, attrs):
        if attrs["new_password"] != attrs["new_password_confirm"]:
            raise serializers.ValidationError({"new_password_confirm": ["Passwords do not match."]})
        validate_password(attrs["new_password"])
        return attrs


class PasswordChangeSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)
    new_password_confirm = serializers.CharField(write_only=True)

    def validate_current_password(self, value):
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Current password is incorrect.")
        return value

    def validate(self, attrs):
        if attrs["new_password"] != attrs["new_password_confirm"]:
            raise serializers.ValidationError({"new_password_confirm": ["Passwords do not match."]})
        validate_password(attrs["new_password"])
        return attrs


class AccountDeleteSerializer(serializers.Serializer):
    password = serializers.CharField(write_only=True)
    confirmation = serializers.CharField(required=True)

    def validate_confirmation(self, value):
        if value != "DELETE":
            raise serializers.ValidationError("You must type DELETE to confirm account deletion.")
        return value

    def validate_password(self, value):
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Password is incorrect.")
        return value
