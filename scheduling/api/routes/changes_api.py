
from datetime import datetime, timedelta

from flask import Blueprint, request, jsonify
from sqlalchemy import select

from database.connection import SessionLocal
from models.sprint2_models import Appointment, Slot, AuditLog


changes_api = Blueprint("changes_api", __name__)

ALLOWED_REASONS = {
    "patient_request",
    "provider_unavailable",
    "clinical_change",
    "other"
}


# --------------------------------------------------
# 1. CANCEL APPOINTMENT
# POST /api/v1/appointments/<appt_id>/cancel
# --------------------------------------------------

@changes_api.route(
    "/api/v1/appointments/<appt_id>/cancel",
    methods=["POST"]
)
def cancel_appointment(appt_id):

    data = request.get_json(silent=True) or {}

    actor_type = data.get("actor_type")
    reason = data.get("reason")

    if actor_type not in ["patient", "staff"]:
        return jsonify({
            "error": "actor_type must be patient or staff"
        }), 400

    if actor_type == "staff" and reason not in ALLOWED_REASONS:
        return jsonify({
            "error": "Invalid cancellation reason"
        }), 400

    if actor_type == "patient":
        reason = "patient_request"

    try:
        with SessionLocal.begin() as session:

            appointment = session.execute(
                select(Appointment)
                .where(Appointment.appt_id == appt_id)
                .with_for_update()
            ).scalar_one_or_none()

            if appointment is None:
                return jsonify({
                    "error": "Appointment not found"
                }), 404

            if appointment.status not in ["booked", "rescheduled"]:
                return jsonify({
                    "error": "Appointment cannot be cancelled"
                }), 409

            slot = session.execute(
                select(Slot)
                .where(Slot.slot_id == appointment.slot_id)
                .with_for_update()
            ).scalar_one_or_none()

            if slot is None:
                return jsonify({
                    "error": "Appointment slot not found"
                }), 404

            # Patient cancellation cutoff: 2 hours
            # Staff can cancel anytime
            if actor_type == "patient":
                if slot.start_at <= datetime.now() + timedelta(hours=2):
                    return jsonify({
                        "error": (
                            "Patient cancellation must be at least "
                            "2 hours before appointment"
                        )
                    }), 422

            old_slot_id = appointment.slot_id

            appointment.status = "cancelled"
            appointment.cancelled_reason = reason
            appointment.cancelled_at = datetime.now()

            # Reopen the cancelled slot
            slot.status = "open"

            session.add(AuditLog(
                appt_id=appointment.appt_id,
                action="cancel",
                old_slot_id=old_slot_id,
                reason=reason
            ))

        return jsonify({
            "message": "Appointment cancelled successfully",
            "appt_id": appt_id,
            "status": "cancelled"
        }), 200

    except Exception as e:
        print("Cancellation error:", e)
        return jsonify({
            "error": "Unable to cancel appointment"
        }), 500


# --------------------------------------------------
# 2. RESCHEDULE APPOINTMENT
# POST /api/v1/appointments/<appt_id>/reschedule
# --------------------------------------------------

@changes_api.route(
    "/api/v1/appointments/<appt_id>/reschedule",
    methods=["POST"]
)
def reschedule_appointment(appt_id):

    data = request.get_json(silent=True) or {}

    new_slot_id = data.get("new_slot_id")

    if not new_slot_id:
        return jsonify({
            "error": "new_slot_id is required"
        }), 400

    try:
        with SessionLocal.begin() as session:

            appointment = session.execute(
                select(Appointment)
                .where(Appointment.appt_id == appt_id)
                .with_for_update()
            ).scalar_one_or_none()

            if appointment is None:
                return jsonify({
                    "error": "Appointment not found"
                }), 404

            if appointment.status != "booked":
                return jsonify({
                    "error": "Appointment is not booked"
                }), 409

            old_slot = session.execute(
                select(Slot)
                .where(Slot.slot_id == appointment.slot_id)
                .with_for_update()
            ).scalar_one_or_none()

            if old_slot is None:
                return jsonify({
                    "error": "Current slot not found"
                }), 404

            # Patient rescheduling cutoff: 2 hours
            if old_slot.start_at <= datetime.now() + timedelta(hours=2):
                return jsonify({
                    "error": (
                        "Rescheduling must be done at least "
                        "2 hours before appointment"
                    )
                }), 422

            if new_slot_id == old_slot.slot_id:
                return jsonify({
                    "error": "New slot must be different from current slot"
                }), 400

            new_slot = session.execute(
                select(Slot)
                .where(Slot.slot_id == new_slot_id)
                .with_for_update()
            ).scalar_one_or_none()

            if new_slot is None:
                return jsonify({
                    "error": "New slot not found"
                }), 404

            if new_slot.status != "open":
                return jsonify({
                    "error": "New slot is not available"
                }), 409

            old_slot_id = old_slot.slot_id

            # Release old slot
            old_slot.status = "open"

            # Book new slot
            new_slot.status = "booked"

            # Appointment remains booked after rescheduling
            appointment.slot_id = new_slot_id
            appointment.status = "booked"

            session.add(AuditLog(
                appt_id=appointment.appt_id,
                action="reschedule",
                old_slot_id=old_slot_id,
                new_slot_id=new_slot_id
            ))

        return jsonify({
            "message": "Appointment rescheduled successfully",
            "appt_id": appt_id,
            "old_slot_id": old_slot_id,
            "new_slot_id": new_slot_id
        }), 200

    except Exception as e:
        print("Rescheduling error:", e)
        return jsonify({
            "error": "Unable to reschedule appointment"
        }), 500


# --------------------------------------------------
# 3. GET APPOINTMENT DETAILS
# GET /api/v1/appointments/<appt_id>
# --------------------------------------------------

@changes_api.route(
    "/api/v1/appointments/<appt_id>",
    methods=["GET"]
)
def get_appointment(appt_id):

    try:
        with SessionLocal() as session:

            appointment = session.execute(
                select(Appointment)
                .where(Appointment.appt_id == appt_id)
            ).scalar_one_or_none()

            if appointment is None:
                return jsonify({
                    "error": "Appointment not found"
                }), 404

            return jsonify({
                "appt_id": appointment.appt_id,
                "patient_id": appointment.patient_id,
                "slot_id": appointment.slot_id,
                "type": appointment.type,
                "status": appointment.status,
                "channel": appointment.channel,
                "created_at": str(appointment.created_at),
                "cancelled_reason": appointment.cancelled_reason,
                "cancelled_at": (
                    str(appointment.cancelled_at)
                    if appointment.cancelled_at else None
                )
            }), 200

    except Exception as e:
        print("Get appointment error:", e)
        return jsonify({
            "error": "Unable to fetch appointment"
        }), 500
