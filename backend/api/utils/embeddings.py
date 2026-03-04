import os
from pathlib import Path

import requests
from pypdf import PdfReader


ML_SERVICE_URL = os.environ.get("ML_SERVICE_URL", "http://ml_service:8001/embed")


def generate_embeddings(texts: list[str]) -> list[list[float]]:
    """
    Batch request to ML service. Returns embeddings in same order.
    """
    r = requests.post(ML_SERVICE_URL, json={"texts": texts}, timeout=120)
    r.raise_for_status()
    return r.json()["embeddings"]


def generate_embedding(text: str) -> list[float]:
    return generate_embeddings([text])[0]


def _extract_text_from_pdf(file_path: str) -> str:
    reader = PdfReader(file_path)
    parts: list[str] = []
    for page in reader.pages:
        page_text = page.extract_text() or ""
        if page_text.strip():
            parts.append(page_text)
    return "\n\n".join(parts).strip()


def extract_text_from_file(file_path: str) -> str:
    """
    Extract text from a document on disk.
    - PDFs: use pypdf to pull text from each page.
    - Other files: fall back to reading as UTF-8 text.
    """
    suffix = Path(file_path).suffix.lower()

    if suffix == ".pdf":
        return _extract_text_from_pdf(file_path)

    # Fallback for txt/markdown/etc. Ignore decode errors so we don't crash.
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    except OSError:
        return ""

