"""Admin boundaries and tenant isolation for configuration and CRM records."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from sales.models import Contact, Lead
from .models import Membership, Tenant


class RoleBoundaryTests(TestCase):
    def setUp(self):
        self.admin = get_user_model().objects.create_user(username="admin")
        self.member = get_user_model().objects.create_user(username="member")
        self.tenant = Tenant.objects.create(name="North")
        self.other = Tenant.objects.create(name="South")
        Membership.objects.create(user=self.admin, tenant=self.tenant, role="admin")
        Membership.objects.create(user=self.member, tenant=self.tenant, role="member")
        self.client = APIClient()
        self.client.force_authenticate(user=self.member)

    def test_member_cannot_change_catalog_campaign_or_consent(self):
        contact = Contact.objects.create(tenant=self.tenant, first_name="Ada", last_name="North")
        base = f"/api/tenants/{self.tenant.pk}/"
        self.assertEqual(self.client.post(base + "products/", {
            "name": "Service", "sku": "S1", "unit_price": "10.00", "currency": "INR",
        }, format="json").status_code, 403)
        self.assertEqual(self.client.post(base + "campaigns/", {"name": "Launch"}, format="json").status_code, 403)
        self.assertEqual(self.client.post(base + f"contacts/{contact.pk}/consent/", {
            "granted": True, "source": "spoken",
        }, format="json").status_code, 403)
        self.assertEqual(self.client.post(base + "members/", {"username": "outsider"}, format="json").status_code, 405)
        self.assertEqual(self.client.post(base + "leads/", {
            "first_name": "Ben", "last_name": "North",
        }, format="json").status_code, 201)

    def test_other_tenant_and_removed_member_have_no_record_access(self):
        lead = Lead.objects.create(tenant=self.other, first_name="Private", last_name="Lead")
        base = f"/api/tenants/{self.tenant.pk}/"
        self.assertEqual(self.client.get(f"/api/tenants/{self.other.pk}/leads/").status_code, 403)
        self.assertEqual(self.client.get(base + f"leads/{lead.pk}/").status_code, 404)
        self.assertEqual(self.client.patch(base + f"leads/{lead.pk}/", {"first_name": "Wrong"}, format="json").status_code, 404)
        Membership.objects.filter(user=self.member, tenant=self.tenant).delete()
        self.assertEqual(self.client.get(base + "leads/").status_code, 403)

    def test_admin_can_manage_catalog_campaign_and_consent(self):
        contact = Contact.objects.create(tenant=self.tenant, first_name="Ada", last_name="North")
        self.client.force_authenticate(user=self.admin)
        base = f"/api/tenants/{self.tenant.pk}/"
        self.assertEqual(self.client.post(base + "products/", {
            "name": "Service", "sku": "S1", "unit_price": "10.00", "currency": "INR",
        }, format="json").status_code, 201)
        self.assertEqual(self.client.post(base + "campaigns/", {"name": "Launch"}, format="json").status_code, 201)
        self.assertEqual(self.client.post(base + f"contacts/{contact.pk}/consent/", {
            "granted": True, "source": "spoken",
        }, format="json").status_code, 201)
