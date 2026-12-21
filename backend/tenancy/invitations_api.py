"""One-time, tenant-bound invitations for the first onboarding journey."""

import hashlib
import secrets
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .authentication import NoChallengeBasicAuthentication
from .email_delivery import deliver, public_link
from .models import Membership, TenantInvitation
from .rate_limits import client_ip, hit_limit


class IssueInput(serializers.Serializer):
    email = serializers.EmailField(max_length=254)


class AcceptInput(serializers.Serializer):
    token = serializers.CharField(min_length=32, max_length=200, trim_whitespace=True)
    username = serializers.CharField(max_length=150, trim_whitespace=True)
    password = serializers.CharField(max_length=128, trim_whitespace=False)


def require_admin(request, tenant_id):
    if not Membership.objects.filter(
        user=request.user, tenant_id=tenant_id, role=Membership.Role.ADMIN
    ).exists():
        raise PermissionDenied("Administrator access required.")


class TenantInvitations(APIView):
    authentication_classes = [NoChallengeBasicAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, tenant_id):
        require_admin(request, tenant_id)
        now = timezone.now()
        rows = TenantInvitation.objects.filter(tenant_id=tenant_id).order_by("-created_at")[:100]
        response = Response([{
            "id": str(row.pk),
            "email": row.email,
            "status": ("accepted" if row.accepted_at else "revoked" if row.revoked_at
                       else "expired" if row.expires_at <= now else "pending"),
            "expires_at": row.expires_at,
        } for row in rows])
        response["Cache-Control"] = "no-store"
        return response

    @transaction.atomic
    def post(self, request, tenant_id):
        require_admin(request, tenant_id)
        hit_limit("invite-admin", f"{tenant_id}:{request.user.pk}", 20)
        payload = IssueInput(data=request.data)
        payload.is_valid(raise_exception=True)
        email = payload.validated_data["email"].strip().lower()
        hit_limit("invite-address", f"{tenant_id}:{email}", 3)
        if Membership.objects.filter(tenant_id=tenant_id, user__email__iexact=email).exists():
            raise serializers.ValidationError({"email": "This address already belongs to a workspace member."})
        now = timezone.now()
        TenantInvitation.objects.filter(
            tenant_id=tenant_id, email__iexact=email,
            accepted_at__isnull=True, revoked_at__isnull=True,
        ).update(revoked_at=now)
        secret = secrets.token_urlsafe(48)
        link = public_link("invite", secret)
        invitation = TenantInvitation.objects.create(
            tenant_id=tenant_id,
            invited_by=request.user,
            email=email,
            token_hash=hashlib.sha256(secret.encode("utf-8")).hexdigest(),
            expires_at=now + timedelta(hours=48),
        )
        deliver("Join your CRM workspace", f"You were invited to a CRM workspace. Open this link within 48 hours:\n{link}\n\nIf you did not expect this invitation, ignore this email.", email)
        response = Response({
            "invitation_id": str(invitation.pk),
            "expires_at": invitation.expires_at,
        }, status=201)
        response["Cache-Control"] = "no-store"
        return response


class TenantInvitationDetail(APIView):
    authentication_classes = [NoChallengeBasicAuthentication]
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def delete(self, request, tenant_id, invitation_id):
        require_admin(request, tenant_id)
        invitation = get_object_or_404(
            TenantInvitation.objects.select_for_update(), pk=invitation_id, tenant_id=tenant_id,
        )
        if invitation.accepted_at:
            raise serializers.ValidationError("This invitation has already been accepted.")
        if invitation.revoked_at is None:
            invitation.revoked_at = timezone.now()
            invitation.save(update_fields=["revoked_at"])
        return Response(status=204)


class AcceptInvitation(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        hit_limit("invite-accept-ip", client_ip(request), 30)
        return self._accept(request)

    @transaction.atomic
    def _accept(self, request):
        payload = AcceptInput(data=request.data)
        payload.is_valid(raise_exception=True)
        token_hash = hashlib.sha256(payload.validated_data["token"].encode("utf-8")).hexdigest()
        invitation = TenantInvitation.objects.select_for_update().filter(token_hash=token_hash).first()
        if (
            invitation is None or invitation.accepted_at is not None
            or invitation.revoked_at is not None or invitation.expires_at <= timezone.now()
        ):
            raise serializers.ValidationError("Invitation is invalid or expired.")

        username = payload.validated_data["username"]
        password = payload.validated_data["password"]
        User = get_user_model()
        user = User.objects.filter(username=username).first()
        if user is not None:
            if (
                not user.is_active or user.email.lower() != invitation.email
                or not user.check_password(password)
            ):
                raise serializers.ValidationError("Invitation and account credentials do not match.")
        else:
            if User.objects.filter(email__iexact=invitation.email).exists():
                raise serializers.ValidationError("Sign in with the existing account for this address.")
            user = User(username=username, email=invitation.email)
            try:
                validate_password(password, user=user)
            except DjangoValidationError as exc:
                raise serializers.ValidationError({"password": exc.messages}) from exc
            user.set_password(password)
            user.save()

        membership, created = Membership.objects.get_or_create(
            tenant=invitation.tenant, user=user,
            defaults={"role": Membership.Role.MEMBER},
        )
        if not created:
            raise serializers.ValidationError("This account is already a workspace member.")
        invitation.accepted_at = timezone.now()
        invitation.accepted_by = user
        invitation.save(update_fields=["accepted_at", "accepted_by"])
        response = Response({
            "tenant_id": str(invitation.tenant_id),
            "username": user.get_username(),
            "role": membership.role,
        }, status=201)
        response["Cache-Control"] = "no-store"
        return response
