# assistant/views.py
import re, json
import os
import time
from django.db import connection
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .models import Conversation, Message
from .serializers import (
    ConversationSerializer,
    ConversationDetailSerializer,
    MessageSerializer,
)
# Usamos la capa RAG como fuente de cache y recuperación
from rag.providers import Embeddings
from rag.models import QARecord
from rag.utils import normalize_question as qnorm
from .translate import tr_en_es

# Ajustes (puedes moverlos a settings/env)
CACHE_MIN_SIM = float(os.getenv("CACHE_MIN_SIM", "0.92"))
TOP_K = int(os.getenv("TOP_K", "6"))
RERANK_TOP = int(os.getenv("RERANK_TOP", "3"))


def _to_meta(meta):
    if isinstance(meta, dict):
        return meta
    if isinstance(meta, str):
        try:
            return json.loads(meta) if meta else {}
        except Exception:
            return {}
    return {}

_HARD_HINTS = re.compile(
    r"\b(call|stoppage|stop play|resume|check|restart|count|stall|time\s*cap|time\s*limit|"
    r"offside|pull|foul|violation|travel|must|should|may|is\s+required)\b",
    flags=re.I
)


def _key_points(text, query, max_points=5):
    # corta por puntos o saltos de línea
    sents = re.split(r"(?<=[\.\!\?])\s+|\n+", text or "")
    qterms = set(re.findall(r"[a-záéíóúñü]+", (query or "").lower()))
    scored = []
    for s in sents:
        t = s.strip()
        if not t: 
            continue
        base = sum(1 for w in qterms if w in t.lower())
        if _HARD_HINTS.search(t):
            base += 2
        if base:
            scored.append((base, t))
    scored.sort(key=lambda x: x[0], reverse=True)
    seen = set()
    out = []
    for _, t in scored:
        k = t.lower()
        if k in seen:
            continue
        seen.add(k)
        out.append(t)
        if len(out) >= max_points:
            break
    return out


def _template_answer(top_rows, question):
    cites = []
    key_points = []
    for cid, content, meta, sim in top_rows:
        m = _to_meta(meta)
        cites.append({
            "rule_number": m.get("rule_number"),
            "heading": m.get("heading", ""),
            "excerpt": (content or "")[:220],
            "sim": float(sim or 0.0),
            "chunk_id": cid,
            "doc_type": m.get("doc_type"),
            "title": m.get("title"),
        })
        key_points.extend(_key_points(content, question, max_points=3))

    # dedup de puntos clave
    seen = set(); kp = []
    for t in key_points:
        k = t.strip().lower()
        if k not in seen:
            seen.add(k); kp.append(t)

    # traducir bullets EN->ES si está disponible (usa assistant/translate.py)
    try:
        kp = [tr_en_es(t) for t in kp]
    except Exception:
        pass

    how_to = "En cancha:\n"
    if kp:
        how_to += "- " + "\n- ".join(kp)
    else:
        how_to += ("Anuncia la situación (p. ej., ‘travel’ o ‘tiempo límite’), "
                   "detén la jugada si corresponde, dialoga brevemente y reanuda según procedimiento.")

    return {
        "answer": "Según el reglamento WFDF, revisa las secciones citadas abajo. "
                  "He extraído puntos clave del texto para guiar la aplicación.",
        "how_to": how_to,
        "citations": cites,
        "confidence": "Media",
        "from_cache": None,
    }



class StartConversationView(APIView):
    """Crea una conversación nueva (para el front tipo chat)."""
    def post(self, request):
        lang = request.data.get("lang", "es")
        title = request.data.get("title", "")
        conv = Conversation.objects.create(lang=lang, title=title)
        return Response(ConversationSerializer(conv).data, status=status.HTTP_201_CREATED)


