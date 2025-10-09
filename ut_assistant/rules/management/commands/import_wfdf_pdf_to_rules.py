import io
import os
import hashlib
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from pypdf import PdfReader
from rules.models import RuleDocument, RuleChunk


class Command(BaseCommand):
    help = "Importa un PDF de WFDF (Rules o Appendix) a RuleDocument/RuleChunk (un chunk por página)."

    def add_arguments(self, parser):
        parser.add_argument("pdf_path", type=str, help="Ruta al PDF local")
        parser.add_argument("--title", type=str, default=None, help="Título para RuleDocument")
        parser.add_argument("--doc-version", type=str, default="2025-2028", help="Versión (ej. 2025-2028)")
        parser.add_argument("--lang", type=str, default="en", help="Idioma (en/es)")
        parser.add_argument("--doc-type", type=str, choices=["Rules", "Appendix"], default="Rules",
                            help="Tipo de documento")
        parser.add_argument("--source-url", type=str, default="", help="URL de origen (opcional)")
        parser.add_argument("--wipe", action="store_true", help="Eliminar chunks previos del documento antes de importar")

    def handle(self, *args, **opts):
        path = opts["pdf_path"]
        if not os.path.exists(path):
            raise CommandError(f"No encontré el archivo: {path}")

        # Lee bytes y calcula checksum
        try:
            with open(path, "rb") as fh:
                data = fh.read()
        except Exception as e:
            raise CommandError(f"No pude leer el archivo: {e}")

        checksum = hashlib.sha256(data).hexdigest()

        # Parse PDF
        try:
            reader = PdfReader(io.BytesIO(data))
        except Exception as e:
            raise CommandError(f"No pude abrir el PDF: {e}")

        # ⚠️ Cambios clave: usar doc_version y doc_type
        doc_type = opts["doc_type"]
        title = opts["title"] or f"WFDF {doc_type} of Ultimate {opts['doc_version']}"
        version = opts["doc_version"]
        lang = opts["lang"]
        source_url = opts["source_url"].strip()

        with transaction.atomic():
            rd, created = RuleDocument.objects.get_or_create(
                title=title, version=version, lang=lang,
                defaults={"checksum": checksum, "source_url": source_url}
            )
            # Actualiza metadata si cambió
            updates = []
            if rd.checksum != checksum:
                rd.checksum = checksum
                updates.append("checksum")
            if source_url and rd.source_url != source_url:
                rd.source_url = source_url
                updates.append("source_url")
            if updates:
                rd.save(update_fields=updates)

            if opts["wipe"]:
                RuleChunk.objects.filter(document=rd).delete()

            chunks = []
            for i, page in enumerate(reader.pages, start=1):
                try:
                    text = page.extract_text() or ""
                except Exception:
                    text = ""
                # primer renglón como heading (si existe)
                heading = ""
                if text:
                    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
                    heading = (lines[0] if lines else "")[:180]

                chunks.append(RuleChunk(
                    document=rd,
                    rule_number=f"p.{i}",
                    heading=heading,
                    text=text
                ))

            if chunks:
                RuleChunk.objects.bulk_create(chunks, batch_size=200)

        self.stdout.write(self.style.SUCCESS(
            f"Importado '{rd.title}' [{lang}, {version}, {doc_type}] con {len(chunks)} páginas."
        ))
