from flask import Blueprint, jsonify, request
from werkzeug.security import check_password_hash

from scheduling.api.auth import create_user_token, current_user_id, role_required
from scheduling.api.errors import ApiError
from scheduling.api.repositories import authenticate_user, record_login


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

    user = authenticate_user(email.strip().lower())
    if user is None or not check_password_hash(user["password_hash"], password):
        raise ApiError("Invalid email or password", 401)

    record_login(user["user_id"])

    return jsonify(
        {
            "access_token": create_user_token(user),
            "token_type": "Bearer",
            "user": {
                "user_id": user["user_id"],
                "email": user["email"],
                "role": user["role"],
            },
        }
    ), 200


@auth_bp.get("/me")
@role_required("admin", "patient", "provider")
def me():
    return jsonify({"user_id": current_user_id()}), 200
