from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from .models import Account, Contact, Lead, Opportunity


class ConversionInput(serializers.Serializer):
    account = serializers.PrimaryKeyRelatedField(queryset=Account.objects.none(), required=False)
    opportunity_name = serializers.CharField(max_length=200, required=False, allow_blank=False)

    def __init__(self, *args, tenant, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["account"].queryset = Account.objects.filter(tenant=tenant)


@transaction.atomic
def convert_lead(*, lead_id, tenant, account=None, opportunity_name=None):
    lead = Lead.objects.select_for_update().get(pk=lead_id, tenant=tenant)
    if lead.status == Lead.Status.CONVERTED:
        return lead
    if lead.status == Lead.Status.DISQUALIFIED:
        raise serializers.ValidationError("A disqualified lead cannot be converted.")

    if account is None and lead.company:
        account = Account.objects.create(tenant=tenant, name=lead.company)
    if opportunity_name and account is None:
        raise serializers.ValidationError("An account or lead company is required for an opportunity.")

    contact = Contact.objects.create(
        tenant=tenant,
        account=account,
        first_name=lead.first_name,
        last_name=lead.last_name,
        email=lead.email,
        phone=lead.phone,
    )
    opportunity = None
    if opportunity_name:
        opportunity = Opportunity.objects.create(
            tenant=tenant,
            account=account,
            name=opportunity_name,
        )
    lead.status = Lead.Status.CONVERTED
    lead.converted_at = timezone.now()
    lead.converted_contact = contact
    lead.converted_opportunity = opportunity
    lead.save(update_fields=["status", "converted_at", "converted_contact", "converted_opportunity"])
    return lead
