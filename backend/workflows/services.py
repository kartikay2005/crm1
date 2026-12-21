from django.db import transaction
from sales.models import Task
from .models import WorkflowRule, WorkflowRun


@transaction.atomic
def apply_lead_created(lead):
    for rule in WorkflowRule.objects.filter(tenant=lead.tenant, active=True):
        if WorkflowRun.objects.filter(rule=rule, lead=lead).exists():
            continue
        task = Task.objects.create(
            tenant=lead.tenant,
            lead=lead,
            title=rule.task_title,
        )
        WorkflowRun.objects.create(rule=rule, lead=lead, task=task)
