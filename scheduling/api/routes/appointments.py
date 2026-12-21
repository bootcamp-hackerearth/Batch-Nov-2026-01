from datetime import datetime, timedelta
from uuid import uuid4

from flask import Blueprint, request, jsonify
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from scheduling.api.routes.waitlist import offer_reopened_slot
from scheduling.database.connection import SessionLocal
from scheduling.database.models import Patient, Slot, Appointment, Reminder
from scheduling.domain.booking import (
    APPOINTMENT_TYPES,
    APPOINTMENT_CHANNELS,
    CANCELLATION_CUTOFF_HOURS,
    validate_slot_for_booking,
    SlotUnavailableError
)


appointment_bp = Blueprint('appointments', __name__)


@appointment_bp.before_request
def log_appointment_request():
    print(f'{request.method} {request.path}')
def create_appointment_reminders(session, appointment, patient, slot):
    """Create email and SMS reminders based on patient consent."""

    appointment_at = slot.start_at

    if not appointment_at:
        return

    reminder_at = appointment_at - timedelta(hours=24)
    current_time = datetime.now()

    # If the appointment is less than 24 hours away,
    # schedule the reminder immediately.
    if reminder_at < current_time:
        reminder_at = current_time

    if patient.consent_email and patient.email:
        email_reminder = Reminder(
            reminder_id=str(uuid4()),
            appt_id=appointment.appt_id,
            channel="email",
            recipient_email=patient.email,
            scheduled_at=reminder_at,
            appointment_at=appointment_at,
            status="queued",
            attempts=0
        )

        session.add(email_reminder)

    if patient.consent_sms and patient.mobile_e164:
        sms_reminder = Reminder(
            reminder_id=str(uuid4()),
            appt_id=appointment.appt_id,
            channel="sms",
            recipient_email=None,
            scheduled_at=reminder_at,
            appointment_at=appointment_at,
            status="queued",
            attempts=0
        )

        session.add(sms_reminder)

def appointment_to_dict(appointment):
    return {
        "appt_id": appointment.appt_id,
        "patient_id": appointment.patient_id,
        "slot_id": appointment.slot_id,
        "type": appointment.type,
        "status": appointment.status,
        "channel": appointment.channel,
        "created_at": (
            appointment.created_at.isoformat()
            if appointment.created_at else None
        ),
        "cancelled_reason": appointment.cancelled_reason
    }


# CREATE APPOINTMENT
@appointment_bp.route('', methods=['POST'])
def create_appointment():

    data = request.get_json(silent=True) or {}

    if not data:
        return jsonify({"error": "Request body is required"}), 400

    patient_id = data.get("patient_id")
    slot_id = data.get("slot_id")
    appointment_type = data.get("type")
    channel = data.get("channel")
    idempotency_key = request.headers.get("Idempotency-Key")

    if not all([
        patient_id,
        slot_id,
        appointment_type,
        channel,
        idempotency_key
    ]):
        return jsonify({
            "error": "patient_id, slot_id, type, channel and Idempotency-Key are required"
        }), 400

    if appointment_type not in APPOINTMENT_TYPES.values():
        return jsonify({"error": "Invalid appointment type"}), 400

    if channel not in APPOINTMENT_CHANNELS.values():
        return jsonify({"error": "Invalid booking channel"}), 400

    session = SessionLocal()

    try:
        # Check duplicate request
        existing_appointment = session.query(Appointment).filter_by(
            idempotency_key=idempotency_key
        ).first()

        if existing_appointment:
            return jsonify({
                "message": "Appointment already created",
                "appointment": appointment_to_dict(existing_appointment)
            }), 200

        # Check patient
        patient = session.query(Patient).filter_by(
            patient_id=patient_id
        ).first()

        if not patient:
            return jsonify({"error": "Patient not found"}), 404

        # Lock slot to prevent double booking
        slot = session.execute(
            select(Slot)
            .where(Slot.slot_id == slot_id)
            .with_for_update()
        ).scalar_one_or_none()

        if not slot:
            return jsonify({"error": "Slot not found"}), 404

        # Validate booking rules
        validate_slot_for_booking(slot)

        # Create appointment
        appointment = Appointment(
            appt_id=str(uuid4()),
            patient_id=patient_id,
            slot_id=slot_id,
            type=appointment_type,
            status="booked",
            channel=channel,
            created_at=datetime.now(),
            cancelled_reason=None,
            idempotency_key=idempotency_key
        )


        # Update slot status
        slot.status = "booked"

        # Add appointment
        session.add(appointment)

        # Create reminders based on patient consent
        create_appointment_reminders(
            session,
            appointment,
            patient,
            slot
        )

        # Save appointment and reminders together
        session.commit()
        session.refresh(appointment)

        return jsonify({
            "message": "Appointment booked successfully",
            "appointment": appointment_to_dict(appointment)
        }), 201

    except SlotUnavailableError as e:
        session.rollback()
        return jsonify({"error": str(e)}), 409

    except ValueError as e:
        session.rollback()
        return jsonify({"error": str(e)}), 400

    except IntegrityError:
        session.rollback()
        return jsonify({
            "error": "Booking conflict or duplicate idempotency key"
        }), 409

    except SQLAlchemyError:
        session.rollback()
        return jsonify({"error": "Database error"}), 500

    finally:
        session.close()


