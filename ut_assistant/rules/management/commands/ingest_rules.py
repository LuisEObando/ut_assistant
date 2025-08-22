import json
from django.core.management.base import BaseCommand
from rules.models import RuleDocument, RuleChunk


class Command(BaseCommand):
    help = "Ingesta reglas desde un JSON de ejemplo"

    def add_arguments(self, parser):
        parser.add_argument("--file", type=str, required=True, help="Ruta al JSON")

    def handle(self, *args, **opts):
        path = opts["file"]
        data = json.load(open(path, "r", encoding="utf-8"))
        created_docs = {}

        for item in data:
            doc_info = tuple(item["document"].get(k) for k in ("title","version","lang"))
            if doc_info not in created_docs:
                doc, _ = RuleDocument.objects.get_or_create(
                    title=item["document"]["title"],
                    version=item["document"]["version"],
                    lang=item["document"]["lang"],
                )
                created_docs[doc_info] = doc
            doc = created_docs[doc_info]

            RuleChunk.objects.create(
                document=doc,
                rule_number=item["rule_number"],
                heading=item.get("heading",""),
                text=item["text"],
            )

        self.stdout.write(self.style.SUCCESS("Ingesta completada"))
