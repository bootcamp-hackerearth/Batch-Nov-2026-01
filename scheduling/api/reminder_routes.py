
from flask import Blueprint, request

from scheduling.domain.reminders import (
    schedule_reminders,
    cancel_reminders_for_appointment,
    process_due_email_reminders,
    process_due_sms_reminders,
)

reminder_bp = Blueprint(
    "reminders",
    __name__,
    url_prefix="/api/v1/reminders"
)


@reminder_bp.post("/appointments/<string:appt_id>/schedule")
def create_appointment_reminders(appt_id):
    try:
        reminders = schedule_reminders(appt_id)

        return {
            "message": "Reminders scheduled successfully",
            "appointment_id": appt_id,
            "created_count": len(reminders),
            "reminders": [
                {
                    "reminder_id": reminder.reminder_id,
                    "channel": reminder.channel,
                    "scheduled_at": reminder.scheduled_at.isoformat(),
                    "status": reminder.status,
                }
                for reminder in reminders
            ],
        }, 201

    except ValueError as error:
        return {"error": str(error)}, 400

    except Exception:
        return {"error": "Unable to schedule reminders"}, 500


@reminder_bp.post("/appointments/<string:appt_id>/cancel")
def cancel_appointment_reminders(appt_id):
    try:
        cancelled_count = cancel_reminders_for_appointment(appt_id)

        return {
            "message": "Pending reminders cancelled",
            "appointment_id": appt_id,
            "cancelled_count": cancelled_count,
        }, 200

    except Exception:
        return {"error": "Unable to cancel reminders"}, 500

@reminder_bp.post("/process")
def process_reminders():
    try:
        results = process_due_email_reminders()

        return {
            "message": "Email reminder processing completed",
            "processed_count": len(results),
            "results": results,
        }, 200

    except Exception:
        return {"error": "Reminder processing failed"}, 500


@reminder_bp.post("/process-all")
def process_all_reminders():
    try:
        email_results = process_due_email_reminders()
        sms_results = process_due_sms_reminders()

        return {
            "message": "Reminder processing completed",
            "email": email_results,
            "sms": sms_results,
            "total_processed": len(email_results) + len(sms_results),
        }, 200

    except Exception:
        return {"error": "Reminder processing failed"}, 500
