from rest_framework import serializers
from django.contrib.auth import get_user_model

from .models import Document, EmbeddingChunk


User = get_user_model()

class DocumentUploadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Document
        fields = ["title", "file_path"]

class EmbeddingChunkSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmbeddingChunk
        fields = ["chunk_index", "chunk_text", "embedding"]


class RegisterSerializer(serializers.ModelSerializer):
    """
    Simple user registration serializer that matches the frontend payload.
    Expects: username, email (optional), password, password2.
    """

    password = serializers.CharField(write_only=True)
    password2 = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ["username", "email", "password", "password2"]

    def validate(self, attrs):
        if attrs.get("password") != attrs.get("password2"):
            raise serializers.ValidationError({"password2": "Passwords do not match."})
        return attrs

    def create(self, validated_data):
        validated_data.pop("password2", None)
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user
