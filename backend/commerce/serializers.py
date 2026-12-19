from decimal import Decimal
from rest_framework import serializers

from .models import Product, Quote, QuoteLine, Invoice


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = [
            "id", "name", "sku", "description", "unit_price",
            "currency", "active", "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def validate_unit_price(self, value):
        if value < 0:
            raise serializers.ValidationError("Price must be zero or greater.")
        return value

from django.db import transaction
from sales.models import Account


class QuoteLineInput(serializers.Serializer):
    product = serializers.PrimaryKeyRelatedField(queryset=Product.objects.none())
    quantity = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0.01"))

    def __init__(self, *args, tenant, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["product"].queryset = Product.objects.filter(tenant=tenant, active=True)


class QuoteSerializer(serializers.ModelSerializer):
    account = serializers.PrimaryKeyRelatedField(queryset=Account.objects.none())
    lines = serializers.ListField(child=serializers.DictField(), write_only=True, required=True, allow_empty=False)
    total = serializers.SerializerMethodField()

    class Meta:
        model = Quote
        fields = ["id", "account", "status", "currency", "lines", "total", "created_at"]
        read_only_fields = ["id", "status", "currency", "total", "created_at"]

    def get_fields(self):
        fields = super().get_fields()
        fields["account"].queryset = Account.objects.filter(tenant=self.context["view"].tenant)
        return fields

    def validate_lines(self, value):
        tenant = self.context["view"].tenant
        validated = []
        for line in value:
            serializer = QuoteLineInput(data=line, tenant=tenant)
            serializer.is_valid(raise_exception=True)
            validated.append(serializer.validated_data)
        return validated

    def validate(self, attrs):
        if self.instance:
            raise serializers.ValidationError("Quote lines cannot be edited after creation.")
        currencies = {line["product"].currency for line in attrs["lines"]}
        if len(currencies) != 1:
            raise serializers.ValidationError("All products in a quote must use one currency.")
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        lines = validated_data.pop("lines")
        currency = lines[0]["product"].currency
        quote = Quote.objects.create(currency=currency, **validated_data)
        QuoteLine.objects.bulk_create([
            QuoteLine(
                quote=quote,
                product=line["product"],
                description=line["product"].name,
                quantity=line["quantity"],
                unit_price=line["product"].unit_price,
            )
            for line in lines
        ])
        return quote

    def get_total(self, quote):
        return str(sum(
            (line.quantity * line.unit_price for line in quote.lines.all()),
            start=Decimal("0.00"),
        ))


class QuoteStatusSerializer(serializers.ModelSerializer):
    total = serializers.SerializerMethodField()

    class Meta:
        model = Quote
        fields = ["id", "account", "status", "currency", "lines", "total", "created_at"]
        read_only_fields = ["id", "account", "currency", "total", "created_at"]

    def get_lines(self, quote):
        return [
            {"product": str(line.product_id), "description": line.description,
             "quantity": str(line.quantity), "unit_price": str(line.unit_price)}
            for line in quote.lines.all()
        ]

    def validate_status(self, value):
        current = self.instance.status
        allowed = {
            Quote.Status.DRAFT: {Quote.Status.SENT},
            Quote.Status.SENT: {Quote.Status.ACCEPTED, Quote.Status.REJECTED},
            Quote.Status.ACCEPTED: set(),
            Quote.Status.REJECTED: set(),
        }
        if value != current and value not in allowed[current]:
            raise serializers.ValidationError("Invalid quote status transition.")
        return value

    def get_total(self, quote):
        return str(sum(
            (line.quantity * line.unit_price for line in quote.lines.all()),
            start=Decimal("0.00"),
        ))




class InvoiceSerializer(serializers.ModelSerializer):
    account = serializers.UUIDField(source="quote.account_id", read_only=True)
    currency = serializers.CharField(source="quote.currency", read_only=True)
    total = serializers.SerializerMethodField()
    lines = serializers.SerializerMethodField()

    class Meta:
        model = Invoice
        fields = ["id", "number", "quote", "account", "currency", "lines", "total", "created_at"]
        read_only_fields = fields

    def get_lines(self, invoice):
        return [
            {
                "description": line.description,
                "quantity": str(line.quantity),
                "unit_price": str(line.unit_price),
            }
            for line in invoice.quote.lines.all()
        ]

    def get_total(self, invoice):
        return str(sum(
            (line.quantity * line.unit_price for line in invoice.quote.lines.all()),
            start=Decimal("0.00"),
        ))
