from rest_framework.throttling import AnonRateThrottle, SimpleRateThrottle, UserRateThrottle


class BurstAnonRateThrottle(AnonRateThrottle):
    scope = "anon"


class BurstUserRateThrottle(UserRateThrottle):
    scope = "user"


class RegisterRateThrottle(AnonRateThrottle):
    scope = "register"


class LoginRateThrottle(AnonRateThrottle):
    """
    Throttles login attempts by client IP.
    With rate '5/minute', 5 attempts pass and the 6th is throttled to HTTP 429.
    """
    scope = "login"


class PasswordResetThrottle(SimpleRateThrottle):
    """
    Throttles password reset requests by email or IP.
    """
    scope = "password_reset"

    def get_cache_key(self, request, view):
        email = request.data.get("email")
        if email:
            ident = email.strip().lower()
        else:
            ident = self.get_ident(request)
        return self.cache_format % {"scope": self.scope, "ident": ident}
