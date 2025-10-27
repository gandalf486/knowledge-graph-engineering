# RelationalDB to GraphRAG Transformation System

## Overview

This project implements a production-grade system that transforms structured data from a relational database (e.g., PostgreSQL) into a semantically enriched knowledge graph. The goal is to unlock the value hidden in relational schemas by representing tables, columns, and foreign key relationships as a flexible graph structure.

This graph can then be used as the foundation for a powerful Retrieval-Augmented Generation (RAG) system, enabling natural language queries over structured enterprise data.

## Components

The system is composed of several microservices that work in concert:

- **Schema Service**: Connects to a relational database to inspect its schema (tables, columns, foreign keys). It then uses an LLM to propose a high-level ontology (a graph-based schema), grouping similar tables and inferring semantic relationships. This proposal can be reviewed and approved by a human expert.
- **Graph Construction Service**: Once an ontology is approved, this service consumes events and transforms relational rows into graph nodes and edges according to the defined ontology, persisting them in a graph database like Neo4j.
- **Enrichment Service**: Adds further semantic value to the graph. It can generate vector embeddings for nodes, enabling semantic search capabilities. It uses rate limiting and caching for efficiency.
- **Retrieval Service**: Provides an agentic query layer over the generated graph. It can plan how to answer a user's question by combining vector search and graph traversal, streaming the results back to the user.
- **Frontend**: A React-based user interface for reviewing and approving LLM-generated ontology proposals, and for monitoring the transformation process.
- **Common Infrastructure**: The project relies on shared components for reliable messaging (`RabbitMQ`), caching (`Redis`), and data persistence (`PostgreSQL`, `Neo4j`). A transactional outbox pattern ensures data consistency between services.

## Quickstart (local)

Start the core infra:

```bash
docker-compose up -d rabbitmq redis postgres neo4j
```

Build and run services using the provided Dockerfiles.
