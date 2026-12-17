from datetime import datetime, timedelta
from uuid import uuid4

from flask import Blueprint, request, jsonify
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from scheduling.database.connection import SessionLocal
from scheduling.database.models import (
    Patient,
    Provider,
    Slot,
    WaitlistEntry,
    AuditLog,
    Appointment
)

# F-06: WAITLIST CONFIGURATION

OFFER_HOLD_MINUTES = 10

waitlist_bp = Blueprint('waitlist', __name__)


# F-06: OFFER REOPENED SLOT TO WAITLIST

def offer_reopened_slot(session, slot, now=None, exclude_entry_id=None):

    now = now or datetime.now()

    if slot.status != "open":
        return None

    if not slot.start_at:
        return None

    # Find matching waiting entries
    query = (
        select(WaitlistEntry)
        .where(
            WaitlistEntry.status == "waiting",
            WaitlistEntry.provider_id == slot.provider_id,
            WaitlistEntry.preferred_from <= slot.start_at,
            WaitlistEntry.preferred_to >= slot.start_at
        )
    )

    # Exclude the entry whose previous offer expired
    if exclude_entry_id:
        query = query.where(
            WaitlistEntry.entry_id != exclude_entry_id
        )

    entries = session.execute(
        query
        .order_by(
            WaitlistEntry.priority.asc(),
            WaitlistEntry.created_at.asc()
        )
        .with_for_update()
    ).scalars().all()

    if not entries:
        return None

    # Select highest-priority, oldest entry
    entry = entries[0]

    # Offer slot for 10 minutes
    entry.status = "offered"
    entry.offered_slot_id = slot.slot_id
    entry.offer_expires_at = (
        now + timedelta(minutes=OFFER_HOLD_MINUTES)
    )

    # Hold slot
    slot.status = "offered"

    # Record offer in audit log
    session.add(
        AuditLog(
            actor="system",
            action="offer",
            entity="waitlist",
            entity_id=entry.entry_id,
            at=now,
            detail={
                "slot_id": slot.slot_id,
                "patient_id": entry.patient_id,
                "offer_expires_at": entry.offer_expires_at.isoformat()
            }
        )
    )

    return entry


# F-06: EXPIRE WAITLIST OFFERS

def expire_offers(session, now=None):

    now = now or datetime.now()

    new_offers = []

    # Find expired offers
    expired_entries = session.execute(
        select(WaitlistEntry)
        .where(
            WaitlistEntry.status == "offered",
            WaitlistEntry.offer_expires_at <= now
        )
        .with_for_update()
    ).scalars().all()

    for entry in expired_entries:

        offered_slot_id = entry.offered_slot_id

        # Reset expired entry
        entry.status = "waiting"
        entry.offer_expires_at = None
        entry.offered_slot_id = None

        if not offered_slot_id:
            continue

        # Find and lock offered slot
        slot = session.execute(
            select(Slot)
            .where(Slot.slot_id == offered_slot_id)
            .with_for_update()
        ).scalar_one_or_none()

        if not slot:
            continue

        # Offer slot to next eligible patient
        if slot.status == "offered":

            slot.status = "open"

            next_entry = offer_reopened_slot(
                session,
                slot,
                now,
                exclude_entry_id=entry.entry_id
            )

            if next_entry:
                new_offers.append(next_entry)

        # Record expiration in audit log
        session.add(
            AuditLog(
                actor="system",
                action="offer_expired",
                entity="waitlist",
                entity_id=entry.entry_id,
                at=now,
                detail={
                    "slot_id": offered_slot_id
                }
            )
        )

    return new_offers


# CONVERT WAITLIST ENTRY INTO JSON

def waitlist_to_dict(entry):

    return {
        "entry_id": entry.entry_id,
        "patient_id": entry.patient_id,
        "provider_id": entry.provider_id,
        "preferred_from": (
            entry.preferred_from.isoformat()
            if entry.preferred_from else None
        ),
        "preferred_to": (
            entry.preferred_to.isoformat()
            if entry.preferred_to else None
        ),
        "priority": entry.priority,
        "status": entry.status,
        "offer_expires_at": (
            entry.offer_expires_at.isoformat()
            if entry.offer_expires_at else None
        ),
        "created_at": (
            entry.created_at.isoformat()
            if entry.created_at else None
        ),
        "offered_slot_id": entry.offered_slot_id
    }


