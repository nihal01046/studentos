import os
from .base import *

DEBUG = True

ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]

EMAIL_HOST = os.environ.get("EMAIL_HOST", "").strip()
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "").strip()
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "").strip()
EMAIL_USE_TLS = os.environ.get("EMAIL_USE_TLS", "True") == "True"
EMAIL_USE_SSL = os.environ.get("EMAIL_USE_SSL", "False") == "True"

_configured_email_backend = os.environ.get("EMAIL_BACKEND", "").strip()
if _configured_email_backend:
    EMAIL_BACKEND = _configured_email_backend
elif EMAIL_HOST and EMAIL_HOST_USER and EMAIL_HOST_PASSWORD:
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
else:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# Relax burst auth throttles in dev to allow fast end-to-end smoke verification suites
REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["register"] = "60/minute"
REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["login"] = "60/minute"

