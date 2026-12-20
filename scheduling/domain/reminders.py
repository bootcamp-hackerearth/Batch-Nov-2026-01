
from datetime import datetime, timedelta

from scheduling.extensions import db
from scheduling.models import (
    ReminderModel,
    AppointmentModel,
    SlotModel,
    PatientModel,
)
import os
from scheduling.api.services.gmail_service import send_gmail
import logging
from email.message import EmailMessage
import requests

REMINDER_OFFSETS = [24, 2]


def schedule_reminders(appt_id):
    appointment = db.session.get(AppointmentModel, appt_id)

    if appointment is None:
        raise ValueError("Appointment not found")

    if appointment.status != "booked":
        raise ValueError("Appointment is not active")

    patient = db.session.get(PatientModel, appointment.patient_id)
    slot = db.session.get(SlotModel, appointment.slot_id)

    if patient is None or slot is None:
        raise ValueError("Patient or slot not found")

    channels = []

    if patient.consent_email and patient.email:
        channels.append("email")

    if patient.consent_sms and patient.mobile_e164:
        channels.append("sms")

    created = []

    for hours in REMINDER_OFFSETS:
        scheduled_at = slot.start_at - timedelta(hours=hours)

        for channel in channels:
            existing = db.session.execute(
                db.select(ReminderModel).where(
                    ReminderModel.appt_id == appt_id,
                    ReminderModel.channel == channel,
                    ReminderModel.scheduled_at == scheduled_at,
                )
            ).scalar_one_or_none()

            if existing is None:
                reminder = ReminderModel(
                    appt_id=appt_id,
                    channel=channel,
                    scheduled_at=scheduled_at,
                    status="queued",
                    attempts=0,
                )
                db.session.add(reminder)
                created.append(reminder)

    db.session.commit()
    return created


def cancel_reminders_for_appointment(appt_id):
    reminders = db.session.execute(
        db.select(ReminderModel).where(
            ReminderModel.appt_id == appt_id,
            ReminderModel.status == "queued",
        )
    ).scalars().all()

    for reminder in reminders:
        reminder.status = "cancelled"

    db.session.commit()
    return len(reminders)

def send_email_reminder(reminder, patient, slot):
    return send_gmail(
        recipient=patient.email,
        subject="Healthcare Appointment Reminder",
        body=(
            f"Hello {patient.full_name},\n\n"
            "This is a reminder about your upcoming appointment.\n"
            f"Appointment date: {slot.start_at:%d-%m-%Y}\n"
            f"Appointment time: {slot.start_at:%I:%M %p}\n\n"
            "Please contact your clinic if you need assistance."
        )
    )

def send_sms_reminder(reminder, patient, slot):
    api_key = os.getenv("TEXTBEE_API_KEY")
    device_id = os.getenv("TEXTBEE_DEVICE_ID")

    if not api_key or not device_id:
        raise ValueError("TextBee credentials are not configured")

    url = f"https://api.textbee.dev/api/v1/gateway/devices/{device_id}/send-sms"

    headers = {
        "x-api-key": api_key,
        "Content-Type": "application/json",
    }

    payload = {
        "recipients": [patient.mobile_e164],
        "message": (
            f"Hello {patient.full_name}, reminder: "
            f"your healthcare appointment is scheduled for "
            f"{slot.start_at.strftime('%d-%m-%Y')} at "
            f"{slot.start_at.strftime('%I:%M %p')}."
        ),
    }

    response = requests.post(
        url,
        headers=headers,
        json=payload,
        timeout=20,
    )
    response.raise_for_status()
    return response.json()


def process_due_email_reminders(now=None):
    now = now or datetime.now()

    reminders = db.session.execute(
        db.select(ReminderModel).where(
            ReminderModel.channel == "email",
            ReminderModel.status == "queued",
            ReminderModel.scheduled_at <= now,
            ReminderModel.attempts < 3,
        )
    ).scalars().all()

    results = []

    for reminder in reminders:
        reminder.attempts += 1

        try:
            appointment = db.session.get(
                AppointmentModel, reminder.appt_id
            )

            if appointment is None or appointment.status != "booked":
                reminder.status = "cancelled"
                results.append({
                    "reminder_id": reminder.reminder_id,
                    "status": "cancelled",
                })
                continue

            patient = db.session.get(
                PatientModel, appointment.patient_id
            )
            slot = db.session.get(SlotModel, appointment.slot_id)

            if patient is None or slot is None:
                raise ValueError("Patient or slot not found")

            if not patient.consent_email or not patient.email:
                reminder.status = "cancelled"
                results.append({
                    "reminder_id": reminder.reminder_id,
                    "status": "cancelled",
                })
                continue

            send_email_reminder(reminder, patient, slot)

            reminder.status = "sent"
            reminder.sent_at = now

            results.append({
                "reminder_id": reminder.reminder_id,
                "status": "sent",
            })

        except Exception:
            logging.exception(
                "Email reminder failed: %s",
                reminder.reminder_id,
            )

            if reminder.attempts >= 3:
                reminder.status = "failed"
            else:
                reminder.scheduled_at = now + timedelta(minutes=5)

            results.append({
                "reminder_id": reminder.reminder_id,
                "status": reminder.status,
                "attempts": reminder.attempts,
            })

        db.session.commit()

    return results


def process_due_sms_reminders(now=None):
    now = now or datetime.now()

    reminders = db.session.execute(
        db.select(ReminderModel).where(
            ReminderModel.channel == "sms",
            ReminderModel.status == "queued",
            ReminderModel.scheduled_at <= now,
            ReminderModel.attempts < 3,
        )
    ).scalars().all()

    results = []

    for reminder in reminders:
        reminder.attempts += 1

        try:
            appointment = db.session.get(
                AppointmentModel, reminder.appt_id
            )

            if appointment is None or appointment.status != "booked":
                reminder.status = "cancelled"
                results.append({
                    "reminder_id": reminder.reminder_id,
                    "status": "cancelled",
                })
                continue

            patient = db.session.get(
                PatientModel, appointment.patient_id
            )
            slot = db.session.get(SlotModel, appointment.slot_id)

            if patient is None or slot is None:
                raise ValueError("Patient or slot not found")

            if not patient.consent_sms or not patient.mobile_e164:
                reminder.status = "cancelled"
                results.append({
                    "reminder_id": reminder.reminder_id,
                    "status": "cancelled",
                })
                continue

            send_sms_reminder(reminder, patient, slot)

            reminder.status = "sent"
            reminder.sent_at = now

            results.append({
                "reminder_id": reminder.reminder_id,
                "status": "sent",
            })

        except Exception:
            logging.exception(
                "SMS reminder failed: %s",
                reminder.reminder_id,
            )

            if reminder.attempts >= 3:
                reminder.status = "failed"
            else:
                reminder.scheduled_at = now + timedelta(minutes=5)

            results.append({
                "reminder_id": reminder.reminder_id,
                "status": reminder.status,
                "attempts": reminder.attempts,
            })

        db.session.commit()

    return results
