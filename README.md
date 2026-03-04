## AI-Powered Semantic Document Intelligence Platform

### Overview

This project is a **full-stack semantic document search platform**. Users can:

- **Upload documents**
- Have them **processed asynchronously** into text chunks
- Generate **vector embeddings** via a separate ML service
- Run **semantic search** over stored chunks using multiple similarity algorithms.

Instead of keyword search, the system converts text into vectors and ranks results using **cosine**, **dot product**, or **Euclidean** distance over embeddings stored in PostgreSQL with **pgvector**.

The architecture is designed for production-style deployments:

- Django REST API backend
- PostgreSQL + pgvector for vector storage and search
- Celery + Redis for background processing (RabbitMQ-ready)
- Decoupled FastAPI-based ML embedding service

---

## 1. Architecture

- **Frontend Client** (HTML + CSS + Vanilla JS served via NGINX)
  -   User Registration
  -   User Login
  -   JWT Token Handling
  -   Document Upload Interface
  -   Semantic Search Interface
  -   Clean dark‑theme UI
  -   API integration with backend
- **Django REST API backend** (`backend/`)
  - Authentication (JWT)
  - Document upload and status
  - Search endpoints
- **Async layer**
  - Celery worker using Redis as broker/result backend
  - Background document processing (extract → chunk → embed → store)
- **ML service** (`ml_service/`)
  - Sentence-transformer embedding model
  - Batch embedding generation and normalization
- **Database**
  - PostgreSQL with `pgvector` extension
  - `EmbeddingChunk` table with `VectorField` + IVFFlat index

High-level flow:

1. Client uploads a document to the Django API.
2. API enqueues a Celery task.
3. Worker extracts text, chunks, and calls the ML service for embeddings.
4. Embeddings + chunks are stored in Postgres.
5. Client calls the search endpoint with a query; query is embedded and matched in Postgres using pgvector.

---

## 2. Components & Tech Stack

### Frontend

-   HTML5
-   CSS3
-   Vanilla JavaScript
-   NGINX
-   Docker

### Backend (`backend/`)

- Django + Django REST Framework
- JWT auth via `djangorestframework-simplejwt`
- Celery for background tasks
- Redis as message broker and result backend
- PostgreSQL with `pgvector` for vector search

### ML Service (`ml_service/`)

- FastAPI
- `sentence-transformers` (`all-MiniLM-L6-v2`)
- Torch, NumPy

### Infrastructure

- Docker images for:
  - `backend`
  - `ml_service`
  - `celery` worker
  - `postgres` (pgvector image)
  - `redis`
- Orchestrated with `docker-compose.yml`

---

## 3. Setup & Installation

You can run everything via **Docker Compose** (recommended) or run services locally with your own Python environment.

### 3.1. Prerequisites

- Docker + Docker Compose
- Git

Optional (for local, non-Docker runs):

- Python 3.11
- PostgreSQL with `pgvector` extension installed
- Redis

### 3.2. Environment Variables

Create a `.env` file in the project root (already present in this repo). At minimum:

```env
POSTGRES_DB=semantic_db
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
REDIS_URL=redis://redis:6379/0
ML_SERVICE_URL=http://ml_service:8001/embed
```

- `REDIS_URL` is used by Celery.
- `ML_SERVICE_URL` is used by the backend to call the ML service.
- For production, you should also externalize the Django `SECRET_KEY` and other sensitive settings.

---

## 4. Running with Docker Compose

From the project root:

```bash
docker-compose build
docker-compose up
```

This will start:

- **Postgres (pgvector)** on `localhost:5432`
- **Redis** on `localhost:6379`
- **Backend (Django + Gunicorn)** on `http://localhost:8000`
- **ML service (FastAPI)** on `http://localhost:8001`
- **Celery worker** (no exposed port; processes background tasks)

To stop:

```bash
docker-compose down
```

---

## 5. Data Model

### User

- Extends `AbstractUser` with a `role` field:
  - `user`
  - `admin`

### Document

- Belongs to a `User`
- Fields:
  - `title`
  - `file_path` (uploaded file)
  - `extracted_text`
  - `status` (`processing` / `completed`)
  - `created_at`, `updated_at`

### EmbeddingChunk

- Belongs to a `Document`
- Fields:
  - `chunk_index`
  - `chunk_text`
  - `embedding` (`VectorField(dimensions=384)`)
