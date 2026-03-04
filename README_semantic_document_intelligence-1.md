# AI-Powered Semantic Document Intelligence Platform

## Overview

The AI-Powered Semantic Document Intelligence Platform is a scalable
full-stack application that enables users to upload documents and
perform semantic (meaning-based) search using machine learning
embeddings. Instead of traditional keyword matching, this system
converts text into vector representations and ranks results using
similarity algorithms such as cosine similarity, dot product, and
Euclidean distance.

The architecture is designed with production-readiness in mind. It
includes a Django REST API backend, PostgreSQL database, asynchronous
task processing with Celery and Redis (RabbitMQ-ready), and a decoupled
ML embedding service responsible for text extraction, chunking,
embedding generation, and similarity computation.

------------------------------------------------------------------------

## Core Features

-   Secure authentication (JWT-based)
-   Document upload with processing status tracking
-   Asynchronous embedding generation using Celery
-   Decoupled ML service for model flexibility
-   Vector-based semantic search
-   Multiple similarity algorithms (cosine, dot, Euclidean)
-   Ranked search results with similarity scores
-   Scalable architecture (Redis → RabbitMQ upgrade path)

------------------------------------------------------------------------

## Architecture Summary

Frontend\
↓\
Django REST API\
↓\
Celery Task Queue (Redis broker, RabbitMQ-ready)\
↓\
ML Embedding Service\
↓\
PostgreSQL (Documents + EmbeddingChunks)\
↓\
Search Endpoint → Ranked Results

------------------------------------------------------------------------

## Engineering Decisions

### Why Async Processing?

Embedding generation is CPU-intensive. Running it synchronously would
block API threads and reduce performance. Using Celery ensures
non-blocking processing and horizontal scalability.

### Why Separate ML Service?

Separating the ML layer allows: - Independent scaling (including GPU
deployment) - Model swapping without modifying the API layer - Cleaner
separation of concerns - Microservice-ready architecture

### Why PostgreSQL First?

Postgres provides reliability, transactional safety, and can be upgraded
with pgvector. It simplifies deployment while keeping a scalable path
open.

------------------------------------------------------------------------

## Scalability Roadmap

-   Replace Redis with RabbitMQ for distributed scaling
-   Integrate pgvector extension
-   Upgrade to FAISS for high-volume vector search
-   Deploy ML service on GPU infrastructure
-   Add caching for frequent queries
-   Implement hybrid keyword + vector search

------------------------------------------------------------------------
