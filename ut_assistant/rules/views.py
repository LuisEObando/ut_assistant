from rest_framework.views import APIView
from rest_framework.response import Response
from django.db.models import Q
from .models import RuleChunk
from .serializers import RuleChunkSerializer


class RuleSearchView(APIView):
    def get(self, request):
        q = request.query_params.get("q", "").strip()
        qs = RuleChunk.objects.all()
        if q:
            # búsqueda sencilla: por número o texto
            qs = qs.filter(Q(rule_number__icontains=q) | Q(text__icontains=q) | Q(heading__icontains=q))
        qs = qs[:20]
        return Response(RuleChunkSerializer(qs, many=True).data)
