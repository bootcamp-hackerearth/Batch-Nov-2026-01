from flask import Blueprint, request, jsonify
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from scheduling.database.connection import SessionLocal
from scheduling.database.models import Patient

patient_bp = Blueprint("patient", __name__)


# 1. Register a new patient
@patient_bp.route("/", methods=["POST"])
def create_patient():

    db = SessionLocal()

    try:
        data = request.get_json()

        if not data:
            return jsonify({
                "status": "error",
                "message": "Request body is required"
            }), 400

        required_fields = ["patient_id", "full_name"]

        for field in required_fields:
            if not data.get(field):
                return jsonify({
                    "status": "error",
                    "message": f"{field} is required"
                }), 400

        patient = Patient(
            patient_id=data["patient_id"],
            mrn=data.get("mrn"),
            full_name=data["full_name"],
            dob=data.get("dob"),
            mobile_e164=data.get("mobile_e164"),
            email=data.get("email"),
            consent_sms=data.get("consent_sms", False),
            consent_email=data.get("consent_email", False),
            no_show_count_12m=data.get("no_show_count_12m", 0)
        )

        db.add(patient)
        db.commit()
        db.refresh(patient)

        return jsonify({
            "status": "success",
            "message": "Patient registered successfully",
            "patient_id": patient.patient_id
        }), 201

    except IntegrityError:
        db.rollback()

        return jsonify({
            "status": "error",
            "message": "Patient ID or MRN already exists"
        }), 409

    except SQLAlchemyError:
        db.rollback()

        return jsonify({
            "status": "error",
            "message": "Database operation failed"
        }), 500

    finally:
        db.close()


# 2. Retrieve all patients
@patient_bp.route("/", methods=["GET"])
def get_all_patients():

    db = SessionLocal()

    try:
        patients = db.query(Patient).all()

        result = []

        for patient in patients:
            result.append({
                "patient_id": patient.patient_id,
                "mrn": patient.mrn,
                "full_name": patient.full_name,
                "dob": patient.dob.isoformat() if patient.dob else None,
                "mobile_e164": patient.mobile_e164,
                "email": patient.email,
                "consent_sms": patient.consent_sms,
                "consent_email": patient.consent_email,
                "no_show_count_12m": patient.no_show_count_12m
            })

        return jsonify({
            "status": "success",
            "count": len(result),
            "patients": result
        }), 200

    finally:
        db.close()


# 3. Retrieve patient by ID
@patient_bp.route("/<string:patient_id>", methods=["GET"])
def get_patient(patient_id):

    db = SessionLocal()

    try:
        patient = db.get(Patient, patient_id)

        if not patient:
            return jsonify({
                "status": "error",
                "message": "Patient not found"
            }), 404

        return jsonify({
            "status": "success",
            "patient": {
                "patient_id": patient.patient_id,
                "mrn": patient.mrn,
                "full_name": patient.full_name,
                "dob": patient.dob.isoformat() if patient.dob else None,
                "mobile_e164": patient.mobile_e164,
                "email": patient.email,
                "consent_sms": patient.consent_sms,
                "consent_email": patient.consent_email,
                "no_show_count_12m": patient.no_show_count_12m
            }
        }), 200

    finally:
        db.close()


# 4. Update patient
@patient_bp.route("/<string:patient_id>", methods=["PUT"])
def update_patient(patient_id):

    db = SessionLocal()

    try:
        patient = db.get(Patient, patient_id)

        if not patient:
            return jsonify({
                "status": "error",
                "message": "Patient not found"
            }), 404

        data = request.get_json()

        if not data:
            return jsonify({
                "status": "error",
                "message": "Request body is required"
            }), 400

        allowed_fields = [
            "mrn",
            "full_name",
            "dob",
            "mobile_e164",
            "email",
            "consent_sms",
            "consent_email",
            "no_show_count_12m"
        ]

        for field in allowed_fields:
            if field in data:
                setattr(patient, field, data[field])

        db.commit()

        return jsonify({
            "status": "success",
            "message": "Patient updated successfully"
        }), 200

    except IntegrityError:
        db.rollback()

        return jsonify({
            "status": "error",
            "message": "MRN already exists"
        }), 409

    except SQLAlchemyError:
        db.rollback()

        return jsonify({
            "status": "error",
            "message": "Database operation failed"
        }), 500

    finally:
        db.close()


# 5. Delete patient
@patient_bp.route("/<string:patient_id>", methods=["DELETE"])
def delete_patient(patient_id):

    db = SessionLocal()

    try:
        patient = db.get(Patient, patient_id)

        if not patient:
            return jsonify({
                "status": "error",
                "message": "Patient not found"
            }), 404

        db.delete(patient)
        db.commit()

        return jsonify({
            "status": "success",
            "message": "Patient deleted successfully"
        }), 200

    except IntegrityError:
        db.rollback()

        return jsonify({
            "status": "error",
            "message": "Patient cannot be deleted because related records exist"
        }), 409

    except SQLAlchemyError:
        db.rollback()

        return jsonify({
            "status": "error",
            "message": "Database operation failed"
        }), 500

    finally:
        db.close()