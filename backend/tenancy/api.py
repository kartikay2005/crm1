import uuid

from django.db.models import CharField, Q, TextField
from tenancy.authentication import NoChallengeBasicAuthentication
from tenancy.authentication import TenantTokenAuthentication
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet

from .models import Membership


class TenantModelViewSet(ModelViewSet):
    authentication_classes = [TenantTokenAuthentication, NoChallengeBasicAuthentication]
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "patch", "head", "options"]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        membership = Membership.objects.filter(
            user=request.user,
            tenant_id=kwargs["tenant_id"],
        ).select_related("tenant").first()
        if membership is None:
            raise PermissionDenied("Tenant access denied.")
        self.tenant = membership.tenant
        self.membership = membership

    def get_queryset(self):
        return self.queryset.filter(tenant=self.tenant)

    def list(self, request, *args, **kwargs):
        """Offer bounded list queries while preserving the existing array response for old clients."""
        params = request.query_params
        if not any(key in params for key in ("q", "state", "sort", "page", "page_size", "ids")):
            return super().list(request, *args, **kwargs)

        def positive_int(key, default, maximum):
            raw = params.get(key, str(default))
            try:
                value = int(raw)
            except (TypeError, ValueError) as exc:
                raise ValidationError({key: "Enter a whole number."}) from exc
            if value < 1 or value > maximum:
                raise ValidationError({key: f"Enter a number from 1 to {maximum}."})
            return value

        page = positive_int("page", 1, 1_000_000)
        page_size = positive_int("page_size", 20, 100)
        sort = params.get("sort", "newest")
        if sort not in ("newest", "oldest", "name"):
            raise ValidationError({"sort": "Choose newest, oldest or name."})
        query = params.get("q", "").strip()
        if len(query) > 200:
            raise ValidationError({"q": "Search must be 200 characters or fewer."})

        queryset = self.filter_queryset(self.get_queryset())
        raw_ids = params.get("ids")
        if raw_ids is not None:
            values = raw_ids.split(",")
            if not 1 <= len(values) <= 100:
                raise ValidationError({"ids": "Choose 1 to 100 record IDs."})
            try:
                ids = [uuid.UUID(value.strip()) for value in values]
            except ValueError as exc:
                raise ValidationError({"ids": "Enter valid record IDs."}) from exc
            queryset = queryset.filter(pk__in=ids)
        model = queryset.model
        if query:
            text_fields = [field.name for field in model._meta.fields
                           if isinstance(field, (CharField, TextField))]
            search = Q()
            for field in text_fields:
                search |= Q(**{f"{field}__icontains": query})
            queryset = queryset.filter(search) if text_fields else queryset.none()

        state = params.get("state", "").strip()
        if state:
            if len(state) > 50:
                raise ValidationError({"state": "Filter value is too long."})
            field_names = {field.name for field in model._meta.fields}
            filter_field = next((name for name in ("status", "stage", "kind", "active", "priority")
                                 if name in field_names), None)
            if filter_field is None:
                raise ValidationError({"state": "This resource has no state filter."})
            if filter_field == "active":
                if state not in ("true", "false"):
                    raise ValidationError({"state": "Choose true or false."})
                queryset = queryset.filter(active=state == "true")
            else:
                queryset = queryset.filter(**{filter_field: state})

        field_names = {field.name for field in model._meta.fields}
        if sort == "name":
            if {"first_name", "last_name"} <= field_names:
                ordering = ("last_name", "first_name", "id")
            else:
                name_field = next((name for name in ("name", "title", "subject", "summary")
                                   if name in field_names), "id")
                ordering = (name_field, "id")
        else:
            ordering = ("created_at", "id") if sort == "oldest" else ("-created_at", "-id")
        queryset = queryset.order_by(*ordering)
        count = queryset.count()
        offset = (page - 1) * page_size
        serializer = self.get_serializer(queryset[offset:offset + page_size], many=True)
        return Response({"count": count, "page": page, "page_size": page_size, "results": serializer.data})

    def perform_create(self, serializer):
        serializer.save(tenant=self.tenant)


class AdminWriteMixin:
    """Keep configuration and consent changes behind the tenant admin role."""

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if request.method not in ("GET", "HEAD", "OPTIONS") and self.membership.role != Membership.Role.ADMIN:
            raise PermissionDenied("Administrator access required.")
