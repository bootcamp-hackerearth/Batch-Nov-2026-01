
from sqlalchemy import Column, BigInteger, String, Date, DateTime, Boolean
from sqlalchemy.sql import func
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class AuditLog(Base):
    __tablename__ = "audit_logs"

    audit_id = Column(BigInteger, primary_key=True, autoincrement=True)
    appt_id = Column(String(36), nullable=False, index=True)
    action = Column(String(30), nullable=False)
    old_slot_id = Column(String(36), nullable=True)
    new_slot_id = Column(String(36), nullable=True)
    reason = Column(String(255), nullable=True)
    created_at = Column(DateTime, server_default=func.current_timestamp())


class Patient(Base):
    __tablename__ = "patients"

    patient_id = Column(String(36), primary_key=True)
    full_name = Column(String(100), nullable=False)
    dob = Column(Date, nullable=True)
    mobile_e164 = Column(String(20), nullable=True)
    email = Column(String(120), nullable=True)

class Provider(Base):
    __tablename__ = "providers"

    provider_id = Column(String(36), primary_key=True)
    name = Column(String(100), nullable=False)
    speciality = Column(String(100), nullable=True)
    clinic_id = Column(String(36), nullable=True)
    active = Column(Boolean, default=True, server_default="1")


class Slot(Base):
    __tablename__ = "slots"

    slot_id = Column(String(36), primary_key=True)
    provider_id = Column(String(36), nullable=False)
    start_at = Column(DateTime, nullable=False)
    end_at = Column(DateTime, nullable=False)
    status = Column(String(20), nullable=False, default="open", server_default="open")


class Appointment(Base):
    __tablename__ = "appointments"

    appt_id = Column(String(36), primary_key=True)
    patient_id = Column(String(36), nullable=False)
    slot_id = Column(String(36), nullable=False)
    type = Column(String(30), nullable=False)
    status = Column(String(20), nullable=False, default="booked", server_default="booked")
    channel = Column(String(20), nullable=False)
    created_at = Column(DateTime, server_default=func.current_timestamp())
    cancelled_reason = Column(String(255), nullable=True)
    cancelled_at = Column(DateTime, nullable=True)
    updated_at = Column(
        DateTime,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp()
    )