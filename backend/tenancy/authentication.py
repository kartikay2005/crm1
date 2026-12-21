import hashlib

from django.utils import timezone
from rest_framework.authentication import BaseAuthentication, BasicAuthentication
from rest_framework.exceptions import AuthenticationFailed

from .models import BrowserSession, IntegrationToken, Membership
from .rate_limits import client_ip, hit_limit


class TenantTokenAuthentication(BaseAuthentication):
    def authenticate(self, request):
        header = request.META.get("HTTP_AUTHORIZATION", "")
        if not header.startswith("Bearer "):
            return None
        secret = header[7:].strip()
        if len(secret) < 32 or len(secret) > 200:
            raise AuthenticationFailed("Invalid integration token.")
        tenant_id = request.resolver_match.kwargs.get("tenant_id")
        if tenant_id is None:
            raise AuthenticationFailed("A tenant is required for integration tokens.")
        token_hash = hashlib.sha256(secret.encode("utf-8")).hexdigest()
        token = IntegrationToken.objects.filter(
            token_hash=token_hash,
            tenant_id=tenant_id,
            revoked_at__isnull=True,
            expires_at__gt=timezone.now(),
        ).select_related("user").first()
        if token is None or not token.user.is_active:
            raise AuthenticationFailed("Invalid integration token.")
        if request.method not in ("GET", "HEAD", "OPTIONS") and token.scope != IntegrationToken.Scope.WRITE:
            raise AuthenticationFailed("Write access is required.")
        if not Membership.objects.filter(user=token.user, tenant_id=tenant_id).exists():
            raise AuthenticationFailed("Membership is no longer active.")
        return token.user, token

    def authenticate_header(self, request):
        return "Bearer"


class NoChallengeBasicAuthentication(BasicAuthentication):
    """Accept Basic credentials or a revocable browser session without a native login dialog."""

    def authenticate(self, request):
        header = request.META.get("HTTP_AUTHORIZATION", "")
        if not header.startswith("Session "):
            if header.startswith("Basic "):
                if request.path != "/api/auth/session/":
                    raise AuthenticationFailed("Sign in to obtain a browser session.")
                hit_limit("basic-ip", client_ip(request), 30)
            return super().authenticate(request)
        secret = header[8:].strip()
        if len(secret) < 32 or len(secret) > 200:
            raise AuthenticationFailed("Invalid browser session.")
        token_hash = hashlib.sha256(secret.encode("utf-8")).hexdigest()
        session = BrowserSession.objects.filter(
            token_hash=token_hash,
            expires_at__gt=timezone.now(),
        ).select_related("user").first()
        if session is None or not session.user.is_active:
            raise AuthenticationFailed("Invalid browser session.")
        return session.user, session

    def authenticate_header(self, request):
        return None
