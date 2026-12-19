from tenancy.api import TenantModelViewSet

from .models import Case
from .serializers import CaseSerializer


class CaseViewSet(TenantModelViewSet):
    queryset = Case.objects.all()
    serializer_class = CaseSerializer
