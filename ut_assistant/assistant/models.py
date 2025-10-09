import uuid
from django.db import models
from django.contrib.auth import get_user_model

class Conversation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=160, blank=True)
    lang = models.CharField(max_length=5, default="es")
    user = models.ForeignKey(get_user_model(), null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title or f"Conv {self.id}"

class Message(models.Model):
    ROLES = (("user", "user"), ("assistant", "assistant"))
    conversation = models.ForeignKey(Conversation, related_name="messages", on_delete=models.CASCADE)
    role = models.CharField(max_length=10, choices=ROLES)
    text = models.TextField()
    answer_json = models.JSONField(null=True, blank=True)  
    citations = models.JSONField(default=list, blank=True)
    step_used = models.IntegerField(default=0)
    latency_ms = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

class QACache(models.Model):
    """Cache semántico simple (por ahora exact match normalizado)."""
    question_norm = models.CharField(max_length=512, unique=True)
    answer_json = models.JSONField()
    hits = models.PositiveIntegerField(default=0)
    last_hit_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
