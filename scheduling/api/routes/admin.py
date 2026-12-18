
from flask import Blueprint, jsonify
from sqlalchemy import select, func

from database.connection import SessionLocal
from models.sprint2_models import (
    Patient,
    Provider,
    Slot,
    Appointment,
    WaitlistEntry,
    Reminder
)

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/dashboard", methods=["GET"])
def dashboard():
    with SessionLocal() as session:
        patient_count = session.scalar(
            select(func.count()).select_from(Patient)
        )

        provider_count = session.scalar(
            select(func.count()).select_from(Provider)
        )

        slot_count = session.scalar(
            select(func.count()).select_from(Slot)
        )

        appointment_count = session.scalar(
            select(func.count()).select_from(Appointment)
        )

        waitlist_count = session.scalar(
            select(func.count()).select_from(WaitlistEntry)
        )

        reminder_count = session.scalar(
            select(func.count()).select_from(Reminder)
        )

        return jsonify({
            "patients": patient_count,
            "providers": provider_count,
            "slots": slot_count,
            "appointments": appointment_count,
            "waitlist_entries": waitlist_count,
            "reminders": reminder_count
        }), 200
