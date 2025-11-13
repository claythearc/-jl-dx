"""
Rate limiting middleware implementing ADR-008.
"""
import time
from django.http import JsonResponse
from django.conf import settings
from services.rate_limiter import RateLimiter


class RateLimitMiddleware:
    """
    Global API rate limiting middleware (ADR-008).
    Uses Redis-based sliding window rate limiter.
    """

    def __init__(self, get_response):
        self.get_response = get_response
        self.rate_limiter = RateLimiter()

    def __call__(self, request):
        # Skip rate limiting for unauthenticated requests or non-API paths
        if not hasattr(request, 'org_id') or not request.org_id:
            return self.get_response(request)

        if not request.path.startswith('/api/'):
            return self.get_response(request)

        # Get organization's rate limit tier
        from apps.organizations.models import Organization
        try:
            org = Organization.objects.get(id=request.org_id)
            tier = org.subscription_tier
        except Organization.DoesNotExist:
            tier = 'free'

        # Get rate limits for tier
        limits = settings.RATE_LIMITS.get(tier, settings.RATE_LIMITS['free'])

        # Check API rate limit (per minute)
        result = self.rate_limiter.check_rate_limit(
            key=f"api:{request.org_id}",
            max_requests=limits['api_calls'],
            window_seconds=60
        )

        # Proceed with request
        response = self.get_response(request)

        # Add rate limit headers
        response['X-RateLimit-Limit'] = limits['api_calls']
        response['X-RateLimit-Remaining'] = result['remaining']
        response['X-RateLimit-Reset'] = result['reset_at']

        # Return 429 if rate limit exceeded
        if not result['allowed']:
            return JsonResponse(
                {
                    'error': 'Rate limit exceeded',
                    'error_code': 'RATE_LIMIT_EXCEEDED',
                    'message': f"You have exceeded the rate limit of {limits['api_calls']} requests per minute",
                    'retry_after': result['reset_at'] - int(time.time()),
                    'tier': tier,
                },
                status=429
            )

        return response
