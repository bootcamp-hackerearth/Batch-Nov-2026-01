from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from sqlalchemy import ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.dialects import mysql
from sqlalchemy.orm import Mapped, mapped_column, relationship

from scheduling.api.models.base import Base

if TYPE_CHECKING:
    from scheduling.api.models.schedule_template import ScheduleTemplate
    from scheduling.api.models.slot import Slot
    from scheduling.api.models.waitlist_entry import WaitlistEntry
    from scheduling.api.models.app_user import AppUser


class Provider(Base):
    __tablename__ = "providers"

    provider_id: Mapped[str] = mapped_column(mysql.CHAR(36), primary_key=True)
    user_id: Mapped[Optional[int]] = mapped_column(
        mysql.INTEGER(unsigned=True),
        ForeignKey("app_user.user_id", ondelete="SET NULL"),
        unique=True,
        nullable=True,
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    specialty: Mapped[str] = mapped_column(String(100), nullable=False)
    clinic_id: Mapped[str] = mapped_column(String(100), nullable=False)
    active: Mapped[bool] = mapped_column(
        mysql.BOOLEAN,
        nullable=False,
        server_default="1",
    )

    schedule_templates: Mapped[list["ScheduleTemplate"]] = relationship(
        back_populates="provider"
    )
    slots: Mapped[list["Slot"]] = relationship(back_populates="provider")
    waitlist_entries: Mapped[list["WaitlistEntry"]] = relationship(
        back_populates="provider"
    )
    user: Mapped[Optional["AppUser"]] = relationship(back_populates="provider")

    __table_args__ = (
        UniqueConstraint("user_id", name="uq_provider_user"),
        Index(
            "ix_providers_search",
            "specialty",
            "clinic_id",
            "active",
        ),
    )
