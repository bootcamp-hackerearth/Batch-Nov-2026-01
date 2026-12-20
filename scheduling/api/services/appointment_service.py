
from datetime import datetime

from database.connection import SessionLocal
from models.sprint2_models import Appointment, Patient, Slot


def book_appointment(data):

    with SessionLocal.begin() as db:

        # Check duplicate appointment ID
        existing = db.get(Appointment, data["appt_id"])

        if existing:
            return {"error": "Appointment ID already exists"}, 409

        # Check patient
        patient = db.get(Patient, data["patient_id"])

        if not patient:
            return {"error": "Patient not found"}, 404

        # Check slot
        slot = db.get(Slot, data["slot_id"])

        if not slot:
            return {"error": "Slot not found"}, 404

        if slot.status != "open":
            return {"error": "Slot is not available"}, 409

        # Create appointment
        appointment = Appointment(
            appt_id=data["appt_id"],
            patient_id=data["patient_id"],
            slot_id=data["slot_id"],
            type=data.get("type", "consultation"),
            status="booked",
            channel=data.get("channel", "web"),
            created_at=datetime.now()
        )

        # Mark slot as booked
        slot.status = "booked"

        db.add(appointment)

    return {
        "message": "Appointment created successfully",
        "appointment_id": data["appt_id"],
        "patient_id": data["patient_id"],
        "slot_id": data["slot_id"],
        "status": "booked"
    }, 201
