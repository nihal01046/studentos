from .base import *

DEBUG = False

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "unique-snowflake",
    }
}

EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

# Isolate unit tests from developer .env OAuth credentials unless explicitly overridden
GITHUB_CLIENT_ID = ""
GITHUB_CLIENT_SECRET = ""
