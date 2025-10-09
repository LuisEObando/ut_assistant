from django.urls import path
from .views import AskView
from .views import StartConversationView, AskView, ConversationHistoryView

urlpatterns = [
    path("start/", StartConversationView.as_view(), name="assistant-start"),
    path("ask/", AskView.as_view(), name="assistant-ask"),
    path("history/<uuid:conversation_id>/", ConversationHistoryView.as_view(), name="assistant-history"),
]
