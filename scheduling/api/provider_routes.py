
from flask import Blueprint, request
from sqlalchemy.exc import IntegrityError
from uuid import uuid4
from scheduling.extensions import db
from scheduling.models import ProviderModel
from scheduling.api.auth_utils import (
    hash_password,
    verify_password,
    generate_token,
    token_required,
    role_required,
)


provider_bp = Blueprint(
    "providers", __name__, url_prefix="/api/v1/providers"
)



@provider_bp.post("")
@role_required("admin")
def create_provider():
    data = request.get_json(silent=True)

    if not data:
        return {"error": "JSON request body is required"}, 400

    required_fields = ["provider_id", "name", "email", "password", "specialty", "clinic_id"]

    for field in required_fields:
        if not data.get(field):
            return {"error": f"{field} is required"}, 400

    provider = ProviderModel(
        provider_id=data["provider_id"],
        name=data["name"],
        email=data["email"],
        password_hash=hash_password(data["password"]),
        specialty=data["specialty"],
        clinic_id=data["clinic_id"],
        active=data.get("active", True)
    )

    try:
        db.session.add(provider)
        db.session.commit()

        return {
            "message": "Provider created successfully",
            "provider_id": provider.provider_id
        }, 201

    except IntegrityError:
        db.session.rollback()
        return {"error": "Provider ID already exists"}, 409

    except Exception:
        db.session.rollback()
        return {"error": "Unable to create provider"}, 500
    
@provider_bp.post("/register")
def register_provider():
    data = request.get_json(silent=True) or {}

    required = ["name", "email", "password", "specialty", "clinic_id"]
    if any(not data.get(field) for field in required):
        return {"error": "All fields are required"}, 400

    provider = ProviderModel(
        provider_id=str(uuid4()),
        name=data["name"],
        email=data["email"],
        password_hash=hash_password(data["password"]),
        specialty=data["specialty"],
        clinic_id=data["clinic_id"],
        active=True
    )

    db.session.add(provider)
    db.session.commit()

    return {"message": "Provider registered successfully",
            "provider_id": provider.provider_id}, 201


@provider_bp.post("/login")
def login_provider():
    data = request.get_json(silent=True) or {}

    provider = db.session.execute(
        db.select(ProviderModel).where(
            ProviderModel.email == data.get("email")
        )
    ).scalar_one_or_none()

    if provider is None or not verify_password(
        data.get("password", ""), provider.password_hash
    ):
        return {"error": "Invalid email or password"}, 401

    token = generate_token(provider.provider_id, "provider")
    return {
        "message": "Login successful",
        "access_token": token,
        "token_type": "Bearer"
    }, 200
from scheduling.api.auth_utils import token_required

@provider_bp.get("/<string:provider_id>")
@token_required
def get_provider(provider_id):
    provider = db.session.get(ProviderModel, provider_id)

    if provider is None:
        return {"error": "Provider not found"}, 404

    if request.user_role != "provider":
        return {"error": "Access denied"}, 403

    if request.user_id != provider_id:
        return {"error": "Access denied"}, 403

    return {
        "provider_id": provider.provider_id,
        "name": provider.name,
        "email": provider.email,
        "specialty": provider.specialty,
        "clinic_id": provider.clinic_id
    }, 200

@provider_bp.put("/<string:provider_id>")
def update_provider(provider_id):
    data = request.get_json(silent=True)

    if not data:
        return {"error": "JSON body is required"}, 400

    provider = db.session.get(ProviderModel, provider_id)

    if provider is None:
        return {"error": "Provider not found"}, 404

    if "name" in data:
        provider.name = data["name"]

    if "specialty" in data:
        provider.specialty = data["specialty"]

    if "clinic_id" in data:
        provider.clinic_id = data["clinic_id"]

    if "active" in data:
        provider.active = data["active"]

    db.session.commit()

    return {
        "message": "Provider updated successfully",
        "provider_id": provider.provider_id
    }, 200