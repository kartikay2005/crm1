from django.db.models import Count, Sum
from rest_framework import serializers
from tenancy.authentication import NoChallengeBasicAuthentication
from tenancy.authentication import TenantTokenAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from sales.models import Lead, Opportunity, Task
from support.models import Case
from tenancy.models import Membership

from .provider import AIProviderFailure, request_overview


class OverviewInput(serializers.Serializer):
    question = serializers.CharField(max_length=1000, allow_blank=False, trim_whitespace=True)


class WorkspaceBriefing(APIView):
    authentication_classes = [TenantTokenAuthentication, NoChallengeBasicAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, tenant_id):
        if not Membership.objects.filter(user=request.user, tenant_id=tenant_id).exists():
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Tenant access denied.")
        payload = OverviewInput(data=request.data)
        payload.is_valid(raise_exception=True)
        metrics = {
            "lead_statuses": list(
                Lead.objects.filter(tenant_id=tenant_id)
                .values("status").annotate(count=Count("id")).order_by("status")
            ),
            "opportunity_stages": [
                {
                    "stage": row["stage"],
                    "currency": row["currency"],
                    "count": row["count"],
                    "amount": str(row["amount"] or 0),
                }
                for row in Opportunity.objects.filter(tenant_id=tenant_id)
                .values("stage", "currency")
                .annotate(count=Count("id"), amount=Sum("amount"))
                .order_by("stage", "currency")
            ],
            "case_priorities": list(
                Case.objects.filter(tenant_id=tenant_id)
                .values("status", "priority")
                .annotate(count=Count("id"))
                .order_by("status", "priority")
            ),
            "open_tasks": Task.objects.filter(
                tenant_id=tenant_id, status=Task.Status.OPEN
            ).count(),
        }
        model, result = request_overview(payload.validated_data["question"], metrics)
        if not isinstance(result, dict) or not isinstance(result.get("answer"), str):
            raise AIProviderFailure()
        highlights = result.get("highlights")
        if (
            not isinstance(highlights, list)
            or len(highlights) > 5
            or any(not isinstance(item, str) or len(item) > 300 for item in highlights)
        ):
            raise AIProviderFailure()
        if not Membership.objects.filter(user=request.user, tenant_id=tenant_id).exists():
            raise PermissionDenied("Tenant access denied.")
        return Response({
            "answer": result["answer"][:5000],
            "highlights": highlights,
            "model": model,
        })
