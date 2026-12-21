from django.db import DatabaseError, connection
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.http import require_safe

from health import health_payload
from support.views import CaseViewSet
from commerce.views import ProductViewSet, QuoteViewSet, InvoiceViewSet
from marketing.views import CampaignViewSet, ContactConsentViewSet
from workflows.views import WorkflowRuleViewSet
from data_lifecycle.views import ImportContacts
from ai_assistant.views import PlanFollowUps, ApplyFollowUps, AIAuditHistory
from ai_assistant.overview import WorkspaceBriefing
from crm.workspace import workspace
from crm.exports import ExportRecords
from sales.dashboard import SalesDashboard
from sales.views import AccountViewSet, ContactViewSet, LeadViewSet, OpportunityViewSet, TaskViewSet, ActivityViewSet
from tenancy.views import MyTenants
from tenancy.session_api import BrowserSessionView
from tenancy.settings_api import TenantSettings
from tenancy.field_api import FieldDefinitionViewSet
from tenancy.members_api import TenantMembers, TenantMemberDetail
from tenancy.tokens_api import IntegrationTokens, RevokeIntegrationToken
from tenancy.invitations_api import TenantInvitations, TenantInvitationDetail, AcceptInvitation
from tenancy.password_api import ChangePassword
from tenancy.recovery_api import RequestPasswordRecovery, ConfirmPasswordRecovery


@require_safe
def liveness(request):
    return JsonResponse(health_payload())


