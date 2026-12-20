
from datetime import datetime

from flask import Blueprint, request
from scheduling.domain.waitlist_service import expire_waitlist_offers

from scheduling.extensions import db
from scheduling.models import (
    WaitlistEntryModel,
    PatientModel,
    ProviderModel,
    AppointmentModel,
    SlotModel,
)

waitlist_bp = Blueprint(
    "waitlist",
    __name__,
    url_prefix="/api/v1/waitlist"
)


@waitlist_bp.post("")
def join_waitlist():
    data = request.get_json(silent=True)

    if not data:
        return {"error": "JSON request body is required"}, 400

    patient_id = data.get("patient_id")
    provider_id = data.get("provider_id")
    preferred_from = data.get("preferred_from")
    preferred_to = data.get("preferred_to")
    priority = data.get("priority", 2)
    appointment_type = data.get("appointment_type", "new")
    channel = data.get("channel", "portal")

    if not all([patient_id, provider_id, preferred_from, preferred_to]):
        return {"error": "patient_id, provider_id, preferred_from and preferred_to are required"}, 400

    try:
        preferred_from = datetime.fromisoformat(preferred_from)
        preferred_to = datetime.fromisoformat(preferred_to)
    except (ValueError, TypeError):
        return {"error": "Invalid datetime format. Use ISO format."}, 400

    if preferred_from >= preferred_to:
        return {"error": "Invalid preferred time window"}, 400

    if priority not in (1, 2):
        return {"error": "Priority must be 1 or 2"}, 400

    if appointment_type not in {"new", "follow_up", "procedure"}:
        return {"error": "Invalid appointment type"}, 400

    if channel not in {"portal", "app", "phone", "walk_in"}:
        return {"error": "Invalid channel"}, 400

    patient = db.session.get(PatientModel, patient_id)
    if patient is None:
        return {"error": "Patient not found"}, 404

    provider = db.session.get(ProviderModel, provider_id)
    if provider is None or not provider.active:
        return {"error": "Active provider not found"}, 404

    duplicate = db.session.execute(
        db.select(WaitlistEntryModel).where(
            WaitlistEntryModel.patient_id == patient_id,
            WaitlistEntryModel.provider_id == provider_id,
            WaitlistEntryModel.preferred_from == preferred_from,
            WaitlistEntryModel.preferred_to == preferred_to,
            WaitlistEntryModel.status.in_(["waiting", "offered"])
        )
    ).scalar_one_or_none()

    if duplicate:
        return {"error": "Active waitlist entry already exists"}, 409

    try:
        entry = WaitlistEntryModel(
            patient_id=patient_id,
            provider_id=provider_id,
            preferred_from=preferred_from,
            preferred_to=preferred_to,
            priority=priority,
            appointment_type=appointment_type,
            channel=channel
        )

        db.session.add(entry)
        db.session.commit()

        return {
            "message": "Successfully joined waitlist",
            "entry_id": entry.entry_id,
            "patient_id": entry.patient_id,
            "provider_id": entry.provider_id,
            "status": entry.status
        }, 201

    except Exception:
        db.session.rollback()
        return {"error": "Unable to join waitlist"}, 500

@waitlist_bp.get("/patients/<string:patient_id>")
def get_patient_waitlist(patient_id):
    patient = db.session.get(PatientModel, patient_id)

    if patient is None:
        return {"error": "Patient not found"}, 404

    now = datetime.now()

    entries = db.session.execute(
        db.select(WaitlistEntryModel).where(
            WaitlistEntryModel.patient_id == patient_id
        ).order_by(WaitlistEntryModel.created_at.desc())
    ).scalars().all()

    return {
        "patient_id": patient_id,
        "total": len(entries),
        "entries": [
            {
                "entry_id": entry.entry_id,
                "provider_id": entry.provider_id,
                "status": entry.status,
                "priority": entry.priority,
                "offered_slot_id": entry.offered_slot_id,
                "offer_expires_at": (
                    entry.offer_expires_at.isoformat()
                    if entry.offer_expires_at else None
                ),
                "offer_active": (
                    entry.status == "offered"
                    and entry.offer_expires_at is not None
                    and entry.offer_expires_at > now
                )
            }
            for entry in entries
        ]
    }, 200


from sqlalchemy.exc import IntegrityError


@waitlist_bp.post("/<string:entry_id>/accept")
def accept_waitlist_offer(entry_id):
    data = request.get_json(silent=True) or {}
    patient_id = data.get("patient_id")

    if not patient_id:
        return {"error": "patient_id is required"}, 400

    try:
        entry = db.session.execute(
            db.select(WaitlistEntryModel)
            .where(WaitlistEntryModel.entry_id == entry_id)
            .with_for_update()
        ).scalar_one_or_none()

        if entry is None:
            return {"error": "Waitlist entry not found"}, 404

        if entry.patient_id != patient_id:
            return {"error": "This offer belongs to another patient"}, 403

        if entry.status != "offered":
            return {"error": "No active offer found"}, 409

        now = datetime.now()

        if entry.offer_expires_at is None or now >= entry.offer_expires_at:
            entry.status = "waiting"
            entry.offered_slot_id = None
            entry.offer_expires_at = None
            db.session.commit()
            return {"error": "Waitlist offer has expired"}, 409

        slot = db.session.execute(
            db.select(SlotModel)
            .where(SlotModel.slot_id == entry.offered_slot_id)
            .with_for_update()
        ).scalar_one_or_none()

        if slot is None or slot.status != "offered":
            return {"error": "Offered slot is no longer available"}, 409

        appointment = AppointmentModel(
            patient_id=entry.patient_id,
            slot_id=slot.slot_id,
            type=entry.appointment_type,
            channel=entry.channel,
            idempotency_key=f"waitlist-{entry.entry_id}-{slot.slot_id}"
        )

        slot.status = "booked"
        entry.status = "booked"
        entry.offer_expires_at = None

        db.session.add(appointment)
        db.session.commit()

        return {
            "message": "Waitlist offer accepted successfully",
            "entry_id": entry.entry_id,
            "appt_id": appointment.appt_id,
            "slot_id": slot.slot_id,
            "appointment_status": appointment.status,
            "waitlist_status": entry.status
        }, 201

    except IntegrityError:
        db.session.rollback()
        return {"error": "Slot already booked or duplicate appointment"}, 409

    except Exception:
        db.session.rollback()
        return {"error": "Unable to accept waitlist offer"}, 500
    
@waitlist_bp.post("/expire-offers")
def expire_offers():
    try:
        count = expire_waitlist_offers()
        return {
            "message": "Expired offers processed",
            "expired_count": count
        }, 200
    except Exception:
        db.session.rollback()
        return {"error": "Unable to process expired offers"}, 500

@waitlist_bp.post("/test-offer/<string:slot_id>")
def test_offer(slot_id):
    from scheduling.domain.waitlist_service import process_reopened_slot

    try:
        entry = process_reopened_slot(slot_id)

        if entry is None:
            return {"message": "No eligible waiting entry found"}, 404

        return {
            "message": "Waitlist offer created",
            "entry_id": entry.entry_id,
            "patient_id": entry.patient_id,
            "slot_id": entry.offered_slot_id,
            "expires_at": entry.offer_expires_at.isoformat(),
            "status": entry.status
        }, 200

    except ValueError as e:
        return {"error": str(e)}, 400

    except Exception:
        db.session.rollback()
        return {"error": "Unable to create offer"}, 500