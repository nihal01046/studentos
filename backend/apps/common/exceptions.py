import logging
from rest_framework import exceptions, status
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

logger = logging.getLogger(__name__)

ERROR_CODE_MAP = {
    status.HTTP_400_BAD_REQUEST: "VALIDATION_ERROR",
    status.HTTP_401_UNAUTHORIZED: "NOT_AUTHENTICATED",
    status.HTTP_403_FORBIDDEN: "PERMISSION_DENIED",
    status.HTTP_404_NOT_FOUND: "NOT_FOUND",
    status.HTTP_409_CONFLICT: "CONFLICT",
    status.HTTP_429_TOO_MANY_REQUESTS: "RATE_LIMITED",
    status.HTTP_500_INTERNAL_SERVER_ERROR: "INTERNAL_ERROR",
    status.HTTP_503_SERVICE_UNAVAILABLE: "SERVICE_UNAVAILABLE",
}

DEFAULT_MESSAGES = {
    "VALIDATION_ERROR": "Invalid input provided.",
    "NOT_AUTHENTICATED": "Authentication credentials were not provided or are invalid.",
    "PERMISSION_DENIED": "You do not have permission to perform this action.",
    "NOT_FOUND": "The requested resource was not found.",
    "CONFLICT": "A conflict occurred with existing data.",
    "RATE_LIMITED": "Request was throttled. Please try again later.",
    "INTERNAL_ERROR": "An internal server error occurred.",
    "SERVICE_UNAVAILABLE": "This service is currently unavailable.",
}


def _clean_error_value(val):
    if isinstance(val, (int, float, bool)):
        return val
    return str(val)


def _normalize_details(data):
    """
    Recursively normalize error details into field -> [list of values] or mapped dict.
    Preserves integer lists when the field is a list of numeric identifiers like missing_steps.
    """
    if isinstance(data, dict):
        result = {}
        for k, v in data.items():
            if k == "missing_steps" and isinstance(v, (list, tuple)):
                result[k] = [int(item) for item in v if str(item).isdigit()]
            elif isinstance(v, (list, tuple)):
                result[k] = [_clean_error_value(item) for item in v]
            elif isinstance(v, dict):
                result[k] = _normalize_details(v)
            else:
                result[k] = [_clean_error_value(v)]
        return result
    elif isinstance(data, (list, tuple)):
        return {"non_field_errors": [_clean_error_value(item) for item in data]}
    else:
        return {"non_field_errors": [_clean_error_value(data)]}


def custom_exception_handler(exc, context):
    """
    Global exception handler that formats every error into:
    {
        "success": false,
        "error": {
            "code": "VALIDATION_ERROR",
            "message": "Human readable message",
            "details": {
                "field": ["reason"]
            }
        }
    }
    Enforces HTTP 401 NOT_AUTHENTICATED on all unauthenticated requests.
    """
    response = drf_exception_handler(exc, context)

    if response is None:
        logger.exception("Unhandled server exception: %s", exc)
        return Response(
            {
                "success": False,
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "An internal server error occurred. Please try again later.",
                    "details": {},
                },
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    # Standardize DRF unauthenticated status to HTTP 401
    if isinstance(exc, (exceptions.NotAuthenticated, exceptions.AuthenticationFailed)):
        response.status_code = status.HTTP_401_UNAUTHORIZED

    code = ERROR_CODE_MAP.get(response.status_code, "VALIDATION_ERROR" if response.status_code < 500 else "INTERNAL_ERROR")
    raw_data = response.data
    details = {}
    message = DEFAULT_MESSAGES.get(code, "An error occurred.")

    if isinstance(raw_data, dict):
        if "detail" in raw_data:
            detail_val = raw_data["detail"]
            if isinstance(detail_val, (list, tuple)) and detail_val:
                detail_val = detail_val[0]
            if hasattr(detail_val, "code"):
                if detail_val.code == "throttled":
                    code = "RATE_LIMITED"
                elif detail_val.code in ("not_authenticated", "authentication_failed"):
                    code = "NOT_AUTHENTICATED"
                    response.status_code = status.HTTP_401_UNAUTHORIZED
            message = str(detail_val)
            remaining = {k: v for k, v in raw_data.items() if k != "detail"}
            if remaining:
                details = _normalize_details(remaining)
        else:
            details = _normalize_details(raw_data)
            if "non_field_errors" in details and details["non_field_errors"]:
                message = str(details["non_field_errors"][0])
            elif details:
                first_key = next(iter(details))
                first_errs = details[first_key]
                if isinstance(first_errs, list) and first_errs:
                    message = f"{first_key}: {first_errs[0]}"
    elif isinstance(raw_data, list):
        details = {"non_field_errors": [_clean_error_value(x) for x in raw_data]}
        if raw_data:
            message = str(raw_data[0])
    else:
        message = str(raw_data)

    payload = {
        "success": False,
        "error": {
            "code": code,
            "message": message,
            "details": details,
        },
    }

    response.data = payload
    return response
