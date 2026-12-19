"""Tenant-scoped list queries used by the daily-work record screen."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from tenancy.models import Membership, Tenant
from .models import Account, Lead


class RecordListQueryTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="list-user")
        self.tenant = Tenant.objects.create(name="North")
        self.other = Tenant.objects.create(name="South")
        Membership.objects.create(user=self.user, tenant=self.tenant, role="member")
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
        self.accounts_url = f"/api/tenants/{self.tenant.id}/accounts/"
        self.leads_url = f"/api/tenants/{self.tenant.id}/leads/"

    def test_query_search_sort_and_page_are_tenant_scoped(self):
        for name in ("Alpha Two", "Beta", "Alpha One"):
            Account.objects.create(tenant=self.tenant, name=name)
        Account.objects.create(tenant=self.other, name="Alpha Hidden")

        first = self.client.get(self.accounts_url, {"q": "alpha", "sort": "name", "page": 1, "page_size": 1})
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.json()["count"], 2)
        self.assertEqual(first.json()["page"], 1)
        self.assertEqual([row["name"] for row in first.json()["results"]], ["Alpha One"])

        second = self.client.get(self.accounts_url, {"q": "alpha", "sort": "name", "page": 2, "page_size": 1})
        self.assertEqual([row["name"] for row in second.json()["results"]], ["Alpha Two"])
        self.assertEqual(len(self.client.get(self.accounts_url).json()), 3)  # old callers still get an array

    def test_state_filter_and_invalid_page(self):
        Lead.objects.create(tenant=self.tenant, first_name="Ada", last_name="North", status="new")
        Lead.objects.create(tenant=self.tenant, first_name="Ben", last_name="North", status="qualified")
        Lead.objects.create(tenant=self.other, first_name="Hidden", last_name="South", status="qualified")

        response = self.client.get(self.leads_url, {"page": 1, "state": "qualified"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 1)
        self.assertEqual(response.json()["results"][0]["first_name"], "Ben")
        self.assertEqual(self.client.get(self.leads_url, {"page": 0}).status_code, 400)

    def test_bounded_id_lookup_keeps_tenant_scope(self):
        visible = Account.objects.create(tenant=self.tenant, name="Visible")
        Account.objects.create(tenant=self.tenant, name="Not requested")
        hidden = Account.objects.create(tenant=self.other, name="Hidden")
        response = self.client.get(self.accounts_url, {
            "ids": f"{visible.id},{hidden.id}", "page": 1, "page_size": 20,
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 1)
        self.assertEqual(response.json()["results"][0]["id"], str(visible.id))
        self.assertEqual(self.client.get(self.accounts_url, {"ids": "not-a-uuid"}).status_code, 400)
