import unittest
from datetime import datetime
from unittest.mock import patch

from scheduling.jobs.tasks.reminder_tasks import process_due_reminders


class TestReminderTasks(unittest.TestCase):

    def setUp(self):
        self.engine = object()

        self.reminder = {
            "reminder_id": "reminder-1",
            "appt_id": "appointment-1",
            "channel": "email",
            "recipient_email": "patient@example.com",
            "patient_email": "patient@example.com",
            "recipient_phone": None,
            "consent_email": True,
            "consent_sms": True,
            "appointment_status": "booked",
            "scheduled_at": datetime(2026, 12, 12, 9),
            "appointment_at": datetime(2026, 12, 13, 9),
            "current_appointment_at": datetime(2026, 12, 13, 9),
        }

    @patch("scheduling.jobs.tasks.reminder_tasks.mark_reminder_cancelled")
    @patch("scheduling.jobs.tasks.reminder_tasks.claim_due_reminders")
    @patch("scheduling.jobs.tasks.reminder_tasks.get_engine")
    def test_cancels_reminder_after_rescheduling(
            self, get_engine, claim_due, mark_cancelled
    ):
        engine = object()
        get_engine.return_value = engine

        outdated_reminder = dict(
            self.reminder,
            current_appointment_at=datetime(2026, 12, 13, 10)
        )

        claim_due.return_value = [outdated_reminder]

        result = process_due_reminders()

        self.assertEqual(
            result,
            {"claimed": 1, "sent": 0, "failed": 0, "cancelled": 1}
        )

        mark_cancelled.assert_called_once_with(
            engine,
            "reminder-1"
        )
    @patch("scheduling.jobs.tasks.reminder_tasks.mark_reminder_sent")
    @patch("scheduling.jobs.tasks.reminder_tasks.mark_reminder_failed")
    @patch("scheduling.jobs.tasks.reminder_tasks.claim_due_reminders")
    @patch("scheduling.jobs.tasks.reminder_tasks.get_engine")
    @patch("scheduling.jobs.tasks.reminder_tasks.send_gmail")
    def test_processes_due_reminders_and_records_delivery_results(
        self, send_email, get_engine, claim_due, mark_failed, mark_sent
    ):
        failed_reminder = dict(
            self.reminder,
            reminder_id="reminder-2"
        )

        claim_due.return_value = [
            self.reminder,
            failed_reminder
        ]

        get_engine.return_value = self.engine

        send_email.side_effect = [
            None,
            ValueError("Email sending failed")
        ]

        result = process_due_reminders()

        self.assertEqual(
            result,
            {"claimed": 2, "sent": 1, "failed": 1, "cancelled": 0}
        )

        mark_sent.assert_called_once()

        mark_sent.assert_called_with(
            self.engine,
            "reminder-1",
            unittest.mock.ANY
        )

        mark_failed.assert_called_once_with(
            self.engine,
            "reminder-2"
        )
    @patch("scheduling.jobs.tasks.reminder_tasks.mark_reminder_cancelled")
    @patch("scheduling.jobs.tasks.reminder_tasks.mark_reminder_failed")
    @patch("scheduling.jobs.tasks.reminder_tasks.claim_due_reminders")
    @patch("scheduling.jobs.tasks.reminder_tasks.get_engine")
    @patch("scheduling.jobs.tasks.reminder_tasks.send_gmail")
    def test_cancels_sms_reminders_without_sending(
        self, send_email, get_engine, claim_due,
        mark_failed, mark_cancelled
    ):
        engine = object()
        get_engine.return_value = engine

        sms_reminder = dict(
            self.reminder,
            reminder_id="reminder-sms-1",
            channel="sms"
        )

        claim_due.return_value = [sms_reminder]

        result = process_due_reminders()

        self.assertEqual(
            result,
            {"claimed": 1, "sent": 0, "failed": 0, "cancelled": 1}
        )

        mark_cancelled.assert_called_once_with(
            engine,
            "reminder-sms-1"
        )

        send_email.assert_not_called()
        mark_failed.assert_not_called()