import csv

from django.http import StreamingHttpResponse
from tenancy.authentication import NoChallengeBasicAuthentication
from tenancy.authentication import TenantTokenAuthentication
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from commerce.models import Product, Quote
from marketing.models import Campaign
from sales.models import Account, Contact, Lead, Opportunity, Task, Activity
from support.models import Case
from tenancy.models import Membership


EXPORTS = {
    "accounts": (Account, ("id", "name", "website", "created_at")),
    "contacts": (Contact, ("id", "first_name", "last_name", "email", "phone", "account_id", "created_at")),
    "leads": (Lead, ("id", "first_name", "last_name", "company", "email", "phone", "status", "created_at")),
    "opportunities": (Opportunity, ("id", "name", "account_id", "stage", "amount", "currency", "expected_close_date", "created_at")),
    "tasks": (Task, ("id", "title", "status", "due_at", "contact_id", "lead_id", "opportunity_id", "created_at")),
    "activities": (Activity, ("id", "kind", "summary", "occurred_at", "contact_id", "lead_id", "opportunity_id", "created_at")),
    "cases": (Case, ("id", "subject", "description", "status", "priority", "contact_id", "created_at")),
    "products": (Product, ("id", "name", "sku", "description", "unit_price", "currency", "active", "created_at")),
    "campaigns": (Campaign, ("id", "name", "description", "status", "created_at")),
    "quotes": (Quote, ("id", "account_id", "status", "currency", "created_at")),
}


def spreadsheet_safe(value):
    if value is None:
        return ""
    text = str(value)
    if text.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + text
    return text


class CsvBuffer:
    def write(self, value):
        return value


class ExportRecords(APIView):
    authentication_classes = [TenantTokenAuthentication, NoChallengeBasicAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, tenant_id, resource):
        if not Membership.objects.filter(user=request.user, tenant_id=tenant_id).exists():
            raise PermissionDenied("Tenant access denied.")
        if resource not in EXPORTS:
            raise NotFound("Unknown export resource.")
        model, fields = EXPORTS[resource]
        rows = model.objects.filter(tenant_id=tenant_id).order_by("pk").values_list(*fields)
        writer = csv.writer(CsvBuffer())

        def stream():
            yield writer.writerow(fields)
            for row in rows.iterator(chunk_size=1000):
                yield writer.writerow([spreadsheet_safe(value) for value in row])

        response = StreamingHttpResponse(stream(), content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="{resource}.csv"'
        return response
