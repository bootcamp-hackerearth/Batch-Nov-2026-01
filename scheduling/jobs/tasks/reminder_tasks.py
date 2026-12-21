import datetime
import logging

from scheduling.api.services.gmail_service import send_gmail

from scheduling.jobs.reminder_store import (
    claim_due_reminders,
    get_engine,
    mark_reminder_failed,
    mark_reminder_sent,
    mark_reminder_cancelled,
)

logger = logging.getLogger(__name__)


def process_due_reminders(batch_size=100):
    """Process due email reminders. SMS is temporarily disabled."""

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
            # SMS integration is deferred until after internal review.
            if row["channel"] == "sms":
                mark_reminder_cancelled(
                    get_engine(),
                    row["reminder_id"]
                )
                cancelled_count += 1
                continue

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

                recipient = (
                    row["recipient_email"]
                    or row["patient_email"]
                )

                if not recipient:
                    raise ValueError(
                        "Patient email address is missing."
                    )

                send_gmail(
                    recipient=recipient,
                    subject="Appointment Reminder",
                    body=(
                        f"This is a reminder for your appointment "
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