import io, os
import numpy as np
from django.db import transaction, connection
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view, parser_classes
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.response import Response
from rest_framework import status
from .models import Document, Chunk, ChatSession, Message, QARecord
from .serializers import IngestResponseSerializer, ChatRequestSerializer
from .utils import simple_chunk, extract_text_from_pdf, extract_text_from_docx
from .providers import Embeddings, LLM

TOP_K = int(os.getenv("TOP_K", "6"))
RERANK_TOP = int(os.getenv("RERANK_TOP", "3"))
CACHE_MIN_SIM = float(os.getenv("CACHE_MIN_SIM", "0.92"))
SYSTEM_PROMPT = os.getenv("SYSTEM_PROMPT", "Responde en español. Cita páginas/secciones si están en el contexto.")


@api_view(["POST"])
@parser_classes([MultiPartParser, FormParser])
def ingest(request):
    f = request.FILES.get("file")
    if not f:
        return Response({"error": "Falta archivo"}, status=400)

    ext = (f.name.split(".")[-1] or "").lower()
    raw = io.BytesIO(f.read())

    if ext == "pdf":
        text, meta = extract_text_from_pdf(raw)
    elif ext == "docx":
        text, meta = extract_text_from_docx(raw)
    else:
        text, meta = raw.getvalue().decode("utf-8", errors="ignore"), {}

    parts = simple_chunk(text)
    if not parts:
        return Response({"error": "No se pudo extraer texto"}, status=400)

    embs = Embeddings.embed_texts(parts)

    with transaction.atomic():
        doc = Document.objects.create(name=f.name, source="upload")
        for content, vec in zip(parts, embs):
            Chunk.objects.create(document=doc, content=content, meta=meta, embedding=list(vec))

    data = {"document_id": doc.id, "chunks": len(parts)}
    return Response(IngestResponseSerializer(data).data, status=201)


def _cosine_sim(a: np.ndarray, b: np.ndarray) -> float:
    num = float(np.dot(a, b))
    den = float(np.linalg.norm(a) * np.linalg.norm(b)) or 1e-9
    return num / den


@api_view(["POST"])
@parser_classes([JSONParser])
def chat(request):
    s = ChatRequestSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    msg = s.validated_data["message"].strip()
    if not msg:
        return Response({"error": "Mensaje vacío"}, status=400)

    # 1) Cache semántica
    qvec = Embeddings.embed_texts([msg])[0]
    with connection.cursor() as cur:
        cur.execute("""
            SELECT id, answer, citations, 1 - (question_embedding <=> %s::vector) AS sim
            FROM rag_qarecord
            ORDER BY question_embedding <=> %s::vector
            LIMIT 1
        """, [list(qvec), list(qvec)])
        row = cur.fetchone()

    if row and row[3] is not None and float(row[3]) >= CACHE_MIN_SIM:
        return Response({"answer": row[1], "citations": row[2], "cache_hit": True})

    # 2) Recuperación por ANN
    with connection.cursor() as cur:
        cur.execute("""
            SELECT id, content, meta, 1 - (embedding <=> %s::vector) AS sim
            FROM rag_chunk
            ORDER BY embedding <=> %s::vector
            LIMIT %s
        """, [list(qvec), list(qvec), TOP_K])
        rows = cur.fetchall()

    if not rows:
        return Response({"answer": "No hay contexto indexado aún."}, status=200)

    top = rows[:RERANK_TOP]
    contexts, citations = [], []
    for cid, content, meta, sim in top:
        contexts.append(content)
        citations.append({"chunk_id": cid, "meta": meta, "sim": float(sim or 0.0)})

    system_msg = {"role": "system", "content": SYSTEM_PROMPT}
    user_msg = {"role": "user", "content": f"Pregunta: {msg}\n\nContexto:\n\n" + "\n\n---\n\n".join(contexts)}
    answer = LLM.chat([system_msg, user_msg])

    # (opcional) sesión de chat
    session_id = s.validated_data.get("session_id")
    if session_id:
        session = get_object_or_404(ChatSession, pk=session_id)
    else:
        session = ChatSession.objects.create(title=msg[:60])
    Message.objects.create(session=session, role="user", content=msg)
    Message.objects.create(session=session, role="assistant", content=answer, meta={"citations": citations})

    # Guarda en QARecord (cache futura)
    QARecord.objects.create(
        question=msg,
        question_embedding=list(qvec),
        answer=answer,
        citations=citations
    )

    return Response({"session_id": session.id, "answer": answer, "citations": citations, "cache_hit": False})
