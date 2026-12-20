from sqlalchemy import select
from sqlalchemy.orm import Session

from scheduling.api.models.audit_log import AuditLog


class AuditLogService:
    def __init__(self, session: Session):
        self.session = session

    def create(self, audit_log: AuditLog) -> AuditLog:
        self.session.add(audit_log)
        self.session.commit()
        self.session.refresh(audit_log)
        return audit_log

    def get(self, audit_id: int) -> AuditLog | None:
        return self.session.get(AuditLog, audit_id)

    def list(
        self,
        entity: str | None = None,
        entity_id: str | None = None,
    ) -> list[AuditLog]:
        statement = select(AuditLog).order_by(AuditLog.at.desc())
        if entity:
            statement = statement.where(AuditLog.entity == entity)
        if entity_id:
            statement = statement.where(AuditLog.entity_id == entity_id)
        return list(self.session.scalars(statement))
