"""Integration tokens cannot escape their tenant, scope or current membership."""

import hashlib
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from .models import IntegrationToken, Membership, Tenant


class IntegrationTokenBoundaryTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="integrator")
        self.tenant = Tenant.objects.create(name="North")
        self.other = Tenant.objects.create(name="South")
        self.membership = Membership.objects.create(user=self.user, tenant=self.tenant, role="admin")
        self.secret = "integration-token-secret-with-high-entropy-placeholder"
        self.token = IntegrationToken.objects.create(
            tenant=self.tenant, user=self.user, name="integration",
            token_hash=hashlib.sha256(self.secret.encode()).hexdigest(),
            scope=IntegrationToken.Scope.READ,
            expires_at=timezone.now() + timedelta(hours=1),
        )
        self.client = APIClient()
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + self.secret)

    def test_read_scope_and_admin_routes_are_enforced(self):
        base = f"/api/tenants/{self.tenant.pk}/"
        self.assertEqual(self.client.get(base + "leads/").status_code, 200)
        self.assertEqual(self.client.post(base + "leads/", {
            "first_name": "Ada", "last_name": "North",
        }, format="json").status_code, 401)
        self.assertEqual(self.client.get(base + "settings/").status_code, 403)
        self.assertEqual(self.client.post(base + "invitations/", {
            "email": "someone@example.test",
        }, format="json").status_code, 403)

    def test_cross_tenant_revocation_and_membership_loss(self):
        base = f"/api/tenants/{self.tenant.pk}/"
        self.assertEqual(self.client.get(f"/api/tenants/{self.other.pk}/leads/").status_code, 401)
        self.token.scope = IntegrationToken.Scope.WRITE
        self.token.save(update_fields=["scope"])
        self.assertEqual(self.client.post(base + "leads/", {
            "first_name": "Ada", "last_name": "North",
        }, format="json").status_code, 201)
        self.membership.delete()
        self.assertEqual(self.client.get(base + "leads/").status_code, 401)
        Membership.objects.create(user=self.user, tenant=self.tenant, role="member")
        self.token.revoked_at = timezone.now()
        self.token.save(update_fields=["revoked_at"])
        self.assertEqual(self.client.get(base + "leads/").status_code, 401)
