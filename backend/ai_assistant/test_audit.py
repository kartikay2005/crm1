"""AI proposal decisions leave a tenant-scoped, prompt-free history."""

from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from sales.models import Lead, Task
from tenancy.models import Membership, Tenant

from .provider import AIProviderUnavailable


class AIAuditTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="planner")
        self.other_user = get_user_model().objects.create_user(username="other-planner")
        self.tenant = Tenant.objects.create(name="North")
        self.other_tenant = Tenant.objects.create(name="South")
        Membership.objects.create(user=self.user, tenant=self.tenant)
        Membership.objects.create(user=self.other_user, tenant=self.tenant)
        self.lead = Lead.objects.create(tenant=self.tenant, first_name="Ada", last_name="North")
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
        self.plan_url = f"/api/tenants/{self.tenant.pk}/ai/plan/"
        self.events_url = f"/api/tenants/{self.tenant.pk}/ai/events/"

    @patch("ai_assistant.views.request_plan")
    def test_create_apply_and_replay_are_audited_without_prompt(self, request_plan):
        request_plan.return_value = ("local-model", {
            "answer": "Follow up", "actions": [{"lead_id": str(self.lead.pk), "title": "Call Ada"}],
        })
        plan = self.client.post(self.plan_url, {"prompt": "Confidential request"}, format="json")
        self.assertEqual(plan.status_code, 201)
        url = f"/api/tenants/{self.tenant.pk}/ai/proposals/{plan.json()['proposal_id']}/apply/"
        self.assertEqual(self.client.post(url, {}, format="json").status_code, 200)
        self.assertTrue(self.client.post(url, {}, format="json").json()["replayed"])
        self.assertEqual(Task.objects.filter(tenant=self.tenant, lead=self.lead).count(), 1)
        events = self.client.get(self.events_url)
        self.assertEqual(events.status_code, 200)
        self.assertEqual([event["event"] for event in events.json()], ["replayed", "applied", "planned"])
        self.assertNotIn("Confidential request", events.content.decode())
        self.assertEqual(self.client.get(f"/api/tenants/{self.other_tenant.pk}/ai/events/").status_code, 403)
        other_client = APIClient()
        other_client.force_authenticate(user=self.other_user)
        self.assertEqual(other_client.get(self.events_url).json(), [])

    @patch("ai_assistant.views.request_plan", side_effect=AIProviderUnavailable())
    def test_provider_outage_is_audited_without_prompt(self, _request_plan):
        response = self.client.post(self.plan_url, {"prompt": "Private customer details"}, format="json")
        self.assertEqual(response.status_code, 503)
        events = self.client.get(self.events_url).json()
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["event"], "plan_failed")
        self.assertEqual(events[0]["reason"], "provider_unavailable")
        self.assertNotIn("Private customer details", str(events))

    @patch("ai_assistant.views.request_plan")
    def test_changed_lead_rejects_apply_and_records_reason(self, request_plan):
        request_plan.return_value = ("local-model", {
            "answer": "Follow up", "actions": [{"lead_id": str(self.lead.pk), "title": "Call Ada"}],
        })
        plan = self.client.post(self.plan_url, {"prompt": "Plan follow-up"}, format="json")
        self.assertEqual(plan.status_code, 201)
        self.lead.status = Lead.Status.CONVERTED
        self.lead.save(update_fields=["status"])
        url = f"/api/tenants/{self.tenant.pk}/ai/proposals/{plan.json()['proposal_id']}/apply/"
        self.assertEqual(self.client.post(url, {}, format="json").status_code, 400)
        self.assertFalse(Task.objects.filter(tenant=self.tenant, lead=self.lead).exists())
        events = self.client.get(self.events_url).json()
        self.assertEqual(events[0]["event"], "apply_rejected")
        self.assertEqual(events[0]["reason"], "lead_changed")

    @patch("ai_assistant.views.request_plan", return_value=("local-model", {"answer": "x", "actions": ["bad"]}))
    def test_invalid_model_output_is_audited(self, _request_plan):
        response = self.client.post(self.plan_url, {"prompt": "Plan follow-up"}, format="json")
        self.assertEqual(response.status_code, 502)
        events = self.client.get(self.events_url).json()
        self.assertEqual(events[0]["event"], "plan_failed")
        self.assertEqual(events[0]["reason"], "invalid_model_output")
