from celery import shared_task
from django.db import transaction

from .models import Document, EmbeddingChunk
from .utils.embeddings import extract_text_from_file, generate_embeddings
from .utils.chunking import chunk_text


@shared_task(bind=True, max_retries=3)
def process_document_task(self, document_id):
    try:
        doc = Document.objects.get(id=document_id)

        # 1) Extract text
        text = extract_text_from_file(doc.file_path.path)
        doc.extracted_text = text
        doc.save(update_fields=["extracted_text"])

        # 2) Chunk text
        chunks = chunk_text(text)

        # Guard: no chunks → fail fast
        if not chunks:
            doc.status = "failed"
            doc.save(update_fields=["status"])
            return

        # 3) Embed chunks (batch)
        embeddings = generate_embeddings(chunks)

        # Guard: mismatch between chunks and embeddings
        if len(embeddings) != len(chunks):
            raise ValueError(f"Embedding count mismatch: {len(embeddings)} != {len(chunks)}")

        # 4) Save results atomically + idempotently
        with transaction.atomic():
            # If the task retries, prevent duplicates
            EmbeddingChunk.objects.filter(document=doc).delete()

            for i, (chunk, vector) in enumerate(zip(chunks, embeddings)):
                EmbeddingChunk.objects.create(
                    document=doc,
                    chunk_index=i,
                    chunk_text=chunk,
                    embedding=vector
                )

            doc.status = "completed"
            doc.save(update_fields=["status"])

    except Exception as exc:
        # exponential backoff: 2,4,8 seconds...
        raise self.retry(exc=exc, countdown=2 ** self.request.retries)