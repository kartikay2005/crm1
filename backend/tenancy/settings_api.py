from rest_framework import serializers
from tenancy.authentication import NoChallengeBasicAuthentication
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Membership


class TenantSettings(APIView):
    authentication_classes = [NoChallengeBasicAuthentication]
    permission_classes = [IsAuthenticated]

    def get_membership(self, request, tenant_id):
        membership = Membership.objects.filter(
            user=request.user, tenant_id=tenant_id
        ).select_related("tenant").first()
        if membership is None:
            raise PermissionDenied("Tenant access denied.")
        return membership

    def get(self, request, tenant_id):
        tenant = self.get_membership(request, tenant_id).tenant
        return Response({"name": tenant.name, "brand_color": tenant.brand_color})

    def patch(self, request, tenant_id):
        membership = self.get_membership(request, tenant_id)
        if membership.role != Membership.Role.ADMIN:
            raise PermissionDenied("Administrator access required.")

        class SettingsInput(serializers.Serializer):
            name = serializers.CharField(max_length=200, required=False, allow_blank=False)
            brand_color = serializers.RegexField(r"^#[0-9a-fA-F]{6}$", required=False)

        payload = SettingsInput(data=request.data)
        payload.is_valid(raise_exception=True)
        tenant = membership.tenant
        for field, value in payload.validated_data.items():
            setattr(tenant, field, value)
        if payload.validated_data:
            tenant.save(update_fields=list(payload.validated_data))
        return Response({"name": tenant.name, "brand_color": tenant.brand_color})
