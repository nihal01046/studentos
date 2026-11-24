import logging
import time

logger = logging.getLogger("studentos.requests")


class RequestLogMiddleware:
    """
    Middleware that logs method, path, status code, and latency for incoming API requests.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start_time = time.time()
        response = self.get_response(request)
        duration = time.time() - start_time

        if request.path.startswith("/api/"):
            user_id = getattr(request.user, "id", "anonymous") if hasattr(request, "user") else "anonymous"
            logger.info(
                "%s %s %s %.3fs user=%s",
                request.method,
                request.path,
                response.status_code,
                duration,
                user_id,
            )

        return response
