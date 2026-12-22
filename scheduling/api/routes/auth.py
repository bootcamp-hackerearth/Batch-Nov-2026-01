from flask import Blueprint, jsonify, request
from werkzeug.security import check_password_hash

from scheduling.api.auth import create_user_token, current_user_id, role_required
from scheduling.api.errors import ApiError
from scheduling.api.database import get_session
from scheduling.api.services.app_user_service import AppUserService
from scheduling.api.serialization import serialize_model


auth_bp = Blueprint("auth", __name__)


@auth_bp.post("/login")
def login():
    payload = request.get_json(silent=True) or {}
    email = payload.get("email")
    password = payload.get("password")

    if not isinstance(email, str) or not email.strip():
        raise ApiError("email is required")
    if not isinstance(password, str) or not password:
        raise ApiError("password is required")

    session = get_session()
    try:
        user = AppUserService(session).get_by_email(email)
        if user is None or not check_password_hash(user.password_hash, password):
            raise ApiError("Invalid email or password", 401)
    finally:
        session.close()

    return jsonify(
        {
            "access_token": create_user_token(user),
            "token_type": "Bearer",
            "user": {
                "user_id": user.user_id,
                "email": user.email,
                "role": user.role,
            },
        }
    ), 200


@auth_bp.get("/me")
@role_required("admin", "patient", "provider")
def me():
    return jsonify({"user_id": current_user_id()}), 200


@auth_bp.get("/users")
@role_required("admin")
def list_users():
    session = get_session()
    try:
        users = AppUserService(session).list()
        return jsonify([serialize_model(user) for user in users])
    finally:
        session.close()


@auth_bp.post("/users")
@role_required("admin","patient")
def create_user():
    payload = request.get_json(silent=True) or {}
    email = payload.get("email")
    password = payload.get("password")
    role = payload.get("role")
    if not isinstance(email, str) or not email.strip():
        raise ApiError("email is required")
    if not isinstance(password, str) or not password:
        raise ApiError("password is required")
    if role not in {"admin", "patient", "provider"}:
        raise ApiError("role must be admin, patient, or provider")
    session = get_session()
    try:
        user = AppUserService(session).create(email, password, role)
        return jsonify(serialize_model(user)), 201
    finally:
        session.close()
