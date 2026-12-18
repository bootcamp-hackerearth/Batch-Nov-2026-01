
from datetime import datetime

from flask import Blueprint, request, jsonify
from sqlalchemy import select

from database.connection import SessionLocal
from models.sprint2_models import Reminder, Appointment

reminder_bp = Blueprint("reminders", __name__)


@reminder_bp.route("/", methods=["GET"])
def list_reminders():
    with SessionLocal() as session:
        reminders = session.execute(
            select(Reminder)
        ).scalars().all()

        return jsonify([
            {
                "reminder_id": r.reminder_id,
                "appt_id": r.appt_id,
                "channel": r.channel,
                "scheduled_at": str(r.scheduled_at),
                "status": r.status
            }
            for r in reminders
        ]), 200


@reminder_bp.route("/", methods=["POST"])
def create_reminder():
    data = request.get_json(silent=True) or {}

    required = ["reminder_id", "appt_id", "channel", "scheduled_at"]
    if any(not data.get(field) for field in required):
        return jsonify({"error": "reminder_id, appt_id, channel and scheduled_at are required"}), 400

    if data["channel"] not in ["email", "sms"]:
        return jsonify({"error": "channel must be email or sms"}), 400

    try:
        scheduled_at = datetime.fromisoformat(data["scheduled_at"])

        with SessionLocal.begin() as session:
            if not session.get(Appointment, data["appt_id"]):
                return jsonify({"error": "Appointment not found"}), 404

            if session.get(Reminder, data["reminder_id"]):
                return jsonify({"error": "Reminder ID already exists"}), 409

            reminder = Reminder(
                reminder_id=data["reminder_id"],
                appt_id=data["appt_id"],
                channel=data["channel"],
                scheduled_at=scheduled_at,
                status="queued"
            )
            session.add(reminder)

        return jsonify({"message": "Reminder created successfully"}), 201

    except ValueError:
        return jsonify({"error": "Invalid scheduled_at date format"}), 400
    except Exception:
        return jsonify({"error": "Unable to create reminder"}), 400


@reminder_bp.route("/<string:reminder_id>", methods=["PUT"])
def update_reminder(reminder_id):
    data = request.get_json(silent=True) or {}
    new_status = data.get("status")

    if new_status not in ["queued", "sent", "failed"]:
        return jsonify({"error": "Invalid reminder status"}), 400

    with SessionLocal.begin() as session:
        reminder = session.get(Reminder, reminder_id)

        if not reminder:
            return jsonify({"error": "Reminder not found"}), 404

        reminder.status = new_status

    return jsonify({"message": "Reminder status updated"}), 200
