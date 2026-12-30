import json
from django.test import TestCase
from rest_framework import status


class RootAndPublicRoutesTests(TestCase):
    def test_root_returns_api_status_envelope(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        payload = json.loads(response.content.decode("utf-8"))
        self.assertTrue(payload["success"])
        self.assertEqual(payload["message"], "API is running successfully")
        self.assertEqual(payload["data"]["service"], "GO StudentOS API")
        self.assertEqual(payload["data"]["status"], "ok")
        self.assertEqual(payload["data"]["docs"], "/api/docs/")
        self.assertEqual(payload["data"]["schema"], "/api/schema/")

    def test_swagger_docs_and_schema_still_succeed(self):
        docs_response = self.client.get("/api/docs/")
        self.assertEqual(docs_response.status_code, status.HTTP_200_OK)

        schema_response = self.client.get("/api/schema/")
        self.assertEqual(schema_response.status_code, status.HTTP_200_OK)

    def test_existing_public_api_v1_csrf_still_succeeds(self):
        csrf_response = self.client.get("/api/v1/auth/csrf/")
        self.assertEqual(csrf_response.status_code, status.HTTP_200_OK)
        payload = json.loads(csrf_response.content.decode("utf-8"))
        self.assertTrue(payload["success"])
        self.assertIn("csrfToken", payload["data"])
