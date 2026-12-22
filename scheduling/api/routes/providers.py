from uuid import uuid4

from flask import Blueprint, jsonify, request

from scheduling.api.auth import role_required
from scheduling.api.database import get_session
from scheduling.api.errors import ApiError
from scheduling.api.models.provider import Provider
from scheduling.api.services.app_user_service import AppUserService
from scheduling.api.services.provider_service import ProviderService
from scheduling.api.serialization import serialize_model


provider_bp = Blueprint("providers", __name__)


@provider_bp.get("")
@role_required("admin", "patient", "provider")
def get_providers():
    session = get_session()
    try:
        providers = ProviderService(session).list(active_only=True)
        return jsonify([serialize_model(provider) for provider in providers])
    finally:
        session.close()


@provider_bp.post("")
@role_required("admin")
def create_provider():
    payload = request.get_json(silent=True) or {}
    required = ("name", "email", "password", "specialty", "clinic_id")
    if any(not payload.get(field) for field in required):
        raise ApiError("name, email, password, specialty, and clinic_id are required")

    session = get_session()

    try:
        with session.begin():
            app_puser = AppUserService(session).create(payload["email"], payload["password"], "provider")

            session.flush()
            provider = Provider(
                provider_id=str(uuid4()),
                name=payload["name"],
                specialty=payload["specialty"],
                clinic_id=payload["clinic_id"],
                active=bool(payload.get("active", True)),
                user_id=app_puser.user_id,
            )
            
            created = ProviderService(session).create(provider)
        
        return jsonify(serialize_model(created)), 201
    except Exception:
        raise
        
    finally:
        session.close()


@provider_bp.patch("/<provider_id>")
@role_required("admin")
def update_provider(provider_id):
    payload = request.get_json(silent=True) or {}
    session = get_session()
    try:
        provider = ProviderService(session).update(provider_id, **payload)
        if provider is None:
            raise ApiError("Provider not found", 404)
        return jsonify(serialize_model(provider))
    finally:
        session.close()


@provider_bp.delete("/<provider_id>")
@role_required("admin")
def delete_provider(provider_id):
    session = get_session()
    try:
        if not ProviderService(session).delete(provider_id):
            raise ApiError("Provider not found", 404)
        return "", 204
    finally:
        session.close()
