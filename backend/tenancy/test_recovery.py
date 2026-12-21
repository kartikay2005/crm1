"""Password recovery is email-based, one-time and resistant to enumeration."""

import hashlib
import re
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from .models import BrowserSession, PasswordRecovery


@override_settings(CRM_PUBLIC_BASE_URL="http://testserver", DEFAULT_FROM_EMAIL="crm@example.test", EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class PasswordRecoveryTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="recover-me", email="person@example.test", password="Old-Password-12345"
        )
        self.client = APIClient()

    def test_request_is_generic_and_reset_revokes_sessions_and_replay(self):
        missing = self.client.post("/api/auth/password/recovery/", {"email": "missing@example.test"}, format="json")
        known = self.client.post("/api/auth/password/recovery/", {"email": self.user.email}, format="json")
        self.assertEqual(missing.status_code, 200)
        self.assertEqual(known.json(), missing.json())
        self.assertEqual(len(mail.outbox), 1)
        token = re.search(r"#reset=(\S+)", mail.outbox[0].body).group(1)
        BrowserSession.objects.create(
            user=self.user, token_hash=hashlib.sha256(b"active-browser-session-secret-long-enough").hexdigest(),
            expires_at=timezone.now() + timedelta(hours=1),
        )
        confirm = self.client.post("/api/auth/password/recovery/confirm/", {
            "token": token, "new_password": "New-Password-12345",
        }, format="json")
        self.assertEqual(confirm.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("New-Password-12345"))
        self.assertFalse(BrowserSession.objects.filter(user=self.user).exists())
        self.assertEqual(self.client.post("/api/auth/password/recovery/confirm/", {
            "token": token, "new_password": "Another-Password-12345",
        }, format="json").status_code, 400)

    def test_expired_token_and_weak_password_do_not_change_account(self):
        self.client.post("/api/auth/password/recovery/", {"email": self.user.email}, format="json")
        token = re.search(r"#reset=(\S+)", mail.outbox[0].body).group(1)
        url = "/api/auth/password/recovery/confirm/"
        self.assertEqual(self.client.post(url, {"token": token, "new_password": "123"}, format="json").status_code, 400)
        PasswordRecovery.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self.client.post(url, {"token": token, "new_password": "New-Password-12345"}, format="json").status_code, 400)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("Old-Password-12345"))

    def test_request_limit_applies_to_unknown_addresses_too(self):
        url = "/api/auth/password/recovery/"
        for _ in range(3):
            self.assertEqual(self.client.post(url, {"email": "missing@example.test"}, format="json").status_code, 200)
        self.assertEqual(self.client.post(url, {"email": "missing@example.test"}, format="json").status_code, 429)

    def test_password_change_invalidates_outstanding_reset_link(self):
        self.client.post("/api/auth/password/recovery/", {"email": self.user.email}, format="json")
        token = re.search(r"#reset=(\S+)", mail.outbox[0].body).group(1)
        signed_in = APIClient()
        signed_in.force_authenticate(user=self.user)
        self.assertEqual(signed_in.post("/api/auth/password/change/", {
            "current_password": "Old-Password-12345", "new_password": "Changed-Password-12345",
        }, format="json").status_code, 200)
        self.assertEqual(self.client.post("/api/auth/password/recovery/confirm/", {
            "token": token, "new_password": "Another-Password-12345",
        }, format="json").status_code, 400)
