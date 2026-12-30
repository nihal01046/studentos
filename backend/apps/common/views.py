from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import permissions, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView


class APIRootView(APIView):
    """
    Public API status and service discovery endpoint mapped to `/`.
    """

    permission_classes = [permissions.AllowAny]

    @extend_schema(
        operation_id="api_root_status",
        summary="API health and root status",
        responses={
            200: inline_serializer(
                "APIRootStatusResponse",
                fields={
                    "service": serializers.CharField(),
                    "status": serializers.CharField(),
                    "version": serializers.CharField(),
                    "docs": serializers.CharField(),
                    "schema": serializers.CharField(),
                    "message": serializers.CharField(),
                },
            )
        },
    )
    def get(self, request):
        return Response(
            {
                "service": "GO StudentOS API",
                "status": "ok",
                "version": "1.0.0",
                "docs": "/api/docs/",
                "schema": "/api/schema/",
                "message": "API is running successfully",
                "_message": "API is running successfully",
            },
            status=status.HTTP_200_OK,
        )
