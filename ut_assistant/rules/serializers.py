from rest_framework import serializers
from .models import RuleChunk


class RuleChunkSerializer(serializers.ModelSerializer):
    class Meta:
        model = RuleChunk
        fields = ("id", "rule_number", "heading", "text")
