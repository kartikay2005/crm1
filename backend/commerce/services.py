from django.db import transaction
from rest_framework.exceptions import ValidationError

from .models import Invoice, Quote


@transaction.atomic
def create_invoice_from_quote(*, quote_id, tenant):
    quote = Quote.objects.select_for_update().get(pk=quote_id, tenant=tenant)
    if quote.status != Quote.Status.ACCEPTED:
        raise ValidationError("Only accepted quotes can become invoice drafts.")
    invoice, _ = Invoice.objects.get_or_create(
        quote=quote,
        defaults={"tenant": tenant},
    )
    return invoice