- Index:
  - IVFFlat index on `embedding` for fast ANN search using pgvector.

---

## 6. API Endpoints

All backend API endpoints are prefixed with `/api/` (see `backend/api/urls.py` and `backend/backend/urls.py`).

### 6.1. Authentication (JWT)

- **POST** `/api/token/`
  - Request: `{"username": "...", "password": "..."}`  
  - Response: `{"access": "<jwt>", "refresh": "<jwt>"}`  

- **POST** `/api/token/refresh/`
  - Request: `{"refresh": "<jwt>"}`  
  - Response: `{"access": "<new_access_token>"}`  

All authenticated requests should include:

```http
Authorization: Bearer <access_token>
```

### 6.2. Document Upload

- **POST** `/api/documents/upload/`
  - Auth required.
  - Multipart form data:
    - `title` (string)
    - `file_path` (file)
  - Behavior:
    - Creates a `Document` with `status="processing"`.
    - Enqueues a Celery task to:
      - Extract text
      - Chunk text
      - Call ML service for embeddings
      - Store `EmbeddingChunk` rows and mark status `"completed"`.

You can track document status by querying the `Document` via the Django admin or by adding a simple status endpoint in your client (`GET /api/documents/<id>/` if/when exposed).

### 6.3. Search

- **POST** `/api/search/`
  - Auth required.
  - JSON body:

    ```json
    {
      "query": "find content about ...",
      "algorithm": "cosine"  // optional: "cosine" (default), "l2", or "dot"
    }
    ```

  - Behavior:
    1. Calls ML service to embed `query`.
    2. Chooses distance/similarity based on `algorithm`:
       - `"cosine"` → cosine distance
       - `"l2"` / `"euclidean"` → L2/Euclidean distance
       - `"dot"` / `"max_inner_product"` / `"mip"` → inner product
    3. Uses pgvector to annotate each `EmbeddingChunk` with a similarity score.
    4. Returns the top 10 results ordered by similarity.

  - Example response:

    ```json
    [
      { "text": "chunk text 1 ...", "score": 0.12 },
      { "text": "chunk text 2 ...", "score": 0.23 }
    ]
    ```

Pagination and additional filters can be added on top of this core behavior.

---

## 7. Async Processing (Celery)

The core background task is `process_document_task` in `backend/api/tasks.py`:

1. Load the uploaded file.
2. Extract text from the file.
3. Chunk text using a sentence-aware strategy (`backend/api/utils/chunking.py`).
4. Call ML service in batch to embed all chunks.
5. Store embeddings and chunks in Postgres (`EmbeddingChunk`).
6. Update `Document.status` to `"completed"`.

The task is configured with:

- `max_retries=3`
- Exponential backoff on retry: `2 ** retries`

Celery uses:

- `CELERY_BROKER_URL` and `CELERY_RESULT_BACKEND` from Django settings, both pointing to Redis by default.

---

## 8. ML Service Details

The ML service (`ml_service/main.py`) exposes:

- **POST** `/embed`

  ```json
  {
    "texts": ["text 1", "text 2", "..."]
  }
  ```

  - Returns:

    ```json
    {
      "embeddings": [[...], [...], ...]
    }
    ```

  - Implementation:
    - Loads `all-MiniLM-L6-v2` once at startup.
    - Uses `model.encode(..., normalize_embeddings=True)` to normalize vectors.

- **GET** `/health`
  - Returns `{"status": "ok"}` for health checks.

---

## 9. Running Tests

Backend tests focus on:

- JWT authentication flow
- Document upload API and Celery task enqueueing
- Embedding client behavior
- Search endpoint behavior with mocked embeddings

Run tests (inside Docker) from the project root:

```bash
docker-compose exec backend python manage.py test api.tests
```

---

## 10. Scalability & Future Work

- **Scalability roadmap**:
  - Swap Redis broker with RabbitMQ for multi-node scaling.
  - Tune IVFFlat index parameters (lists, probes) for different workloads.
  - Add caching for frequent queries (Redis).
  - Optionally integrate an external vector DB or FAISS for very large-scale search.
  - Combine keyword + vector search for hybrid ranking.

- **Potential extensions**:
  - Richer file types (PDF, DOCX) with robust extraction.
  - Exposed document status and metrics endpoints.
  - Evaluation tooling (e.g., Precision@K for search quality).

This README reflects the current implementation and provides a foundation for extending the platform into a production-grade semantic document intelligence system.

