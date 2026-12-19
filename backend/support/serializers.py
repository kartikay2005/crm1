from rest_framework import serializers

from sales.models import Contact
from .models import Case


class CaseSerializer(serializers.ModelSerializer):
    contact = serializers.PrimaryKeyRelatedField(
        queryset=Contact.objects.none(), required=False, allow_null=True
    )

    class Meta:
        model = Case
        fields = [
            "id", "contact", "subject", "description", "status",
            "priority", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def get_fields(self):
        fields = super().get_fields()
        fields["contact"].queryset = Contact.objects.filter(
            tenant=self.context["view"].tenant
        )
        return fields
