from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, String, UniqueConstraint
from sqlalchemy.dialects import mysql
from sqlalchemy.orm import Mapped, mapped_column, relationship

from scheduling.api.models.base import Base

if TYPE_CHECKING:
    from scheduling.api.models.patient import Patient
    from scheduling.api.models.provider import Provider


class AppUser(Base):
    __tablename__ = "app_user"

    user_id: Mapped[int] = mapped_column(
        mysql.INTEGER(unsigned=True),
        primary_key=True,
        autoincrement=True,
    )
    email: Mapped[str] = mapped_column(
        String(254),
        nullable=False,
        unique=True,
    )
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(10), nullable=False)

    patient: Mapped[Optional["Patient"]] = relationship(
        back_populates="user",
        uselist=False,
    )
    provider: Mapped[Optional["Provider"]] = relationship(
        back_populates="user",
        uselist=False,
    )

    __table_args__ = (
        UniqueConstraint("user_id", "role", name="uq_app_user_role"),
        CheckConstraint(
            "role IN ('admin', 'patient', 'provider')",
            name="ck_app_user_role",
        ),
    )

