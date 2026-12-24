from rest_framework import permissions


class IsOwner(permissions.BasePermission):
    """
    Object-level permission to only allow owners of an object to view or edit it.
    """

    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False

        # If obj is User itself
        if hasattr(obj, "email") and hasattr(obj, "check_password"):
            return obj == request.user

        # If obj has user FK
        if hasattr(obj, "user"):
            return obj.user == request.user

        # If obj has profile FK
        if hasattr(obj, "profile") and hasattr(obj.profile, "user"):
            return obj.profile.user == request.user

        return False


class IsVerified(permissions.BasePermission):
    """
    Allows access only to authenticated users with verified email.
    """

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and getattr(request.user, "is_email_verified", False)
        )


class IsTPOOrAdmin(permissions.BasePermission):
    """
    Allows access only to Training & Placement Officers (tpo) or Admins.
    """

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and (
                getattr(request.user, "role", None) in ("tpo", "admin")
                or getattr(request.user, "is_superuser", False)
            )
        )


class IsAdminRole(permissions.BasePermission):
    """
    Allows access only to platform Administrators.
    """

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and (
                getattr(request.user, "role", None) == "admin"
                or getattr(request.user, "is_superuser", False)
            )
        )
