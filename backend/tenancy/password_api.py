"""Authenticated password change with browser-session revocation."""

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .authentication import NoChallengeBasicAuthentication
from .models import BrowserSession, PasswordRecovery


class PasswordChangeInput(serializers.Serializer):
    current_password = serializers.CharField(max_length=128, trim_whitespace=False)
    new_password = serializers.CharField(max_length=128, trim_whitespace=False)


class ChangePassword(APIView):
    authentication_classes = [NoChallengeBasicAuthentication]
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        payload = PasswordChangeInput(data=request.data)
        payload.is_valid(raise_exception=True)
        user = get_user_model().objects.select_for_update().get(pk=request.user.pk)
        current = payload.validated_data["current_password"]
        new = payload.validated_data["new_password"]
        if not user.check_password(current):
            raise serializers.ValidationError({"current_password": "Current password is incorrect."})
        try:
            validate_password(new, user=user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"new_password": exc.messages}) from exc
        user.set_password(new)
        user.save(update_fields=["password"])
        BrowserSession.objects.filter(user=user).delete()
        PasswordRecovery.objects.filter(user=user, used_at__isnull=True).update(used_at=timezone.now())
        response = Response({"detail": "Password changed. Sign in again."})
        response["Cache-Control"] = "no-store"
        return response
