"""
Rate limiter service implementing ADR-008 (Token Bucket with Redis).
"""
import time
from redis import Redis
from django.conf import settings


class RateLimiter:
    """
    Token bucket rate limiter using Redis sliding window.
    Based on ADR-008: Redis for ephemeral rate limits.
    """

    def __init__(self):
        self.redis = Redis.from_url(settings.REDIS_URL, decode_responses=True)

    def check_rate_limit(self, key: str, max_requests: int, window_seconds: int) -> dict:
        """
        Check if request is within rate limit using sliding window.

        Args:
            key: Rate limit key (e.g., "api:org_123", "scans:org_456")
            max_requests: Maximum requests allowed in window
            window_seconds: Time window in seconds

        Returns:
            {
                'allowed': bool,
                'remaining': int,
                'reset_at': int (unix timestamp)
            }
        """
        now = time.time()
        window_key = f"ratelimit:{key}"

        # Use pipeline for atomic operations
        pipe = self.redis.pipeline()

        # Remove old entries outside window
        pipe.zremrangebyscore(window_key, 0, now - window_seconds)

        # Count requests in current window
        pipe.zcard(window_key)

        # Add current request timestamp
        pipe.zadd(window_key, {str(now): now})

        # Set expiry on key
        pipe.expire(window_key, window_seconds)

        results = pipe.execute()
        current_count = results[1]

        if current_count < max_requests:
            return {
                'allowed': True,
                'remaining': max_requests - current_count - 1,
                'reset_at': int(now + window_seconds)
            }
        else:
            # Get oldest timestamp in window for accurate reset time
            oldest = self.redis.zrange(window_key, 0, 0, withscores=True)
            if oldest:
                reset_at = int(oldest[0][1] + window_seconds)
            else:
                reset_at = int(now + window_seconds)

            return {
                'allowed': False,
                'remaining': 0,
                'reset_at': reset_at
            }

    def reset_limit(self, key: str):
        """Reset rate limit for a key (useful for testing)."""
        window_key = f"ratelimit:{key}"
        self.redis.delete(window_key)
