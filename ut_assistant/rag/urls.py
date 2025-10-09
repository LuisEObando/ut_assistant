from django.urls import path
from .views import ingest, chat

urlpatterns = [
    path("ingest/", ingest, name="rag_ingest"),
    path("chat/", chat, name="rag_chat"),
]
