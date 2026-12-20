from __future__ import annotations

from datetime import date, time
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Index, String
from sqlalchemy.dialects import mysql
from sqlalchemy.orm import Mapped, mapped_column, relationship

from scheduling.api.models.base import Base

if TYPE_CHECKING:
    from scheduling.api.models.provider import Provider
    from scheduling.api.models.slot import Slot


class ScheduleTemplate(Base):
    __tablename__ = "schedule_templates"

    template_id: Mapped[str] = mapped_column(mysql.CHAR(36), primary_key=True)
    provider_id: Mapped[str] = mapped_column(
        mysql.CHAR(36),
        ForeignKey("providers.provider_id"),
        nullable=False,
    )
    clinic_id: Mapped[str] = mapped_column(String(100), nullable=False)
    weekday: Mapped[int] = mapped_column(
        mysql.TINYINT(unsigned=True),
        nullable=False,
    )
    start_time: Mapped[time] = mapped_column(mysql.TIME, nullable=False)
    end_time: Mapped[time] = mapped_column(mysql.TIME, nullable=False)
    slot_minutes: Mapped[int] = mapped_column(
        mysql.SMALLINT(unsigned=True),
        nullable=False,
        server_default="15",
    )
    effective_from: Mapped[date] = mapped_column(mysql.DATE, nullable=False)
    effective_to: Mapped[date | None] = mapped_column(mysql.DATE, nullable=True)

    provider: Mapped["Provider"] = relationship(
        back_populates="schedule_templates"
    )
    slots: Mapped[list["Slot"]] = relationship(back_populates="template")

    __table_args__ = (
        CheckConstraint(
            "weekday BETWEEN 1 AND 7",
            name="ck_templates_weekday",
        ),
        CheckConstraint(
            "slot_minutes IN (5, 10, 15, 20, 30, 60)",
            name="ck_templates_slot_minutes",
        ),
        CheckConstraint("end_time > start_time", name="ck_templates_time_range"),
        CheckConstraint(
            "effective_to IS NULL OR effective_to >= effective_from",
            name="ck_templates_effective_dates",
        ),
        Index(
            "ix_templates_provider_weekday",
            "provider_id",
            "weekday",
        ),
        Index("ix_templates_clinic", "clinic_id"),
    )
