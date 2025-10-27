# Entity Extraction Service

## Overview

The Entity Extraction Service is a core component of the ingestion pipeline. Its primary responsibility is to process raw text chunks, identify meaningful entities (like people, organizations, or locations), and determine the relationships between them.

It employs a hybrid approach, combining the speed and determinism of traditional NLP models with the advanced reasoning capabilities of Large Language Models (LLMs). This allows for efficient and sophisticated information extraction.

## Key Features

- **Hybrid Extraction Model**:
  - **spaCy**: Used for initial, high-speed Named Entity Recognition (NER) to identify common entities.
  - **LLM-based Relation Classification**: For ambiguous or complex relationships between entities, the service queries an LLM to classify the connection, providing richer context than simple co-occurrence.

- **Asynchronous & High-Throughput**: Built with `asyncio` and `aiohttp`, the service can process multiple chunks of text concurrently, making non-blocking calls to the LLM endpoint for maximum efficiency.

- **Rate Limiting**: Includes a `TokenBucket` rate limiter to manage the frequency of calls to the LLM API. This prevents overwhelming the API, controls costs, and ensures stable operation. The rate is configurable via environment variables.

- **Transactional Outbox Pattern**: To ensure reliable and "at-least-once" delivery of extracted data, the service uses the transactional outbox pattern.
  - Entities and relations are first written to a local SQLite database within the same transaction.
  - A separate `outbox_relay.py` process reads from this database and reliably publishes the events to a message queue (RabbitMQ).
  - This guarantees that no data is lost, even if the message broker is temporarily unavailable.

- **Idempotency & Deduplication**:
  - **Idempotency**: The outbox pattern uses a unique key for each event, allowing downstream consumers to safely re-process messages without creating duplicate data.
  - **Entity Deduplication**: The service includes an experimental feature for near-duplicate entity detection. It uses Locality-Sensitive Hashing (LSH) as a "blocking" mechanism to group potentially similar entities, which can then be compared for similarity.

## Architecture

1.  **Consumer**: A message queue consumer (`chunk_consumer.py`) listens for incoming text chunks from the `ingestion_service`.
2.  **Processing**: For each chunk, `main.py:process_chunk` orchestrates the extraction:
    - spaCy performs initial NER.
    - Subject-Verb-Object (SVO) logic identifies candidate relationships.
    - Ambiguous candidates are sent to an LLM for classification.
3.  **Storage & Outbox**:
    - Extracted entities and relations are saved to a local SQLite database (`entity_extraction.db`).
    - An `outbox` table within the same database records corresponding `entity_created` and `relation_created` events.
4.  **Relay**: The `outbox_relay.py` script polls the `outbox` table and publishes pending events to the appropriate RabbitMQ queues.

## Usage
The service consists of three main processes that should be run concurrently.

1.  **Start the API Server**:
    ```bash
    uvicorn entity_extraction.main:app --reload --port 8002
    ```

2.  **Start the Message Consumer**:
    This process listens for chunks from the ingestion pipeline.
    ```bash
    python -m entity_extraction.chunk_consumer
    ```

3.  **Start the Outbox Relay**:
    This process ensures extracted data is published to the message queue.
    ```bash
    python -m entity_extraction.outbox_relay
    ```

## Requirements
- Python 3.9+
- FastAPI, Uvicorn
- spaCy (`en_core_web_sm`)
- aiohttp
- pika

## API Endpoints

- `GET /entities`: Fetches all entities extracted and stored in the local database.
- `GET /deduplication/blocks`: An experimental endpoint to view the results of the LSH-based deduplication blocking.
- `GET /health`: A health check endpoint for monitoring.
