# Embedding Service

## Redis Caching and Async Batching

This service uses Redis for embedding cache and supports async batch embedding with leaky bucket rate limiting.

Set Redis host/port with environment variables `REDIS_HOST` and `REDIS_PORT` (default: localhost:6379).

Install dependencies:
```
pip install -r requirements.txt
```

Start a local Redis server for development:
```
brew install redis
redis-server
```

Batch endpoint:
```
POST /embed_batch
Body: {"texts": ["text1", "text2", ...], "high_value": false}
```
