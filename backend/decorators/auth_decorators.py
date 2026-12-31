# decorators/auth_decorators.py

from functools import wraps
from flask import session, request
from services.response_service import error_response

def login_required(f):
    """ Ensures user is logged in via the filesystem session. """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return error_response("Authentication required", status=401, code='authentication_required')
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    """ Ensures user is an admin. Does not conflict with login_required. """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Even if login_required isn't used, we check the session here
        if 'user_id' not in session:
            return error_response("Authentication required", status=401, code='authentication_required')
        
        if session.get('role') != 'admin':
            return error_response("Forbidden: Admin access only", status=403, code='forbidden')
        return f(*args, **kwargs)
    return decorated_function

def csrf_protect(f):
    """
    Custom CSRF protection. 
    Verifies that the X-CSRF-Token header matches the one in the session.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if request.method in ['POST', 'PUT', 'DELETE', 'PATCH']:
            sent_token = request.headers.get('X-CSRF-Token')
            session_token = session.get('csrf_token')
            
            if not session_token or sent_token != session_token:
                return error_response("CSRF token missing or invalid", status=400, code='invalid_csrf_token')
        return f(*args, **kwargs)
    return decorated_function
