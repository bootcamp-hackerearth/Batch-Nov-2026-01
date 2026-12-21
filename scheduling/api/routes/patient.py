
import re

from flask import Blueprint, request, jsonify
from sqlalchemy import select

from database.connection import SessionLocal
from models.sprint2_models import Patient

patient_bp = Blueprint("patient", __name__)


# Mobile number validation
def validate_mobile(mobile):
    if not mobile or not isinstance(mobile, str):
        return False

    # Accept 10-digit Indian mobile number or +91 followed by 10 digits
    pattern = r"^(?:\+91)?[6-9]\d{9}$"

    return re.fullmatch(pattern, mobile) is not None


# Email validation
def validate_email(email):
    if not email or not isinstance(email, str):
        return False

    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"

    return re.fullmatch(pattern, email) is not None


# GET - Retrieve all patients
@patient_bp.route("/", methods=["GET"])
def list_patients():
    with SessionLocal() as session:
        patients = session.execute(
            select(Patient)
        ).scalars().all()

        return jsonify([
            {
                "patient_id": p.patient_id,
                "full_name": p.full_name,
                "dob": str(p.dob) if p.dob else None,
                "mobile": p.mobile,
                "email": p.email
            }
            for p in patients
        ]), 200


# GET - Retrieve patient by ID
@patient_bp.route("/<string:patient_id>", methods=["GET"])
def get_patient(patient_id):
    with SessionLocal() as session:
        patient = session.get(Patient, patient_id)

        if not patient:
            return jsonify({
                "error": "Patient not found"
            }), 404

        return jsonify({
            "patient_id": patient.patient_id,
            "full_name": patient.full_name,
            "dob": str(patient.dob) if patient.dob else None,
            "mobile": patient.mobile,
            "email": patient.email
        }), 200


# POST - Create patient
@patient_bp.route("/", methods=["POST"])
def create_patient():
    data = request.get_json(silent=True) or {}

    if not data.get("patient_id") or not data.get("full_name"):
        return jsonify({
            "error": "patient_id and full_name are required"
        }), 400

    mobile = data.get("mobile")
    email = data.get("email")

    # Validate mobile number
    if not validate_mobile(mobile):
        return jsonify({
            "error": "Invalid mobile number. Enter a valid 10-digit Indian mobile number with optional +91."
        }), 400

    # Validate email
    if not validate_email(email):
        return jsonify({
            "error": "Invalid email address"
        }), 400

    try:
        with SessionLocal.begin() as session:

            if session.get(Patient, data["patient_id"]):
                return jsonify({
                    "error": "Patient ID already exists"
                }), 409

            patient = Patient(
                patient_id=data["patient_id"],
                full_name=data["full_name"],
                dob=data.get("dob"),
                mobile=mobile,
                email=email
            )

            session.add(patient)

        return jsonify({
            "message": "Patient created successfully"
        }), 201

    except Exception as e:
        print("Create patient error:", e)

        return jsonify({
            "error": "Unable to create patient. Check the supplied data."
        }), 400


# PUT - Update patient
@patient_bp.route("/<string:patient_id>", methods=["PUT"])
def update_patient(patient_id):
    data = request.get_json(silent=True) or {}

    try:
        with SessionLocal.begin() as session:

            patient = session.get(Patient, patient_id)

            if not patient:
                return jsonify({
                    "error": "Patient not found"
                }), 404

            mobile = data.get("mobile", patient.mobile)
            email = data.get("email", patient.email)

            # Validate mobile number
            if not validate_mobile(mobile):
                return jsonify({
                    "error": "Invalid mobile number. Enter a valid 10-digit Indian mobile number with optional +91."
                }), 400

            # Validate email
            if not validate_email(email):
                return jsonify({
                    "error": "Invalid email address"
                }), 400

            patient.full_name = data.get(
                "full_name", patient.full_name
            )
            patient.dob = data.get("dob", patient.dob)
            patient.mobile = mobile
            patient.email = email

        return jsonify({
            "message": "Patient updated successfully"
        }), 200

    except Exception as e:
        print("Update patient error:", e)

        return jsonify({
            "error": "Unable to update patient"
        }), 400


# DELETE - Delete patient
@patient_bp.route("/<string:patient_id>", methods=["DELETE"])
def delete_patient(patient_id):
    try:
        with SessionLocal.begin() as session:

            patient = session.get(Patient, patient_id)

            if not patient:
                return jsonify({
                    "error": "Patient not found"
                }), 404

            session.delete(patient)

        return jsonify({
            "message": "Patient deleted successfully"
        }), 200

    except Exception as e:
        print("Delete patient error:", e)

        return jsonify({
            "error": "Cannot delete patient because related records may exist"
        }), 409
