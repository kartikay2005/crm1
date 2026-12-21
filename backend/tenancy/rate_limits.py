"""Database-backed fixed-window limits for public identity endpoints."""

import hashlib

from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from rest_framework.exceptions import Throttled

from .models import SecurityRateLimit


def client_ip(request):
    return request.META.get("REMOTE_ADDR", "unknown")[:100]


def hit_limit(scope, identifier, limit):
    now = timezone.now()
    window = now.replace(minute=0, second=0, microsecond=0)
    key_hash = hashlib.sha256(
        f"{settings.SECRET_KEY}:{scope}:{identifier}".encode("utf-8")
    ).hexdigest()
    with transaction.atomic():
        row, _ = SecurityRateLimit.objects.select_for_update().get_or_create(
            key_hash=key_hash, window_start=window, defaults={"count": 0},
        )
        if row.count >= limit:
            raise Throttled(detail="Too many requests. Try again later.")
        SecurityRateLimit.objects.filter(pk=row.pk).update(count=F("count") + 1)
