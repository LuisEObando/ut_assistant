from django.db import models
from pgvector.django import VectorField, IvfflatIndex

EMB_DIM = 1536


class Document(models.Model):
    name = models.CharField(max_length=255)
    source = models.CharField(max_length=50, default='upload')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Chunk(models.Model):
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name='chunks')
    content = models.TextField()
    meta = models.JSONField(default=dict, blank=True)
    embedding = VectorField(dimensions=EMB_DIM)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=['document'])]

    def __str__(self):
        return f"Chunk {self.id} · {self.document.name}"


class ChatSession(models.Model):
    title = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title or f"sesión {self.id}"


class Message(models.Model):
    ROLE_CHOICES = (('user','user'), ('assistant','assistant'))
    session = models.ForeignKey(ChatSession, related_name='messages', on_delete=models.CASCADE)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    content = models.TextField()
    meta = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class QARecord(models.Model):
    question = models.TextField()
    question_norm = models.CharField(max_length=512, db_index=True, default="")  # NUEVO
    question_embedding = VectorField(dimensions=EMB_DIM)
    answer = models.TextField()
    citations = models.JSONField(default=list, blank=True)
    helpful = models.BooleanField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            IvfflatIndex(
                name="qa_question_ivf",
                fields=["question_embedding"],
                lists=100,
                opclasses=["vector_cosine_ops"],
            ),
        ]
