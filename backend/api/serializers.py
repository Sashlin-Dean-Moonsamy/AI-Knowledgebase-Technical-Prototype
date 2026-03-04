from rest_framework import serializers
from .models import Document, EmbeddingChunk

class DocumentUploadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Document
        fields = ["title", "file_path"]

class EmbeddingChunkSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmbeddingChunk
        fields = ["chunk_index", "chunk_text", "embedding"]