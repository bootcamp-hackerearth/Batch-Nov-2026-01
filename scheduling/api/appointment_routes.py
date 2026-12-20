
from datetime import datetime, timedelta
from flask import Blueprint, request
from sqlalchemy.exc import IntegrityError
from scheduling.extensions import db
from scheduling.models import AppointmentModel, SlotModel, PatientModel,AuditLogModel
from scheduling.domain.waitlist_service import offer_reopened_slot

appointment_bp = Blueprint(
    "appointments", __name__, url_prefix="/api/v1/appointments"
)


@appointment_bp.post("")
def book_appointment():
    data = request.get_json(silent=True)

    if not data:
        return {"error": "JSON request body is required"}, 400

    patient_id = data.get("patient_id")
    slot_id = data.get("slot_id")
    appt_type = data.get("type")
    channel = data.get("channel")
    idempotency_key = data.get("idempotency_key")

    if not all([patient_id, slot_id, appt_type, channel, idempotency_key]):
        return {"error": "patient_id, slot_id, type, channel and idempotency_key are required"}, 400

    if appt_type not in {"new", "follow_up", "procedure"}:
        return {"error": "Invalid appointment type"}, 400

    if channel not in {"portal", "app", "phone", "walk_in"}:
        return {"error": "Invalid booking channel"}, 400

    existing = db.session.execute(
        db.select(AppointmentModel).where(
            AppointmentModel.idempotency_key == idempotency_key
        )
    ).scalar_one_or_none()

    if existing:
        return {"appt_id": existing.appt_id, "message": "Appointment already booked"}, 200

    patient = db.session.get(PatientModel, patient_id)
    if patient is None:
        return {"error": "Patient not found"}, 404

    slot = db.session.execute(
    db.select(SlotModel).where(SlotModel.slot_id == slot_id)
    ).scalar_one_or_none()
    if slot is None:
        return {"error": "Slot not found"}, 404

    now = datetime.now()

    if slot.status != "open":
        return {"error": "Slot is not available"}, 409

    if slot.start_at <= now:
        return {"error": "Cannot book a past slot"}, 400

    if slot.start_at > now + timedelta(days=90):
        return {"error": "Slot must be within the next 90 days"}, 400

    if slot.start_at.date() == now.date() and slot.start_at < now + timedelta(minutes=60):
        return {"error": "Same-day bookings require at least 60 minutes notice"}, 400

    appointment = AppointmentModel(
        patient_id=patient_id,
        slot_id=slot_id,
        type=appt_type,
        channel=channel,
        idempotency_key=idempotency_key
    )

    try:
        slot.status = "booked"
        db.session.add(appointment)
        db.session.commit()

        return {
            "message": "Appointment booked successfully",
            "appt_id": appointment.appt_id,
            "patient_id": patient_id,
            "slot_id": slot_id,
            "status": appointment.status
        }, 201

    except IntegrityError:
        db.session.rollback()
        return {"error": "Slot already booked or duplicate request"}, 409

    except Exception:
        db.session.rollback()
        return {"error": "Internal server error"}, 500
    