# GET ALL APPOINTMENTS
@appointment_bp.route('', methods=['GET'])
def list_appointment():

    patient_id = request.args.get('patient')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)

    if page < 1 or per_page < 1 or per_page > 100:
        return jsonify({"error": "Invalid pagination parameters"}), 400

    session = SessionLocal()

    try:
        query = session.query(Appointment)

        if patient_id:
            query = query.filter(
                Appointment.patient_id == patient_id
            )

        total = query.count()

        appointments = (
            query.order_by(Appointment.created_at.desc())
            .offset((page - 1) * per_page)
            .limit(per_page)
            .all()
        )

        return jsonify({
            "data": [
                appointment_to_dict(a) for a in appointments
            ],
            "pagination": {
                "page": page,
                "per_page": per_page,
                "total": total,
                "total_pages": (total + per_page - 1) // per_page
            }
        }), 200

    except SQLAlchemyError:
        return jsonify({"error": "Database error"}), 500

    finally:
        session.close()


# GET APPOINTMENT BY ID
@appointment_bp.route('/<string:appointment_id>', methods=['GET'])
def get_appointments(appointment_id):

    session = SessionLocal()

    try:
        appointment = session.query(Appointment).filter_by(
            appt_id=appointment_id
        ).first()

        if not appointment:
            return jsonify({"error": "Appointment not found"}), 404

        return jsonify({
            "appointment": appointment_to_dict(appointment)
        }), 200

    except SQLAlchemyError:
        return jsonify({"error": "Database error"}), 500

    finally:
        session.close()


# CANCEL APPOINTMENT
@appointment_bp.route('/<string:appointment_id>', methods=['DELETE'])
def cancel_appointment(appointment_id):

    data = request.get_json(silent=True) or {}

    patient_id = data.get("patient_id")
    cancelled_reason = data.get("cancelled_reason")

    if cancelled_reason and len(cancelled_reason) > 100:
        return jsonify({
            "error": "Cancellation reason cannot exceed 100 characters"
        }), 400

    if not patient_id:
        return jsonify({
            "error": "patient_id is required"
        }), 400

    session = SessionLocal()

    try:
        # Find appointment
        appointment = session.execute(
            select(Appointment)
            .where(Appointment.appt_id == appointment_id)
            .with_for_update()
        ).scalar_one_or_none()

        if not appointment:
            return jsonify({
                "error": "Appointment not found"
            }), 404

        # Verify patient ownership
        if appointment.patient_id != patient_id:
            return jsonify({
                "error": "This appointment does not belong to this patient"
            }), 403

        # Check appointment status
        if appointment.status != "booked":
            return jsonify({
                "error": "Only booked appointments can be cancelled"
            }), 409

        # Find and lock associated slot
        slot = session.execute(
            select(Slot)
            .where(Slot.slot_id == appointment.slot_id)
            .with_for_update()
        ).scalar_one_or_none()

        if not slot:
            return jsonify({
                "error": "Associated slot not found"
            }), 404

        if not slot.start_at:
            return jsonify({
                "error": "Slot start time is missing"
            }), 400

        # Check cancellation cutoff
        current_time = datetime.now()

        cancellation_deadline = (
            slot.start_at -
            timedelta(hours=CANCELLATION_CUTOFF_HOURS)
        )

        if current_time >= cancellation_deadline:
            return jsonify({
                "error": "Appointments cannot be cancelled within 2 hours of the appointment"
            }), 400

        # Cancel pending reminders for this appointment
        session.query(Reminder).filter(
            Reminder.appt_id == appointment_id,
            Reminder.status == "queued"
        ).update(
            {"status": "cancelled"},
            synchronize_session=False
        )

        # Reopen slot
        slot.status = "open"

        # Offer reopened slot to the waitlist
        offer_reopened_slot(
            session,
            slot,
            current_time
        )

        session.commit()

        return jsonify({
            "message": "Appointment cancelled successfully",
            "appointment": appointment_to_dict(appointment)
        }), 200

    except SQLAlchemyError:
        session.rollback()
        return jsonify({
            "error": "Database error"
        }), 500

    finally:
        session.close()


