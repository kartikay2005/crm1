"""The tenant-bound lead-to-deal conversion contract."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from tenancy.models import Membership, Tenant
from .models import Account, Contact, Lead, Opportunity


class ConversionJourneyTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="sales-user")
        self.tenant = Tenant.objects.create(name="North")
        self.other = Tenant.objects.create(name="South")
        Membership.objects.create(user=self.user, tenant=self.tenant, role="member")
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_convert_to_existing_account_and_opportunity_once(self):
        account = Account.objects.create(tenant=self.tenant, name="Acme")
        lead = Lead.objects.create(tenant=self.tenant, first_name="Ada", last_name="North", company="Other")
        url = f"/api/tenants/{self.tenant.id}/leads/{lead.id}/convert/"
        payload = {"account": str(account.id), "opportunity_name": "Acme rollout"}
        first = self.client.post(url, payload, format="json")
        self.assertEqual(first.status_code, 200)
        contact = Contact.objects.get(pk=first.json()["contact"])
        opportunity = Opportunity.objects.get(pk=first.json()["opportunity"])
        self.assertEqual(contact.account_id, account.id)
        self.assertEqual(opportunity.account_id, account.id)
        self.assertEqual(opportunity.name, "Acme rollout")
        second = self.client.post(url, payload, format="json")
        self.assertEqual(second.json(), first.json())
        self.assertEqual(Contact.objects.filter(tenant=self.tenant).count(), 1)
        self.assertEqual(Opportunity.objects.filter(tenant=self.tenant).count(), 1)

    def test_other_tenant_account_is_rejected(self):
        account = Account.objects.create(tenant=self.other, name="Private")
        lead = Lead.objects.create(tenant=self.tenant, first_name="Ben", last_name="North")
        response = self.client.post(
            f"/api/tenants/{self.tenant.id}/leads/{lead.id}/convert/",
            {"account": str(account.id), "opportunity_name": "Private deal"}, format="json",
        )
        self.assertEqual(response.status_code, 400)
        lead.refresh_from_db()
        self.assertEqual(lead.status, "new")
        self.assertFalse(Contact.objects.filter(tenant=self.tenant).exists())