@require_safe
def readiness(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
            if cursor.fetchone() != (1,):
                return JsonResponse({'status': 'unavailable'}, status=503)
    except DatabaseError:
        return JsonResponse({'status': 'unavailable'}, status=503)
    return JsonResponse(health_payload())


urlpatterns = [
    path('', workspace),
    path('api/me/tenants/', MyTenants.as_view()),
    path('api/auth/session/', BrowserSessionView.as_view()),
    path('api/auth/password/change/', ChangePassword.as_view()),
    path('api/auth/password/recovery/', RequestPasswordRecovery.as_view()),
    path('api/auth/password/recovery/confirm/', ConfirmPasswordRecovery.as_view()),
    path('api/invitations/accept/', AcceptInvitation.as_view()),
    path('api/tenants/<uuid:tenant_id>/invitations/', TenantInvitations.as_view()),
    path('api/tenants/<uuid:tenant_id>/invitations/<uuid:invitation_id>/', TenantInvitationDetail.as_view()),
    path('api/tenants/<uuid:tenant_id>/settings/', TenantSettings.as_view()),
    path('api/tenants/<uuid:tenant_id>/accounts/', AccountViewSet.as_view({'get': 'list', 'post': 'create'})),
    path('api/tenants/<uuid:tenant_id>/accounts/<uuid:pk>/', AccountViewSet.as_view({'get': 'retrieve', 'patch': 'partial_update'})),
    path('api/tenants/<uuid:tenant_id>/contacts/', ContactViewSet.as_view({'get': 'list', 'post': 'create'})),
    path('api/tenants/<uuid:tenant_id>/contacts/<uuid:pk>/', ContactViewSet.as_view({'get': 'retrieve', 'patch': 'partial_update'})),
    path('api/tenants/<uuid:tenant_id>/leads/', LeadViewSet.as_view({'get': 'list', 'post': 'create'})),
    path('api/tenants/<uuid:tenant_id>/leads/<uuid:pk>/', LeadViewSet.as_view({'get': 'retrieve', 'patch': 'partial_update'})),
    path('api/tenants/<uuid:tenant_id>/leads/<uuid:pk>/convert/', LeadViewSet.as_view({'post': 'convert'})),
    path('api/tenants/<uuid:tenant_id>/opportunities/', OpportunityViewSet.as_view({'get': 'list', 'post': 'create'})),
    path('api/tenants/<uuid:tenant_id>/opportunities/<uuid:pk>/', OpportunityViewSet.as_view({'get': 'retrieve', 'patch': 'partial_update'})),
    path('api/tenants/<uuid:tenant_id>/tasks/', TaskViewSet.as_view({'get': 'list', 'post': 'create'})),
    path('api/tenants/<uuid:tenant_id>/tasks/<uuid:pk>/', TaskViewSet.as_view({'get': 'retrieve', 'patch': 'partial_update'})),
    path('api/tenants/<uuid:tenant_id>/dashboard/', SalesDashboard.as_view()),
    path('api/tenants/<uuid:tenant_id>/fields/', FieldDefinitionViewSet.as_view({'get': 'list', 'post': 'create'})),
    path('api/tenants/<uuid:tenant_id>/fields/<int:pk>/', FieldDefinitionViewSet.as_view({'get': 'retrieve', 'patch': 'partial_update'})),
    path('api/tenants/<uuid:tenant_id>/cases/', CaseViewSet.as_view({'get': 'list', 'post': 'create'})),
    path('api/tenants/<uuid:tenant_id>/cases/<uuid:pk>/', CaseViewSet.as_view({'get': 'retrieve', 'patch': 'partial_update'})),
    path('api/tenants/<uuid:tenant_id>/products/', ProductViewSet.as_view({'get': 'list', 'post': 'create'})),
    path('api/tenants/<uuid:tenant_id>/products/<uuid:pk>/', ProductViewSet.as_view({'get': 'retrieve', 'patch': 'partial_update'})),
    path('api/tenants/<uuid:tenant_id>/campaigns/', CampaignViewSet.as_view({'get': 'list', 'post': 'create'})),
    path('api/tenants/<uuid:tenant_id>/campaigns/<uuid:pk>/', CampaignViewSet.as_view({'get': 'retrieve', 'patch': 'partial_update'})),
    path('api/tenants/<uuid:tenant_id>/campaigns/<uuid:pk>/audience/', CampaignViewSet.as_view({'get': 'audience'})),
    path('api/tenants/<uuid:tenant_id>/contacts/<uuid:pk>/consent/', ContactConsentViewSet.as_view({'post': 'consent'})),
    path('api/tenants/<uuid:tenant_id>/exports/<str:resource>/', ExportRecords.as_view()),
    path('api/tenants/<uuid:tenant_id>/quotes/', QuoteViewSet.as_view({'get': 'list', 'post': 'create'})),
    path('api/tenants/<uuid:tenant_id>/quotes/<uuid:pk>/', QuoteViewSet.as_view({'get': 'retrieve', 'patch': 'partial_update'})),
    path('api/tenants/<uuid:tenant_id>/quotes/<uuid:pk>/invoice/', QuoteViewSet.as_view({'post': 'invoice'})),
    path('api/tenants/<uuid:tenant_id>/invoices/', InvoiceViewSet.as_view({'get': 'list'})),
    path('api/tenants/<uuid:tenant_id>/invoices/<uuid:pk>/', InvoiceViewSet.as_view({'get': 'retrieve'})),
    path('api/tenants/<uuid:tenant_id>/members/', TenantMembers.as_view()),
    path('api/tenants/<uuid:tenant_id>/members/<int:pk>/', TenantMemberDetail.as_view()),
    path('api/tenants/<uuid:tenant_id>/activities/', ActivityViewSet.as_view({'get': 'list', 'post': 'create'})),
    path('api/tenants/<uuid:tenant_id>/activities/<uuid:pk>/', ActivityViewSet.as_view({'get': 'retrieve'})),
    path('api/tenants/<uuid:tenant_id>/workflow-rules/', WorkflowRuleViewSet.as_view({'get': 'list', 'post': 'create'})),
    path('api/tenants/<uuid:tenant_id>/workflow-rules/<uuid:pk>/', WorkflowRuleViewSet.as_view({'get': 'retrieve', 'patch': 'partial_update'})),
    path('api/tenants/<uuid:tenant_id>/contacts/import/', ImportContacts.as_view()),
    path('api/tenants/<uuid:tenant_id>/ai/plan/', PlanFollowUps.as_view()),
    path('api/tenants/<uuid:tenant_id>/ai/events/', AIAuditHistory.as_view()),
    path('api/tenants/<uuid:tenant_id>/ai/proposals/<uuid:proposal_id>/apply/', ApplyFollowUps.as_view()),
    path('api/tenants/<uuid:tenant_id>/ai/briefing/', WorkspaceBriefing.as_view()),
    path('api/tenants/<uuid:tenant_id>/integration-tokens/', IntegrationTokens.as_view()),
    path('api/tenants/<uuid:tenant_id>/integration-tokens/<int:pk>/', RevokeIntegrationToken.as_view()),
    path('health/live/', liveness),
    path('health/ready/', readiness),
]
