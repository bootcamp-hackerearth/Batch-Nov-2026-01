from sqlalchemy import select
from sqlalchemy.orm import Session

from scheduling.api.models.schedule_template import ScheduleTemplate


class ScheduleTemplateService:
    def __init__(self, session: Session):
        self.session = session

    def create(self, template: ScheduleTemplate) -> ScheduleTemplate:
        self.session.add(template)
        self.session.commit()
        self.session.refresh(template)
        return template

    def get(self, template_id: str) -> ScheduleTemplate | None:
        return self.session.get(ScheduleTemplate, template_id)

    def list(self, provider_id: str | None = None) -> list[ScheduleTemplate]:
        statement = select(ScheduleTemplate).order_by(
            ScheduleTemplate.effective_from,
            ScheduleTemplate.weekday,
            ScheduleTemplate.start_time,
        )
        if provider_id:
            statement = statement.where(
                ScheduleTemplate.provider_id == provider_id
            )
        return list(self.session.scalars(statement))

    def update(
        self,
        template_id: str,
        **values,
    ) -> ScheduleTemplate | None:
        template = self.get(template_id)
        if template is None:
            return None
        for key, value in values.items():
            if hasattr(template, key):
                setattr(template, key, value)
        self.session.commit()
        self.session.refresh(template)
        return template

    def delete(self, template_id: str) -> bool:
        template = self.get(template_id)
        if template is None:
            return False
        self.session.delete(template)
        self.session.commit()
        return True
