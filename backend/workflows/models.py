import uuid

from django.db import models
from sales.models import Lead, Task
from tenancy.models import Tenant


class WorkflowRule(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE)
    name = models.CharField(max_length=200)
    task_title = models.CharField(max_length=200)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name", "id"]


class WorkflowRun(models.Model):
    rule = models.ForeignKey(WorkflowRule, on_delete=models.PROTECT)
    lead = models.ForeignKey(Lead, on_delete=models.PROTECT)
    task = models.OneToOneField(Task, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["rule", "lead"], name="unique_lead_workflow_run"),
        ]
