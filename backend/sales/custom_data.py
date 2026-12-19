from datetime import date
from decimal import Decimal, InvalidOperation

from rest_framework import serializers

from tenancy.models import FieldDefinition


class CustomDataMixin:
    resource_name = None

    def validate_custom_data(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError("Custom data must be an object.")
        definitions = {
            definition.key: definition
            for definition in FieldDefinition.objects.filter(
                tenant=self.context["view"].tenant,
                resource=self.resource_name,
                active=True,
            )
        }
        unknown = set(value) - set(definitions)
        if unknown:
            raise serializers.ValidationError("Unknown custom fields: " + ", ".join(sorted(unknown)))
        merged = dict(self.instance.custom_data) if self.instance else {}
        merged.update(value)
        for key, definition in definitions.items():
            item = merged.get(key)
            if definition.required and (item is None or item == ""):
                raise serializers.ValidationError({key: "This field is required."})
            if item is None:
                continue
            if definition.data_type == "text" and not isinstance(item, str):
                raise serializers.ValidationError({key: "Enter text."})
            if definition.data_type == "boolean" and type(item) is not bool:
                raise serializers.ValidationError({key: "Enter true or false."})
            if definition.data_type == "number":
                if type(item) is bool or not isinstance(item, (int, float, str)):
                    raise serializers.ValidationError({key: "Enter a number."})
                try:
                    Decimal(str(item))
                except InvalidOperation as exc:
                    raise serializers.ValidationError({key: "Enter a number."}) from exc
            if definition.data_type == "date":
                if not isinstance(item, str):
                    raise serializers.ValidationError({key: "Enter an ISO date."})
                try:
                    date.fromisoformat(item)
                except ValueError as exc:
                    raise serializers.ValidationError({key: "Enter an ISO date."}) from exc
        return merged

    def validate(self, attrs):
        attrs = super().validate(attrs)
        if "custom_data" not in attrs and not self.instance:
            attrs["custom_data"] = self.validate_custom_data({})
        return attrs
