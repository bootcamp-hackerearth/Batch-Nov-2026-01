from datetime import datetime

from flask import Blueprint, request, jsonify
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from scheduling.database.connection import SessionLocal
from scheduling.database.models import Slot


slot_bp = Blueprint("slot", __name__)


# Convert Slot object into JSON
def slot_to_dict(slot):
    return {
        "slot_id": slot.slot_id,
        "provider_id": slot.provider_id,
        "start_at": slot.start_at.isoformat() if slot.start_at else None,
        "end_at": slot.end_at.isoformat() if slot.end_at else None,
        "status": slot.status
    }


# 1. CREATE SLOT
@slot_bp.route("/", methods=["POST"])
def create_slot():

    data = request.get_json()

    if not data:
        return jsonify({"error": "Request body is required"}), 400

    required_fields = ["slot_id", "provider_id", "start_at", "end_at"]

    for field in required_fields:
        if not data.get(field):
            return jsonify({"error": f"{field} is required"}), 400

    try:
        start_at = datetime.fromisoformat(data["start_at"])
        end_at = datetime.fromisoformat(data["end_at"])

        if end_at <= start_at:
            return jsonify({
                "error": "end_at must be later than start_at"
            }), 400

    except ValueError:
        return jsonify({
            "error": "Invalid datetime format. Use YYYY-MM-DDTHH:MM:SS"
        }), 400

    session = SessionLocal()

    try:
        slot = Slot(
            slot_id=data["slot_id"],
            provider_id=data["provider_id"],
            start_at=start_at,
            end_at=end_at,
            status=data.get("status", "open")
        )

        session.add(slot)
        session.commit()
        session.refresh(slot)

        return jsonify({
            "message": "Slot created successfully",
            "slot": slot_to_dict(slot)
        }), 201

    except IntegrityError:
        session.rollback()
        return jsonify({
            "error": "Slot already exists or provider_id is invalid"
        }), 409

    except SQLAlchemyError:
        session.rollback()
        return jsonify({"error": "Database error"}), 500

    finally:
        session.close()


# 2. GET ALL SLOTS
@slot_bp.route("/", methods=["GET"])
def get_all_slots():

    session = SessionLocal()

    try:
        slots = session.query(Slot).all()

        return jsonify({
            "slots": [slot_to_dict(slot) for slot in slots]
        }), 200

    except SQLAlchemyError:
        return jsonify({"error": "Database error"}), 500

    finally:
        session.close()


# 3. GET SLOT BY ID
@slot_bp.route("/<string:slot_id>", methods=["GET"])
def get_slot(slot_id):

    session = SessionLocal()

    try:
        slot = session.query(Slot).filter_by(slot_id=slot_id).first()

        if not slot:
            return jsonify({"error": "Slot not found"}), 404

        return jsonify({
            "slot": slot_to_dict(slot)
        }), 200

    except SQLAlchemyError:
        return jsonify({"error": "Database error"}), 500

    finally:
        session.close()


# 4. UPDATE SLOT
@slot_bp.route("/<string:slot_id>", methods=["PUT"])
def update_slot(slot_id):

    data = request.get_json()

    if not data:
        return jsonify({"error": "Request body is required"}), 400

    session = SessionLocal()

    try:
        slot = session.query(Slot).filter_by(slot_id=slot_id).first()

        if not slot:
            return jsonify({"error": "Slot not found"}), 404

        if "provider_id" in data:
            slot.provider_id = data["provider_id"]

        if "start_at" in data:
            slot.start_at = datetime.fromisoformat(data["start_at"])

        if "end_at" in data:
            slot.end_at = datetime.fromisoformat(data["end_at"])

        if "status" in data:
            slot.status = data["status"]

        if slot.start_at and slot.end_at:
            if slot.end_at <= slot.start_at:
                return jsonify({
                    "error": "end_at must be later than start_at"
                }), 400

        session.commit()
        session.refresh(slot)

        return jsonify({
            "message": "Slot updated successfully",
            "slot": slot_to_dict(slot)
        }), 200

    except ValueError:
        session.rollback()
        return jsonify({
            "error": "Invalid datetime format. Use YYYY-MM-DDTHH:MM:SS"
        }), 400

    except IntegrityError:
        session.rollback()
        return jsonify({
            "error": "Invalid provider_id or database constraint violation"
        }), 409

    except SQLAlchemyError:
        session.rollback()
        return jsonify({"error": "Database error"}), 500

    finally:
        session.close()


# 5. DELETE SLOT
@slot_bp.route("/<string:slot_id>", methods=["DELETE"])
def delete_slot(slot_id):

    session = SessionLocal()

    try:
        slot = session.query(Slot).filter_by(slot_id=slot_id).first()

        if not slot:
            return jsonify({"error": "Slot not found"}), 404

        session.delete(slot)
        session.commit()

        return jsonify({
            "message": "Slot deleted successfully"
        }), 200

    except IntegrityError:
        session.rollback()
        return jsonify({
            "error": "Cannot delete slot because it is referenced by another record"
        }), 409

    except SQLAlchemyError:
        session.rollback()
        return jsonify({"error": "Database error"}), 500

    finally:
        session.close()