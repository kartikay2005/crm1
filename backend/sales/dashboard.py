from django.db.models import Count, Sum
from tenancy.authentication import NoChallengeBasicAuthentication
from tenancy.authentication import TenantTokenAuthentication
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from tenancy.models import Membership
from .models import Account, Contact, Lead, Opportunity, Task


class SalesDashboard(APIView):
    authentication_classes = [TenantTokenAuthentication, NoChallengeBasicAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, tenant_id):
        if not Membership.objects.filter(user=request.user, tenant_id=tenant_id).exists():
            raise PermissionDenied("Tenant access denied.")
        revenue = list(
            Opportunity.objects.filter(tenant_id=tenant_id, stage=Opportunity.Stage.WON)
            .values("currency")
            .annotate(amount=Sum("amount"))
            .order_by("currency")
        )
        stages = list(
            Opportunity.objects.filter(tenant_id=tenant_id)
            .values("stage")
            .annotate(count=Count("id"))
            .order_by("stage")
        )
        return Response({
            "accounts": Account.objects.filter(tenant_id=tenant_id).count(),
            "contacts": Contact.objects.filter(tenant_id=tenant_id).count(),
            "active_leads": Lead.objects.filter(tenant_id=tenant_id).exclude(
                status__in=[Lead.Status.CONVERTED, Lead.Status.DISQUALIFIED]
            ).count(),
            "open_tasks": Task.objects.filter(tenant_id=tenant_id, status=Task.Status.OPEN).count(),
            "opportunity_stages": stages,
            "won_revenue": revenue,
        })
