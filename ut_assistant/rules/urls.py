from django.urls import path
from .views import RuleSearchView

urlpatterns = [
    path("search/", RuleSearchView.as_view(), name="rules-search"),
]
