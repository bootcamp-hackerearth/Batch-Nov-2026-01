from flask import Blueprint, request, jsonify
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from scheduling.database.connection import SessionLocal
from scheduling.database.models import Provider

provider_bp = Blueprint("provider", __name__)


# 1. CREATE PROVIDER
@provider_bp.route("/", methods=["POST"])
def create_provider():
    db = SessionLocal()

    try:
        data = request.get_json()

        if not data:
            return jsonify({
                "status": "error",
                "message": "Request body is required"
            }), 400

        required_fields = ["provider_id", "name"]

        for field in required_fields:
            if not data.get(field):
                return jsonify({
                    "status": "error",
                    "message": f"{field} is required"
                }), 400

        provider = Provider(
            provider_id=data["provider_id"],
            name=data["name"],
            specialty=data.get("specialty"),
            clinic_id=data.get("clinic_id"),
            active=data.get("active", True)
        )

        db.add(provider)
        db.commit()
        db.refresh(provider)

        return jsonify({
            "status": "success",
            "message": "Provider registered successfully",
            "provider_id": provider.provider_id
        }), 201

    except IntegrityError:
        db.rollback()
        return jsonify({
            "status": "error",
            "message": "Provider ID already exists"
        }), 409

    except SQLAlchemyError:
        db.rollback()
        return jsonify({
            "status": "error",
            "message": "Database operation failed"
        }), 500

    finally:
        db.close()


# 2. GET ALL PROVIDERS
@provider_bp.route("/", methods=["GET"])
def get_all_providers():
    db = SessionLocal()

    try:
        providers = db.query(Provider).all()

        result = []

        for provider in providers:
            result.append({
                "provider_id": provider.provider_id,
                "name": provider.name,
                "specialty": provider.specialty,
                "clinic_id": provider.clinic_id,
                "active": provider.active
            })

        return jsonify({
            "status": "success",
            "count": len(result),
            "providers": result
        }), 200

    finally:
        db.close()


# 3. GET PROVIDER BY ID
@provider_bp.route("/<string:provider_id>", methods=["GET"])
def get_provider(provider_id):
    db = SessionLocal()

    try:
        provider = db.get(Provider, provider_id)

        if not provider:
            return jsonify({
                "status": "error",
                "message": "Provider not found"
            }), 404

        return jsonify({
            "status": "success",
            "provider": {
                "provider_id": provider.provider_id,
                "name": provider.name,
                "specialty": provider.specialty,
                "clinic_id": provider.clinic_id,
                "active": provider.active
            }
        }), 200

    finally:
        db.close()


# 4. UPDATE PROVIDER
@provider_bp.route("/<string:provider_id>", methods=["PUT"])
def update_provider(provider_id):
    db = SessionLocal()

    try:
        provider = db.get(Provider, provider_id)

        if not provider:
            return jsonify({
                "status": "error",
                "message": "Provider not found"
            }), 404

        data = request.get_json()

        if not data:
            return jsonify({
                "status": "error",
                "message": "Request body is required"
            }), 400

        allowed_fields = [
            "name",
            "specialty",
            "clinic_id",
            "active"
        ]

        for field in allowed_fields:
            if field in data:
                setattr(provider, field, data[field])

        db.commit()

        return jsonify({
            "status": "success",
            "message": "Provider updated successfully"
        }), 200

    except SQLAlchemyError:
        db.rollback()
        return jsonify({
            "status": "error",
            "message": "Database operation failed"
        }), 500

    finally:
        db.close()


# 5. DELETE PROVIDER
@provider_bp.route("/<string:provider_id>", methods=["DELETE"])
def delete_provider(provider_id):
    db = SessionLocal()

    try:
        provider = db.get(Provider, provider_id)

        if not provider:
            return jsonify({
                "status": "error",
                "message": "Provider not found"
            }), 404

        db.delete(provider)
        db.commit()

        return jsonify({
            "status": "success",
            "message": "Provider deleted successfully"
        }), 200

    except IntegrityError:
        db.rollback()
        return jsonify({
            "status": "error",
            "message": "Provider cannot be deleted because related records exist"
        }), 409

    except SQLAlchemyError:
        db.rollback()
        return jsonify({
            "status": "error",
            "message": "Database operation failed"
        }), 500

    finally:
        db.close()