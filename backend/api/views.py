from rest_framework import generics, permissions
from rest_framework.views import APIView
from rest_framework.response import Response
from django.db.models import F
from pgvector.django import CosineDistance, L2Distance, MaxInnerProduct

from .models import Document, EmbeddingChunk
from .serializers import DocumentUploadSerializer
from .tasks import process_document_task
from api.utils.embeddings import generate_embedding  # utility for embedding

# ---------- Upload Document ----------
class DocumentUploadView(generics.CreateAPIView):
    queryset = Document.objects.all()
    serializer_class = DocumentUploadSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        doc = serializer.save(user=self.request.user)
        process_document_task.delay(doc.id)

# ---------- Search Endpoint ----------
class SearchView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        query = request.data.get("query")
        algorithm = (request.data.get("algorithm") or "cosine").lower()

        if not query:
            return Response({"detail": "query is required"}, status=400)

        query_vector = generate_embedding(query)

        # Choose distance / similarity function
        if algorithm == "cosine":
            distance_expr = CosineDistance("embedding", query_vector)
            order_by = "similarity"  # smaller distance = closer match
        elif algorithm in ("euclidean", "l2"):
            distance_expr = L2Distance("embedding", query_vector)
            order_by = "similarity"
        elif algorithm in ("dot", "max_inner_product", "mip"):
            distance_expr = MaxInnerProduct("embedding", query_vector)
            order_by = "-similarity"  # larger inner product = closer match
        else:
            return Response({"detail": f"Unknown algorithm '{algorithm}'"}, status=400)

        chunks = EmbeddingChunk.objects.annotate(similarity=distance_expr).order_by(
            order_by
        )[:10]

        safe_results = []
        for c in chunks:
            score = float(c.similarity)
            if not (score == score) or score in (float("inf"), float("-inf")):
                continue
            safe_results.append({"text": c.chunk_text, "score": score})

        return Response(safe_results)