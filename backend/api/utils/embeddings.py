import os
import requests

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

def extract_text_from_file(file_path):
    # implement actual PDF / DOCX extraction
    with open(file_path, 'r', encoding='utf-8') as f:
        return f.read()
