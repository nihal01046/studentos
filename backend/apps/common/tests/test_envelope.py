import json
from django.test import TestCase
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory
from rest_framework.views import APIView
from apps.common.renderers import EnvelopedJSONRenderer


class DummySuccessView(APIView):
    renderer_classes = [EnvelopedJSONRenderer]
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        return Response({"name": "Test Student", "score": 85})


class DummyMessageView(APIView):
    renderer_classes = [EnvelopedJSONRenderer]
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        return Response({"item": 1, "_message": "Custom message"})


class EnvelopedRendererTests(TestCase):
    def setUp(self):
        self.factory = APIRequestFactory()

    def test_successful_response_envelope(self):
        request = self.factory.get("/dummy/")
        view = DummySuccessView.as_view()
        response = view(request)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        response.render()
        content = json.loads(response.content.decode("utf-8"))
        self.assertTrue(content["success"])
        self.assertEqual(content["data"]["name"], "Test Student")
        self.assertEqual(content["data"]["score"], 85)
        self.assertEqual(content["message"], "Operation completed successfully")

    def test_custom_message_extraction(self):
        request = self.factory.get("/dummy-msg/")
        view = DummyMessageView.as_view()
        response = view(request)
        response.render()
        content = json.loads(response.content.decode("utf-8"))
        self.assertTrue(content["success"])
        self.assertEqual(content["message"], "Custom message")
        self.assertNotIn("_message", content["data"])
