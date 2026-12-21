from datetime import timedelta
from uuid import UUID

from django.db import transaction
from django.db.models import Max
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers
from tenancy.authentication import NoChallengeBasicAuthentication
from tenancy.authentication import TenantTokenAuthentication
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from sales.models import Lead, Task
from tenancy.models import Membership
from .models import AIAuditEvent, AIProposal
from .provider import AIProviderFailure, AIProviderUnavailable, request_plan


class PromptInput(serializers.Serializer):
    prompt = serializers.CharField(max_length=1000, allow_blank=False, trim_whitespace=True)


def require_membership(request, tenant_id):
    if not Membership.objects.filter(user=request.user, tenant_id=tenant_id).exists():
        raise PermissionDenied("Tenant access denied.")


def record_event(request, tenant_id, event, proposal=None, reason=""):
    AIAuditEvent.objects.create(
        tenant_id=tenant_id, actor=request.user, proposal=proposal, event=event, reason=reason,
    )


class AIAuditHistory(APIView):
    authentication_classes = [TenantTokenAuthentication, NoChallengeBasicAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, tenant_id):
        require_membership(request, tenant_id)
        rows = AIAuditEvent.objects.filter(tenant_id=tenant_id, actor=request.user)[:100]
        response = Response([{
            "id": str(row.pk), "proposal_id": str(row.proposal_id) if row.proposal_id else None,
            "event": row.event, "reason": row.reason, "created_at": row.created_at,
        } for row in rows])
        response["Cache-Control"] = "no-store"
        return response


class PlanFollowUps(APIView):
    authentication_classes = [TenantTokenAuthentication, NoChallengeBasicAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, tenant_id):
        require_membership(request, tenant_id)
        payload = PromptInput(data=request.data)
        payload.is_valid(raise_exception=True)
        now = timezone.now()
        candidates = list(
            Lead.objects.filter(tenant_id=tenant_id).exclude(
                status__in=[Lead.Status.CONVERTED, Lead.Status.DISQUALIFIED]
            ).annotate(last_activity=Max("activities__occurred_at"))
            .order_by("created_at", "id")[:50]
        )
        lead_context = [
            {
                "id": str(lead.pk),
                "status": lead.status,
                "days_since_activity": max(
                    0, (now - (lead.last_activity or lead.created_at)).days
                ),
            }
            for lead in candidates
        ]
        try:
            model, plan = request_plan(payload.validated_data["prompt"], lead_context)
            if not isinstance(plan, dict) or not isinstance(plan.get("answer"), str):
                raise AIProviderFailure()
            actions = plan.get("actions")
            if not isinstance(actions, list) or len(actions) > 10:
                raise AIProviderFailure()
            allowed_ids = {item["id"] for item in lead_context}
            clean_actions = []
            seen = set()
            for action in actions:
                if not isinstance(action, dict):
                    raise AIProviderFailure()
                title = action.get("title")
                lead_id = action.get("lead_id")
                if (
                    not isinstance(title, str)
                    or not title.strip()
                    or len(title) > 200
                    or not isinstance(lead_id, str)
                ):
                    raise AIProviderFailure()
                try:
                    normalized_id = str(UUID(lead_id))
                except ValueError as exc:
                    raise AIProviderFailure() from exc
                if normalized_id not in allowed_ids or normalized_id in seen:
                    raise AIProviderFailure()
                seen.add(normalized_id)
                clean_actions.append({"lead_id": normalized_id, "title": title.strip()})
        except (AIProviderFailure, AIProviderUnavailable) as exc:
            reason = "provider_unavailable" if isinstance(exc, AIProviderUnavailable) else "invalid_model_output"
            record_event(request, tenant_id, AIAuditEvent.Event.PLAN_FAILED, reason=reason)
            raise
        require_membership(request, tenant_id)
        with transaction.atomic():
            proposal = AIProposal.objects.create(
                tenant_id=tenant_id,
                actor=request.user,
                model_name=model,
                answer=plan["answer"][:5000],
                actions=clean_actions,
                expires_at=now + timedelta(minutes=10),
            )
            record_event(request, tenant_id, AIAuditEvent.Event.PLANNED, proposal=proposal)
        return Response({
            "proposal_id": str(proposal.pk),
            "answer": proposal.answer,
            "actions": clean_actions,
            "expires_at": proposal.expires_at,
            "context_lead_count": len(lead_context),
        }, status=201)


class ApplyFollowUps(APIView):
    authentication_classes = [TenantTokenAuthentication, NoChallengeBasicAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, tenant_id, proposal_id):
        require_membership(request, tenant_id)
        reason = ""
        try:
            with transaction.atomic():
                proposal = get_object_or_404(
                    AIProposal.objects.select_for_update(),
                    pk=proposal_id, tenant_id=tenant_id, actor=request.user,
                )
                if proposal.applied_at:
                    record_event(request, tenant_id, AIAuditEvent.Event.REPLAYED, proposal=proposal)
                    return Response({"task_ids": proposal.task_ids, "replayed": True})
                if timezone.now() > proposal.expires_at:
                    reason = "expired"
                    raise ValidationError("This proposal has expired. Create a new plan.")
                ids = [UUID(item["lead_id"]) for item in proposal.actions]
                leads = {
                    lead.pk: lead
                    for lead in Lead.objects.select_for_update().filter(tenant_id=tenant_id, pk__in=ids)
                }
                if len(leads) != len(ids) or any(
                    leads[lead_id].status in (Lead.Status.CONVERTED, Lead.Status.DISQUALIFIED)
                    for lead_id in ids
                ):
                    reason = "lead_changed"
                    raise ValidationError("A lead changed. Create a new plan.")
                tasks = [
                    Task.objects.create(
                        tenant_id=tenant_id, lead=leads[UUID(action["lead_id"])], title=action["title"],
                    ) for action in proposal.actions
                ]
                proposal.task_ids = [str(task.pk) for task in tasks]
                proposal.applied_at = timezone.now()
                proposal.save(update_fields=["task_ids", "applied_at"])
                record_event(request, tenant_id, AIAuditEvent.Event.APPLIED, proposal=proposal)
                return Response({"task_ids": proposal.task_ids, "replayed": False})
        except ValidationError:
            record_event(request, tenant_id, AIAuditEvent.Event.APPLY_REJECTED, proposal=proposal, reason=reason)
            raise
