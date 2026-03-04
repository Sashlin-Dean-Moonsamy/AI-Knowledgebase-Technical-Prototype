import logging
import time

from celery import shared_task
from django.db import transaction

from .models import Document, EmbeddingChunk
from .utils.embeddings import extract_text_from_file, generate_embeddings
from .utils.chunking import chunk_text


logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def process_document_task(self, document_id):
    start_time = time.perf_counter()
    try:
        doc = Document.objects.get(id=document_id)
        logger.info(
            "Starting document processing task",
            extra={
                "document_id": doc.id,
                "user_id": getattr(doc.user, "id", None),
                "doc_filename": getattr(doc.file_path, "name", None),
            },
        )

        # 1) Extract text
        extract_start = time.perf_counter()
        text = extract_text_from_file(doc.file_path.path)
        extract_ms = (time.perf_counter() - extract_start) * 1000.0
        doc.extracted_text = text
        doc.save(update_fields=["extracted_text"])

        # 2) Chunk text
        chunk_start = time.perf_counter()
        chunks = chunk_text(text)
        chunk_ms = (time.perf_counter() - chunk_start) * 1000.0

        # Guard: no chunks → fail fast
        if not chunks:
            doc.status = "failed"
            doc.save(update_fields=["status"])
            logger.warning(
                "Document processing produced no chunks",
                extra={
                    "document_id": doc.id,
                    "user_id": getattr(doc.user, "id", None),
                    "extract_ms": round(extract_ms, 2),
                    "chunk_ms": round(chunk_ms, 2),
                },
            )
            return

        # 3) Embed chunks (batch)
        embed_start = time.perf_counter()
        embeddings = generate_embeddings(chunks)
        embed_ms = (time.perf_counter() - embed_start) * 1000.0

        # Guard: mismatch between chunks and embeddings
        if len(embeddings) != len(chunks):
            raise ValueError(f"Embedding count mismatch: {len(embeddings)} != {len(chunks)}")

        # 4) Save results atomically
        with transaction.atomic():
            # If the task retries, prevent duplicates
            EmbeddingChunk.objects.filter(document=doc).delete()

            for i, (chunk, vector) in enumerate(zip(chunks, embeddings)):
                EmbeddingChunk.objects.create(
                    document=doc,
                    chunk_index=i,
                    chunk_text=chunk,
                    embedding=vector,
                )

            doc.status = "completed"
            doc.save(update_fields=["status"])

        total_ms = (time.perf_counter() - start_time) * 1000.0
        logger.info(
            "Document processing completed",
            extra={
                "document_id": doc.id,
                "user_id": getattr(doc.user, "id", None),
                "doc_filename": getattr(doc.file_path, "name", None),
                "chunk_count": len(chunks),
                "extract_ms": round(extract_ms, 2),
                "chunk_ms": round(chunk_ms, 2),
                "embed_ms": round(embed_ms, 2),
                "total_ms": round(total_ms, 2),
            },
        )

    except FileNotFoundError:
        # Document file is missing on disk; mark as failed but do not retry.
        try:
            doc = Document.objects.get(id=document_id)
        except Document.DoesNotExist:
            doc = None

        if doc is not None:
            doc.status = "failed"
            doc.save(update_fields=["status"])

        logger.warning(
            "Document file not found on disk; marking as failed",
            extra={"document_id": document_id},
        )
        return

    except Exception as exc:
        logger.exception(
            "Document processing failed; scheduling retry",
            extra={"document_id": document_id, "retries": self.request.retries},
        )
        # exponential backoff: 2,4,8 seconds...
        raise self.retry(exc=exc, countdown=2 ** self.request.retries)