from rest_framework import generics, permissions
from rest_framework.views import APIView
from rest_framework.response import Response
from django.db.models import F
from .models import Document, EmbeddingChunk
from .serializers import DocumentUploadSerializer
from .tasks import process_document_task
from backend.api.utils.embeddings import generate_embedding  # utility for embedding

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
        algorithm = request.data.get("algorithm", "cosine")

        query_vector = generate_embedding(query)

        # Postgres vector search example
        chunks = EmbeddingChunk.objects.annotate(
            similarity=F("embedding") @ query_vector
        ).order_by("-similarity")[:10]

        results = [{"text": c.chunk_text, "score": float(c.similarity)} for c in chunks]
        return Response(results)