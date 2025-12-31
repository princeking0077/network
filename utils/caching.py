"""Caching utilities for Network Pharmacology Platform."""

import functools
import hashlib
import json
from typing import Any, Callable, Optional
from cachetools import TTLCache, LRUCache

from .logger import get_logger

logger = get_logger(__name__)

# Global caches
memory_cache = TTLCache(maxsize=1000, ttl=3600)  # 1 hour TTL
lru_cache = LRUCache(maxsize=500)


def generate_cache_key(*args, **kwargs) -> str:
    """
    Generate a cache key from function arguments.

    Args:
        *args: Positional arguments
        **kwargs: Keyword arguments

    Returns:
        Cache key string
    """
    key_data = {
        "args": args,
        "kwargs": {k: v for k, v in kwargs.items() if k not in ["cache", "force_refresh"]},
    }
    key_str = json.dumps(key_data, sort_keys=True, default=str)
    return hashlib.md5(key_str.encode()).hexdigest()


def cache_result(
    ttl: Optional[int] = 3600,
    cache_type: str = "ttl",
    key_func: Optional[Callable] = None,
):
    """
    Decorator to cache function results.

    Args:
        ttl: Time to live in seconds (for TTL cache)
        cache_type: Type of cache ('ttl', 'lru', or 'db')
        key_func: Optional function to generate cache key

    Returns:
        Decorated function
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # Check if caching is disabled
            use_cache = kwargs.pop("cache", True)
            force_refresh = kwargs.pop("force_refresh", False)

            if not use_cache or force_refresh:
                return func(*args, **kwargs)

            # Generate cache key
            if key_func:
                cache_key = key_func(*args, **kwargs)
            else:
                cache_key = f"{func.__module__}.{func.__name__}:{generate_cache_key(*args, **kwargs)}"

            # Select cache
            if cache_type == "ttl":
                cache = memory_cache
            elif cache_type == "lru":
                cache = lru_cache
            else:
                # Database cache handled by DatabaseManager
                return func(*args, **kwargs)

            # Check cache
            if cache_key in cache:
                logger.debug(f"Cache hit for {func.__name__}")
                return cache[cache_key]

            # Call function and cache result
            logger.debug(f"Cache miss for {func.__name__}")
            result = func(*args, **kwargs)
            cache[cache_key] = result

            return result

        return wrapper

    return decorator


def clear_cache(cache_type: str = "all"):
    """
    Clear cached data.

    Args:
        cache_type: Type of cache to clear ('ttl', 'lru', 'db', or 'all')
    """
    if cache_type in ["ttl", "all"]:
        memory_cache.clear()
        logger.info("TTL cache cleared")

    if cache_type in ["lru", "all"]:
        lru_cache.clear()
        logger.info("LRU cache cleared")

    if cache_type in ["db", "all"]:
        # Database cache clearing handled by DatabaseManager
        logger.info("Database cache should be cleared via DatabaseManager")


def get_cache_stats() -> dict:
    """
    Get cache statistics.

    Returns:
        Dictionary with cache statistics
    """
    return {
        "ttl_cache": {
            "size": len(memory_cache),
            "maxsize": memory_cache.maxsize,
            "currsize": memory_cache.currsize,
        },
        "lru_cache": {
            "size": len(lru_cache),
            "maxsize": lru_cache.maxsize,
            "currsize": lru_cache.currsize,
        },
    }
