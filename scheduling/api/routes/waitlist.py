
from flask import Blueprint, request, jsonify
from sqlalchemy import select

from database.connection import SessionLocal
from models.sprint2_models import WaitlistEntry, Patient, Provider

waitlist_bp = Blueprint("waitlist", __name__)


@waitlist_bp.route("/", methods=["GET"])
def list_waitlist():
    with SessionLocal() as session:
        entries = session.execute(
            select(WaitlistEntry)
        ).scalars().all()

        return jsonify([
            {
                "entry_id": e.entry_id,
                "patient_id": e.patient_id,
                "provider_id": e.provider_id,
                "preferred_date": str(e.preferred_date) if e.preferred_date else None,
                "status": e.status
            }
            for e in entries
        ]), 200


@waitlist_bp.route("/", methods=["POST"])
def add_to_waitlist():
    data = request.get_json(silent=True) or {}

    required = ["entry_id", "patient_id", "provider_id"]
    if any(not data.get(field) for field in required):
        return jsonify({"error": "entry_id, patient_id and provider_id are required"}), 400

    try:
        with SessionLocal.begin() as session:
            if not session.get(Patient, data["patient_id"]):
                return jsonify({"error": "Patient not found"}), 404

            if not session.get(Provider, data["provider_id"]):
                return jsonify({"error": "Provider not found"}), 404

            if session.get(WaitlistEntry, data["entry_id"]):
                return jsonify({"error": "Waitlist entry already exists"}), 409

            entry = WaitlistEntry(
                entry_id=data["entry_id"],
                patient_id=data["patient_id"],
                provider_id=data["provider_id"],
                preferred_date=data.get("preferred_date"),
                status="waiting"
            )
            session.add(entry)

        return jsonify({"message": "Patient added to waitlist"}), 201

    except Exception:
        return jsonify({"error": "Unable to add patient to waitlist"}), 400


@waitlist_bp.route("/<string:entry_id>", methods=["PUT"])
def update_waitlist_status(entry_id):
    data = request.get_json(silent=True) or {}
    new_status = data.get("status")

    if new_status not in ["waiting", "notified", "booked", "cancelled"]:
        return jsonify({"error": "Invalid waitlist status"}), 400

    with SessionLocal.begin() as session:
        entry = session.get(WaitlistEntry, entry_id)

        if not entry:
            return jsonify({"error": "Waitlist entry not found"}), 404

        entry.status = new_status

    return jsonify({"message": "Waitlist status updated"}), 200


@waitlist_bp.route("/<string:entry_id>", methods=["GET"])
def get_waitlist_entry(entry_id):
    with SessionLocal() as db:
        entry = db.get(WaitlistEntry, entry_id)

        if not entry:
            return jsonify({"error": "Waitlist entry not found"}), 404

        return jsonify({
            "entry_id": entry.entry_id,
            "patient_id": entry.patient_id,
            "provider_id": entry.provider_id,
            "preferred_date": str(entry.preferred_date) if entry.preferred_date else None,
            "status": entry.status
        }), 200

@waitlist_bp.route("/<string:entry_id>", methods=["DELETE"])
def delete_waitlist_entry(entry_id):
    with SessionLocal.begin() as session:
        entry = session.get(WaitlistEntry, entry_id)

        if not entry:
            return jsonify({"error": "Waitlist entry not found"}), 404

        session.delete(entry)

    return jsonify({"message": "Waitlist entry deleted successfully"}), 200