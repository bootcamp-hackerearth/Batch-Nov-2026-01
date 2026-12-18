
from datetime import datetime

from flask import Blueprint, request, jsonify
from sqlalchemy import select

from database.connection import SessionLocal
from models.sprint2_models import Slot, Provider

slot_bp = Blueprint("slots", __name__)


@slot_bp.route("/", methods=["GET"])
def list_slots():
    with SessionLocal() as session:
        slots = session.execute(select(Slot)).scalars().all()

        return jsonify([
            {
                "slot_id": s.slot_id,
                "provider_id": s.provider_id,
                "start_at": str(s.start_at),
                "end_at": str(s.end_at),
                "status": s.status
            }
            for s in slots
        ]), 200


@slot_bp.route("/available", methods=["GET"])
def available_slots():
    with SessionLocal() as session:
        slots = session.execute(
            select(Slot).where(Slot.status == "open")
        ).scalars().all()

        return jsonify([
            {
                "slot_id": s.slot_id,
                "provider_id": s.provider_id,
                "start_at": str(s.start_at),
                "end_at": str(s.end_at)
            }
            for s in slots
        ]), 200


@slot_bp.route("/<string:slot_id>", methods=["GET"])
def get_slot(slot_id):
    with SessionLocal() as session:
        slot = session.get(Slot, slot_id)

        if not slot:
            return jsonify({"error": "Slot not found"}), 404

        return jsonify({
            "slot_id": slot.slot_id,
            "provider_id": slot.provider_id,
            "start_at": str(slot.start_at),
            "end_at": str(slot.end_at),
            "status": slot.status
        }), 200


@slot_bp.route("/", methods=["POST"])
def create_slot():
    data = request.get_json(silent=True) or {}

    required = ["slot_id", "provider_id", "start_at", "end_at"]
    if any(not data.get(field) for field in required):
        return jsonify({"error": "slot_id, provider_id, start_at and end_at are required"}), 400

    try:
        start_at = datetime.fromisoformat(data["start_at"])
        end_at = datetime.fromisoformat(data["end_at"])

        if end_at <= start_at:
            return jsonify({"error": "end_at must be after start_at"}), 400

        with SessionLocal.begin() as session:
            if not session.get(Provider, data["provider_id"]):
                return jsonify({"error": "Provider not found"}), 404

            if session.get(Slot, data["slot_id"]):
                return jsonify({"error": "Slot ID already exists"}), 409

            slot = Slot(
                slot_id=data["slot_id"],
                provider_id=data["provider_id"],
                start_at=start_at,
                end_at=end_at,
                status="open"
            )
            session.add(slot)

        return jsonify({"message": "Slot created successfully"}), 201

    except ValueError:
        return jsonify({"error": "Use ISO format for dates, e.g. 2026-12-20T10:00:00"}), 400
    except Exception:
        return jsonify({"error": "Unable to create slot"}), 400
