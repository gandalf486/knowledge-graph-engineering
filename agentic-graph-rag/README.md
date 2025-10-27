
# Agentic Graph RAG as a Service

## Overview

This project provides a modular, production-grade Retrieval-Augmented Generation (RAG) platform. It enhances traditional RAG by integrating a knowledge graph, which provides structured, relational context that significantly improves the accuracy and relevance of generated responses.

The system is designed as a set of microservices that work together to ingest documents, build a knowledge graph, and answer queries using an agentic approach that combines semantic search with graph traversal. It is built for extensibility, observability, and enterprise-grade governance.

---

## Architecture

The platform is composed of several independent microservices, each with a distinct responsibility. This design promotes separation of concerns, scalability, and maintainability.

- **Ingestion Service**: Document upload, PDF parsing, chunking, PII redaction (Presidio), and provenance logging. Forwards redacted chunks to the pipeline.
- **Entity Extraction Service**: Consumes text chunks and performs hybrid entity and relation extraction. It uses spaCy for fast, deterministic recognition and leverages LLMs for more complex relation classification. It features async processing, rate limiting, and a transactional outbox pattern to guarantee reliable, idempotent event delivery to other services.
- **Embedding Service**: Generates vector embeddings for text. This service is highly efficient, featuring async batch processing, a leaky bucket rate limiter to manage API costs, and Redis caching to avoid re-computing embeddings for identical text.
- **Graph Service**: The core of the knowledge graph. It consumes entity and relation events to build and maintain the graph in a supported database (Neo4j or Neptune). It exposes an API for graph traversal and management, powered by a query compiler that translates a formal Abstract Syntax Tree (AST) into either Cypher (for Neo4j) or Gremlin (for Neptune).
- **Retrieval Orchestrator**: The "brain" of the query system. It uses an LLM-powered agentic planner to break down a user's natural language query into a multi-step execution plan (DAG). This plan orchestrates calls to other services (e.g., vector search, graph traversal). It uses Redis to cache plans and a Learning-to-Rank (LTR) model to fuse and re-rank results from different sources.
- **Ontology Service**: Provides tools for managing the knowledge graph's schema (the ontology). It supports LLM-assisted schema creation, versioning, branching, and merging. A human-in-the-loop review queue and a persistent audit log ensure governance and control over schema changes, with Role-Based Access Control (RBAC) for security.
- **Frontend**: React-based UI for ontology management, review, and search.
- **Infrastructure**: The project includes a complete setup for local development and deployment using Docker Compose. It also provides centralized configuration, structured JSON logging, and OpenTelemetry tracing for observability across all services.

---

## Key Features

- **Asynchronous & Resilient**: All services are built with `asyncio` and FastAPI for high performance. Rate limiting, circuit breakers, and the transactional outbox pattern ensure the system is resilient and handles external API and inter-service communication gracefully.
- **Hybrid Retrieval**: Combines the strengths of semantic (vector) search for finding relevant documents and graph-based reasoning for exploring explicit relationships and discovering multi-hop connections.
- **Agentic Planning**: An LLM-powered agent dynamically creates and executes retrieval plans, making the system adaptable to a wide range of complex queries without pre-programmed logic.
- **Governance & Human-in-the-Loop**: The Ontology Service provides a robust framework for schema management, including version control, RBAC, and a mandatory review queue for critical changes. This ensures that the knowledge graph remains consistent and high-quality.
- **Data Security**: PII is automatically detected and redacted at the start of the ingestion pipeline, and a provenance log tracks the history of all data transformations.
- **Observability**: With structured logging and distributed tracing, the behavior of the entire system can be monitored, debugged, and analyzed from a central location.
- **Database Agnostic Graph Layer**: The `Graph Service` uses a compiler and adapter pattern, allowing it to support multiple graph databases (Neo4j and Neptune) with a unified query interface.

---

## Quickstart

Each service is a FastAPI app. To run a service:

```bash
cd <service_dir>
pip install -r requirements.txt
uvicorn main:app --reload
```

Or start all services with Docker Compose:

```bash
docker-compose up --build
```

---

## Project Structure

- `ingestion_service/`: Document upload, PII redaction, provenance
- `entity_extraction/`: Async entity/relation extraction, outbox
- `embedding_service/`: Embedding, batching, Redis cache
- `graph_service/`: Knowledge graph, AST, parity
- `retrieval_orchestrator/`: Agentic planner, Redis, LTR
- `ontology_service/`: Ontology, review queue, audit log, RBAC
- `frontend/`: React UI
- `infra/`: Deployment, config, tracing
- `tests/`: Test cases and integration tests

---

## Requirements

- Python 3.9+
- FastAPI, spaCy, aiohttp, openai, presidio-analyzer, presidio-anonymizer, redis, neo4j, pika, pdfplumber, uvicorn, etc.
- Node.js (for frontend)
- Docker, docker-compose (for deployment)

---

## Governance & Security

- RBAC for ontology and review actions
- Persistent audit log for all review/governance actions
- Provenance ledger for all data transformations and redactions

---

## Observability

- OpenTelemetry tracing and structured JSON logging for all services
- Health endpoints for monitoring

---

## License
MIT
