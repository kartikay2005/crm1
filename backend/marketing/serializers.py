from rest_framework import serializers

from .models import Campaign


class CampaignSerializer(serializers.ModelSerializer):
    class Meta:
        model = Campaign
        fields = ["id", "name", "description", "status", "created_at"]
        read_only_fields = ["id", "created_at"]


class ConsentInput(serializers.Serializer):
    granted = serializers.BooleanField()
    source = serializers.CharField(max_length=200, allow_blank=False, trim_whitespace=True)
