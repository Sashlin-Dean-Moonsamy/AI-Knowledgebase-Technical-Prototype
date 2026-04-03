from fastapi import FastAPI
from pydantic import BaseModel
from sentence_transformers import SentenceTransformer

# create API
app = FastAPI(title="ML Embedding Service")

# load embedding model once when server starts
model = SentenceTransformer("all-MiniLM-L6-v2")


# request format
class EmbedRequest(BaseModel):
    texts: list[str]


# endpoint
@app.post("/embed")
def embed(req: EmbedRequest):

    embeddings = model.encode(
        req.texts,
        convert_to_numpy=True,
        normalize_embeddings=True
    )
 
    return {
        "embeddings": embeddings.tolist()
    }


@app.get("/health")
def health():
    return {"status": "ok"}