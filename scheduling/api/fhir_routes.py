
from flask import Blueprint

from scheduling.extensions import db
from scheduling.models import AppointmentModel, SlotModel

from scheduling.fhir.fhir import (
    appointment_to_fhir,
    get_fhir_slots,
)

fhir_bp = Blueprint(
    "fhir",
    __name__,
    url_prefix="/api/v1/fhir"
)


@fhir_bp.get("/appointments/<string:appt_id>")
def get_appointment_resource(appt_id):
    appointment = db.session.get(AppointmentModel, appt_id)

    if appointment is None:
        return {"error": "Appointment not found"}, 404

    slot = db.session.get(SlotModel, appointment.slot_id)

    if slot is None:
        return {"error": "Appointment slot not found"}, 404

    try:
        resource = appointment_to_fhir(appointment, slot)
        return resource, 200
    except ValueError as e:
        return {"error": str(e)}, 400


@fhir_bp.get("/providers/<string:provider_id>/slots")
def get_provider_slot_resources(provider_id):
    slots = db.session.execute(
        db.select(SlotModel).where(
            SlotModel.provider_id == provider_id
        )
    ).scalars().all()

    try:
        bundle = get_fhir_slots(provider_id, slots)
        return bundle, 200
    except ValueError as e:
        return {"error": str(e)}, 400
