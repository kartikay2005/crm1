import hashlib
import secrets
from datetime import timedelta

from django.utils import timezone
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .authentication import NoChallengeBasicAuthentication
from .models import BrowserSession


class BrowserSessionView(APIView):
    authentication_classes = [NoChallengeBasicAuthentication]
    permission_classes = [IsAuthenticated]
    http_method_names = ["post", "delete", "options"]

    def post(self, request):
        if not request.META.get("HTTP_AUTHORIZATION", "").startswith("Basic "):
            raise PermissionDenied("Sign in with your username and password.")
        secret = secrets.token_urlsafe(48)
        session = BrowserSession.objects.create(
            user=request.user,
            token_hash=hashlib.sha256(secret.encode("utf-8")).hexdigest(),
            expires_at=timezone.now() + timedelta(hours=8),
        )
        response = Response({"token": secret, "expires_at": session.expires_at}, status=201)
        response["Cache-Control"] = "no-store"
        return response

    def delete(self, request):
        if not isinstance(request.auth, BrowserSession):
            raise PermissionDenied("A browser session is required.")
        request.auth.delete()
        return Response(status=204)
