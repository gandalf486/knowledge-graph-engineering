# Graph Service

## Overview
Manages the knowledge graph (Neo4j/Neptune), supports a formal AST schema, and ensures Cypher/Gremlin query parity. Provides entity/relation ingestion and query endpoints.

- **AST-based query compilation**
- **Cypher/Gremlin parity and test suite**
- **Entity/relation ingestion**
- **Graph traversal and property queries**

## Usage
- Start the service: `uvicorn main:app --reload`
- Connects to Neo4j or Neptune (configurable)

## Requirements
- FastAPI, neo4j

## Testing
Run the parity test suite:
```
python -m unittest tests/test_parity.py
```
