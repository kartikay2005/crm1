from django.db import models
from tenancy.models import Tenant


class FieldDefinition(models.Model):
    class Resource(models.TextChoices):
        ACCOUNT = "accounts"
        CONTACT = "contacts"
        LEAD = "leads"

    class DataType(models.TextChoices):
        TEXT = "text"
        NUMBER = "number"
        BOOLEAN = "boolean"
        DATE = "date"

    tenant = models.ForeignKey("tenancy.Tenant", on_delete=models.CASCADE)
    resource = models.CharField(max_length=10, choices=Resource)
    key = models.SlugField(max_length=50)
    label = models.CharField(max_length=100)
    data_type = models.CharField(max_length=10, choices=DataType)
    required = models.BooleanField(default=False)
    active = models.BooleanField(default=True)
    version = models.PositiveIntegerField(default=1)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "resource", "key"], name="unique_tenant_resource_field")]
        ordering = ["resource", "key"]
