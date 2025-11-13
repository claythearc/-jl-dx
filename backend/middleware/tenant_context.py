"""
Tenant context middleware implementing ADR-001 (Multi-tenancy with RLS).
"""
from django.db import connection


class TenantContextMiddleware:
    """
    Set PostgreSQL session variable for Row-Level Security (ADR-001).
    This enables database-level tenant isolation.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Set org_id in PostgreSQL session if user is authenticated
        if hasattr(request, 'org_id') and request.org_id:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT set_config('app.current_org_id', %s, true)",
                    [str(request.org_id)]
                )

                # Also set user role for RLS policies
                if hasattr(request, 'user_role'):
                    cursor.execute(
                        "SELECT set_config('app.user_role', %s, true)",
                        [request.user_role]
                    )

        response = self.get_response(request)
        return response
