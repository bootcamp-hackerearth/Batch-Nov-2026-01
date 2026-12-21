import datetime
import logging

from scheduling.api.services.gmail_service import send_gmail
from scheduling.api.services.sms_service import send_sms

from scheduling.jobs.reminder_store import (
    claim_due_reminders,
    get_engine,
    mark_reminder_failed,
    mark_reminder_sent,
    mark_reminder_cancelled,
)

logger = logging.getLogger(__name__)


def process_due_reminders(batch_size=100):
    """Process due email and SMS reminders using their respective services."""

    now = datetime.datetime.now()

    due_reminders = claim_due_reminders(
        get_engine(),
        now,
        batch_size
    )

    sent_count = 0
    failed_count = 0
    cancelled_count = 0

    for row in due_reminders:

        try:
            # Cancel reminders if the appointment was rescheduled.
            if row["appointment_at"] != row["current_appointment_at"]:
                mark_reminder_cancelled(
                    get_engine(),
                    row["reminder_id"]
                )
                cancelled_count += 1
                continue
            # Do not send reminders for cancelled appointments.
            if row["appointment_status"] != "booked":
                mark_reminder_cancelled(
                    get_engine(),
                    row["reminder_id"]
                )
                cancelled_count += 1
                continue

            # Email reminder
            if row["channel"] == "email":

                if not row["consent_email"]:
                    mark_reminder_cancelled(
                        get_engine(),
                        row["reminder_id"]
                    )
                    cancelled_count += 1
                    continue

                recipient = row["recipient_email"] or row["patient_email"]

                if not recipient:
                    raise ValueError("Patient email address is missing.")

                send_gmail(
                    recipient=recipient,
                    subject="Appointment Reminder",
                    body=(
                        f"This is a reminder for your appointment "
                        f"scheduled at {row['appointment_at']}."
                    )
                )

            # SMS reminder
            elif row["channel"] == "sms":

                if not row["consent_sms"]:
                    mark_reminder_cancelled(
                        get_engine(),
                        row["reminder_id"]
                    )
                    cancelled_count += 1
                    continue

                phone = row["recipient_phone"]

                if not phone:
                    raise ValueError("Patient mobile number is missing.")

                send_sms(
                    recipients=[phone],
                    message=(
                        f"Appointment reminder: Your appointment is "
                        f"scheduled at {row['appointment_at']}."
                    )
                )

            else:
                raise ValueError(
                    f"Unsupported reminder channel: {row['channel']}"
                )

        except Exception:
            mark_reminder_failed(
                get_engine(),
                row["reminder_id"]
            )

            logger.exception(
                "Failed to send reminder %s",
                row["reminder_id"]
            )

            failed_count += 1

        else:
            mark_reminder_sent(
                get_engine(),
                row["reminder_id"],
                now
            )

            sent_count += 1

    return {
        "claimed": len(due_reminders),
        "sent": sent_count,
        "failed": failed_count,
        "cancelled": cancelled_count,
    }


from scheduling.jobs.celery_app import celery_app


@celery_app.task(
    name="scheduling.process_due_reminders",
    bind=True,
    max_retries=3,
)
def process_due_reminders_task(self):
    """Run the database-backed reminder processor."""

    logger.info("Celery reminder task started.")

    try:
        result = process_due_reminders()

        logger.info(
            "Celery reminder task completed: %s",
            result
        )

        return result

    except Exception as exc:
        logger.exception("Celery reminder task failed.")

        raise self.retry(
            exc=exc,
            countdown=60,
        )