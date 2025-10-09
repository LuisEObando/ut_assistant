# rag/serializers.py
from rest_framework import serializers


class IngestResponseSerializer(serializers.Serializer):
    document_id = serializers.IntegerField()
    chunks = serializers.IntegerField()


class ChatRequestSerializer(serializers.Serializer):
    session_id = serializers.IntegerField(required=False)
    message = serializers.CharField()
