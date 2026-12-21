import uuid

from django.conf import settings
from django.db import models
from tenancy.models import Tenant


class Account(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE)
    name = models.CharField(max_length=200)
    website = models.URLField(blank=True)
    custom_data = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["tenant", "name"], name="sales_acc_tenant_name_idx")]
        ordering = ["name", "id"]


class Contact(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE)
    account = models.ForeignKey(Account, on_delete=models.SET_NULL, null=True, blank=True, related_name="contacts")
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    custom_data = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["tenant", "last_name"], name="sales_con_tenant_last_idx")]
        ordering = ["last_name", "first_name", "id"]



class Lead(models.Model):
    class Status(models.TextChoices):
        NEW = "new"
        CONTACTED = "contacted"
        QUALIFIED = "qualified"
        DISQUALIFIED = "disqualified"
        CONVERTED = "converted"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    company = models.CharField(max_length=200, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    custom_data = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=20, choices=Status, default=Status.NEW)
    converted_at = models.DateTimeField(null=True, blank=True)
    converted_contact = models.OneToOneField("Contact", on_delete=models.PROTECT, null=True, blank=True, related_name="source_lead")
    converted_opportunity = models.OneToOneField("Opportunity", on_delete=models.PROTECT, null=True, blank=True, related_name="source_lead")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["tenant", "status"], name="sales_lead_tenant_status_idx")]
        ordering = ["-created_at", "id"]


class Opportunity(models.Model):
    class Stage(models.TextChoices):
        QUALIFICATION = "qualification"
        PROPOSAL = "proposal"
        NEGOTIATION = "negotiation"
        WON = "won"
        LOST = "lost"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE)
    account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name="opportunities")
    name = models.CharField(max_length=200)
    stage = models.CharField(max_length=20, choices=Stage, default=Stage.QUALIFICATION)
    amount = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=3, default="INR")
    expected_close_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["tenant", "stage"], name="sales_opp_tenant_stage_idx")]
        ordering = ["-created_at", "id"]


class Task(models.Model):
    class Status(models.TextChoices):
        OPEN = "open"
        DONE = "done"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    status = models.CharField(max_length=10, choices=Status, default=Status.OPEN)
    due_at = models.DateTimeField(null=True, blank=True)
    contact = models.ForeignKey(Contact, on_delete=models.PROTECT, null=True, blank=True, related_name="tasks")
    lead = models.ForeignKey(Lead, on_delete=models.PROTECT, null=True, blank=True, related_name="tasks")
    opportunity = models.ForeignKey(Opportunity, on_delete=models.PROTECT, null=True, blank=True, related_name="tasks")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.CheckConstraint(
            condition=(
                models.Q(contact__isnull=False, lead__isnull=True, opportunity__isnull=True)
                | models.Q(contact__isnull=True, lead__isnull=False, opportunity__isnull=True)
                | models.Q(contact__isnull=True, lead__isnull=True, opportunity__isnull=False)
                | models.Q(contact__isnull=True, lead__isnull=True, opportunity__isnull=True)
            ),
            name="sales_task_one_related_record",
        )]
        ordering = ["status", "due_at", "id"]




class Activity(models.Model):
    class Kind(models.TextChoices):
        NOTE = "note"
        CALL = "call"
        MEETING = "meeting"
        EMAIL = "email"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    kind = models.CharField(max_length=10, choices=Kind)
    summary = models.TextField()
    occurred_at = models.DateTimeField()
    contact = models.ForeignKey(Contact, on_delete=models.PROTECT, null=True, blank=True, related_name="activities")
    lead = models.ForeignKey(Lead, on_delete=models.PROTECT, null=True, blank=True, related_name="activities")
    opportunity = models.ForeignKey(Opportunity, on_delete=models.PROTECT, null=True, blank=True, related_name="activities")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.CheckConstraint(
            condition=(
                models.Q(contact__isnull=False, lead__isnull=True, opportunity__isnull=True)
                | models.Q(contact__isnull=True, lead__isnull=False, opportunity__isnull=True)
                | models.Q(contact__isnull=True, lead__isnull=True, opportunity__isnull=False)
            ),
            name="sales_activity_one_related_record",
        )]
        indexes = [models.Index(fields=["tenant", "-occurred_at"], name="sales_activity_tenant_time_idx")]
        ordering = ["-occurred_at", "-created_at"]
