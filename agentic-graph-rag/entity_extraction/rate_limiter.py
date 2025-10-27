import asyncio
import time

class TokenBucket:
    def __init__(self, tokens, refill_rate):
        self.capacity = tokens
        self.tokens = tokens
        self.refill_rate = refill_rate
        self.last_refill = time.monotonic()
        self.lock = asyncio.Lock()

    async def consume(self):
        async with self.lock:
            now = time.monotonic()
            elapsed = now - self.last_refill
            refill = int(elapsed * self.refill_rate)
            if refill > 0:
                self.tokens = min(self.capacity, self.tokens + refill)
                self.last_refill = now
            if self.tokens > 0:
                self.tokens -= 1
                return True
            return False
