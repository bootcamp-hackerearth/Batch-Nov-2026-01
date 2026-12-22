from flask import Blueprint, jsonify, request

from scheduling.api.database import get_session
from scheduling.api.errors import ApiError
from scheduling.api.services.fhir_service import FhirService


fhir_bp = Blueprint("fhir", __name__)


@fhir_bp.get("/R4/Appointment/<appointment_id>")
def get_fhir_appointment(appointment_id):
    session = get_session()
    try:
        resource = FhirService(session).get_appointment(appointment_id)
        if resource is None:
            raise ApiError("Appointment or appointment slot not found", 404)
        return jsonify(resource)
    finally:
        session.close()


@fhir_bp.get("/R4/Slot")
def get_fhir_slots():
    schedule = request.args.get("schedule", "").strip()
    if not schedule:
        raise ApiError("schedule query parameter is required")

    provider_id = schedule.removeprefix("Provider/").strip()
    if not provider_id:
        raise ApiError("schedule must identify a provider")

    session = get_session()
    try:
        bundle = FhirService(session).list_slots(provider_id)
        return jsonify(bundle)
    finally:
        session.close()
