"""Email-only, single-use password recovery with generic request responses."""

import hashlib
import logging
import secrets
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .email_delivery import EmailUnavailable, deliver, public_link
from .models import BrowserSession, PasswordRecovery
from .rate_limits import client_ip, hit_limit

logger = logging.getLogger(__name__)


class RecoveryRequestInput(serializers.Serializer):
    email = serializers.EmailField(max_length=254)


class RecoveryConfirmInput(serializers.Serializer):
    token = serializers.CharField(min_length=32, max_length=200, trim_whitespace=True)
    new_password = serializers.CharField(max_length=128, trim_whitespace=False)


class RequestPasswordRecovery(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        payload = RecoveryRequestInput(data=request.data)
        payload.is_valid(raise_exception=True)
        email = payload.validated_data["email"].strip().lower()
        hit_limit("recovery-ip", client_ip(request), 20)
        hit_limit("recovery-email", email, 3)
        # Configuration is checked regardless of account existence.
        public_link("reset", "configuration-check")
        users = get_user_model().objects.filter(
            email__iexact=email, is_active=True,
        ).order_by("pk")[:5]
        for user in users:
            if not user.has_usable_password():
                continue
            secret = secrets.token_urlsafe(48)
            recovery = PasswordRecovery.objects.create(
                user=user,
                password_hash=user.password,
                token_hash=hashlib.sha256(secret.encode("utf-8")).hexdigest(),
                expires_at=timezone.now() + timedelta(hours=1),
            )
            link = public_link("reset", secret)
            try:
                deliver("Reset your CRM password", f"A password reset was requested for CRM account {user.get_username()}. Open this link within one hour:\n{link}\n\nIf you did not request this, ignore this email.", email)
            except EmailUnavailable:
                # The response remains indistinguishable for unknown accounts and mail failures.
                recovery.delete()
                logger.exception("CRM password recovery email failed")
        response = Response({"detail": "If this address has a CRM account, a reset link will be sent."})
        response["Cache-Control"] = "no-store"
        return response


class ConfirmPasswordRecovery(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        hit_limit("recovery-confirm-ip", client_ip(request), 30)
        return self._confirm(request)

    @transaction.atomic
    def _confirm(self, request):
        payload = RecoveryConfirmInput(data=request.data)
        payload.is_valid(raise_exception=True)
        token_hash = hashlib.sha256(payload.validated_data["token"].encode("utf-8")).hexdigest()
        recovery = PasswordRecovery.objects.select_for_update().select_related("user").filter(
            token_hash=token_hash,
        ).first()
        if (
            recovery is None or recovery.used_at is not None
            or recovery.expires_at <= timezone.now() or not recovery.user.is_active
            or recovery.password_hash != recovery.user.password
        ):
            raise serializers.ValidationError("Reset link is invalid or expired.")
        user = get_user_model().objects.select_for_update().get(pk=recovery.user_id)
        new_password = payload.validated_data["new_password"]
        try:
            validate_password(new_password, user=user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"new_password": exc.messages}) from exc
        user.set_password(new_password)
        user.save(update_fields=["password"])
        BrowserSession.objects.filter(user=user).delete()
        PasswordRecovery.objects.filter(user=user, used_at__isnull=True).update(used_at=timezone.now())
        response = Response({"detail": "Password reset. Sign in with your new password."})
        response["Cache-Control"] = "no-store"
        return response
