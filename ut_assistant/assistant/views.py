from rest_framework.views import APIView
from rest_framework.response import Response
from django.db.models import Q
from rules.models import RuleChunk


def make_answer(question: str, lang="es"):
    # 1) búsqueda muy simple
    hits = RuleChunk.objects.filter(
        Q(rule_number__icontains=question) | Q(text__icontains=question) | Q(heading__icontains=question)
    )[:3]

    if not hits:
        # fallback: sin resultados
        return {
            "answer": "No encuentro una regla exacta en la base por ahora. Intenta reformular o prueba con otra palabra clave.",
            "citations": [],
            "confidence": "Baja",
        }

    # 2) “plantilla” con citas
    cites = [{"rule_number": h.rule_number, "heading": h.heading, "excerpt": h.text[:180]} for h in hits]
    answer = (
        "Según el reglamento, aplica la(s) regla(s) citada(s) abajo. "
        "En cancha: confirma la situación con el rival, detén la jugada si es necesario y aplica el procedimiento indicado."
    )

    return {"answer": answer, "citations": cites, "confidence": "Media"}


class AskView(APIView):
    def post(self, request):
        question = request.data.get("question", "").strip()
        lang = request.data.get("lang", "es")
        result = make_answer(question, lang=lang)
        return Response(result)
