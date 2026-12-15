 #F-07

import os
import logging
import smtplib
from email.message import EmailMessage
from pathlib import Path
import resend
from resend.exceptions import ResendError
from dotenv import load_dotenv
import threading
import datetime
from uuid import uuid4


STATUS = ["queued", "sending", "sent", "delivered", "failed", "cancelled"]
logger = logging.getLogger(__name__)

DEMO_TO_EMAIL = os.getenv("DEMO_RECEIPIENT_EMAIL")

class Reminder:

    def __init__(self, appt_id, scheduled_at, channel="email", status="queued", appointment_at=None):
        self._reminder_id = str(uuid4())
        self.appt_id = appt_id
        self.channel = channel
        self.scheduled_at = scheduled_at
        self.appointment_at = appointment_at if appointment_at is not None else scheduled_at
        self.sent_at = None
        self.status = status
        self.attempts = 0

    @property
    def reminder_id(self):
        return self._reminder_id
        
    @reminder_id.setter
    def patient_id(self, value):
        if self._reminder_id is not None:
            raise ValueError("Reminder Id already defined, cannot change the value.")
        self._reminder_id = value

    def _send_email_reminder(self):
        params: resend.Emails.SendParams = {
            "from": "NoReply <allanjoe2020@gmail.com>",
            "to": ["manmohanselvam1110@gmail.com"],
            "subject": "Reminder for your appointment",
            "html": f"Your Appointment {self.appt_id} is scheduled at <strong>{self.appointment_at}</strong>!! This is a reminder email, please do not reply."
        }

        resend.Emails.send(params)


    def _send_gmail_reminder(self, to_email):
        msg = EmailMessage()
        msg["Subject"] = "Reminder"
        msg["From"] = os.getenv("EMAIL_USER")
        msg["To"] = to_email
        msg.set_content(f"Your Appointment {self.appt_id} is scheduled at {self.appointment_at}. This is a reminder email, please do not reply.")

        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(
                os.getenv("EMAIL_USER"),
                os.getenv("EMAIL_APP_PASSWORD")
            )
            server.send_message(msg)

    def _send_sms_reminder(self):
        raise NotImplementedError("SMS reminders are not implemented.")
    
    def send_reminder(self, to_email=DEMO_TO_EMAIL):
        if self.channel == "email":
            # self._send_email_reminder()
            self._send_gmail_reminder(to_email=to_email)
        elif self.channel == "sms":
            self._send_sms_reminder()
        else:
            raise ValueError(f"Unsupported reminder channel: {self.channel}")

    def _get_appointment_info(self):
        pass

class Scheduler:
    reminder_queue: list[str]

    def __init__(
        self,
        queued_reminders=None,
        reminders=None,
        appointments=None,
        patients=None,
        poll_interval=300,
        waitlist=None,
    ):
        self.queued = queued_reminders if queued_reminders is not None else []
        self.reminder_queue = self.queued
        self.reminders = reminders if reminders is not None else {}
        self.poll_interval = poll_interval
        self.appointments=appointments
        self.patients=patients
        self.waitlist = waitlist

        print(os.getenv("EMAIL_USER"))
        print(os.getenv("EMAIL_APP_PASSWORD"))

        # Threading settings
        self._event = threading.Event()
        self._lock = threading.Lock()
        self._in_progress = set()
        self._thread = threading.Thread(target=self.run, daemon=True)

    def start(self):
        self._thread.start()

    def stop(self, timeout=None):
        self._event.set()
        if self._thread.is_alive() and threading.current_thread() is not self._thread:
            self._thread.join(timeout)

    def run(self):
        while not self._event.is_set():
            if self.waitlist is not None:
                self.waitlist.expire_offers()
            self.reminder_task()
            self._event.wait(timeout=self.poll_interval)

    def add_reminder(self, reminder):
        with self._lock:
            self.reminders[reminder.reminder_id] = reminder
            if reminder.reminder_id not in self.queued:
                self.queued.append(reminder.reminder_id)

    def cancel_reminders_for_appointment(self, appt_id):
        cancelled_count = 0
        with self._lock:
            for reminder_id in list(self.queued):
                reminder = self.reminders.get(reminder_id)
                if (
                    reminder is not None
                    and reminder.appt_id == appt_id
                    and reminder.status == "queued"
                    and reminder_id not in self._in_progress
                ):
                    reminder.status = "cancelled"
                    self.queued.remove(reminder_id)
                    cancelled_count += 1
        return cancelled_count

    def reminder_task(self, current_time=None):
        current_time = current_time or datetime.datetime.now()
        due_reminders = []

        with self._lock:
            for reminder_id in list(self.queued):
                reminder = self.reminders.get(reminder_id)

                if reminder is None or reminder.status != "queued":
                    self.queued.remove(reminder_id)
                elif (
                    current_time >= reminder.scheduled_at
                    and reminder_id not in self._in_progress
                ):
                    self._in_progress.add(reminder_id)
                    due_reminders.append((reminder_id, reminder))

        for reminder_id, reminder in due_reminders:
            try:
                appt_id = reminder.appt_id
                appointment = self.appointments.get(appt_id, None)
                if not appointment:
                    raise ValueError("Appointment Not Found")
                patient_id = appointment["patient_id"]

                patient = self.patients.get(patient_id, None)

                if not patient:
                    raise ValueError("Patient Not Found")

                patient_email = patient.email if patient.email else None

                reminder.send_reminder(to_email=patient_email)
            except (smtplib.SMTPException, OSError, ResendError, NotImplementedError):
                with self._lock:
                    reminder.attempts += 1
                    reminder.status = "failed"
                    self.queued.remove(reminder_id)
                logger.exception("Failed to send reminder %s", reminder_id)
            else:                   # Executes if try block completes execution
                with self._lock:
                    reminder.sent_at = current_time
                    reminder.status = "sent"
                    self.queued.remove(reminder_id)
            finally:
                with self._lock:
                    self._in_progress.discard(reminder_id)



def schedule_reminder(appt_id, appointment_date, appointment_time, queued_reminders, reminders):
    if isinstance(appointment_date, str):
        appointment_date = datetime.date.fromisoformat(appointment_date)
    
    if isinstance(appointment_time, str):
        appointment_time = datetime.time.fromisoformat(appointment_time)
    
    if not isinstance(appointment_date, datetime.date):
        raise TypeError("appointment_date must be a date or ISO date string.")
    
    if not isinstance(appointment_time, datetime.time):
        raise TypeError("appointment_time must be a time or ISO time string.")

    appointment_at = datetime.datetime.combine(appointment_date, appointment_time)
    reminder_at = appointment_at - datetime.timedelta(hours=24)
    n_reminder = Reminder(appt_id, reminder_at, appointment_at=appointment_at)
    queued_reminders.append(n_reminder.reminder_id)
    reminders[n_reminder.reminder_id] = n_reminder
    return n_reminder


if __name__ == "__main__":
    env_path = Path(__file__).resolve().parent / ".env"

    load_dotenv("../.env")

    resend.api_key = os.getenv('RESEND_MAIL_API_KEY')
    print(resend.api_key)

    test_reminder = Reminder(1, "12/12/26", "email", "queued")
    test_reminder.send_reminder()