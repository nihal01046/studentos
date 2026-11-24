from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

User = get_user_model()


class AccountDeletionTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email="delete_me@college.edu",
            password="Password123!",
            first_name="Delete",
            last_name="Test",
        )
        self.client.force_authenticate(user=self.user)
        self.account_url = "/api/v1/auth/account/"

    def test_account_deletion_requires_correct_password(self):
        payload = {"password": "WrongPassword!", "confirmation": "DELETE"}
        res = self.client.delete(self.account_url, payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", res.data["error"]["details"])

    def test_account_deletion_requires_typed_delete_confirmation(self):
        payload = {"password": "Password123!", "confirmation": "delete"}  # Lowercase not allowed
        res = self.client.delete(self.account_url, payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("confirmation", res.data["error"]["details"])

    def test_account_deletion_anonymises_pii_and_soft_deletes(self):
        user_id = self.user.id
        payload = {"password": "Password123!", "confirmation": "DELETE"}
        res = self.client.delete(self.account_url, payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        # Refresh from all_objects (since default objects manager excludes soft-deleted)
        user = User.all_objects.get(id=user_id)
        self.assertFalse(user.is_active)
        self.assertIsNotNone(user.deleted_at)
        self.assertEqual(user.email, f"deleted+{user_id}@invalid")
        self.assertEqual(user.first_name, "")
        self.assertEqual(user.last_name, "")
        self.assertIsNone(user.phone_number)
