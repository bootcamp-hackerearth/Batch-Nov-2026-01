from uuid import uuid4

from flask import Blueprint, jsonify, request

from scheduling.api.auth import current_user_id, role_required
from scheduling.api.database import get_session
from scheduling.api.errors import ApiError
from scheduling.api.models.patient import Patient
from scheduling.api.services.app_user_service import AppUserService
from scheduling.api.services.patient_service import PatientService
from scheduling.api.serialization import serialize_model


patient_bp = Blueprint("patients", __name__)


@patient_bp.get("/me")
@role_required("patient")
def get_my_patient_profile():
    session = get_session()
    try:
        patient = PatientService(session).get_by_user_id(int(current_user_id()))
        if patient is None:
            raise ApiError("Patient profile not found", 404)
        return jsonify(serialize_model(patient))
    finally:
        session.close()


@patient_bp.get("")
@role_required("admin")
def list_patients():
    session = get_session()
    try:
        patients = PatientService(session).list()
        return jsonify([serialize_model(patient) for patient in patients])
    finally:
        session.close()


@patient_bp.post("")
@role_required("admin")
def create_patient():
    payload = request.get_json(silent=True) or {}
    required = ("mrn", "full_name", "dob", "mobile_e164")
    if any(not payload.get(field) for field in required):
        raise ApiError("mrn, full_name, dob, and mobile_e164 are required")
    patient = Patient(
        patient_id=str(uuid4()),
        mrn=payload["mrn"],
        full_name=payload["full_name"],
        dob=payload["dob"],
        mobile_e164=payload["mobile_e164"],
        email=payload.get("email"),
        consent_sms=bool(payload.get("consent_sms", False)),
        consent_email=bool(payload.get("consent_email", False)),
        no_show_count_12m=int(payload.get("no_show_count_12m", 0)),
        user_id=payload.get("user_id"),
    )
    session = get_session()
    try:
        created = PatientService(session).create(patient)
        return jsonify(serialize_model(created)), 201
    finally:
        session.close()

@patient_bp.post("/register")
def register_patient():
    payload = request.get_json(silent=True) or {}
    required = ("email", "password", "mrn", "full_name", "dob", "mobile_e164")
    if any(not payload.get(field) for field in required):
        raise ApiError("email, password, mrn, full_name, dob, and mobile_e164 are required")

    session = get_session()

    try:
        with session.begin():
            app_puser = AppUserService(session).create(payload["email"], payload["password"], "patient")

            session.flush()

            new_patient = Patient(
                patient_id=str(uuid4()),
                mrn=payload["mrn"],
                full_name=payload["full_name"],
                dob=payload["dob"],
                mobile_e164=payload["mobile_e164"],
                email=payload.get("email"),
                consent_sms=bool(payload.get("consent_sms", False)),
                consent_email=bool(payload.get("consent_email", False)),
                no_show_count_12m=int(payload.get("no_show_count_12m", 0)),
                user_id=app_puser.user_id
            )
            created = PatientService(session).create(new_patient)


        return jsonify(serialize_model(created)), 201
    except Exception:
        raise
    finally:
        session.close()
    
    

@patient_bp.patch("/<patient_id>")
@role_required("admin", "patient")
def update_patient(patient_id):
    payload = request.get_json(silent=True) or {}
    session = get_session()
    try:
        patient = PatientService(session).update(patient_id, **payload)
        if patient is None:
            raise ApiError("Patient not found", 404)
        return jsonify(serialize_model(patient))
    finally:
        session.close()


@patient_bp.delete("/<patient_id>")
@role_required("admin")
def delete_patient(patient_id):
    session = get_session()
    try:
        if not PatientService(session).delete(patient_id):
            raise ApiError("Patient not found", 404)
        return "", 204
    finally:
        session.close()
