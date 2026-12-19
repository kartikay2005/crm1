from rest_framework import serializers
from .models import Account, Contact, Lead, Opportunity, Task, Activity
from .custom_data import CustomDataMixin


class AccountSerializer(CustomDataMixin, serializers.ModelSerializer):
    resource_name = "accounts"
    class Meta:
        model = Account
        fields = ["id", "name", "website", "custom_data", "created_at"]
        read_only_fields = ["id", "created_at"]


class ContactSerializer(CustomDataMixin, serializers.ModelSerializer):
    resource_name = "contacts"
    account = serializers.PrimaryKeyRelatedField(queryset=Account.objects.none(), allow_null=True, required=False)

    class Meta:
        model = Contact
        fields = ["id", "account", "first_name", "last_name", "email", "phone", "custom_data", "created_at"]
        read_only_fields = ["id", "created_at"]

    def get_fields(self):
        fields = super().get_fields()
        tenant = self.context["view"].tenant
        fields["account"].queryset = Account.objects.filter(tenant=tenant)
        return fields


class LeadSerializer(CustomDataMixin, serializers.ModelSerializer):
    resource_name = "leads"
    class Meta:
        model = Lead
        fields = ["id", "first_name", "last_name", "company", "email", "phone", "custom_data", "status", "created_at"]
        read_only_fields = ["id", "created_at"]

    def validate(self, attrs):
        if self.instance and self.instance.status == Lead.Status.CONVERTED:
            raise serializers.ValidationError("A converted lead cannot be changed.")
        if attrs.get("status") == Lead.Status.CONVERTED:
            raise serializers.ValidationError("Use the lead conversion action.")
        return attrs

class OpportunitySerializer(serializers.ModelSerializer):
    account = serializers.PrimaryKeyRelatedField(queryset=Account.objects.none())

    class Meta:
        model = Opportunity
        fields = ["id", "account", "name", "stage", "amount", "currency", "expected_close_date", "created_at"]
        read_only_fields = ["id", "created_at"]

    def get_fields(self):
        fields = super().get_fields()
        fields["account"].queryset = Account.objects.filter(tenant=self.context["view"].tenant)
        return fields


class TaskSerializer(serializers.ModelSerializer):
    contact = serializers.PrimaryKeyRelatedField(queryset=Contact.objects.none(), allow_null=True, required=False)
    lead = serializers.PrimaryKeyRelatedField(queryset=Lead.objects.none(), allow_null=True, required=False)
    opportunity = serializers.PrimaryKeyRelatedField(queryset=Opportunity.objects.none(), allow_null=True, required=False)

    class Meta:
        model = Task
        fields = ["id", "title", "status", "due_at", "contact", "lead", "opportunity", "created_at"]
        read_only_fields = ["id", "created_at"]

    def get_fields(self):
        fields = super().get_fields()
        tenant = self.context["view"].tenant
        fields["contact"].queryset = Contact.objects.filter(tenant=tenant)
        fields["lead"].queryset = Lead.objects.filter(tenant=tenant)
        fields["opportunity"].queryset = Opportunity.objects.filter(tenant=tenant)
        return fields

    def validate(self, attrs):
        current = self.instance
        related = [
            attrs.get("contact", current.contact if current else None),
            attrs.get("lead", current.lead if current else None),
            attrs.get("opportunity", current.opportunity if current else None),
        ]
        if sum(record is not None for record in related) > 1:
            raise serializers.ValidationError("A task can reference only one CRM record.")
        return attrs







class ActivitySerializer(serializers.ModelSerializer):
    actor = serializers.CharField(source="actor.username", read_only=True)
    contact = serializers.PrimaryKeyRelatedField(queryset=Contact.objects.none(), required=False)
    lead = serializers.PrimaryKeyRelatedField(queryset=Lead.objects.none(), required=False)
    opportunity = serializers.PrimaryKeyRelatedField(queryset=Opportunity.objects.none(), required=False)

    class Meta:
        model = Activity
        fields = [
            "id", "kind", "summary", "occurred_at", "contact", "lead",
            "opportunity", "actor", "created_at",
        ]
        read_only_fields = ["id", "actor", "created_at"]

    def get_fields(self):
        fields = super().get_fields()
        tenant = self.context["view"].tenant
        fields["contact"].queryset = Contact.objects.filter(tenant=tenant)
        fields["lead"].queryset = Lead.objects.filter(tenant=tenant)
        fields["opportunity"].queryset = Opportunity.objects.filter(tenant=tenant)
        return fields

    def validate(self, attrs):
        if sum(attrs.get(key) is not None for key in ("contact", "lead", "opportunity")) != 1:
            raise serializers.ValidationError("Choose exactly one contact, lead or opportunity.")
        return attrs
