from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase
from django.core.files.uploadedfile import SimpleUploadedFile
from unittest.mock import patch, MagicMock

from api import utils as api_utils


class AuthenticatedAPITestCase(APITestCase):
    """
    Base class that creates a user and authenticates the DRF test client
    using the JWT token-obtain endpoint.
    """

    username = "testuser"
    password = "testpass123"

    def setUp(self):
        user_model = get_user_model()
        self.user = user_model.objects.create_user(
            username=self.username,
            password=self.password,
        )

        token_url = reverse("token_obtain_pair")
        response = self.client.post(
            token_url,
            {"username": self.username, "password": self.password},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        access = response.data["access"]

        # Attach JWT to all subsequent requests
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")


class DocumentUploadAPITests(AuthenticatedAPITestCase):
    @patch("api.views.process_document_task.delay")
    def test_upload_document_triggers_celery_task(self, mock_delay):
        """
        Uploading a document with a valid JWT should:
        - return 201 CREATED
        - enqueue the Celery task with the new document's ID
        """
        url = reverse("document-upload")

        test_file = SimpleUploadedFile(
            "test.txt",
            b"hello world",
            content_type="text/plain",
        )

        response = self.client.post(
            url,
            {"title": "Test doc", "file_path": test_file},
            format="multipart",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(mock_delay.called, "Celery task should be enqueued")


class EmbeddingUtilsTests(TestCase):
    """
    Unit tests for the ML service embedding client.
    These tests mock out the HTTP call so they don't require the ML service.
    """

    @patch("api.utils.embeddings.requests.post")
    def test_generate_embeddings_calls_ml_service_and_returns_vectors(self, mock_post):
        from api.utils import embeddings as embeddings_utils

        # Arrange: fake response from ML service
        fake_vectors = [[0.1, 0.2, 0.3]]
        mock_response = MagicMock()
        mock_response.json.return_value = {"embeddings": fake_vectors}
        mock_response.raise_for_status = MagicMock()
        mock_post.return_value = mock_response

        # Act
        texts = ["hello world"]
        result = embeddings_utils.generate_embeddings(texts)

        # Assert
        mock_post.assert_called_once()
        args, kwargs = mock_post.call_args
        self.assertIn("json", kwargs)
        self.assertEqual(kwargs["json"], {"texts": texts})

        self.assertEqual(result, fake_vectors)
