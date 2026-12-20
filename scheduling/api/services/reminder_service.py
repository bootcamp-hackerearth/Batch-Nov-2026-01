from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from scheduling.api.models.reminder import Reminder


class ReminderService:
    def __init__(self, session: Session):
        self.session = session

    def create(self, reminder: Reminder) -> Reminder:
        self.session.add(reminder)
        self.session.commit()
        self.session.refresh(reminder)
        return reminder

    def get(self, reminder_id: str) -> Reminder | None:
        return self.session.get(Reminder, reminder_id)

    def list(self, status: str | None = None) -> list[Reminder]:
        statement = select(Reminder).order_by(Reminder.scheduled_at)
        if status:
            statement = statement.where(Reminder.status == status)
        return list(self.session.scalars(statement))

    def list_due(self, now: datetime) -> list[Reminder]:
        statement = (
            select(Reminder)
            .where(Reminder.status == "queued", Reminder.scheduled_at <= now)
            .order_by(Reminder.scheduled_at)
        )
        return list(self.session.scalars(statement))

    def update(self, reminder_id: str, **values) -> Reminder | None:
        reminder = self.get(reminder_id)
        if reminder is None:
            return None
        for key, value in values.items():
            if hasattr(reminder, key):
                setattr(reminder, key, value)
        self.session.commit()
        self.session.refresh(reminder)
        return reminder

    def delete(self, reminder_id: str) -> bool:
        reminder = self.get(reminder_id)
        if reminder is None:
            return False
        self.session.delete(reminder)
        self.session.commit()
        return True
