from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from scheduling.api.models.appointment import Appointment
from scheduling.api.models.patient import Patient
from scheduling.api.models.reminder import Reminder
from scheduling.api.models.slot import Slot

from scheduling.jobs.tasks.email_tasks import send_email
from scheduling.jobs.tasks.sms_tasks import send_sms_msg

class AppointmentConflict(ValueError):
    pass


class AppointmentService:
    def __init__(self, session: Session):
        self.session = session

    def create(
        self,
        slot_id: str,
        patient_id: str,
        appointment_type: str,
        channel: str,
        idempotency_key: str,
    ) -> Appointment:
        existing = self.session.scalar(
            select(Appointment).where(
                Appointment.idempotency_key == idempotency_key
            )
        )
        if existing is not None:
            return existing

        slot = self.session.scalar(
            select(Slot).where(Slot.slot_id == slot_id).with_for_update()
        )
        if slot is None:
            raise AppointmentConflict("Slot not found")
        if slot.status != "open":
            raise AppointmentConflict("Slot is not available")

        patient = self.session.get(Patient, patient_id)
        if patient is None:
            raise AppointmentConflict("Patient not found")

        appointment = Appointment(
            appt_id=str(uuid4()),
            slot_id=slot.slot_id,
            patient_id=patient.patient_id,
            type=appointment_type,
            status="booked",
            channel=channel,
            idempotency_key=idempotency_key,
        )
        slot.status = "booked"
        self.session.add(appointment)
        self.session.flush()

        now = (
            appointment.created_at
            if appointment.created_at is not None
            else datetime.now(timezone.utc).replace(tzinfo=None)
        )
        scheduled_times = {
            "sms": patient.consent_sms,
            "email": patient.consent_email,
        }
        for reminder_channel, eligible in scheduled_times.items():
            if not eligible:
                continue

            if reminder_channel == "email":
                send_email.delay(
                    recipient = patient.email,
                    subject = "Appointment Booked Successfully",
                    body = f"Your Appointment scheduled at: {slot.start_at} is booked Successfully."
                )

            if reminder_channel == "sms":
                send_sms_msg.delay(
                    recipients = [patient.mobile_e164],
                    message = f"Your Appointment scheduled at: {slot.start_at} is booked Successfully."
                )

            for offset in (timedelta(hours=24), timedelta(hours=2)):
                scheduled_at = slot.start_at - offset
                if scheduled_at < now:
                    scheduled_at = now
                self.session.add(
                    Reminder(
                        reminder_id=str(uuid4()),
                        appt_id=appointment.appt_id,
                        channel=reminder_channel,
                        scheduled_at=scheduled_at,
                        status="queued",
                        attempts=0,
                    )
                )

        self.session.commit()
        self.session.refresh(appointment)
        return appointment

    def get(self, appointment_id: str) -> Appointment | None:
        return self.session.get(Appointment, appointment_id)

    def list(
        self,
        patient_id: str | None = None,
        provider_id: str | None = None,
    ) -> list[Appointment]:
        statement = select(Appointment).order_by(Appointment.created_at.desc())
        if patient_id:
            statement = statement.where(Appointment.patient_id == patient_id)
        if provider_id:
            statement = statement.join(Appointment.slot).where(
                Slot.provider_id == provider_id
            )
        return list(self.session.scalars(statement))

    def update(
        self,
        appointment_id: str,
        **values,
    ) -> Appointment | None:
        appointment = self.get(appointment_id)
        if appointment is None:
            return None
        for key, value in values.items():
            if hasattr(appointment, key):
                setattr(appointment, key, value)
        self.session.commit()
        self.session.refresh(appointment)
        return appointment

    def cancel(self, appointment_id: str, reason: str) -> Appointment:
        appointment = self.get(appointment_id)
        if appointment is None:
            raise AppointmentConflict("Appointment not found")
        if appointment.status != "booked":
            raise AppointmentConflict("Only booked appointments can be cancelled")

        slot = self.get_slot_locked(appointment.slot_id)
        appointment.status = "cancelled"
        appointment.cancelled_reason = reason
        if slot is not None:
            slot.status = "open"
        for reminder in list(appointment.reminders):
            if reminder.status == "queued":
                self.session.delete(reminder)

        self.session.commit()
        self.session.refresh(appointment)
        return appointment

    def reschedule(
        self,
        appointment_id: str,
        new_slot_id: str,
        idempotency_key: str,
    ) -> Appointment:
        existing = self.session.scalar(
            select(Appointment).where(
                Appointment.idempotency_key == idempotency_key
            )
        )
        if existing is not None:
            return existing

        appointment = self.get(appointment_id)
        if appointment is None:
            raise AppointmentConflict("Appointment not found")
        if appointment.status != "booked":
            raise AppointmentConflict("Only booked appointments can be rescheduled")

        old_slot = self.get_slot_locked(appointment.slot_id)
        new_slot = self.get_slot_locked(new_slot_id)
        if new_slot is None:
            raise AppointmentConflict("New slot not found")
        if new_slot.status != "open":
            raise AppointmentConflict("Slot is not available")

        appointment.status = "cancelled"
        appointment.cancelled_reason = "provider_unavailable"
        for reminder in list(appointment.reminders):
            if reminder.status == "queued":
                self.session.delete(reminder)
        if old_slot is not None:
            old_slot.status = "open"

        new_appointment = Appointment(
            appt_id=str(uuid4()),
            slot_id=new_slot.slot_id,
            patient_id=appointment.patient_id,
            type=appointment.type,
            status="booked",
            channel=appointment.channel,
            idempotency_key=idempotency_key,
        )
        new_slot.status = "booked"
        self.session.add(new_appointment)
        self.session.flush()

        patient = appointment.patient
        for reminder_channel, eligible in (
            ("sms", patient.consent_sms),
            ("email", patient.consent_email),
        ):
            if not eligible:
                continue
            for offset in (timedelta(hours=24), timedelta(hours=2)):
                scheduled_at = new_slot.start_at - offset
                if scheduled_at < new_appointment.created_at:
                    scheduled_at = new_appointment.created_at
                self.session.add(
                    Reminder(
                        reminder_id=str(uuid4()),
                        appt_id=new_appointment.appt_id,
                        channel=reminder_channel,
                        scheduled_at=scheduled_at,
                        status="queued",
                        attempts=0,
                    )
                )

        self.session.commit()
        self.session.refresh(new_appointment)
        return new_appointment

    def delete(self, appointment_id: str) -> bool:
        appointment = self.get(appointment_id)
        if appointment is None:
            return False
        self.session.delete(appointment)
        self.session.commit()
        return True

    def get_slot_locked(self, slot_id: str) -> Slot | None:
        return self.session.scalar(
            select(Slot).where(Slot.slot_id == slot_id).with_for_update()
        )
