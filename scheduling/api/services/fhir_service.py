from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from scheduling.api.models.appointment import Appointment
from scheduling.api.models.slot import Slot
from scheduling.fhir.fhir import appointment_to_fhir, get_fhir_slots


class FhirService:
    def __init__(self, session: Session):
        self.session = session

    @staticmethod
    def _with_utc(value):
        if isinstance(value, datetime):
            if value.tzinfo is None:
                return value.replace(tzinfo=timezone.utc)
            return value.astimezone(timezone.utc)
        return value

    def get_appointment(self, appointment_id: str):
        appointment = self.session.get(Appointment, appointment_id)
        if appointment is None:
            return None

        slot = self.session.get(Slot, appointment.slot_id)
        if slot is None:
            return None

        appointment_slot = self._normalize_slot(slot)
        return appointment_to_fhir(appointment, appointment_slot)

    def list_slots(self, provider_id: str):
        statement = (
            select(Slot)
            .where(Slot.provider_id == provider_id)
            .order_by(Slot.start_at)
        )
        slots = [self._normalize_slot(slot) for slot in self.session.scalars(statement)]
        return get_fhir_slots(provider_id, slots)

    def create_appointment(self, appointment: Appointment) -> Appointment:
        self.session.add(appointment)
        self.session.commit()
        self.session.refresh(appointment)
        return appointment

    def update_appointment(self, appointment_id: str, **values):
        appointment = self.session.get(Appointment, appointment_id)
        if appointment is None:
            return None
        for key, value in values.items():
            if hasattr(appointment, key):
                setattr(appointment, key, value)
        self.session.commit()
        self.session.refresh(appointment)
        return appointment

    def delete_appointment(self, appointment_id: str) -> bool:
        appointment = self.session.get(Appointment, appointment_id)
        if appointment is None:
            return False
        self.session.delete(appointment)
        self.session.commit()
        return True

    def create_slot(self, slot: Slot) -> Slot:
        self.session.add(slot)
        self.session.commit()
        self.session.refresh(slot)
        return slot

    def update_slot(self, slot_id: str, **values):
        slot = self.session.get(Slot, slot_id)
        if slot is None:
            return None
        for key, value in values.items():
            if hasattr(slot, key):
                setattr(slot, key, value)
        self.session.commit()
        self.session.refresh(slot)
        return slot

    def delete_slot(self, slot_id: str) -> bool:
        slot = self.session.get(Slot, slot_id)
        if slot is None:
            return False
        self.session.delete(slot)
        self.session.commit()
        return True

    def _normalize_slot(self, slot: Slot):
        return {
            "slot_id": slot.slot_id,
            "provider_id": slot.provider_id,
            "start_at": self._with_utc(slot.start_at),
            "end_at": self._with_utc(slot.end_at),
            "status": slot.status,
        }
