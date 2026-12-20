
from uuid import uuid4

from flask import Blueprint, request
from sqlalchemy.exc import IntegrityError

from scheduling.extensions import db
from scheduling.models import AdminModel
from scheduling.api.auth_utils import (
    hash_password,
    verify_password,
    generate_token,
    role_required,
)

admin_bp = Blueprint(
    "admins",
    __name__,
    url_prefix="/api/v1/admins"
)


@admin_bp.post("/login")
def login_admin():
    data = request.get_json(silent=True) or {}

    email = data.get("email", "").strip()
    password = data.get("password", "")

    if not email or not password:
        return {"error": "Email and password are required"}, 400

    admin = db.session.execute(
        db.select(AdminModel).where(AdminModel.email == email)
    ).scalar_one_or_none()

    if (
        admin is None
        or not admin.active
        or not verify_password(password, admin.password_hash)
    ):
        return {"error": "Invalid email or password"}, 401

    token = generate_token(admin.admin_id, "admin")

    return {
        "message": "Admin login successful",
        "access_token": token,
        "token_type": "Bearer",
        "admin_id": admin.admin_id
    }, 200


@admin_bp.get("/<string:admin_id>")
@role_required("admin")
def get_admin(admin_id):
    admin = db.session.get(AdminModel, admin_id)

    if admin is None:
        return {"error": "Admin not found"}, 404

    return {
        "admin_id": admin.admin_id,
        "name": admin.name,
        "email": admin.email,
        "active": admin.active
    }, 200
