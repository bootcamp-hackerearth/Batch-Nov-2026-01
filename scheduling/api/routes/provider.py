
from flask import Blueprint, request, jsonify
from sqlalchemy import select

from database.connection import SessionLocal
from models.sprint2_models import Provider

provider_bp = Blueprint("provider", __name__)


@provider_bp.route("/", methods=["GET"])
def list_providers():
    with SessionLocal() as session:
        providers = session.execute(select(Provider)).scalars().all()

        return jsonify([
            {
                "provider_id": p.provider_id,
                "name": p.name,
                "speciality": p.speciality,
                "clinic_id": p.clinic_id,
                "active": p.active
            }
            for p in providers
        ]), 200


@provider_bp.route("/<string:provider_id>", methods=["GET"])
def get_provider(provider_id):
    with SessionLocal() as session:
        provider = session.get(Provider, provider_id)

        if not provider:
            return jsonify({"error": "Provider not found"}), 404

        return jsonify({
            "provider_id": provider.provider_id,
            "name": provider.name,
            "speciality": provider.speciality,
            "clinic_id": provider.clinic_id,
            "active": provider.active
        }), 200


@provider_bp.route("/", methods=["POST"])
def create_provider():
    data = request.get_json(silent=True) or {}

    if not data.get("provider_id") or not data.get("name"):
        return jsonify({"error": "provider_id and name are required"}), 400

    try:
        with SessionLocal.begin() as session:
            if session.get(Provider, data["provider_id"]):
                return jsonify({"error": "Provider ID already exists"}), 409

            provider = Provider(
                provider_id=data["provider_id"],
                name=data["name"],
                speciality=data.get("speciality"),
                clinic_id=data.get("clinic_id"),
                active=data.get("active", True)
            )
            session.add(provider)

        return jsonify({"message": "Provider created successfully"}), 201

    except Exception:
        return jsonify({"error": "Unable to create provider"}), 400


@provider_bp.route("/<string:provider_id>", methods=["PUT"])
def update_provider(provider_id):
    data = request.get_json(silent=True) or {}

    try:
        with SessionLocal.begin() as session:
            provider = session.get(Provider, provider_id)

            if not provider:
                return jsonify({"error": "Provider not found"}), 404

            provider.name = data.get("name", provider.name)
            provider.speciality = data.get("speciality", provider.speciality)
            provider.clinic_id = data.get("clinic_id", provider.clinic_id)
            provider.active = data.get("active", provider.active)

        return jsonify({"message": "Provider updated successfully"}), 200

    except Exception:
        return jsonify({"error": "Unable to update provider"}), 400