@appointment_bp.post("/<string:appt_id>/cancel")
def cancel_appointment(appt_id):
    data = request.get_json(silent=True)

    if not data:
        return {"error": "JSON request body is required"}, 400

    actor = data.get("actor")
    reason = data.get("reason")
    patient_id = data.get("patient_id")
    channel = data.get("channel")

    if not actor or not reason:
        return {"error": "actor and reason are required"}, 400

    appointment = db.session.get(AppointmentModel, appt_id)

    if appointment is None:
        return {"error": "Appointment not found"}, 404

    if appointment.status != "booked":
        return {"error": "Only booked appointments can be cancelled"}, 409

    slot = db.session.execute(
        db.select(SlotModel)
        .where(SlotModel.slot_id == appointment.slot_id)
        .with_for_update()
    ).scalar_one_or_none()

    if slot is None:
        return {"error": "Appointment slot not found"}, 404

    now = datetime.now()

    if actor == "patient":
        if appointment.patient_id != patient_id:
            return {"error": "You cannot cancel another patient's appointment"}, 403

        if channel not in {"portal", "app"}:
            return {"error": "Use portal or app"}, 400

        if now > slot.start_at - timedelta(hours=2):
            return {"error": "Patient cancellation requires at least 2 hours notice"}, 400

    elif actor == "staff":
        if reason not in {
            "patient_request",
            "provider_unavailable",
            "clinical_change",
            "other"
        }:
            return {"error": "Invalid staff cancellation reason"}, 400

    else:
        return {"error": "Invalid actor type"}, 400

    try:
        appointment.status = "cancelled"
        appointment.cancelled_reason = reason
        slot.status = "open"
        waitlist_entry = offer_reopened_slot(slot)

        audit = AuditLogModel(
            actor=actor,
            action="cancelled",
            entity="appointment",
            entity_id=appt_id,
            detail={"reason": reason, "slot_id": slot.slot_id}
        )

        db.session.add(audit)
        db.session.commit()

        return {
    "message": "Appointment cancelled successfully",
    "appt_id": appt_id,
    "status": appointment.status,
    "slot_status": slot.status,
    "waitlist_offer": (
        {
            "entry_id": waitlist_entry.entry_id,
            "patient_id": waitlist_entry.patient_id,
            "expires_at": waitlist_entry.offer_expires_at.isoformat()
        }
        if waitlist_entry else None
    )
}, 200
    
    except Exception:
        db.session.rollback()
        return {"error": "Unable to cancel appointment"}, 500


@appointment_bp.post("/<string:appt_id>/reschedule")
def reschedule_appointment(appt_id):
    data = request.get_json(silent=True)

    if not data:
        return {"error": "JSON request body is required"}, 400

    patient_id = data.get("patient_id")
    new_slot_id = data.get("new_slot_id")
    actor = data.get("actor", "patient")
    reason = data.get("reason")

    if not patient_id or not new_slot_id:
        return {"error": "patient_id and new_slot_id are required"}, 400

    appointment = db.session.get(AppointmentModel, appt_id)

    if appointment is None:
        return {"error": "Appointment not found"}, 404

    if appointment.patient_id != patient_id:
        return {"error": "Appointment does not belong to this patient"}, 403

    if appointment.status != "booked":
        return {"error": "Only booked appointments can be rescheduled"}, 409

    old_slot = db.session.get(SlotModel, appointment.slot_id)
    new_slot = db.session.execute(
        db.select(SlotModel)
        .where(SlotModel.slot_id == new_slot_id)
        .with_for_update()
    ).scalar_one_or_none()

    if old_slot is None or new_slot is None:
        return {"error": "Old or new slot not found"}, 404

    if new_slot.status != "open":
        return {"error": "New slot is not available"}, 409

    now = datetime.now()

    if old_slot.start_at <= now + timedelta(hours=2):
        return {"error": "Rescheduling requires at least 2 hours notice"}, 400

    if new_slot.start_at <= now:
        return {"error": "Cannot reschedule to a past slot"}, 400

    if new_slot.start_at > now + timedelta(days=90):
        return {"error": "New slot must be within the next 90 days"}, 400

    try:
        old_slot.status = "open"
        new_slot.status = "booked"
        appointment.slot_id = new_slot_id

        audit = AuditLogModel(
            actor=actor,
            action="rescheduled",
            entity="appointment",
            entity_id=appt_id,
            detail={
                "old_slot_id": old_slot.slot_id,
                "new_slot_id": new_slot_id,
                "reason": reason
            }
        )

        db.session.add(audit)

        from scheduling.domain.waitlist_service import offer_reopened_slot
        waitlist_entry = offer_reopened_slot(old_slot)

        db.session.commit()

        return {
            "message": "Appointment rescheduled successfully",
            "appt_id": appt_id,
            "old_slot_id": old_slot.slot_id,
            "new_slot_id": new_slot_id,
            "status": appointment.status,
            "old_slot_status": old_slot.status,
            "new_slot_status": new_slot.status,
            "waitlist_offer": waitlist_entry.entry_id if waitlist_entry else None
        }, 200

    except Exception:
        db.session.rollback()
        return {"error": "Unable to reschedule appointment"}, 500
