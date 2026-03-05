"""
Context processor to add session timeout information to all templates.
"""
from django.conf import settings


def session_timeout(request):
    """
    Add session timeout duration to template context.
    """
    return {
        'session_timeout_seconds': getattr(settings, 'SESSION_COOKIE_AGE', 1200),
        'session_timeout_minutes': getattr(settings, 'SESSION_COOKIE_AGE', 1200) // 60,
    }
