
from datetime import date

from database.connection import SessionLocal
from models.sprint2_models import Patient


def list_patients():
    with SessionLocal() as db:
        patients = db.query(Patient).all()

        return [
            {
                "patient_id": p.patient_id,
                "full_name": p.full_name,
                "dob": str(p.dob) if p.dob else None,
                "mobile_e164": p.mobile_e164,
                "email": p.email
            }
            for p in patients
        ]


def get_patient(patient_id):
    with SessionLocal() as db:
        p = db.get(Patient, patient_id)

        if not p:
            return None

        return {
            "patient_id": p.patient_id,
            "full_name": p.full_name,
            "dob": str(p.dob) if p.dob else None,
            "mobile_e164": p.mobile_e164,
            "email": p.email
        }


def create_patient(data):
    with SessionLocal.begin() as db:
        if db.get(Patient, data["patient_id"]):
            return {"error": "Patient ID already exists"}, 409

        dob = data.get("dob")
        if dob:
            try:
                dob = date.fromisoformat(dob)
            except ValueError:
                return {"error": "Invalid DOB format. Use YYYY-MM-DD"}, 400

        patient = Patient(
            patient_id=data["patient_id"],
            full_name=data["full_name"],
            dob=dob,
            mobile_e164=data.get("mobile_e164"),
            email=data.get("email")
        )

        db.add(patient)

    return {"message": "Patient created successfully"}, 201


def update_patient(patient_id, data):
    with SessionLocal.begin() as db:
        patient = db.get(Patient, patient_id)

        if not patient:
            return {"error": "Patient not found"}, 404

        if "full_name" in data:
            patient.full_name = data["full_name"]

        if "dob" in data:
            try:
                patient.dob = (
                    date.fromisoformat(data["dob"])
                    if data["dob"] else None
                )
            except ValueError:
                return {"error": "Invalid DOB format. Use YYYY-MM-DD"}, 400

        if "mobile_e164" in data:
            patient.mobile_e164 = data["mobile_e164"]

        if "email" in data:
            patient.email = data["email"]

    return {"message": "Patient updated successfully"}, 200


def delete_patient(patient_id):
    with SessionLocal.begin() as db:
        patient = db.get(Patient, patient_id)

        if not patient:
            return {"error": "Patient not found"}, 404

        db.delete(patient)

    return {"message": "Patient deleted successfully"}, 200
