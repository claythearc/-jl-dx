"""
JWT Authentication middleware implementing ADR-007.
"""
import jwt
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from django.conf import settings
from apps.users.models import User


class JWTAuthentication(BaseAuthentication):
    """
    JWT authentication for API requests (ADR-007).
    Expects: Authorization: Bearer <token>
    """

    def authenticate(self, request):
        auth_header = request.headers.get('Authorization')
        if not auth_header:
            return None

        try:
            # Parse "Bearer <token>"
            parts = auth_header.split()
            if len(parts) != 2 or parts[0].lower() != 'bearer':
                return None

            token = parts[1]

            # Decode JWT
            payload = jwt.decode(
                token,
                settings.SECRET_KEY,
                algorithms=[settings.JWT_ALGORITHM]
            )

            # Get user from database
            user_id = payload.get('sub')
            user = User.objects.get(id=user_id, is_active=True)

            # Attach org context to request (for multi-tenancy)
            request.org_id = payload.get('org_id')
            request.user_role = payload.get('role')

            return (user, token)

        except (ValueError, jwt.ExpiredSignatureError, jwt.InvalidTokenError, User.DoesNotExist) as e:
            raise AuthenticationFailed(f'Invalid or expired token: {str(e)}')

    def authenticate_header(self, request):
        """Return WWW-Authenticate header for 401 responses."""
        return 'Bearer realm="api"'
