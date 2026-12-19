import hashlib
import secrets
from datetime import timedelta

from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers
from tenancy.authentication import NoChallengeBasicAuthentication
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import IntegrationToken, Membership


class TokenInput(serializers.Serializer):
    name = serializers.CharField(max_length=100, allow_blank=False)
    scope = serializers.ChoiceField(choices=IntegrationToken.Scope.choices)
    expires_in_days = serializers.IntegerField(min_value=1, max_value=365)


def require_admin(request, tenant_id):
    if not Membership.objects.filter(
        user=request.user,
        tenant_id=tenant_id,
        role=Membership.Role.ADMIN,
    ).exists():
        raise PermissionDenied("Administrator access required.")


class IntegrationTokens(APIView):
    authentication_classes = [NoChallengeBasicAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, tenant_id):
        require_admin(request, tenant_id)
        tokens = IntegrationToken.objects.filter(tenant_id=tenant_id)
        response = Response([
            {
                "id": token.pk,
                "name": token.name,
                "scope": token.scope,
                "expires_at": token.expires_at,
                "revoked_at": token.revoked_at,
            }
            for token in tokens
        ])
        response["Cache-Control"] = "no-store"
        return response

    def post(self, request, tenant_id):
        require_admin(request, tenant_id)
        payload = TokenInput(data=request.data)
        payload.is_valid(raise_exception=True)
        secret = secrets.token_urlsafe(48)
        token = IntegrationToken.objects.create(
            tenant_id=tenant_id,
            user=request.user,
            name=payload.validated_data["name"],
            scope=payload.validated_data["scope"],
            expires_at=timezone.now() + timedelta(
                days=payload.validated_data["expires_in_days"]
            ),
            token_hash=hashlib.sha256(secret.encode("utf-8")).hexdigest(),
        )
        response = Response({
            "id": token.pk,
            "token": secret,
            "scope": token.scope,
            "expires_at": token.expires_at,
        }, status=201)
        response["Cache-Control"] = "no-store"
        return response


class RevokeIntegrationToken(APIView):
    authentication_classes = [NoChallengeBasicAuthentication]
    permission_classes = [IsAuthenticated]

    def delete(self, request, tenant_id, pk):
        require_admin(request, tenant_id)
        token = get_object_or_404(IntegrationToken, pk=pk, tenant_id=tenant_id)
        if token.revoked_at is None:
            token.revoked_at = timezone.now()
            token.save(update_fields=["revoked_at"])
        return Response(status=204)