# CREATE WAITLIST ENTRY

@waitlist_bp.route('', methods=['POST'])
def create_waitlist_entry():

    data = request.get_json(silent=True) or {}

    patient_id = data.get("patient_id")
    provider_id = data.get("provider_id")
    preferred_from = data.get("preferred_from")
    preferred_to = data.get("preferred_to")
    priority = data.get("priority", 2)

    if not all([
        patient_id,
        provider_id,
        preferred_from,
        preferred_to
    ]):
        return jsonify({
            "error": "patient_id, provider_id, preferred_from and preferred_to are required"
        }), 400

    if priority not in [1, 2]:
        return jsonify({
            "error": "Priority must be 1 (urgent) or 2 (standard)"
        }), 422

    try:
        preferred_from = datetime.fromisoformat(preferred_from)
        preferred_to = datetime.fromisoformat(preferred_to)

    except (ValueError, TypeError):
        return jsonify({
            "error": "Invalid date format. Use ISO format."
        }), 400

    if preferred_from >= preferred_to:
        return jsonify({
            "error": "Preferred date range is invalid"
        }), 422

    session = SessionLocal()

    try:
        patient = session.query(Patient).filter_by(
            patient_id=patient_id
        ).first()

        if not patient:
            return jsonify({
                "error": "Patient not found"
            }), 404

        provider = session.query(Provider).filter_by(
            provider_id=provider_id
        ).first()

        if not provider:
            return jsonify({
                "error": "Provider not found"
            }), 404

        entry = WaitlistEntry(
            entry_id=str(uuid4()),
            patient_id=patient_id,
            provider_id=provider_id,
            preferred_from=preferred_from,
            preferred_to=preferred_to,
            priority=priority,
            status="waiting",
            offer_expires_at=None,
            created_at=datetime.now(),
            offered_slot_id=None
        )

        session.add(entry)
        session.commit()
        session.refresh(entry)

        return jsonify({
            "message": "Patient added to waitlist successfully",
            "waitlist_entry": waitlist_to_dict(entry)
        }), 201

    except IntegrityError:
        session.rollback()
        return jsonify({
            "error": "Waitlist entry creation conflict"
        }), 409

    except SQLAlchemyError:
        session.rollback()
        return jsonify({
            "error": "Database error"
        }), 500

    finally:
        session.close()


# GET ALL WAITLIST ENTRIES

@waitlist_bp.route('', methods=['GET'])
def list_waitlist_entries():

    session = SessionLocal()

    try:
        entries = session.query(WaitlistEntry).order_by(
            WaitlistEntry.created_at.asc()
        ).all()

        return jsonify({
            "data": [
                waitlist_to_dict(entry) for entry in entries
            ],
            "total": len(entries)
        }), 200

    except SQLAlchemyError:
        return jsonify({
            "error": "Database error"
        }), 500

    finally:
        session.close()


# GET WAITLIST ENTRY BY ID

@waitlist_bp.route('/<string:entry_id>', methods=['GET'])
def get_waitlist_entry(entry_id):

    session = SessionLocal()

    try:
        entry = session.query(WaitlistEntry).filter_by(
            entry_id=entry_id
        ).first()

        if not entry:
            return jsonify({
                "error": "Waitlist entry not found"
            }), 404

        return jsonify({
            "waitlist_entry": waitlist_to_dict(entry)
        }), 200

    except SQLAlchemyError:
        return jsonify({
            "error": "Database error"
        }), 500

    finally:
        session.close()


# UPDATE WAITLIST ENTRY

@waitlist_bp.route('/<string:entry_id>', methods=['PUT'])
def update_waitlist_entry(entry_id):

    data = request.get_json(silent=True) or {}

    session = SessionLocal()

    try:
        entry = session.query(WaitlistEntry).filter_by(
            entry_id=entry_id
        ).first()

        if not entry:
            return jsonify({
                "error": "Waitlist entry not found"
            }), 404

        if entry.status != "waiting":
            return jsonify({
                "error": "Only waiting entries can be updated"
            }), 409

        if "preferred_from" in data:
            entry.preferred_from = datetime.fromisoformat(
                data["preferred_from"]
            )

        if "preferred_to" in data:
            entry.preferred_to = datetime.fromisoformat(
                data["preferred_to"]
            )

        if "priority" in data:

            if data["priority"] not in [1, 2]:
                return jsonify({
                    "error": "Priority must be 1 or 2"
                }), 422

            entry.priority = data["priority"]

        if (
            entry.preferred_from
            and entry.preferred_to
            and entry.preferred_from >= entry.preferred_to
        ):
            return jsonify({
                "error": "Preferred date range is invalid"
            }), 422

        session.commit()
        session.refresh(entry)

        return jsonify({
            "message": "Waitlist entry updated successfully",
            "waitlist_entry": waitlist_to_dict(entry)
        }), 200

    except (ValueError, TypeError):
        session.rollback()
        return jsonify({
            "error": "Invalid date format. Use ISO format."
        }), 400

    except SQLAlchemyError:
        session.rollback()
        return jsonify({
            "error": "Database error"
        }), 500

    finally:
        session.close()


