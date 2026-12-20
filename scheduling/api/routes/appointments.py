from flask import Blueprint, jsonify, request

from scheduling.api.auth import (
    current_user_id,
    current_user_role,
    role_required,
)
from scheduling.api.errors import ApiError
from scheduling.api.database import get_session
from scheduling.api.services.appointment_service import (
    AppointmentConflict,
    AppointmentService,
)
from scheduling.api.services.patient_service import PatientService
from scheduling.api.services.provider_service import ProviderService
from scheduling.api.serialization import serialize_model


appointment_bp = Blueprint("appointments", __name__)

APPOINTMENT_TYPES = {"new", "follow_up", "procedure"}
APPOINTMENT_CHANNELS = {
    "portal",
    "app",
    "phone",
    "walk_in",
}


def _require_idempotency_key():
    key = request.headers.get("Idempotency-Key", "").strip()
    if not key:
        raise ApiError("Idempotency-Key header is required")
    if len(key) > 128:
        raise ApiError("Idempotency-Key cannot exceed 128 characters")
    return key


def _get_request_patient():
    session = get_session()
    try:
        patient = PatientService(session).get_by_user_id(int(current_user_id()))
        if patient is None:
            raise ApiError("Patient profile not found", 404)
        return patient
    finally:
        session.close()


def _ensure_appointment_access(appointment):
    role = current_user_role()
    if role == "admin":
        return
    if role == "patient":
        patient = _get_request_patient()
        if appointment.patient_id != patient.patient_id:
            raise ApiError("You cannot access another patient's appointment", 403)
        return
    if role == "provider":
        session = get_session()
        try:
            provider = ProviderService(session).get_by_user_id(int(current_user_id()))
        finally:
            session.close()
        if provider is None or appointment.slot.provider_id != provider.provider_id:
            raise ApiError("You cannot access another provider's appointment", 403)
        return
    raise ApiError("You do not have permission to access appointments", 403)


@appointment_bp.get("")
@role_required("admin", "patient", "provider")
def get_appointments():
    role = current_user_role()
    if role == "patient":
        patient = _get_request_patient()
        session = get_session()
        try:
            appointments = AppointmentService(session).list(
                patient_id=patient.patient_id
            )
            return jsonify([serialize_model(row) for row in appointments])
        finally:
            session.close()
    elif role == "provider":
        session = get_session()
        try:
            provider = ProviderService(session).get_by_user_id(int(current_user_id()))
            if provider is None:
                raise ApiError("Provider profile not found", 404)
            appointments = AppointmentService(session).list(
                provider_id=provider.provider_id
            )
            return jsonify([serialize_model(row) for row in appointments])
        finally:
            session.close()
    else:
        session = get_session()
        try:
            appointments = AppointmentService(session).list()
            return jsonify([serialize_model(row) for row in appointments])
        finally:
            session.close()


@appointment_bp.get("/<appointment_id>")
@role_required("admin", "patient", "provider")
def get_appointment_details(appointment_id):
    session = get_session()
    try:
        appointment = AppointmentService(session).get(appointment_id)
        if appointment is None:
            raise ApiError("Appointment not found", 404)
        _ensure_appointment_access(appointment)
        return jsonify(serialize_model(appointment))
    finally:
        session.close()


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
            "channel must be one of: portal, app, phone, walk_in"
        )

    patient = _get_request_patient()
    session = get_session()
    try:
        appointment = AppointmentService(session).create(
            slot_id=slot_id.strip(),
            patient_id=patient.patient_id,
            appointment_type=appointment_type,
            channel=channel,
            idempotency_key=_require_idempotency_key(),
        )
        return jsonify(serialize_model(appointment)), 201
    except AppointmentConflict as error:
        raise ApiError(str(error), 409) from error
    finally:
        session.close()


@appointment_bp.post("/<appointment_id>/cancel")
@role_required("admin", "patient", "provider")
def cancel_existing_appointment(appointment_id):
    session = get_session()
    try:
        appointment = AppointmentService(session).get(appointment_id)
        if appointment is None:
            raise ApiError("Appointment not found", 404)
        _ensure_appointment_access(appointment)
        payload = request.get_json(silent=True) or {}
        reason = payload.get("reason", "patient request")
        if not isinstance(reason, str) or not reason.strip():
            raise ApiError("reason must be a non-empty string")

        try:
            cancelled = AppointmentService(session).cancel(
                appointment_id,
                reason.strip(),
            )
            return jsonify(serialize_model(cancelled))
        except AppointmentConflict as error:
            raise ApiError(str(error), 409) from error
    finally:
        session.close()


@appointment_bp.post("/<appointment_id>/reschedule")
@role_required("patient")
def reschedule_existing_appointment(appointment_id):
    session = get_session()
    try:
        appointment = AppointmentService(session).get(appointment_id)
        if appointment is None:
            raise ApiError("Appointment not found", 404)
        _ensure_appointment_access(appointment)
        payload = request.get_json(silent=True) or {}
        new_slot_id = payload.get("new_slot_id")
        if not isinstance(new_slot_id, str) or not new_slot_id.strip():
            raise ApiError("new_slot_id is required")

        try:
            rescheduled = AppointmentService(session).reschedule(
                appointment_id,
                new_slot_id.strip(),
                _require_idempotency_key(),
            )
            return jsonify(serialize_model(rescheduled)), 201
        except AppointmentConflict as error:
            raise ApiError(str(error), 409) from error
    finally:
        session.close()
