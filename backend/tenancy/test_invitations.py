"""Invitation entry point for the first customer onboarding journey."""

from datetime import timedelta
import re

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from .models import Membership, Tenant


@override_settings(CRM_PUBLIC_BASE_URL="http://testserver", DEFAULT_FROM_EMAIL="crm@example.test", EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class InvitationApiTests(TestCase):
    def emailed_token(self):
        return re.search(r"#invite=(\S+)", mail.outbox[-1].body).group(1)

    def setUp(self):
        self.owner = get_user_model().objects.create_user(username="owner", password="OwnerPass-12345")
        self.tenant = Tenant.objects.create(name="North")
        self.other = Tenant.objects.create(name="South")
        Membership.objects.create(user=self.owner, tenant=self.tenant, role=Membership.Role.ADMIN)
        self.client = APIClient()
        self.client.force_authenticate(user=self.owner)
        self.issue_url = f"/api/tenants/{self.tenant.id}/invitations/"

    def test_admin_invites_new_user_once_into_only_their_tenant(self):
        issued = self.client.post(self.issue_url, {"email": "new@example.test"}, format="json")
        self.assertEqual(issued.status_code, 201)
        token = self.emailed_token()
        self.assertNotEqual(token, "")
        self.assertNotIn("token", issued.json())
        self.assertEqual(issued["Cache-Control"], "no-store")
        from .models import TenantInvitation
        self.assertNotEqual(TenantInvitation.objects.get(pk=issued.json()["invitation_id"]).token_hash, token)

        anonymous = APIClient()
        accepted = anonymous.post("/api/invitations/accept/", {
            "token": token,
            "username": "new-user",
            "password": "Strong-New-Pass-12345",
        }, format="json")
        self.assertEqual(accepted.status_code, 201)
        user = get_user_model().objects.get(username="new-user")
        self.assertTrue(user.check_password("Strong-New-Pass-12345"))
        self.assertEqual(user.email, "new@example.test")
        self.assertTrue(Membership.objects.filter(user=user, tenant=self.tenant, role="member").exists())
        self.assertFalse(Membership.objects.filter(user=user, tenant=self.other).exists())
        self.assertEqual(anonymous.post("/api/invitations/accept/", {
            "token": token, "username": "another", "password": "Strong-New-Pass-12345",
        }, format="json").status_code, 400)

    def test_member_cannot_issue_and_admin_can_revoke(self):
        member = get_user_model().objects.create_user(username="member")
        Membership.objects.create(user=member, tenant=self.tenant, role=Membership.Role.MEMBER)
        self.client.force_authenticate(user=member)
        self.assertEqual(self.client.post(self.issue_url, {"email": "new@example.test"}, format="json").status_code, 403)
        self.assertEqual(self.client.get(self.issue_url).status_code, 403)
        self.client.force_authenticate(user=self.owner)
        self.assertEqual(self.client.post(
            f"/api/tenants/{self.other.id}/invitations/", {"email": "wrong@example.test"}, format="json"
        ).status_code, 403)
        issued = self.client.post(self.issue_url, {"email": "new@example.test"}, format="json")
        invitation_id = issued.json()["invitation_id"]
        listed = self.client.get(self.issue_url)
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(listed.json()[0]["email"], "new@example.test")
        self.assertNotIn("token", listed.json()[0])
        revoke_url = f"{self.issue_url}{invitation_id}/"
        self.client.force_authenticate(user=member)
        self.assertEqual(self.client.delete(revoke_url).status_code, 403)
        self.client.force_authenticate(user=self.owner)
        self.assertEqual(self.client.delete(revoke_url).status_code, 204)
        self.assertEqual(APIClient().post("/api/invitations/accept/", {
            "token": self.emailed_token(), "username": "new-user", "password": "Strong-New-Pass-12345",
        }, format="json").status_code, 400)

    def test_existing_user_must_prove_password_and_expired_invite_fails(self):
        existing = get_user_model().objects.create_user(
            username="existing", email="existing@example.test", password="Existing-Pass-12345"
        )
        issued = self.client.post(self.issue_url, {"email": existing.email}, format="json")
        token = self.emailed_token()
        anonymous = APIClient()
        self.assertEqual(anonymous.post("/api/invitations/accept/", {
            "token": token, "username": existing.username, "password": "wrong-password",
        }, format="json").status_code, 400)
        accepted = anonymous.post("/api/invitations/accept/", {
            "token": token, "username": existing.username, "password": "Existing-Pass-12345",
        }, format="json")
        self.assertEqual(accepted.status_code, 201)
        self.assertTrue(Membership.objects.filter(user=existing, tenant=self.tenant).exists())

        from .models import TenantInvitation
        expired = self.client.post(self.issue_url, {"email": "later@example.test"}, format="json")
        TenantInvitation.objects.filter(pk=expired.json()["invitation_id"]).update(
            expires_at=timezone.now() - timedelta(seconds=1)
        )
        self.assertEqual(anonymous.post("/api/invitations/accept/", {
            "token": self.emailed_token(), "username": "later", "password": "Strong-New-Pass-12345",
        }, format="json").status_code, 400)

    def test_weak_password_is_rejected_without_consuming_invitation(self):
        issued = self.client.post(self.issue_url, {"email": "new@example.test"}, format="json")
        response = APIClient().post("/api/invitations/accept/", {
            "token": self.emailed_token(), "username": "new-user", "password": "123",
        }, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(get_user_model().objects.filter(username="new-user").exists())

    @override_settings(CRM_PUBLIC_BASE_URL="")
    def test_missing_delivery_configuration_does_not_issue_invitation(self):
        from .models import TenantInvitation

        response = self.client.post(self.issue_url, {"email": "new@example.test"}, format="json")
        self.assertEqual(response.status_code, 503)
        self.assertFalse(TenantInvitation.objects.exists())

    def test_invalid_accept_attempts_are_limited(self):
        anonymous = APIClient()
        url = "/api/invitations/accept/"
        data = {"token": "invalid-token-value-that-is-long-enough", "username": "fake", "password": "Password-12345"}
        for _ in range(30):
            self.assertEqual(anonymous.post(url, data, format="json").status_code, 400)
        self.assertEqual(anonymous.post(url, data, format="json").status_code, 429)
