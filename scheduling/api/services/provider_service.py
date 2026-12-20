
from sqlalchemy import select

from database.connection import SessionLocal
from models.sprint2_models import Provider


def list_providers():
    with SessionLocal() as db:
        providers = db.scalars(select(Provider)).all()

        return [
            {
                "provider_id": p.provider_id,
                "name": p.name,
                "speciality": p.speciality,
                "clinic_id": p.clinic_id,
                "active": p.active
            }
            for p in providers
        ]


def get_provider(provider_id):
    with SessionLocal() as db:
        p = db.get(Provider, provider_id)

        if not p:
            return None

        return {
            "provider_id": p.provider_id,
            "name": p.name,
            "speciality": p.speciality,
            "clinic_id": p.clinic_id,
            "active": p.active
        }


def create_provider(data):
    with SessionLocal.begin() as db:
        if db.get(Provider, data["provider_id"]):
            return {"error": "Provider ID already exists"}, 409

        provider = Provider(
            provider_id=data["provider_id"],
            name=data["name"],
            speciality=data.get("speciality"),
            clinic_id=data.get("clinic_id"),
            active=data.get("active", True)
        )

        db.add(provider)

    return {"message": "Provider created successfully"}, 201


def update_provider(provider_id, data):
    with SessionLocal.begin() as db:
        p = db.get(Provider, provider_id)

        if not p:
            return {"error": "Provider not found"}, 404

        p.name = data.get("name", p.name)
        p.speciality = data.get("speciality", p.speciality)
        p.clinic_id = data.get("clinic_id", p.clinic_id)
        p.active = data.get("active", p.active)

    return {"message": "Provider updated successfully"}, 200