# RESCHEDULE APPOINTMENT
@appointment_bp.route('/<string:appointment_id>', methods=['PUT'])
def reschedule_appointment(appointment_id):

    data = request.get_json(silent=True) or {}

    if not data:
        return jsonify({
            "error": "Request body is required"
        }), 400

    patient_id = data.get("patient_id")
    new_slot_id = data.get("new_slot_id")

    if not patient_id or not new_slot_id:
        return jsonify({
            "error": "patient_id and new_slot_id are required"
        }), 400

    session = SessionLocal()

    try:
        # Find and lock existing appointment
        appointment = session.execute(
            select(Appointment)
            .where(Appointment.appt_id == appointment_id)
            .with_for_update()
        ).scalar_one_or_none()

        if not appointment:
            return jsonify({
                "error": "Appointment not found"
            }), 404

        # Verify patient ownership
        if appointment.patient_id != patient_id:
            return jsonify({
                "error": "This appointment does not belong to this patient"
            }), 403

        # Check appointment status
        if appointment.status != "booked":
            return jsonify({
                "error": "Only booked appointments can be rescheduled"
            }), 409

        old_slot_id = appointment.slot_id

        if not old_slot_id:
            return jsonify({
                "error": "Existing appointment has no associated slot"
            }), 400

        if new_slot_id == old_slot_id:
            return jsonify({
                "error": "New slot must be different from the current slot"
            }), 400

        # Lock both slots in a consistent order
        slots = session.execute(
            select(Slot)
            .where(Slot.slot_id.in_([old_slot_id, new_slot_id]))
            .order_by(Slot.slot_id)
            .with_for_update()
        ).scalars().all()

        slots_by_id = {
            slot.slot_id: slot for slot in slots
        }

        old_slot = slots_by_id.get(old_slot_id)
        new_slot = slots_by_id.get(new_slot_id)

        if not old_slot:
            return jsonify({
                "error": "Existing appointment slot not found"
            }), 404

        if not new_slot:
            return jsonify({
                "error": "New slot not found"
            }), 404

        if not new_slot.start_at:
            return jsonify({
                "error": "New slot start time is missing"
            }), 400

        if not old_slot.start_at:
            return jsonify({
                "error": "Existing slot start time is missing"
            }), 400

        # Check cancellation cutoff
        current_time = datetime.now()

        cancellation_deadline = (
            old_slot.start_at -
            timedelta(hours=CANCELLATION_CUTOFF_HOURS)
        )

        if current_time >= cancellation_deadline:
            return jsonify({
                "error": "Appointments cannot be rescheduled within 2 hours of the appointment"
            }), 400

        # Validate new slot using existing booking rules
        validate_slot_for_booking(new_slot)

        # Reopen old slot
        old_slot.status = "open"

        # Offer reopened slot to the waitlist
        offer_reopened_slot(
            session,
            old_slot,
            current_time
        )

        # Mark new slot as booked
        new_slot.status = "booked"

        # Update appointment with new slot
        appointment.slot_id = new_slot_id

        # Cancel old pending reminders
        session.query(Reminder).filter(
            Reminder.appt_id == appointment_id,
            Reminder.status == "queued"
        ).update(
            {"status": "cancelled"},
            synchronize_session=False
        )

        # Retrieve patient
        patient = session.query(Patient).filter_by(
            patient_id=appointment.patient_id
        ).first()

        if patient:
            # Create reminders for the new appointment time
            create_appointment_reminders(
                session,
                appointment,
                patient,
                new_slot
            )

        session.commit()
        session.refresh(appointment)

        return jsonify({
            "message": "Appointment rescheduled successfully",
            "appointment": appointment_to_dict(appointment)
        }), 200

    except SlotUnavailableError as e:
        session.rollback()
        return jsonify({
            "error": str(e)
        }), 409

    except ValueError as e:
        session.rollback()
        return jsonify({
            "error": str(e)
        }), 400

    except IntegrityError:
        session.rollback()
        return jsonify({
            "error": "Rescheduling conflict"
        }), 409

    except SQLAlchemyError:
        session.rollback()
        return jsonify({
            "error": "Database error"
        }), 500

    finally:
        session.close()