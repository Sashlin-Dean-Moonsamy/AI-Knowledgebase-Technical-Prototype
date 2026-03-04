import logging
import time

from rest_framework import generics, permissions, status
from rest_framework.views import APIView
from rest_framework.response import Response
from pgvector.django import CosineDistance, L2Distance, MaxInnerProduct

from .models import Document, EmbeddingChunk
from .serializers import DocumentUploadSerializer, RegisterSerializer
from .tasks import process_document_task
from .utils.embeddings import generate_embedding  # utility for embedding


logger = logging.getLogger(__name__)


class RegisterView(generics.CreateAPIView):
    """
    Public endpoint to register a new user.
    """

    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


# ---------- Upload Document ----------
class DocumentUploadView(generics.CreateAPIView):
    queryset = Document.objects.all()
    serializer_class = DocumentUploadSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        doc = serializer.save(user=self.request.user)
        logger.info(
            "Document upload created",
            extra={
                "document_id": doc.id,
                "user_id": getattr(self.request.user, "id", None),
                "filename": getattr(doc.file_path, "name", None),
            },
        )
        process_document_task.delay(doc.id)


# ---------- Search Endpoint ----------
class SearchView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        start_time = time.perf_counter()
        query = request.data.get("query")
        algorithm = (request.data.get("algorithm") or "cosine").lower()

        if not query:
            logger.warning("Search request without query", extra={"user_id": getattr(request.user, "id", None)})
            return Response({"detail": "query is required"}, status=400)

        embed_start = time.perf_counter()
        query_vector = generate_embedding(query)
        embed_duration_ms = (time.perf_counter() - embed_start) * 1000.0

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
            logger.warning(
                "Search request with unknown algorithm",
                extra={
                    "user_id": getattr(request.user, "id", None),
                    "algorithm": algorithm,
                },
            )
            return Response({"detail": f"Unknown algorithm '{algorithm}'"}, status=400)

        # Query only the fields we need and avoid full model instantiation
        query_start = time.perf_counter()
        rows = (
            EmbeddingChunk.objects.only("chunk_text")
            .annotate(similarity=distance_expr)
            .order_by(order_by)
            .values("chunk_text", "similarity")[:10]
        )
        query_duration_ms = (time.perf_counter() - query_start) * 1000.0

        safe_results = []
        for row in rows:
            score = float(row["similarity"])
            if not (score == score) or score in (float("inf"), float("-inf")):
                continue
            safe_results.append({"text": row["chunk_text"], "score": score})

        total_duration_ms = (time.perf_counter() - start_time) * 1000.0
        logger.info(
            "Search completed",
            extra={
                "user_id": getattr(request.user, "id", None),
                "algorithm": algorithm,
                "query_length": len(query),
                "result_count": len(safe_results),
                "embed_ms": round(embed_duration_ms, 2),
                "db_query_ms": round(query_duration_ms, 2),
                "total_ms": round(total_duration_ms, 2),
            },
        )

        return Response(safe_results)