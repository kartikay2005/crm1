from rest_framework import serializers
from tenancy.authentication import NoChallengeBasicAuthentication
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.viewsets import ModelViewSet

from .models import FieldDefinition, Membership


class FieldDefinitionSerializer(serializers.ModelSerializer):
    class Meta:
        model = FieldDefinition
        fields = ["id", "resource", "key", "label", "data_type", "required", "active", "version"]
        read_only_fields = ["id", "version"]

    def validate(self, attrs):
        current = self.instance
        if current and any(
            key in attrs and attrs[key] != getattr(current, key)
            for key in ("resource", "key", "data_type")
        ):
            raise serializers.ValidationError("Resource, key and type cannot change after creation.")
        return attrs


class FieldDefinitionViewSet(ModelViewSet):
    authentication_classes = [NoChallengeBasicAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = FieldDefinitionSerializer
    http_method_names = ["get", "post", "patch", "head", "options"]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        membership = Membership.objects.filter(
            user=request.user,
            tenant_id=kwargs["tenant_id"],
        ).first()
        if membership is None:
            raise PermissionDenied("Tenant access denied.")
        if request.method in ("POST", "PATCH") and membership.role != Membership.Role.ADMIN:
            raise PermissionDenied("Administrator access required.")
        self.tenant_id = membership.tenant_id

    def get_queryset(self):
        return FieldDefinition.objects.filter(tenant_id=self.tenant_id)

    def perform_create(self, serializer):
        serializer.save(tenant_id=self.tenant_id)

    def perform_update(self, serializer):
        serializer.save(version=serializer.instance.version + 1)
