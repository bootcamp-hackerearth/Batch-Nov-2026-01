from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from scheduling.api.models.slot import Slot


class SlotService:
    def __init__(self, session: Session):
        self.session = session

    def create(self, slot: Slot) -> Slot:
        self.session.add(slot)
        self.session.commit()
        self.session.refresh(slot)
        return slot

    def get(self, slot_id: str) -> Slot | None:
        return self.session.get(Slot, slot_id)

    def get_locked(self, slot_id: str) -> Slot | None:
        return self.session.scalar(
            select(Slot).where(Slot.slot_id == slot_id).with_for_update()
        )

    def list(
        self,
        provider_id: str | None = None,
        start_from: datetime | None = None,
        end_to: datetime | None = None,
        open_only: bool = True,
    ) -> list[Slot]:
        statement = select(Slot).order_by(Slot.start_at)
        if open_only:
            statement = statement.where(Slot.status == "open")
        if provider_id:
            statement = statement.where(Slot.provider_id == provider_id)
        if start_from:
            statement = statement.where(Slot.start_at >= start_from)
        if end_to:
            statement = statement.where(Slot.start_at < end_to)
        return list(self.session.scalars(statement))

    def update(self, slot_id: str, **values) -> Slot | None:
        slot = self.get(slot_id)
        if slot is None:
            return None
        for key, value in values.items():
            if hasattr(slot, key):
                setattr(slot, key, value)
        self.session.commit()
        self.session.refresh(slot)
        return slot

    def delete(self, slot_id: str) -> bool:
        slot = self.get(slot_id)
        if slot is None:
            return False
        self.session.delete(slot)
        self.session.commit()
        return True
