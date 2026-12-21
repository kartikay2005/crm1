import uuid

from django.conf import settings
from django.db import models
from tenancy.models import Tenant


class AIProposal(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    model_name = models.CharField(max_length=100)
    answer = models.TextField()
    actions = models.JSONField(default=list)
    task_ids = models.JSONField(default=list)
    expires_at = models.DateTimeField()
    applied_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["tenant", "actor", "-created_at"], name="ai_proposal_actor_time_idx")]
        ordering = ["-created_at"]


class AIAuditEvent(models.Model):
    class Event(models.TextChoices):
        PLANNED = "planned"
        PLAN_FAILED = "plan_failed"
        APPLIED = "applied"
        REPLAYED = "replayed"
        APPLY_REJECTED = "apply_rejected"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    proposal = models.ForeignKey(AIProposal, on_delete=models.SET_NULL, null=True, blank=True)
    event = models.CharField(max_length=20, choices=Event)
    reason = models.CharField(max_length=40, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["tenant", "actor", "-created_at"], name="ai_event_actor_time_idx")]
        ordering = ["-created_at", "-id"]
