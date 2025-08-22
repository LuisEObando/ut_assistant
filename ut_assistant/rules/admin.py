from django.contrib import admin
from .models import RuleDocument, RuleChunk

@admin.register(RuleDocument)
class RuleDocumentAdmin(admin.ModelAdmin):
    list_display = ("title", "version", "lang")


@admin.register(RuleChunk)
class RuleChunkAdmin(admin.ModelAdmin):
    list_display = ("rule_number", "document", "heading")
    search_fields = ("rule_number", "heading", "text")
