
from datetime import datetime
from sqlalchemy import select

from database.connection import SessionLocal
from models.sprint2_models import Reminder, Appointment


def list_reminders():
    with SessionLocal() as db:
        reminders = db.scalars(select(Reminder)).all()

        return [
            {
                "reminder_id": r.reminder_id,
                "appt_id": r.appt_id,
                "channel": r.channel,
                "scheduled_at": str(r.scheduled_at),
                "status": r.status
            }
            for r in reminders
        ]


def create_reminder(data):
    try:
        scheduled_at = datetime.fromisoformat(data["scheduled_at"])
    except (ValueError, TypeError):
        return {"error": "Invalid datetime format"}, 400

    if data.get("channel") not in ["email", "sms"]:
        return {"error": "Channel must be email or sms"}, 400

    with SessionLocal.begin() as db:
        if db.get(Reminder, data["reminder_id"]):
            return {"error": "Reminder ID already exists"}, 409

        appointment = db.get(Appointment, data["appt_id"])

        if not appointment:
            return {"error": "Appointment not found"}, 404

        reminder = Reminder(
            reminder_id=data["reminder_id"],
            appt_id=data["appt_id"],
            channel=data["channel"],
            scheduled_at=scheduled_at,
            status="queued"
        )

        db.add(reminder)

    return {"message": "Reminder created successfully"}, 201


def update_reminder_status(reminder_id, status):
    allowed_statuses = ["queued", "sent", "failed"]

    if status not in allowed_statuses:
        return {"error": "Invalid reminder status"}, 400

    with SessionLocal.begin() as db:
        reminder = db.get(Reminder, reminder_id)

        if not reminder:
            return {"error": "Reminder not found"}, 404

        reminder.status = status

    return {"message": "Reminder status updated successfully"}, 200
