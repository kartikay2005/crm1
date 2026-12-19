import csv
import hashlib
import io

from django.db import transaction
from tenancy.authentication import NoChallengeBasicAuthentication
from tenancy.authentication import TenantTokenAuthentication
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from sales.models import Contact
from sales.serializers import ContactSerializer
from tenancy.models import Membership, Tenant
from .models import ContactImport


class ImportContacts(APIView):
    authentication_classes = [TenantTokenAuthentication, NoChallengeBasicAuthentication]
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser]

    def post(self, request, tenant_id):
        if not Membership.objects.filter(user=request.user, tenant_id=tenant_id).exists():
            raise PermissionDenied("Tenant access denied.")
        upload = request.FILES.get("file")
        if upload is None or upload.size > 2_000_000:
            raise ValidationError({"file": "Supply a CSV file up to 2 MB."})
        raw = upload.read()
        try:
            reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
            if not reader.fieldnames or not {"first_name", "last_name"}.issubset(reader.fieldnames):
                raise ValidationError({"file": "CSV needs first_name and last_name columns."})
            rows = list(reader)
        except UnicodeDecodeError as exc:
            raise ValidationError({"file": "CSV must use UTF-8."}) from exc
        except csv.Error as exc:
            raise ValidationError({"file": "CSV format is invalid."}) from exc
        if len(rows) > 1000:
            raise ValidationError({"file": "A batch may contain at most 1000 rows."})
        mode = request.data.get("mode", "preview")
        if mode not in ("preview", "commit"):
            raise ValidationError({"mode": "Choose preview or commit."})
        content_hash = hashlib.sha256(raw).hexdigest()
        if mode == "preview":
            valid, errors = self.validate_rows(rows, tenant_id)
            return Response({"valid_rows": len(valid), "errors": errors})
        key = request.data.get("idempotency_key", "").strip()
        if not key or len(key) > 100:
            raise ValidationError({"idempotency_key": "Supply a key up to 100 characters."})
        with transaction.atomic():
            tenant = Tenant.objects.select_for_update().get(pk=tenant_id)
            if not Membership.objects.filter(user=request.user, tenant=tenant).exists():
                raise PermissionDenied("Tenant access denied.")
            existing = ContactImport.objects.filter(tenant=tenant, key=key).first()
            if existing:
                if existing.content_hash != content_hash:
                    raise ValidationError({"idempotency_key": "This key belongs to another file."})
                return Response({"created": existing.created_count, "replayed": True})
            valid, errors = self.validate_rows(rows, tenant_id)
            if errors:
                raise ValidationError({"rows": errors})
            for serializer in valid:
                serializer.save(tenant=tenant)
            ContactImport.objects.create(
                tenant=tenant, key=key, content_hash=content_hash,
                created_count=len(valid), actor=request.user,
            )
        return Response({"created": len(valid), "replayed": False}, status=201)

    def validate_rows(self, rows, tenant_id):
        self.tenant = Tenant.objects.get(pk=tenant_id)
        valid = []
        errors = []
        seen_emails = set()
        allowed = {"first_name", "last_name", "email", "phone", "account"}
        for number, row in enumerate(rows, start=2):
            data = {key: value for key, value in row.items() if key in allowed and value}
            email = data.get("email", "").strip().lower()
            serializer = ContactSerializer(data=data, context={"view": self})
            if not serializer.is_valid():
                errors.append({"row": number, "errors": serializer.errors})
                continue
            if email and (
                email in seen_emails
                or Contact.objects.filter(tenant_id=tenant_id, email__iexact=email).exists()
            ):
                errors.append({"row": number, "errors": {"email": ["Duplicate email in this tenant or file."]}})
                continue
            if email:
                seen_emails.add(email)
            valid.append(serializer)
        return valid, errors
