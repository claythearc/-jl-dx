"""
ASGI config for security analysis platform.
Supports async views for Server-Sent Events (ADR-003).
"""
import os
from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development')

application = get_asgi_application()
