import redis
import hashlib
import json
from infra.config import settings

class EmbeddingCache:
    def __init__(self):
        self.r = redis.Redis(host=getattr(settings, "REDIS_HOST", "localhost"), port=getattr(settings, "REDIS_PORT", 6379), db=0)

    def _key(self, text):
        return f"embedding:{hashlib.sha256(text.encode()).hexdigest()}"

    def get(self, text):
        val = self.r.get(self._key(text))
        if val:
            return json.loads(val)
        return None

    def set(self, text, embedding):
        self.r.set(self._key(text), json.dumps(embedding), ex=60*60*24)
