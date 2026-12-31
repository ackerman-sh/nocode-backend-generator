# routes/auth_routes.py

import secrets
from flask import Blueprint, request, jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy.exc import IntegrityError

from config.db_config import db_session_scope
from models.user import User
from decorators.auth_decorators import login_required, csrf_protect
from services.response_service import error_response, success_response
from services.request_validation import (
    RequestValidationError,
    ensure_object_payload,
    validate_payload,
    validation_error_response,
)

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')

@auth_bp.route('/get_token', methods=['GET'])
def get_initial_token():
    """
    PRE-FLIGHT: React calls this on page mount (Register/Login pages).
    This initializes the session and provides the first CSRF token.
    """
    if 'csrf_token' not in session:
        session['csrf_token'] = secrets.token_hex(32)

    return success_response(data={
        "csrf_token": session['csrf_token'],
        "info": "Token initialized for state-changing requests."
    }, status=200)

@auth_bp.route('/register', methods=['POST'])
@csrf_protect  # Now protected via the token from /get_token
def register():
    """
    Production-grade registration with pre-flight CSRF protection.
    """
    try:
        data = ensure_object_payload(request.get_json(silent=True) or {})
        payload = validate_payload(data, {
            'username': {'type': 'string', 'required': True, 'allow_blank': False, 'max_length': 255},
            'email': {'type': 'string', 'required': True, 'allow_blank': False, 'max_length': 255},
            'password': {'type': 'string', 'required': True, 'allow_blank': False, 'max_length': 255},
        }, allow_extra=False)
    except RequestValidationError as error:
        payload, status_code = validation_error_response(error)
        return jsonify(payload), status_code

    username = payload['username'].strip()
    email = payload['email'].strip()
    password = payload['password']

    try:
        with db_session_scope() as db:
            existing_user = db.query(User).filter((User.username == username) | (User.email == email)).first()
            if existing_user:
                session['csrf_token'] = secrets.token_hex(32)
                return error_response(
                    "Username or Email already registered",
                    status=409,
                    code='user_already_exists',
                    data={"new_csrf_token": session['csrf_token']},
                )

            hashed_password = generate_password_hash(password)
            new_user = User(
                username=username,
                email=email,
                password_hash=hashed_password,
                role='user'
            )

            db.add(new_user)
            db.commit()
        
        # ROTATION: Success! Clear the 'anonymous' token
        session.pop('csrf_token', None)

        return success_response(data={
            "user_id": new_user.id
        }, message="User registered successfully", status=201)

    except IntegrityError:
        session['csrf_token'] = secrets.token_hex(32)
        return error_response(
            "Database integrity error",
            status=409,
            code='database_integrity_error',
            data={"new_csrf_token": session['csrf_token']},
        )
    except Exception:
        return error_response("Internal server error", status=500, code='internal_server_error')


@auth_bp.route('/login', methods=['POST'])
@csrf_protect # Every login attempt requires and rotates the CSRF token
def login():
    """
    Secure login with token rotation on every attempt (success or fail).
    """
    try:
        data = ensure_object_payload(request.get_json(silent=True) or {})
        payload = validate_payload(data, {
            'username': {'type': 'string', 'required': True, 'allow_blank': False, 'max_length': 255},
            'password': {'type': 'string', 'required': True, 'allow_blank': False, 'max_length': 255},
        }, allow_extra=False)
    except RequestValidationError as error:
        payload, status_code = validation_error_response(error)
        return jsonify(payload), status_code

    username = payload['username'].strip()
    password = payload['password']

    try:
        with db_session_scope() as db:
            user = db.query(User).filter(User.username == username).first()

            if not user or not check_password_hash(user.password_hash, password):
                session['csrf_token'] = secrets.token_hex(32)
                return error_response(
                    "Invalid credentials",
                    status=401,
                    code='invalid_credentials',
                    data={"new_csrf_token": session['csrf_token']},
                )

            if not user.is_active:
                return error_response("Account disabled", status=403, code='account_disabled')

        # SUCCESS: Regenerate the session completely
        session.clear()
        session['user_id'] = user.id
        session['username'] = user.username
        session['role'] = user.role
        
        # Fresh authenticated token
        auth_csrf_token = secrets.token_hex(32)
        session['csrf_token'] = auth_csrf_token

        return success_response(data={
            "user": {
                "id": user.id,
                "username": user.username,
                "role": user.role
            },
            "csrf_token": auth_csrf_token
        }, message="Login successful", status=200)

    except Exception:
        return error_response("An error occurred during login", status=500, code='login_failed')


@auth_bp.route('/logout', methods=['POST'])
@login_required
@csrf_protect
def logout():
    session.clear()
    return success_response(message="Successfully logged out", status=200)


@auth_bp.route('/me', methods=['GET'])
@login_required
def get_current_user():
    return success_response(data={
        "logged_in": True,
        "user": {
            "id": session.get('user_id'),
            "username": session.get('username'),
            "role": session.get('role')
        }
    }, status=200)
