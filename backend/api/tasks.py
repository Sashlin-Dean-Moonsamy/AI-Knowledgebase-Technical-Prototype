from celery import shared_task
from .models import Document, EmbeddingChunk
from .utils.embeddings import extract_text_from_file, generate_embeddings
from .utils.chunking import chunk_text

@shared_task(bind=True, max_retries=3)
def process_document_task(self, document_id):
    try:
        doc = Document.objects.get(id=document_id)
        text = extract_text_from_file(doc.file_path.path)
        doc.extracted_text = text
        doc.save()

        chunks = chunk_text(text)
        embeddings = generate_embeddings(chunks)

        for i, (chunk_text, vector) in enumerate(zip(chunks, embeddings)):
            EmbeddingChunk.objects.create(
                document=doc,
                chunk_index=i,
                chunk_text=chunk_text,
                embedding=vector
            )

        doc.status = "completed"
        doc.save()

    except Exception as exc:
        raise self.retry(exc=exc, countdown=2 ** self.request.retries)