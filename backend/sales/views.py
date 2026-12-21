import uuid
from django.db import transaction
from tenancy.authentication import NoChallengeBasicAuthentication
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from rest_framework.response import Response

from tenancy.api import TenantModelViewSet
from .models import Account, Contact, Lead, Opportunity, Task, Activity
from .serializers import AccountSerializer, ContactSerializer, LeadSerializer, OpportunitySerializer, TaskSerializer, ActivitySerializer
from .services import ConversionInput, convert_lead
from workflows.services import apply_lead_created


class AccountViewSet(TenantModelViewSet):
    queryset = Account.objects.all()
    serializer_class = AccountSerializer


class ContactViewSet(TenantModelViewSet):
    queryset = Contact.objects.all()
    serializer_class = ContactSerializer



class LeadViewSet(TenantModelViewSet):
    queryset = Lead.objects.all()
    serializer_class = LeadSerializer

    @transaction.atomic
    def perform_create(self, serializer):
        lead = serializer.save(tenant=self.tenant)
        apply_lead_created(lead)

    @action(detail=True, methods=["post"])
    def convert(self, request, tenant_id=None, pk=None):
        lead = self.get_object()
        payload = ConversionInput(data=request.data, tenant=self.tenant)
        payload.is_valid(raise_exception=True)
        converted = convert_lead(lead_id=lead.pk, tenant=self.tenant, **payload.validated_data)
        return Response({
            "lead": str(converted.pk),
            "contact": str(converted.converted_contact_id),
            "opportunity": str(converted.converted_opportunity_id) if converted.converted_opportunity_id else None,
        })

class OpportunityViewSet(TenantModelViewSet):
    queryset = Opportunity.objects.all()
    serializer_class = OpportunitySerializer


class TaskViewSet(TenantModelViewSet):
    queryset = Task.objects.all()
    serializer_class = TaskSerializer






class ActivityViewSet(TenantModelViewSet):
    queryset = Activity.objects.select_related("actor")
    serializer_class = ActivitySerializer
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        queryset = super().get_queryset()
        for field in ("contact", "lead", "opportunity"):
            value = self.request.query_params.get(field)
            if value:
                try:
                    record_id = uuid.UUID(value)
                except ValueError as exc:
                    raise ValidationError({field: "Enter a valid record ID."}) from exc
                queryset = queryset.filter(**{field + "_id": record_id})
        return queryset

    def perform_create(self, serializer):
        serializer.save(tenant=self.tenant, actor=self.request.user)
