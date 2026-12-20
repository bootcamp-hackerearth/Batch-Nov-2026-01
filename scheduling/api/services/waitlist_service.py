
from datetime import date
from sqlalchemy import select

from database.connection import SessionLocal
from models.sprint2_models import (
    WaitlistEntry, Patient, Provider
)


def list_waitlist():
    with SessionLocal() as db:
        entries = db.scalars(select(WaitlistEntry)).all()

        return [
            {
                "entry_id": e.entry_id,
                "patient_id": e.patient_id,
                "provider_id": e.provider_id,
                "preferred_date": (
                    str(e.preferred_date)
                    if e.preferred_date else None
                ),
                "status": e.status
            }
            for e in entries
        ]


def get_waitlist_entry(entry_id):
    with SessionLocal() as db:
        e = db.get(WaitlistEntry, entry_id)

        if not e:
            return None

        return {
            "entry_id": e.entry_id,
            "patient_id": e.patient_id,
            "provider_id": e.provider_id,
            "preferred_date": (
                str(e.preferred_date)
                if e.preferred_date else None
            ),
            "status": e.status
        }


def create_waitlist_entry(data):
    preferred_date = data.get("preferred_date")

    if preferred_date:
        try:
            preferred_date = date.fromisoformat(preferred_date)
        except ValueError:
            return {"error": "Invalid date format. Use YYYY-MM-DD"}, 400

    with SessionLocal.begin() as db:
        if db.get(WaitlistEntry, data["entry_id"]):
            return {"error": "Entry ID already exists"}, 409

        if not db.get(Patient, data["patient_id"]):
            return {"error": "Patient not found"}, 404

        if not db.get(Provider, data["provider_id"]):
            return {"error": "Provider not found"}, 404

        entry = WaitlistEntry(
            entry_id=data["entry_id"],
            patient_id=data["patient_id"],
            provider_id=data["provider_id"],
            preferred_date=preferred_date,
            status="waiting"
        )

        db.add(entry)

    return {"message": "Waitlist entry created successfully"}, 201


def update_waitlist_status(entry_id, status):
    allowed_statuses = [
        "waiting", "notified", "booked", "cancelled"
    ]

    if status not in allowed_statuses:
        return {"error": "Invalid waitlist status"}, 400

    with SessionLocal.begin() as db:
        entry = db.get(WaitlistEntry, entry_id)

        if not entry:
            return {"error": "Waitlist entry not found"}, 404

        entry.status = status

    return {"message": "Waitlist status updated successfully"}, 200
