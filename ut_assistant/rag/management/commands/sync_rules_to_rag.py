
from django.core.management.base import BaseCommand
from django.db import transaction
from rag.providers import Embeddings
from rules.models import RuleDocument, RuleChunk
from rag.models import Document as RagDoc, Chunk

BATCH = 256


def build_chunk_text(rc: RuleChunk) -> str:
    head = f"{rc.rule_number} — {rc.heading}".strip(" —")
    return f"{head}\n{rc.text}".strip()


def chunk_meta(rd: RuleDocument, rc: RuleChunk):
    return {
        "rule_number": rc.rule_number,
        "heading": rc.heading,
        "rule_document_id": rd.id,
        "title": rd.title,
        "version": rd.version,
        "lang": rd.lang,
        "source": "WFDF",
    }


def build_meta(rd, rc):
    doc_type = "Appendix" if "appendix" in (rd.title or "").lower() else "Rules"
    return {
        "doc_type": doc_type,
        "title": rd.title,
        "version": rd.version,
        "lang": rd.lang,
        "rule_number": rc.rule_number,   # ahora mismo es "p.N"
        "heading": rc.heading,
    }


class Command(BaseCommand):
    help = "Sincroniza RuleChunks a rag. (re-embed y crea rag.Document/rag.Chunk)"

    def add_arguments(self, parser):
        parser.add_argument("--lang", type=str, default="en")
        parser.add_argument("--wipe", action="store_true")

    def handle(self, *args, **opts):
        lang = opts["lang"]
        docs = RuleDocument.objects.filter(lang=lang).order_by("id")
        if not docs.exists():
            self.stdout.write("No hay RuleDocument para sincronizar.")
            return

        for rd in docs:
            parts = []
            metas = []
            chunks = RuleChunk.objects.filter(document=rd).order_by("id")
            for rc in chunks:
                parts.append(rc.text or "")
                metas.append(build_meta(rd, rc))

            if not parts:
                continue

            # embebidos (usa tu provider local u openai)
            vecs = Embeddings.embed_texts(parts)

            with transaction.atomic():
                ragdoc, _ = RagDoc.objects.get_or_create(
                    name=rd.title, source="WFDF"
                )
                if opts["wipe"]:
                    ragdoc.chunks.all().delete()

                to_create = []
                for content, vec, meta in zip(parts, vecs, metas):
                    to_create.append(Chunk(
                        document=ragdoc,
                        content=content,
                        meta=meta,
                        embedding=list(vec),
                    ))
                Chunk.objects.bulk_create(to_create, batch_size=200)

            self.stdout.write(f"[{rd.title} {rd.version} ({rd.lang})] sincronizados {len(parts)} chunks.")

        self.stdout.write("Sync completado. Ejecuta: ANALYZE rag_chunk;")