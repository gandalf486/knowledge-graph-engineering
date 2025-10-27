# Retrieval Orchestrator

## Redis Caching

This service uses Redis for caching LLM planner results. Set the Redis URL with the environment variable `REDIS_URL` (default: redis://localhost:6379/0).

Install dependencies:
```
pip install -r requirements.txt
```

Start a local Redis server for development:
```
brew install redis
redis-server
```
