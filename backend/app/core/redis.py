"""
Redis Configuration Module

Redis client setup for caching, session storage, and pub/sub.
"""
import json
from typing import Any, Optional, Union
from datetime import timedelta

import redis.asyncio as redis
from redis.asyncio.client import Redis

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class RedisClient:
    """Redis client wrapper with helper methods."""
    
    _instance: Optional["RedisClient"] = None
    _client: Optional[Redis] = None
    
    def __new__(cls) -> "RedisClient":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    async def connect(self) -> None:
        """Initialize Redis connection."""
        if self._client is None:
            self._client = redis.from_url(
                settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=True,
                max_connections=20,
            )
            logger.info("Redis connection established")
    
    async def disconnect(self) -> None:
        """Close Redis connection."""
        if self._client:
            await self._client.close()
            self._client = None
            logger.info("Redis connection closed")
    
    @property
    def client(self) -> Redis:
        """Get Redis client instance."""
        if self._client is None:
            raise RuntimeError("Redis client not connected. Call connect() first.")
        return self._client
    
    # ============== Basic Operations ==============
    
    async def get(self, key: str) -> Optional[str]:
        """Get value by key."""
        return await self.client.get(key)
    
    async def set(
        self,
        key: str,
        value: Union[str, int, float],
        expire: Optional[Union[int, timedelta]] = None
    ) -> bool:
        """Set key-value pair with optional expiration."""
        return await self.client.set(key, value, ex=expire)
    
    async def delete(self, *keys: str) -> int:
        """Delete one or more keys."""
        return await self.client.delete(*keys)
    
    async def exists(self, key: str) -> bool:
        """Check if key exists."""
        return await self.client.exists(key) > 0
    
    async def expire(self, key: str, seconds: int) -> bool:
        """Set key expiration."""
        return await self.client.expire(key, seconds)
    
    async def ttl(self, key: str) -> int:
        """Get time to live for key."""
        return await self.client.ttl(key)
    
    # ============== JSON Operations ==============
    
    async def get_json(self, key: str) -> Optional[Any]:
        """Get and deserialize JSON value."""
        value = await self.get(key)
        if value:
            return json.loads(value)
        return None
    
    async def set_json(
        self,
        key: str,
        value: Any,
        expire: Optional[Union[int, timedelta]] = None
    ) -> bool:
        """Serialize and set JSON value."""
        return await self.set(key, json.dumps(value), expire)
    
    # ============== Hash Operations ==============
    
    async def hget(self, name: str, key: str) -> Optional[str]:
        """Get hash field value."""
        return await self.client.hget(name, key)
    
    async def hset(self, name: str, key: str, value: str) -> int:
        """Set hash field value."""
        return await self.client.hset(name, key, value)
    
    async def hgetall(self, name: str) -> dict:
        """Get all hash fields and values."""
        return await self.client.hgetall(name)
    
    async def hdel(self, name: str, *keys: str) -> int:
        """Delete hash fields."""
        return await self.client.hdel(name, *keys)
    
    # ============== List Operations ==============
    
    async def lpush(self, key: str, *values: str) -> int:
        """Push values to list head."""
        return await self.client.lpush(key, *values)
    
    async def rpush(self, key: str, *values: str) -> int:
        """Push values to list tail."""
        return await self.client.rpush(key, *values)
    
    async def lrange(self, key: str, start: int, stop: int) -> list:
        """Get list range."""
        return await self.client.lrange(key, start, stop)
    
    async def ltrim(self, key: str, start: int, stop: int) -> bool:
        """Trim list to range."""
        return await self.client.ltrim(key, start, stop)
    
    # ============== Set Operations ==============
    
    async def sadd(self, key: str, *values: str) -> int:
        """Add members to set."""
        return await self.client.sadd(key, *values)
    
    async def smembers(self, key: str) -> set:
        """Get all set members."""
        return await self.client.smembers(key)
    
    async def sismember(self, key: str, value: str) -> bool:
        """Check if value is set member."""
        return await self.client.sismember(key, value)
    
    # ============== Pub/Sub ==============
    
    async def publish(self, channel: str, message: str) -> int:
        """Publish message to channel."""
        return await self.client.publish(channel, message)
    
    def pubsub(self):
        """Get pubsub instance."""
        return self.client.pubsub()
    
    # ============== Cache Patterns ==============
    
    async def cache_get_or_set(
        self,
        key: str,
        factory: callable,
        expire: int = 3600
    ) -> Any:
        """
        Get cached value or compute and cache it.
        
        Args:
            key: Cache key
            factory: Async function to compute value
            expire: Cache TTL in seconds
            
        Returns:
            Cached or computed value
        """
        value = await self.get_json(key)
        if value is not None:
            return value
        
        value = await factory()
        await self.set_json(key, value, expire)
        return value
    
    async def invalidate_pattern(self, pattern: str) -> int:
        """Invalidate all keys matching pattern."""
        keys = []
        async for key in self.client.scan_iter(match=pattern):
            keys.append(key)
        
        if keys:
            return await self.delete(*keys)
        return 0


# Global redis client instance
redis_client = RedisClient()


async def get_redis() -> RedisClient:
    """Get Redis client dependency."""
    return redis_client
