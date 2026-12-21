from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from tenancy.authentication import NoChallengeBasicAuthentication
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Membership, Tenant


class RoleInput(serializers.Serializer):
    role = serializers.ChoiceField(choices=Membership.Role.choices)


class TenantMembers(APIView):
    authentication_classes = [NoChallengeBasicAuthentication]
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "head", "options"]

    def require_admin(self, request, tenant_id):
        if not Membership.objects.filter(
            user=request.user, tenant_id=tenant_id, role=Membership.Role.ADMIN
        ).exists():
            raise PermissionDenied("Administrator access required.")

    def get(self, request, tenant_id):
        self.require_admin(request, tenant_id)
        members = Membership.objects.filter(tenant_id=tenant_id).select_related("user").order_by("user__username")
        return Response([
            {"id": member.pk, "username": member.user.get_username(), "role": member.role}
            for member in members
        ])

class TenantMemberDetail(APIView):
    authentication_classes = [NoChallengeBasicAuthentication]
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def patch(self, request, tenant_id, pk):
        tenant = get_object_or_404(Tenant.objects.select_for_update(), pk=tenant_id)
        self.require_admin(request, tenant)
        member = get_object_or_404(Membership, pk=pk, tenant=tenant)
        payload = RoleInput(data=request.data)
        payload.is_valid(raise_exception=True)
        role = payload.validated_data["role"]
        if member.role == Membership.Role.ADMIN and role != Membership.Role.ADMIN:
            self.require_other_admin(tenant, member)
        member.role = role
        member.save(update_fields=["role"])
        return Response({"id": member.pk, "username": member.user.get_username(), "role": member.role})

    @transaction.atomic
    def delete(self, request, tenant_id, pk):
        tenant = get_object_or_404(Tenant.objects.select_for_update(), pk=tenant_id)
        self.require_admin(request, tenant)
        member = get_object_or_404(Membership, pk=pk, tenant=tenant)
        if member.role == Membership.Role.ADMIN:
            self.require_other_admin(tenant, member)
        member.delete()
        return Response(status=204)

    def require_admin(self, request, tenant):
        if not Membership.objects.filter(
            user=request.user, tenant=tenant, role=Membership.Role.ADMIN
        ).exists():
            raise PermissionDenied("Administrator access required.")

    def require_other_admin(self, tenant, member):
        if not Membership.objects.filter(
            tenant=tenant, role=Membership.Role.ADMIN
        ).exclude(pk=member.pk).exists():
            raise serializers.ValidationError("A tenant must retain an administrator.")
