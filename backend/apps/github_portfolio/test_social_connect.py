from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from django.core import signing
from django.test import TestCase, override_settings
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.careers.models import Skill, StudentSkill
from apps.github_portfolio.social_models import ConsentRecord, LinkedProfile
from apps.github_portfolio.social_views import NOTICE_VERSION, OAuthUpstreamError
from apps.students.models import StudentProfile


@override_settings(
    FRONTEND_URL="http://localhost:3000",
    GITHUB_CLIENT_ID="test-client-id",
    GITHUB_CLIENT_SECRET="test-client-secret",
)
class SocialConnectTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user_a = User.objects.create_user(
            email="oauth-a@example.com",
            password="StrongPassword123!",
            first_name="Student",
            last_name="A",
        )
        self.profile_a, _ = StudentProfile.objects.get_or_create(user=self.user_a)
        self.user_b = User.objects.create_user(
            email="oauth-b@example.com",
            password="StrongPassword123!",
            first_name="Student",
            last_name="B",
        )
        self.profile_b, _ = StudentProfile.objects.get_or_create(user=self.user_b)
        self.py_skill, _ = Skill.objects.get_or_create(
            slug="python",
            defaults={"name": "Python", "category": "language"},
        )
        self.ts_skill, _ = Skill.objects.get_or_create(
            slug="typescript",
            defaults={"name": "TypeScript", "category": "language"},
        )
        self.js_skill, _ = Skill.objects.get_or_create(
            slug="javascript",
            defaults={"name": "JavaScript", "category": "language"},
        )

    def test_unauthenticated_requests_return_401(self):
        for method, url in [
            ("get", "/api/connect/github/start/"),
            ("post", "/api/connect/github/start/"),
            ("get", "/api/connect/github/"),
            ("post", "/api/connect/github/"),
            ("delete", "/api/connect/github/"),
            ("get", "/api/connect/"),
            ("delete", "/api/connect/"),
        ]:
            res = getattr(self.client, method)(url, {}, format="json")
            self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED, f"{method.upper()} {url}")

    def test_unknown_provider_returns_404(self):
        self.client.force_authenticate(user=self.user_a)
        res = self.client.get("/api/connect/unknown/start/")
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)
        res_del = self.client.delete("/api/connect/unknown/")
        self.assertEqual(res_del.status_code, status.HTTP_404_NOT_FOUND)

    def test_start_get_returns_notice_and_config_state(self):
        self.client.force_authenticate(user=self.user_a)
        res = self.client.get("/api/connect/github/start/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.json()["data"]
        self.assertEqual(data["version"], NOTICE_VERSION)
        self.assertIn("GitHub username", data["notice"])
        self.assertIn("age", data["notice_details"])
        self.assertTrue(data["configured"])
        self.assertEqual(data["callback_url"], "http://localhost:3000/connect/github")

    def test_start_post_requires_both_checkboxes_and_current_version(self):
        self.client.force_authenticate(user=self.user_a)
        for bad_payload in [
            {"agreed": False, "is_adult": True, "version": NOTICE_VERSION},
            {"agreed": True, "is_adult": False, "version": NOTICE_VERSION},
            {"agreed": True, "is_adult": True, "version": "0"},
            {"agreed": "yes", "is_adult": True, "version": NOTICE_VERSION},
        ]:
            res = self.client.post("/api/connect/github/start/", bad_payload, format="json")
            self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(ConsentRecord.objects.filter(user=self.user_a).count(), 0)

    @override_settings(GITHUB_CLIENT_ID="", GITHUB_CLIENT_SECRET="")
    def test_start_post_honest_503_when_oauth_unconfigured(self):
        self.client.force_authenticate(user=self.user_a)
        res = self.client.post(
            "/api/connect/github/start/",
            {"agreed": True, "is_adult": True, "version": NOTICE_VERSION},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertEqual(res.json()["error"]["code"], "OAUTH_NOT_CONFIGURED")
        self.assertEqual(ConsentRecord.objects.filter(user=self.user_a).count(), 0)

    def test_start_post_records_consent_once_and_builds_signed_authorize_url(self):
        self.client.force_authenticate(user=self.user_a)
        payload = {"agreed": True, "is_adult": True, "version": NOTICE_VERSION}
        res = self.client.post("/api/connect/github/start/", payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        url = res.json()["data"]["url"]
        parsed = urlparse(url)
        qs = parse_qs(parsed.query)
        self.assertEqual(parsed.netloc, "github.com")
        self.assertEqual(qs["client_id"][0], "test-client-id")
        self.assertEqual(qs["redirect_uri"][0], "http://localhost:3000/connect/github")
        state_data = signing.loads(qs["state"][0], salt="oauth-github", max_age=600)
        self.assertEqual(state_data["user"], str(self.user_a.pk))

        # Calling start again reuses existing active consent rather than duplicating
        self.client.post("/api/connect/github/start/", payload, format="json")
        self.assertEqual(
            ConsentRecord.objects.filter(user=self.user_a, provider="github", withdrawn_at__isnull=True).count(),
            1,
        )

    def test_connect_rejects_invalid_or_cross_user_state_or_missing_consent(self):
        self.client.force_authenticate(user=self.user_b)
        res_bad = self.client.post(
            "/api/connect/github/",
            {"code": "abc", "state": "not-valid-state"},
            format="json",
        )
        self.assertEqual(res_bad.status_code, status.HTTP_400_BAD_REQUEST)

        state_a = signing.dumps({"user": str(self.user_a.pk)}, salt="oauth-github")
        res_cross = self.client.post(
            "/api/connect/github/",
            {"code": "abc", "state": state_a},
            format="json",
        )
        self.assertEqual(res_cross.status_code, status.HTTP_400_BAD_REQUEST)

        state_b = signing.dumps({"user": str(self.user_b.pk)}, salt="oauth-github")
        res_no_consent = self.client.post(
            "/api/connect/github/",
            {"code": "abc", "state": state_b},
            format="json",
        )
        self.assertEqual(res_no_consent.status_code, status.HTTP_403_FORBIDDEN)

    @patch("apps.github_portfolio.social_views.get_json")
    @patch("apps.github_portfolio.social_views._post_form_json")
    def test_full_oauth_flow_persists_profile_skills_without_storing_token_and_disconnects_cleanly(
        self, mock_post_form, mock_get_json
    ):
        # Preserve an existing higher-confidence quiz skill for JavaScript
        StudentSkill.objects.create(
            profile=self.profile_a,
            skill=self.js_skill,
            level=92,
            provenance="quiz",
        )

        self.client.force_authenticate(user=self.user_a)
        start_res = self.client.post(
            "/api/connect/github/start/",
            {"agreed": True, "is_adult": True, "version": NOTICE_VERSION},
            format="json",
        )
        self.assertEqual(start_res.status_code, status.HTTP_200_OK)
        state = parse_qs(urlparse(start_res.json()["data"]["url"]).query)["state"][0]

        mock_post_form.return_value = {"access_token": "gho_secret_token_never_stored"}
        mock_get_json.side_effect = [
            {
                "login": "nihal-dev",
                "avatar_url": "https://avatars.githubusercontent.com/u/1?v=4",
                "public_repos": 12,
            },
            [
                {"name": "api-core", "fork": False, "language": "Python"},
                {"name": "cli-tool", "fork": False, "language": "Python"},
                {"name": "web-app", "fork": False, "language": "TypeScript"},
                {"name": "js-sample", "fork": False, "language": "JavaScript"},
                {"name": "forked-rust-repo", "fork": True, "language": "Rust"},
            ],
        ]

        connect_res = self.client.post(
            "/api/connect/github/",
            {"code": "oauth-code-123", "state": state},
            format="json",
        )
        self.assertEqual(connect_res.status_code, status.HTTP_200_OK)
        body = connect_res.json()["data"]
        self.assertEqual(body["username"], "nihal-dev")
        self.assertEqual(body["public_repos"], 12)
        self.assertEqual(body["skills"], ["python", "typescript", "javascript"])
        self.assertNotIn("rust", body["skills"])  # forked repos ignored

        linked = LinkedProfile.objects.get(user=self.user_a, provider="github")
        self.assertNotIn("gho_secret_token", str(linked.data))

        # Python synced with github provenance; JS quiz skill preserved untouched
        py_student_skill = StudentSkill.objects.get(
            profile=self.profile_a, skill=self.py_skill, deleted_at__isnull=True
        )
        self.assertEqual(py_student_skill.provenance, "github")
        js_student_skill = StudentSkill.objects.get(
            profile=self.profile_a, skill=self.js_skill, deleted_at__isnull=True
        )
        self.assertEqual(js_student_skill.provenance, "quiz")
        self.assertEqual(js_student_skill.level, 92)

        # GET /api/connect/ lists the linked profile & active consent
        list_res = self.client.get("/api/connect/")
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_res.json()["data"]["links"]), 1)

        # Disconnect single provider withdraws consent and deletes github_oauth skills only
        del_res = self.client.delete("/api/connect/github/")
        self.assertEqual(del_res.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(LinkedProfile.objects.filter(user=self.user_a, provider="github").exists())
        consent = ConsentRecord.objects.get(user=self.user_a, provider="github")
        self.assertIsNotNone(consent.withdrawn_at)
        self.assertFalse(
            StudentSkill.objects.filter(
                profile=self.profile_a, skill=self.py_skill, deleted_at__isnull=True
            ).exists()
        )
        self.assertTrue(
            StudentSkill.objects.filter(
                profile=self.profile_a, skill=self.js_skill, deleted_at__isnull=True
            ).exists()
        )

    @patch("apps.github_portfolio.social_views._post_form_json")
    def test_upstream_failure_returns_502_and_delete_all_works(self, mock_post_form):
        self.client.force_authenticate(user=self.user_a)
        ConsentRecord.objects.create(user=self.user_a, provider="github", notice_version=NOTICE_VERSION)
        state = signing.dumps({"user": str(self.user_a.pk)}, salt="oauth-github")

        mock_post_form.side_effect = OAuthUpstreamError("timeout")
        res = self.client.post("/api/connect/github/", {"code": "abc", "state": state}, format="json")
        self.assertEqual(res.status_code, status.HTTP_502_BAD_GATEWAY)

        LinkedProfile.objects.create(
            user=self.user_a,
            provider="github",
            data={"username": "temp", "avatar": "", "public_repos": 0, "skills": []},
        )
        del_all = self.client.delete("/api/connect/")
        self.assertEqual(del_all.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(LinkedProfile.objects.filter(user=self.user_a).exists())
        self.assertFalse(
            ConsentRecord.objects.filter(user=self.user_a, withdrawn_at__isnull=True).exists()
        )

    def test_account_deletion_removes_linked_profiles_and_withdraws_consents(self):
        self.client.force_authenticate(user=self.user_a)
        ConsentRecord.objects.create(user=self.user_a, provider="github", notice_version=NOTICE_VERSION)
        LinkedProfile.objects.create(
            user=self.user_a,
            provider="github",
            data={"username": "nihal-dev", "avatar": "", "public_repos": 3, "skills": ["python"]},
        )

        res = self.client.delete(
            "/api/v1/auth/account/",
            {"password": "StrongPassword123!", "confirmation": "DELETE"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertFalse(LinkedProfile.objects.filter(user=self.user_a).exists())
        self.assertFalse(
            ConsentRecord.objects.filter(user=self.user_a, withdrawn_at__isnull=True).exists()
        )

    @override_settings(
        LINKEDIN_CLIENT_ID="li-client-id",
        LINKEDIN_CLIENT_SECRET="li-client-secret",
    )
    @patch("apps.github_portfolio.social_views.get_json")
    @patch("apps.github_portfolio.social_views._post_form_json")
    def test_linkedin_oauth_notice_start_connect_and_disconnect(self, mock_post_form, mock_get_json):
        self.client.force_authenticate(user=self.user_a)

        # GET /api/connect/linkedin/start/ returns OpenID LinkedIn notice & callback_url
        get_res = self.client.get("/api/connect/linkedin/start/")
        self.assertEqual(get_res.status_code, status.HTTP_200_OK)
        gdata = get_res.json()["data"]
        self.assertTrue(gdata["configured"])
        self.assertEqual(gdata["callback_url"], "http://localhost:3000/connect/linkedin")
        self.assertIn("LinkedIn", gdata["notice_details"]["what_we_collect"])

        # POST /api/connect/linkedin/start/ records consent and builds linkedin authorize URL
        start_res = self.client.post(
            "/api/connect/linkedin/start/",
            {"agreed": True, "is_adult": True, "version": NOTICE_VERSION},
            format="json",
        )
        self.assertEqual(start_res.status_code, status.HTTP_200_OK)
        parsed = urlparse(start_res.json()["data"]["url"])
        qs = parse_qs(parsed.query)
        self.assertEqual(parsed.netloc, "www.linkedin.com")
        self.assertEqual(qs["redirect_uri"][0], "http://localhost:3000/connect/linkedin")
        self.assertEqual(qs["scope"][0], "openid profile email")
        state = qs["state"][0]

        mock_post_form.return_value = {"access_token": "li_secret_token_never_stored"}
        mock_get_json.return_value = {
            "sub": "li_sub_999",
            "name": "Meera Nair",
            "email": "meera@example.com",
            "picture": "https://media.licdn.com/meera.jpg",
        }

        conn_res = self.client.post(
            "/api/connect/linkedin/",
            {"code": "li-code-123", "state": state},
            format="json",
        )
        self.assertEqual(conn_res.status_code, status.HTTP_200_OK)
        cdata = conn_res.json()["data"]
        self.assertEqual(cdata["sub"], "li_sub_999")
        self.assertEqual(cdata["name"], "Meera Nair")
        self.assertEqual(cdata["email"], "meera@example.com")

        lp = LinkedProfile.objects.get(user=self.user_a, provider="linkedin")
        self.assertNotIn("li_secret_token", str(lp.data))

        del_res = self.client.delete("/api/connect/linkedin/")
        self.assertEqual(del_res.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(LinkedProfile.objects.filter(user=self.user_a, provider="linkedin").exists())
        consent = ConsentRecord.objects.get(user=self.user_a, provider="linkedin")
        self.assertIsNotNone(consent.withdrawn_at)

    @override_settings(LINKEDIN_CLIENT_ID="", LINKEDIN_CLIENT_SECRET="")
    def test_linkedin_oauth_honest_503_when_unconfigured(self):
        self.client.force_authenticate(user=self.user_a)
        res = self.client.post(
            "/api/connect/linkedin/start/",
            {"agreed": True, "is_adult": True, "version": NOTICE_VERSION},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertEqual(res.json()["error"]["code"], "OAUTH_NOT_CONFIGURED")
