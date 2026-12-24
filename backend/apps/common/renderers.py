import json
from rest_framework import renderers


class EnvelopedJSONRenderer(renderers.JSONRenderer):
    """
    Standardizes every successful response into:
    {
        "success": true,
        "data": <payload>,
        "message": "Operation completed successfully"
    }
    Leaves already-enveloped payloads and OpenAPI schema responses intact.
    """

    def render(self, data, accepted_media_type=None, renderer_context=None):
        response = renderer_context.get("response") if renderer_context else None

        # Don't envelop if OpenAPI schema or already formatted
        view = renderer_context.get("view") if renderer_context else None
        view_name = getattr(view, "__class__", None).__name__ if view else ""
        if "Spectacular" in view_name or "Schema" in view_name:
            return super().render(data, accepted_media_type, renderer_context)

        if response is not None and response.status_code == 204:
            return b""

        if response is not None and response.status_code >= 400:
            # Error responses are formatted by custom_exception_handler
            if isinstance(data, dict) and "success" in data:
                return super().render(data, accepted_media_type, renderer_context)
            # Fallback if something bypassed exception handler
            data = {
                "success": False,
                "error": {
                    "code": "INTERNAL_ERROR" if response.status_code >= 500 else "VALIDATION_ERROR",
                    "message": "An error occurred.",
                    "details": data if isinstance(data, dict) else {"error": [str(data)]},
                },
            }
            return super().render(data, accepted_media_type, renderer_context)

        # Successful responses (< 400)
        if isinstance(data, dict) and "success" in data:
            return super().render(data, accepted_media_type, renderer_context)

        # Extract optional custom message if provided
        message = "Operation completed successfully"
        if isinstance(data, dict) and "_message" in data:
            message = data.pop("_message")

        enveloped_data = {
            "success": True,
            "data": data if data is not None else {},
            "message": message,
        }

        return super().render(enveloped_data, accepted_media_type, renderer_context)
