"""Password changes revoke browser sessions and require the current secret."""

import hashlib
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from .models import BrowserSession


class PasswordChangeTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="password-user", password="Current-Pass-12345"
        )
        self.secret = "browser-session-secret-long-enough-for-authentication"
        BrowserSession.objects.create(
            user=self.user,
            token_hash=hashlib.sha256(self.secret.encode()).hexdigest(),
            expires_at=timezone.now() + timedelta(hours=1),
        )
        self.client = APIClient()
        self.client.credentials(HTTP_AUTHORIZATION="Session " + self.secret)

    def test_change_password_revokes_existing_browser_session(self):
        response = self.client.post("/api/auth/password/change/", {
            "current_password": "Current-Pass-12345",
            "new_password": "Better-New-Pass-12345",
        }, format="json")
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("Better-New-Pass-12345"))
        self.assertEqual(BrowserSession.objects.filter(user=self.user).count(), 0)
        self.assertEqual(self.client.get("/api/me/tenants/").status_code, 403)

    def test_wrong_current_or_weak_new_password_changes_nothing(self):
        for current, new in (("wrong", "Better-New-Pass-12345"), ("Current-Pass-12345", "123")):
            response = self.client.post("/api/auth/password/change/", {
                "current_password": current, "new_password": new,
            }, format="json")
            self.assertEqual(response.status_code, 400)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("Current-Pass-12345"))
        self.assertEqual(BrowserSession.objects.filter(user=self.user).count(), 1)
