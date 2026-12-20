from sqlalchemy import select
from sqlalchemy.orm import Session

from scheduling.api.models.waitlist_entry import WaitlistEntry


class WaitlistService:
    def __init__(self, session: Session):
        self.session = session

    def create(self, entry: WaitlistEntry) -> WaitlistEntry:
        self.session.add(entry)
        self.session.commit()
        self.session.refresh(entry)
        return entry

    def get(self, entry_id: str) -> WaitlistEntry | None:
        return self.session.get(WaitlistEntry, entry_id)

    def list(self, patient_id: str | None = None) -> list[WaitlistEntry]:
        statement = select(WaitlistEntry).order_by(
            WaitlistEntry.priority,
            WaitlistEntry.preferred_from,
        )
        if patient_id:
            statement = statement.where(
                WaitlistEntry.patient_id == patient_id
            )
        return list(self.session.scalars(statement))

    def update(self, entry_id: str, **values) -> WaitlistEntry | None:
        entry = self.get(entry_id)
        if entry is None:
            return None
        for key, value in values.items():
            if hasattr(entry, key):
                setattr(entry, key, value)
        self.session.commit()
        self.session.refresh(entry)
        return entry

    def delete(self, entry_id: str) -> bool:
        entry = self.get(entry_id)
        if entry is None:
            return False
        self.session.delete(entry)
        self.session.commit()
        return True
