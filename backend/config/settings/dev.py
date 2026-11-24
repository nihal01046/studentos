from .base import *

DEBUG = True

ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]

EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# Relax burst auth throttles in dev to allow fast end-to-end smoke verification suites
REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["register"] = "60/minute"
REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["login"] = "60/minute"