# DELETE WAITLIST ENTRY

@waitlist_bp.route('/<string:entry_id>', methods=['DELETE'])
def delete_waitlist_entry(entry_id):

    session = SessionLocal()

    try:
        entry = session.query(WaitlistEntry).filter_by(
            entry_id=entry_id
        ).first()

        if not entry:
            return jsonify({
                "error": "Waitlist entry not found"
            }), 404

        session.delete(entry)
        session.commit()

        return jsonify({
            "message": "Waitlist entry deleted successfully"
        }), 200

    except SQLAlchemyError:
        session.rollback()
        return jsonify({
            "error": "Database error"
        }), 500

    finally:
        session.close()


# F-06: ACCEPT WAITLIST OFFER

@waitlist_bp.route('/<string:entry_id>/accept', methods=['POST'])
def accept_waitlist_offer(entry_id):

    data = request.get_json(silent=True) or {}

    slot_id = data.get("slot_id")

    if not slot_id:
        return jsonify({
            "error": "slot_id is required"
        }), 400

    session = SessionLocal()

    try:
        # Find and lock waitlist entry
        entry = session.execute(
            select(WaitlistEntry)
            .where(WaitlistEntry.entry_id == entry_id)
            .with_for_update()
        ).scalar_one_or_none()

        if not entry:
            return jsonify({
                "error": "Waitlist entry not found"
            }), 404

        # Verify offer status and slot
        if (
            entry.status != "offered"
            or entry.offered_slot_id != slot_id
        ):
            return jsonify({
                "error": "No valid offer exists for this slot"
            }), 409

        current_time = datetime.now()

        # Check offer expiry
        if (
            not entry.offer_expires_at
            or current_time >= entry.offer_expires_at
        ):
            return jsonify({
                "error": "Waitlist offer has expired"
            }), 409

        # Lock offered slot
        slot = session.execute(
            select(Slot)
            .where(Slot.slot_id == slot_id)
            .with_for_update()
        ).scalar_one_or_none()

        if not slot:
            return jsonify({
                "error": "Slot not found"
            }), 404

        if slot.status != "offered":
            return jsonify({
                "error": "Slot is no longer available"
            }), 409

        # Create appointment
        appointment = Appointment(
            appt_id=str(uuid4()),
            patient_id=entry.patient_id,
            slot_id=slot_id,
            type="new",
            status="booked",
            channel="portal",
            created_at=current_time,
            cancelled_reason=None,
            idempotency_key=f"waitlist-{entry_id}-{slot_id}"
        )

        # Update slot and waitlist status
        slot.status = "booked"
        entry.status = "booked"

        session.add(appointment)

        # Record acceptance in audit log
        session.add(
            AuditLog(
                actor="patient",
                action="accept",
                entity="waitlist",
                entity_id=entry_id,
                at=current_time,
                detail={
                    "slot_id": slot_id,
                    "appointment_id": appointment.appt_id
                }
            )
        )

        session.commit()
        session.refresh(appointment)

        return jsonify({
            "message": "Waitlist offer accepted successfully",
            "appointment": {
                "appt_id": appointment.appt_id,
                "patient_id": appointment.patient_id,
                "slot_id": appointment.slot_id,
                "type": appointment.type,
                "status": appointment.status,
                "channel": appointment.channel,
                "created_at": appointment.created_at.isoformat()
            }
        }), 201

    except IntegrityError:
        session.rollback()
        return jsonify({
            "error": "Appointment booking conflict"
        }), 409

    except SQLAlchemyError:
        session.rollback()
        return jsonify({
            "error": "Database error"
        }), 500

    finally:
        session.close()