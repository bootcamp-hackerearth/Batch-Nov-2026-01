
from flask import Blueprint, request, jsonify
from sqlalchemy import select

from database.connection import SessionLocal
from models.sprint2_models import Patient

patient_bp = Blueprint("patient", __name__)


@patient_bp.route("/", methods=["GET"])
def list_patients():
    with SessionLocal() as session:
        patients = session.execute(select(Patient)).scalars().all()

        return jsonify([
            {
                "patient_id": p.patient_id,
                "full_name": p.full_name,
                "dob": str(p.dob) if p.dob else None,
                "mobile_e164": p.mobile_e164,
                "email": p.email
            }
            for p in patients
        ]), 200


@patient_bp.route("/<string:patient_id>", methods=["GET"])
def get_patient(patient_id):
    with SessionLocal() as session:
        patient = session.get(Patient, patient_id)

        if not patient:
            return jsonify({"error": "Patient not found"}), 404

        return jsonify({
            "patient_id": patient.patient_id,
            "full_name": patient.full_name,
            "dob": str(patient.dob) if patient.dob else None,
            "mobile_e164": patient.mobile_e164,
            "email": patient.email
        }), 200


@patient_bp.route("/", methods=["POST"])
def create_patient():
    data = request.get_json(silent=True) or {}

    if not data.get("patient_id") or not data.get("full_name"):
        return jsonify({"error": "patient_id and full_name are required"}), 400

    try:
        with SessionLocal.begin() as session:
            if session.get(Patient, data["patient_id"]):
                return jsonify({"error": "Patient ID already exists"}), 409

            patient = Patient(
                patient_id=data["patient_id"],
                full_name=data["full_name"],
                dob=data.get("dob"),
                mobile_e164=data.get("mobile_e164"),
                email=data.get("email")
            )
            session.add(patient)

        return jsonify({"message": "Patient created successfully"}), 201

    except Exception:
        return jsonify({"error": "Unable to create patient. Check the supplied data."}), 400


@patient_bp.route("/<string:patient_id>", methods=["PUT"])
def update_patient(patient_id):
    data = request.get_json(silent=True) or {}

    try:
        with SessionLocal.begin() as session:
            patient = session.get(Patient, patient_id)

            if not patient:
                return jsonify({"error": "Patient not found"}), 404

            patient.full_name = data.get("full_name", patient.full_name)
            patient.dob = data.get("dob", patient.dob)
            patient.mobile_e164 = data.get("mobile_e164", patient.mobile_e164)
            patient.email = data.get("email", patient.email)

        return jsonify({"message": "Patient updated successfully"}), 200

    except Exception:
        return jsonify({"error": "Unable to update patient"}), 400


@patient_bp.route("/<string:patient_id>", methods=["DELETE"])
def delete_patient(patient_id):
    try:
        with SessionLocal.begin() as session:
            patient = session.get(Patient, patient_id)

            if not patient:
                return jsonify({"error": "Patient not found"}), 404

            session.delete(patient)

        return jsonify({"message": "Patient deleted successfully"}), 200

    except Exception:
        return jsonify({
            "error": "Cannot delete patient because related records may exist"
        }), 409
