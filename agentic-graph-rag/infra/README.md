# Infra

## Overview
Infrastructure and deployment files for the Agentic Graph RAG platform.

- `docker-compose.yml`: Multi-service orchestration
- `config.py`: Centralized configuration
- `logging_config.py`: Structured logging setup
- `tracing.py`: OpenTelemetry tracing integration

## Usage
- Start all services with Docker Compose:
```
docker-compose up --build
```
- Configure environment variables in `.env` or via `config.py`

## Observability
- All services emit OpenTelemetry traces and structured logs for monitoring.
