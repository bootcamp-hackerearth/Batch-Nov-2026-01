from flask import Blueprint, jsonify, request

from scheduling.api.auth import (
    current_user_id,
    current_user_role,
    role_required,
)
from scheduling.api.errors import ApiError
from scheduling.api.repositories import (
    book_appointment,
    cancel_appointment,
    get_appointment,
    get_patient_for_user,
    get_provider_for_user,
    list_appointments,
    reschedule_appointment,
)
from scheduling.api.serialization import serialize_row


appointment_bp = Blueprint("appointments", __name__)

APPOINTMENT_TYPES = {"new", "follow_up", "procedure"}
APPOINTMENT_CHANNELS = {
    "web",
    "mobile_app",
    "call_centre",
    "front_desk",
    "api",
}


def _require_idempotency_key():
    key = request.headers.get("Idempotency-Key", "").strip()
    if not key:
        raise ApiError("Idempotency-Key header is required")
    if len(key) > 128:
        raise ApiError("Idempotency-Key cannot exceed 128 characters")
    return key


def _get_request_patient():
    patient = get_patient_for_user(current_user_id())
    if patient is None or not patient["is_active"]:
        raise ApiError("Active patient profile not found", 404)
    return patient


def _ensure_appointment_access(appointment):
    role = current_user_role()
    if role == "admin":
        return
    if role == "patient":
        patient = _get_request_patient()
        if appointment["patient_id"] != patient["patient_id"]:
            raise ApiError("You cannot access another patient's appointment", 403)
        return
    if role == "provider":
        provider = get_provider_for_user(current_user_id())
        if provider is None or appointment["provider_id"] != provider["provider_id"]:
            raise ApiError("You cannot access another provider's appointment", 403)
        return
    raise ApiError("You do not have permission to access appointments", 403)


@appointment_bp.get("")
@role_required("admin", "patient", "provider")
def get_appointments():
    role = current_user_role()
    if role == "patient":
        patient = _get_request_patient()
        appointments = list_appointments(patient_id=patient["patient_id"])
    elif role == "provider":
        provider = get_provider_for_user(current_user_id())
        if provider is None:
            raise ApiError("Provider profile not found", 404)
        appointments = list_appointments(provider_id=provider["provider_id"])
    else:
        appointments = list_appointments()
    return jsonify([serialize_row(row) for row in appointments])


@appointment_bp.get("/<appointment_id>")
@role_required("admin", "patient", "provider")
def get_appointment_details(appointment_id):
    appointment = get_appointment(appointment_id)
    if appointment is None:
        raise ApiError("Appointment not found", 404)
    _ensure_appointment_access(appointment)
    return jsonify(serialize_row(appointment))


@appointment_bp.post("")
@role_required("patient")
def create_appointment():
    payload = request.get_json(silent=True) or {}
    slot_id = payload.get("slot_id")
    appointment_type = payload.get("type")
    channel = payload.get("channel")

    if not isinstance(slot_id, str) or not slot_id.strip():
        raise ApiError("slot_id is required")
    if appointment_type not in APPOINTMENT_TYPES:
        raise ApiError("type must be one of: new, follow_up, procedure")
    if channel not in APPOINTMENT_CHANNELS:
        raise ApiError(
            "channel must be one of: web, mobile_app, call_centre, front_desk, api"
        )

    patient = _get_request_patient()
    appointment = book_appointment(
        slot_id.strip(),
        patient["patient_id"],
        appointment_type,
        channel,
        _require_idempotency_key(),
        current_user_id(),
    )
    return jsonify(serialize_row(appointment)), 201


@appointment_bp.post("/<appointment_id>/cancel")
@role_required("admin", "patient", "provider")
def cancel_existing_appointment(appointment_id):
    appointment = get_appointment(appointment_id)
    if appointment is None:
        raise ApiError("Appointment not found", 404)
    _ensure_appointment_access(appointment)

    payload = request.get_json(silent=True) or {}
    reason = payload.get("reason", "patient request")
    if not isinstance(reason, str) or not reason.strip():
        raise ApiError("reason must be a non-empty string")

    cancelled = cancel_appointment(
        appointment_id,
        reason.strip(),
        current_user_id(),
    )
    return jsonify(serialize_row(cancelled))


@appointment_bp.post("/<appointment_id>/reschedule")
@role_required("patient")
def reschedule_existing_appointment(appointment_id):
    appointment = get_appointment(appointment_id)
    if appointment is None:
        raise ApiError("Appointment not found", 404)
    _ensure_appointment_access(appointment)

    payload = request.get_json(silent=True) or {}
    new_slot_id = payload.get("new_slot_id")
    if not isinstance(new_slot_id, str) or not new_slot_id.strip():
        raise ApiError("new_slot_id is required")

    rescheduled = reschedule_appointment(
        appointment_id,
        new_slot_id.strip(),
        _require_idempotency_key(),
        current_user_id(),
    )
    return jsonify(serialize_row(rescheduled)), 201
