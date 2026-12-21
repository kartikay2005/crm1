from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied
from tenancy.api import TenantModelViewSet
from tenancy.models import Membership

from .models import WorkflowRule


class WorkflowRuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkflowRule
        fields = ["id", "name", "task_title", "active", "created_at"]
        read_only_fields = ["id", "created_at"]


class WorkflowRuleViewSet(TenantModelViewSet):
    queryset = WorkflowRule.objects.all()
    serializer_class = WorkflowRuleSerializer

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if request.method in ("POST", "PATCH") and not Membership.objects.filter(
            user=request.user,
            tenant=self.tenant,
            role=Membership.Role.ADMIN,
        ).exists():
            raise PermissionDenied("Administrator access required.")
