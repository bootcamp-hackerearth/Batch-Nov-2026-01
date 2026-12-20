import logging
from datetime import datetime, timedelta

from scheduling.extensions import db
from scheduling.models import AppointmentModel, SlotModel, PatientModel, AuditLogModel

NO_SHOW_GRACE_MINUTES = 15
NO_SHOW_CONFIRM_THRESHOLD = 3

logger = logging.getLogger(__name__)


def mark_no_shows(now=None):
    now = now or datetime.now()
    marked = []

    appointments = db.session.execute(
        db.select(AppointmentModel)
        .join(SlotModel, AppointmentModel.slot_id == SlotModel.slot_id)
        .where(
            AppointmentModel.status == "booked",
            SlotModel.end_at <= now - timedelta(minutes=NO_SHOW_GRACE_MINUTES)
        )
        .with_for_update()
    ).scalars().all()

    for appointment in appointments:
        slot = db.session.get(SlotModel, appointment.slot_id)
        patient = db.session.get(PatientModel, appointment.patient_id)

        if patient is None:
            continue

        appointment.status = "no_show"
        slot.status = "open"

        db.session.add(AuditLogModel(
            actor="system",
            action="no_show",
            entity="appointment",
            entity_id=appointment.appt_id,
            detail={"patient_id": appointment.patient_id}
        ))

        marked.append(appointment.appt_id)
        logger.info("Appointment %s marked as no-show", appointment.appt_id)

    db.session.flush()

    patient_ids = {a.patient_id for a in appointments}

    for patient_id in patient_ids:
        count_no_shows(patient_id, now)

    db.session.commit()
    return marked


def count_no_shows(patient_id, now=None):
    now = now or datetime.now()
    one_year_ago = now - timedelta(days=365)

    patient = db.session.get(PatientModel, patient_id)
    if patient is None:
        raise ValueError("Patient not found")

    count = db.session.execute(
        db.select(db.func.count(AppointmentModel.appt_id))
        .join(SlotModel, AppointmentModel.slot_id == SlotModel.slot_id)
        .where(
            AppointmentModel.patient_id == patient_id,
            AppointmentModel.status == "no_show",
            SlotModel.start_at >= one_year_ago,
            SlotModel.start_at <= now
        )
    ).scalar_one()

    patient.no_show_count_12m = count
    db.session.commit()
    return count


def needs_staff_confirmation(patient_id, now=None):
    return count_no_shows(patient_id, now) >= NO_SHOW_CONFIRM_THRESHOLD


def is_no_show(appt_id):
    appointment = db.session.get(AppointmentModel, appt_id)
    if appointment is None:
        raise ValueError("Appointment not found")

    return appointment.status == "no_show"