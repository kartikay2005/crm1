from django.db.models import OuterRef, Subquery
from rest_framework.decorators import action
from rest_framework.response import Response

from sales.models import Contact
from tenancy.api import AdminWriteMixin, TenantModelViewSet

from .models import Campaign, ConsentEvent
from .serializers import CampaignSerializer, ConsentInput


class CampaignViewSet(AdminWriteMixin, TenantModelViewSet):
    queryset = Campaign.objects.all()
    serializer_class = CampaignSerializer

    @action(detail=True, methods=["get"])
    def audience(self, request, tenant_id=None, pk=None):
        self.get_object()
        latest = ConsentEvent.objects.filter(
            tenant=self.tenant,
            contact_id=OuterRef("pk"),
        ).order_by("-id").values("granted")[:1]
        contacts = Contact.objects.filter(tenant=self.tenant).annotate(
            has_consent=Subquery(latest)
        ).filter(has_consent=True).order_by("last_name", "first_name", "id")
        return Response([
            {
                "id": str(contact.pk),
                "name": (contact.first_name + " " + contact.last_name).strip(),
                "email": contact.email,
            }
            for contact in contacts
        ])


class ContactConsentViewSet(AdminWriteMixin, TenantModelViewSet):
    queryset = Contact.objects.all()
    http_method_names = ["post", "options"]

    @action(detail=True, methods=["post"])
    def consent(self, request, tenant_id=None, pk=None):
        contact = self.get_object()
        payload = ConsentInput(data=request.data)
        payload.is_valid(raise_exception=True)
        event = ConsentEvent.objects.create(
            tenant=self.tenant,
            contact=contact,
            actor=request.user,
            **payload.validated_data,
        )
        return Response({
            "contact": str(contact.pk),
            "granted": event.granted,
            "source": event.source,
            "recorded_at": event.created_at,
        }, status=201)
