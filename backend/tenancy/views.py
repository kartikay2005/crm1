from tenancy.authentication import NoChallengeBasicAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Membership


class MyTenants(APIView):
    authentication_classes = [NoChallengeBasicAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        memberships = Membership.objects.filter(user=request.user).select_related("tenant").order_by("tenant__name", "tenant_id")
        return Response([
            {"id": str(member.tenant_id), "name": member.tenant.name, "role": member.role}
            for member in memberships
        ])
