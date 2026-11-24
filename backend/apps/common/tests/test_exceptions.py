from django.test import TestCase
from rest_framework import exceptions, permissions, status
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory
from rest_framework.views import APIView
from rest_framework_simplejwt.authentication import JWTAuthentication
from apps.common.exceptions import custom_exception_handler


class DummyValidationFailView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        raise exceptions.ValidationError({"email": ["Email already exists."], "age": ["Must be 18+."]})


class DummyAuthFailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response({"status": "ok"})


class DummyNotFoundView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        raise exceptions.NotFound("Object not found.")


class ExceptionHandlerTests(TestCase):
    def setUp(self):
        self.factory = APIRequestFactory()

    def test_validation_error_envelope(self):
        request = self.factory.post("/dummy-val/")
        view = DummyValidationFailView.as_view()
        response = view(request)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        data = response.data
        self.assertFalse(data["success"])
        self.assertEqual(data["error"]["code"], "VALIDATION_ERROR")
        self.assertIn("email", data["error"]["details"])
        self.assertIn("Email already exists.", data["error"]["details"]["email"])
        self.assertIn("age", data["error"]["details"])

    def test_not_authenticated_envelope(self):
        request = self.factory.get("/dummy-auth/")
        view = DummyAuthFailView.as_view()
        response = view(request)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        data = response.data
        self.assertFalse(data["success"])
        self.assertEqual(data["error"]["code"], "NOT_AUTHENTICATED")

    def test_not_found_envelope(self):
        request = self.factory.get("/dummy-404/")
        view = DummyNotFoundView.as_view()
        response = view(request)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        data = response.data
        self.assertFalse(data["success"])
        self.assertEqual(data["error"]["code"], "NOT_FOUND")
