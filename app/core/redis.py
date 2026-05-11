# import redis.asyncio as redis
# import os

# redis_client = None

# async def init_redis():
#     global redis_client
#     redis_client = redis.from_url(
#         os.getenv("REDIS_URL", "redis://localhost:6379/0"),
#         decode_responses=True
#     )

# async def get_cache(key: str):
#     return await redis_client.get(key)

# async def set_cache(key: str, value: str, expire=300):
#     await redis_client.set(key, value, ex=expire)



import redis.asyncio as redis_lib   
import os


class RedisService:
    def __init__(self):
        self.client = None

    async def init(self):
        self.client = redis_lib.from_url(
            os.getenv("REDIS_URL", "redis://localhost:6379/0"),
            decode_responses=True
        )

    def get_client(self):
        if self.client is None:
            raise RuntimeError("Redis not initialized. Call init() first.")
        return self.client

    # -------------------------
    # BASIC OPERATIONS
    # -------------------------

    async def get(self, key: str):
        return await self.get_client().get(key)

    async def set(self, key: str, value: str, expire: int = 300):
        await self.get_client().set(key, value, ex=expire)

    async def delete(self, key: str):
        await self.get_client().delete(key)

    async def delete_pattern(self, pattern: str):
        client = self.get_client()
        keys = []
        async for key in client.scan_iter(pattern):
            keys.append(key)

        if keys:
            await client.delete(*keys)

    async def exists(self, key: str):
        return await self.get_client().exists(key)

    async def incr(self, key: str):
        return await self.get_client().incr(key)

    async def expire(self, key: str, seconds: int):
        await self.get_client().expire(key, seconds)
        
redis = RedisService()