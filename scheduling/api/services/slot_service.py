
from datetime import datetime
from sqlalchemy import select

from database.connection import SessionLocal
from models.sprint2_models import Slot, Provider


def list_slots():
    with SessionLocal() as db:
        slots = db.scalars(select(Slot)).all()

        return [
            {
                "slot_id": s.slot_id,
                "provider_id": s.provider_id,
                "start_at": str(s.start_at),
                "end_at": str(s.end_at),
                "status": s.status
            }
            for s in slots
        ]


def list_available_slots():
    with SessionLocal() as db:
        slots = db.scalars(
            select(Slot).where(Slot.status == "open")
        ).all()

        return [
            {
                "slot_id": s.slot_id,
                "provider_id": s.provider_id,
                "start_at": str(s.start_at),
                "end_at": str(s.end_at),
                "status": s.status
            }
            for s in slots
        ]


def get_slot(slot_id):
    with SessionLocal() as db:
        s = db.get(Slot, slot_id)

        if not s:
            return None

        return {
            "slot_id": s.slot_id,
            "provider_id": s.provider_id,
            "start_at": str(s.start_at),
            "end_at": str(s.end_at),
            "status": s.status
        }


def create_slot(data):
    try:
        start_at = datetime.fromisoformat(data["start_at"])
        end_at = datetime.fromisoformat(data["end_at"])
    except (ValueError, TypeError):
        return {"error": "Invalid datetime format"}, 400

    if end_at <= start_at:
        return {"error": "end_at must be after start_at"}, 400

    with SessionLocal.begin() as db:
        if db.get(Slot, data["slot_id"]):
            return {"error": "Slot ID already exists"}, 409

        provider = db.get(Provider, data["provider_id"])

        if not provider:
            return {"error": "Provider not found"}, 404

        slot = Slot(
            slot_id=data["slot_id"],
            provider_id=data["provider_id"],
            start_at=start_at,
            end_at=end_at,
            status="open"
        )

        db.add(slot)

    return {"message": "Slot created successfully"}, 201
