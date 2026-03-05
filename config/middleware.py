"""
Custom middleware for session management and auto-logout.
"""
from django.contrib.auth import logout
from django.contrib import messages
from django.shortcuts import redirect
from django.utils import timezone
import datetime


class SessionTimeoutMiddleware:
    """
    Middleware to handle session timeout and auto-logout.
    Tracks user's last activity and logs them out if inactive for too long.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            # Get the last activity time from session
            last_activity = request.session.get('last_activity')
            
            if last_activity:
                # Calculate time elapsed since last activity
                last_activity_time = datetime.datetime.fromisoformat(last_activity)
                now = timezone.now()
                elapsed = (now - last_activity_time).total_seconds()
                
                # Get session timeout from settings (default 20 minutes)
                from django.conf import settings
                timeout = getattr(settings, 'SESSION_COOKIE_AGE', 1200)
                
                # If inactive for longer than timeout, logout user
                if elapsed > timeout:
                    logout(request)
                    messages.warning(
                        request,
                        'Anda telah logout otomatis karena tidak aktif selama lebih dari 20 menit.'
                    )
                    # Redirect to login page if they were on admin
                    if request.path.startswith('/admin'):
                        return redirect('login')
            
            # Update last activity time
            request.session['last_activity'] = timezone.now().isoformat()
        
        response = self.get_response(request)
        return response
