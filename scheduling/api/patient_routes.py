
from datetime import date
from uuid import uuid4

from flask import Blueprint, request
from sqlalchemy.exc import IntegrityError

from scheduling.extensions import db
from scheduling.models import PatientModel

from scheduling.api.auth_utils import token_required

from scheduling.api.auth_utils import (
    hash_password,
    verify_password,
    generate_token,
)

patient_bp = Blueprint(
    "patients",
    __name__,
    url_prefix="/api/v1/patients"
)


# POST /api/v1/patients
# Register a new patient
@patient_bp.post("")
def register_patient():

    data = request.get_json(silent=True)

    if not data:
        return {"error": "JSON request body is required"}, 400

    required_fields = ["full_name", "dob", "password"]

    for field in required_fields:
        if not data.get(field):
            return {"error": f"{field} is required"}, 400

    try:
        dob = date.fromisoformat(data["dob"])
    except (ValueError, TypeError):
        return {"error": "dob must use YYYY-MM-DD format"}, 400

    patient = PatientModel(
        patient_id=str(uuid4()),
        mrn=data.get("mrn"),
        full_name=data["full_name"].strip(),
        dob=dob,
        mobile_e164=data.get("mobile_e164"),
        email=data.get("email"),
        password_hash=hash_password(data["password"]),
        consent_sms=data.get("consent_sms", False),
        consent_email=data.get("consent_email", False),
        no_show_count_12m=0
    )

    try:
        db.session.add(patient)
        db.session.commit()

        return {
            "message": "Patient registered successfully",
            "patient_id": patient.patient_id
        }, 201

    except IntegrityError:
        db.session.rollback()
        return {"error": "Patient MRN already exists"}, 409

    except Exception:
        db.session.rollback()
        return {"error": "Unable to register patient"}, 500


# GET /api/v1/patients
# Retrieve all patients
@patient_bp.get("")
@token_required
def list_patients():

    stmt = db.select(PatientModel).order_by(
        PatientModel.full_name
    )

    patients = db.session.execute(stmt).scalars().all()

    return {
        "count": len(patients),
        "patients": [
            {
                "patient_id": patient.patient_id,
                "full_name": patient.full_name,
                "dob": patient.dob.isoformat(),
                "mobile_e164": patient.mobile_e164,
                "email": patient.email,
                "consent_sms": patient.consent_sms,
                "consent_email": patient.consent_email,
                "no_show_count_12m": patient.no_show_count_12m
            }
            for patient in patients
        ]
    }, 200


# GET /api/v1/patients/<patient_id>
# Retrieve an individual patient
@patient_bp.get("/<string:patient_id>")
@token_required
def get_patient(patient_id):

    patient = db.session.get(PatientModel, patient_id)

    if patient is None:
        return {"error": "Patient not found"}, 404

    if request.patient_id != patient_id:
        return {"error": "Access denied"}, 403

    return {
        "patient_id": patient.patient_id,
        "full_name": patient.full_name,
        "dob": patient.dob.isoformat(),
        "mobile_e164": patient.mobile_e164,
        "email": patient.email,
        "consent_sms": patient.consent_sms,
        "consent_email": patient.consent_email,
        "no_show_count_12m": patient.no_show_count_12m
    }, 200

    

@patient_bp.delete("/<string:patient_id>")
@token_required
def delete_patient(patient_id):
    patient = db.session.get(PatientModel, patient_id)

    if patient is None:
        return {"error": "Patient not found"}, 404

    if request.patient_id != patient_id:
            return {"error": "Access denied"}, 403

    try:
        db.session.delete(patient)
        db.session.commit()

        return {"message": "Patient deleted successfully"}, 200

    except Exception:
        db.session.rollback()
        return {"error": "Unable to delete patient"}, 500

@patient_bp.post("/login")
def login_patient():
    data = request.get_json(silent=True) or {}

    email = data.get("email", "").strip()
    password = data.get("password", "")

    if not email or not password:
        return {"error": "Email and password are required"}, 400

    patient = db.session.execute(
        db.select(PatientModel).where(PatientModel.email == email)
    ).scalar_one_or_none()

    if patient is None or not patient.password_hash:
        return {"error": "Invalid email or password"}, 401

    if not verify_password(password, patient.password_hash):
        return {"error": "Invalid email or password"}, 401

    token = generate_token(patient.patient_id, "patient")

    return {
        "message": "Login successful",
        "access_token": token,
        "token_type": "Bearer",
        "patient_id": patient.patient_id,
    }, 200


@patient_bp.put("/<string:patient_id>")
def update_patient(patient_id):
    patient = db.session.get(PatientModel, patient_id)

    if patient is None:
        return {"error": "Patient not found"}, 404

    data = request.get_json(silent=True)

    if not data:
        return {"error": "JSON request body is required"}, 400

    try:
        if "full_name" in data:
            patient.full_name = data["full_name"].strip()

        if "dob" in data:
            patient.dob = date.fromisoformat(data["dob"])

        if "mrn" in data:
            patient.mrn = data["mrn"]

        if "mobile_e164" in data:
            patient.mobile_e164 = data["mobile_e164"]

        if "email" in data:
            patient.email = data["email"]

        if "consent_sms" in data:
            patient.consent_sms = data["consent_sms"]

        if "consent_email" in data:
            patient.consent_email = data["consent_email"]

        db.session.commit()

        return {
            "message": "Patient updated successfully",
            "patient_id": patient.patient_id
        }, 200

    except ValueError:
        db.session.rollback()
        return {"error": "Invalid date. Use YYYY-MM-DD"}, 400

    except Exception:
        db.session.rollback()
        return {"error": "Unable to update patient"}, 500
