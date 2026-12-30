import datetime
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.institutional.aggregators import (
    compute_cohort_readiness_distribution,
    compute_cohort_skill_gaps,
    get_system_admin_metrics,
)
from apps.institutional.models import CollegePlacementDrive, DriveApplication
from apps.students.models import ReferenceCollege, StudentProfile


class InstitutionalAggregatorUnitTests(TestCase):
    def test_empty_cohort_distribution(self):
        res = compute_cohort_readiness_distribution(college_id=999999)
        self.assertEqual(res["total_students"], 0)
        self.assertTrue(res["small_sample_warning"])
        self.assertEqual(res["average_readiness"], 0.0)

    def test_admin_system_metrics(self):
        metrics = get_system_admin_metrics()
        self.assertIn("total_users", metrics)
        self.assertIn("total_students", metrics)
        self.assertIn("total_resumes_analyzed", metrics)
        self.assertIn("total_placement_drives", metrics)


class InstitutionalAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.college_a = ReferenceCollege.objects.create(
            name="Delhi Technological University",
            state="Delhi",
            city="New Delhi",
        )
        self.college_b = ReferenceCollege.objects.create(
            name="NIT Calicut",
            state="Kerala",
            city="Kozhikode",
        )

        # Student in College A
        self.student_a = User.objects.create_user(
            email="student_a@dtu.ac.in",
            password="StrongPassword123!",
            first_name="Student",
            last_name="A",
            role="student",
        )
        self.profile_a, _ = StudentProfile.objects.get_or_create(user=self.student_a)
        self.profile_a.college = self.college_a
        self.profile_a.course = "btech"
        self.profile_a.save()

        # Student in College B
        self.student_b = User.objects.create_user(
            email="student_b@nitc.ac.in",
            password="StrongPassword123!",
            first_name="Student",
            last_name="B",
            role="student",
        )
        self.profile_b, _ = StudentProfile.objects.get_or_create(user=self.student_b)
        self.profile_b.college = self.college_b
        self.profile_b.course = "btech"
        self.profile_b.save()

        # Mentor user
        self.mentor = User.objects.create_user(
            email="mentor@example.com",
            password="StrongPassword123!",
            first_name="Industry",
            last_name="Mentor",
            role="mentor",
        )

        # TPO in College A
        self.tpo_a = User.objects.create_user(
            email="tpo_a@dtu.ac.in",
            password="StrongPassword123!",
            first_name="TPO",
            last_name="A",
            role="tpo",
        )
        self.tpo_profile_a, _ = StudentProfile.objects.get_or_create(user=self.tpo_a)
        self.tpo_profile_a.college = self.college_a
        self.tpo_profile_a.save()

        # TPO in College B
        self.tpo_b = User.objects.create_user(
            email="tpo_b@nitc.ac.in",
            password="StrongPassword123!",
            first_name="TPO",
            last_name="B",
            role="tpo",
        )
        self.tpo_profile_b, _ = StudentProfile.objects.get_or_create(user=self.tpo_b)
        self.tpo_profile_b.college = self.college_b
        self.tpo_profile_b.save()

        # Admin user
        self.admin = User.objects.create_user(
            email="admin@studentos.local",
            password="StrongPassword123!",
            first_name="Platform",
            last_name="Admin",
            role="admin",
            is_staff=True,
        )

    def _drive_payload(self, company="Acme Systems India"):
        return {
            "company_name": company,
            "role_title": "Associate Backend Engineer",
            "drive_date": (datetime.date.today() + datetime.timedelta(days=14)).isoformat(),
            "eligible_courses": ["btech", "mca"],
            "minimum_readiness_score": 60.0,
            "package_lpa": 12.5,
            "description": "On-campus placement drive for software engineers.",
        }

    def test_get_college_cohort(self):
        self.client.force_authenticate(user=self.student_a)
        res = self.client.get("/api/v1/college/cohort/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.json()["data"]
        self.assertEqual(data["college_name"], "Delhi Technological University")
        self.assertIn("distribution", data)
        self.assertIn("top_skill_gaps", data)

    def test_role_authorization_for_drive_creation(self):
        payload = self._drive_payload()

        # Unauthenticated -> 401
        self.client.force_authenticate(user=None)
        self.assertEqual(
            self.client.post("/api/v1/college/drives/", payload, format="json").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        # Student -> 403
        self.client.force_authenticate(user=self.student_a)
        self.assertEqual(
            self.client.post("/api/v1/college/drives/", payload, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Mentor -> 403
        self.client.force_authenticate(user=self.mentor)
        self.assertEqual(
            self.client.post("/api/v1/college/drives/", payload, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # TPO -> 201
        self.client.force_authenticate(user=self.tpo_a)
        res_tpo = self.client.post("/api/v1/college/drives/", payload, format="json")
        self.assertEqual(res_tpo.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res_tpo.json()["data"]["college_id"], self.college_a.id)

        # Admin -> 201 (global drive)
        self.client.force_authenticate(user=self.admin)
        res_admin = self.client.post(
            "/api/v1/college/drives/",
            {**payload, "company_name": "Global Corp", "is_global": True},
            format="json",
        )
        self.assertEqual(res_admin.status_code, status.HTTP_201_CREATED)
        self.assertTrue(res_admin.json()["data"]["is_global"])

    def test_admin_metrics_authorization(self):
        # Unauthenticated -> 401
        self.client.force_authenticate(user=None)
        self.assertEqual(self.client.get("/api/v1/admin/metrics/").status_code, status.HTTP_401_UNAUTHORIZED)

        # Student -> 403
        self.client.force_authenticate(user=self.student_a)
        self.assertEqual(self.client.get("/api/v1/admin/metrics/").status_code, status.HTTP_403_FORBIDDEN)

        # Mentor -> 403
        self.client.force_authenticate(user=self.mentor)
        self.assertEqual(self.client.get("/api/v1/admin/metrics/").status_code, status.HTTP_403_FORBIDDEN)

        # TPO -> 403
        self.client.force_authenticate(user=self.tpo_a)
        self.assertEqual(self.client.get("/api/v1/admin/metrics/").status_code, status.HTTP_403_FORBIDDEN)

        # Admin -> 200
        self.client.force_authenticate(user=self.admin)
        res = self.client.get("/api/v1/admin/metrics/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.json()["data"]
        self.assertGreaterEqual(data["total_users"], 1)
        self.assertGreaterEqual(data["total_students"], 1)

    def test_college_scoping_and_cross_college_isolation(self):
        # TPO A creates a College A drive
        self.client.force_authenticate(user=self.tpo_a)
        res_create = self.client.post("/api/v1/college/drives/", self._drive_payload("CollegeA Systems"), format="json")
        self.assertEqual(res_create.status_code, status.HTTP_201_CREATED)
        drive_a_id = res_create.json()["data"]["id"]

        # TPO A cannot create a drive targeting College B -> 403
        res_cross_post = self.client.post(
            "/api/v1/college/drives/",
            {**self._drive_payload("Spoofed"), "college": self.college_b.id},
            format="json",
        )
        self.assertEqual(res_cross_post.status_code, status.HTTP_403_FORBIDDEN)

        # Student A sees Drive A and can apply -> 201
        self.client.force_authenticate(user=self.student_a)
        drives_a = self.client.get("/api/v1/college/drives/").json()["data"]
        self.assertTrue(any(d["id"] == drive_a_id for d in drives_a))
        res_apply_a = self.client.post(f"/api/v1/college/drives/{drive_a_id}/apply/", {"notes": "Ready"}, format="json")
        self.assertEqual(res_apply_a.status_code, status.HTTP_201_CREATED)
        app_id = res_apply_a.json()["data"]["id"]

        # Student B cannot see Drive A in list, GET detail -> 404, or apply -> 404
        self.client.force_authenticate(user=self.student_b)
        drives_b = self.client.get("/api/v1/college/drives/").json()["data"]
        self.assertFalse(any(d["id"] == drive_a_id for d in drives_b))
        self.assertEqual(self.client.get(f"/api/v1/college/drives/{drive_a_id}/").status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(
            self.client.post(f"/api/v1/college/drives/{drive_a_id}/apply/", {"notes": "Cross"}, format="json").status_code,
            status.HTTP_404_NOT_FOUND,
        )

        # TPO B cannot PATCH, DELETE, or update application status for Drive A -> 404
        self.client.force_authenticate(user=self.tpo_b)
        self.assertEqual(
            self.client.patch(f"/api/v1/college/drives/{drive_a_id}/", {"role_title": "Hacked"}, format="json").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.delete(f"/api/v1/college/drives/{drive_a_id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.patch(f"/api/v1/college/applications/{app_id}/", {"status": "selected"}, format="json").status_code,
            status.HTTP_404_NOT_FOUND,
        )

        # TPO A can PATCH own drive, update application status, and DELETE (204)
        self.client.force_authenticate(user=self.tpo_a)
        res_patch = self.client.patch(
            f"/api/v1/college/drives/{drive_a_id}/",
            {"status": "active"},
            format="json",
        )
        self.assertEqual(res_patch.status_code, status.HTTP_200_OK)
        self.assertEqual(res_patch.json()["data"]["status"], "active")

        res_app_status = self.client.patch(
            f"/api/v1/college/applications/{app_id}/",
            {"status": "shortlisted"},
            format="json",
        )
        self.assertEqual(res_app_status.status_code, status.HTTP_200_OK)
        self.assertEqual(res_app_status.json()["data"]["status"], "shortlisted")

        res_del = self.client.delete(f"/api/v1/college/drives/{drive_a_id}/")
        self.assertEqual(res_del.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(self.client.get(f"/api/v1/college/drives/{drive_a_id}/").status_code, status.HTTP_404_NOT_FOUND)

        # Global open drive is visible across colleges
        self.client.force_authenticate(user=self.admin)
        global_res = self.client.post(
            "/api/v1/college/drives/",
            {**self._drive_payload("Global Open Drive"), "is_global": True},
            format="json",
        )
        global_id = global_res.json()["data"]["id"]
        self.client.force_authenticate(user=self.student_b)
        self.assertEqual(self.client.get(f"/api/v1/college/drives/{global_id}/").status_code, status.HTTP_200_OK)
        self.assertEqual(
            self.client.post(f"/api/v1/college/drives/{global_id}/apply/", {"notes": "Global"}, format="json").status_code,
            status.HTTP_201_CREATED,
        )

    def test_seed_colleges_idempotent_and_tpo_provisioning_admin_only(self):
        from apps.students.management.commands.seed_colleges import CURATED_COLLEGES, seed_reference_colleges

        created_1, total = seed_reference_colleges()
        created_2, _ = seed_reference_colleges()
        self.assertGreater(created_1, 0)
        self.assertEqual(created_2, 0)
        self.assertEqual(total, len(CURATED_COLLEGES))

        candidate = User.objects.create_user(
            email="new_tpo@collegea.edu",
            password="StrongPassword123!",
            role="student",
        )
        StudentProfile.objects.get_or_create(user=candidate)

        # Student & TPO denied on Admin TPO Provision endpoint -> 403
        self.client.force_authenticate(user=self.student_a)
        self.assertEqual(
            self.client.post(
                "/api/v1/admin/tpo/provision/",
                {"email": candidate.email, "college_id": self.college_a.id},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.client.force_authenticate(user=self.tpo_a)
        self.assertEqual(
            self.client.post(
                "/api/v1/admin/tpo/provision/",
                {"email": candidate.email, "college_id": self.college_a.id},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Admin provisions TPO cleanly -> 200
        self.client.force_authenticate(user=self.admin)
        res = self.client.post(
            "/api/v1/admin/tpo/provision/",
            {"email": candidate.email, "college_id": self.college_a.id, "verify_email": True},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        candidate.refresh_from_db()
        self.assertEqual(candidate.role, "tpo")
        self.assertTrue(candidate.is_email_verified)
        self.assertEqual(candidate.profile.college_id, self.college_a.id)

        # Ordered college reference query succeeds cleanly
        list_res = self.client.get("/api/v1/profile/reference/colleges/?q=Indian Institute")
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertGreater(len(list_res.json()["data"]["results"]), 0)