class AskView(APIView):
    """Recibe una pregunta, intenta cache exacta → semántica → retrieval y guarda trazabilidad."""
    def post(self, request):
        t0 = time.perf_counter()
        question = (request.data.get("question") or "").strip()
        lang = request.data.get("lang", "es")
        conv_id = request.data.get("conversation_id")

        if not question:
            return Response({"detail": "Falta 'question'."}, status=400)

        # 1) conversación
        if conv_id:
            try:
                conv = Conversation.objects.get(id=conv_id)
            except Conversation.DoesNotExist:
                return Response({"detail": "conversation_id inválido."}, status=400)
        else:
            conv = Conversation.objects.create(lang=lang)

        # 2) guarda el mensaje del usuario
        Message.objects.create(conversation=conv, role="user", text=question)

        # 3) normalización + embedding de la pregunta
        qn = qnorm(question)
        qvec = Embeddings.embed_texts([question])[0]
        qvec_py = [float(x) for x in (qvec.tolist() if hasattr(qvec, "tolist") else qvec)]
        # --- E0: cache exacta en QARecord.question_norm
        exact = QARecord.objects.filter(question_norm=qn).order_by('-created_at').first()
        if exact:
            ans = {
                "answer": exact.answer,
                "citations": exact.citations,
                "confidence": "Alta",
                "from_cache": "exact",
            }
            asst_msg = Message.objects.create(
                conversation=conv, role="assistant",
                text=ans["answer"],
                answer_json=ans,
                citations=ans.get("citations", []),
                step_used=1,
                latency_ms=int((time.perf_counter() - t0) * 1000),
            )
            return Response({"conversation": str(conv.id), "message": MessageSerializer(asst_msg).data})

        # --- E1: cache semántica (ANN) en QARecord
        with connection.cursor() as cur:
            cur.execute("""
                SELECT id, answer, citations, 1 - (question_embedding <=> %s::vector) AS sim
                FROM rag_qarecord
                ORDER BY question_embedding <=> %s::vector
                LIMIT 1
            """, [qvec_py, qvec_py])
            r = cur.fetchone()

        if r and r[3] is not None and float(r[3]) >= CACHE_MIN_SIM:
            ans = {
                "answer": r[1],
                "citations": r[2],
                "confidence": "Alta",
                "from_cache": "semantic",
            }
            asst_msg = Message.objects.create(
                conversation=conv, role="assistant",
                text=ans["answer"],
                answer_json=ans,
                citations=ans.get("citations", []),
                step_used=2,
                latency_ms=int((time.perf_counter() - t0) * 1000),
            )
            return Response({"conversation": str(conv.id), "message": MessageSerializer(asst_msg).data})

        # --- E2: retrieval contra rag_chunk (ANN), sin LLM (plantilla barata)
        with connection.cursor() as cur:
            cur.execute("""
                SELECT id, content, meta, 1 - (embedding <=> %s::vector) AS sim
                FROM rag_chunk
                ORDER BY embedding <=> %s::vector
                LIMIT %s
            """, [qvec_py, qvec_py, TOP_K])
            rows = cur.fetchall()

        if rows:
            top = rows[:RERANK_TOP]
            ans = _template_answer(top, question)
        else:
            ans = {
                "answer": "No hay contexto indexado aún.",
                "citations": [],
                "confidence": "Baja",
                "from_cache": None,
            }

        # 4) guardar respuesta + cachear para futuro si hubo contexto
        asst_msg = Message.objects.create(
            conversation=conv, role="assistant",
            text=ans["answer"],
            answer_json=ans,
            citations=ans.get("citations", []),
            step_used=3 if rows else 0,
            latency_ms=int((time.perf_counter() - t0) * 1000),
        )

        if rows:
            QARecord.objects.create(
                question=question,
                question_norm=qn,
                question_embedding=qvec_py,
                answer=ans["answer"],
                citations=ans.get("citations", []),
            )

        return Response({"conversation": str(conv.id), "message": MessageSerializer(asst_msg).data})


class ConversationHistoryView(APIView):
    """Devuelve toda la conversación (mensajes)."""
    def get(self, request, conversation_id):
        try:
            conv = Conversation.objects.get(id=conversation_id)
        except Conversation.DoesNotExist:
            return Response({"detail": "conversation_id inválido."}, status=404)
        return Response(ConversationDetailSerializer(conv).data)
