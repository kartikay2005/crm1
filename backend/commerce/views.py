from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from tenancy.api import AdminWriteMixin, TenantModelViewSet
from tenancy.models import Membership

from .models import Product, Quote, Invoice
from .serializers import ProductSerializer, QuoteSerializer, QuoteStatusSerializer, InvoiceSerializer
from .services import create_invoice_from_quote


class ProductViewSet(AdminWriteMixin, TenantModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer


class QuoteViewSet(TenantModelViewSet):
    queryset = Quote.objects.prefetch_related("lines")
    serializer_class = QuoteSerializer

    def get_serializer_class(self):
        if self.action in ("retrieve", "list", "partial_update"):
            return QuoteStatusSerializer
        return QuoteSerializer
    @transaction.atomic
    def partial_update(self, request, *args, **kwargs):
        quote = get_object_or_404(self.get_queryset().select_for_update(), pk=kwargs["pk"])
        self.check_object_permissions(request, quote)
        serializer = QuoteStatusSerializer(quote, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
    @action(detail=True, methods=["post"])
    def invoice(self, request, tenant_id=None, pk=None):
        if not Membership.objects.filter(
            user=request.user, tenant=self.tenant, role=Membership.Role.ADMIN
        ).exists():
            raise PermissionDenied("Administrator access required.")
        quote = self.get_object()
        invoice = create_invoice_from_quote(quote_id=quote.pk, tenant=self.tenant)
        return Response(InvoiceSerializer(invoice).data)


class InvoiceViewSet(TenantModelViewSet):
    queryset = Invoice.objects.select_related("quote").prefetch_related("quote__lines")
    serializer_class = InvoiceSerializer
    http_method_names = ["get", "head", "options"]
