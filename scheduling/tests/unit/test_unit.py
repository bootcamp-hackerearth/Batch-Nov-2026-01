
import unittest
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from flask import Flask

from domain.slots import Slot, search_slots
from domain.booking import book_appointment, cancel_patient_appointment
from domain.provider import Provider
from domain.waitlist import Waitlist

from api.services.appointment_service import book_appointment as db_book_appointment
from api.routes.reminders import reminder_bp

from fhir.fhir import (
    appointment_to_fhir,
    slot_to_fhir,
    get_fhir_appointment,
    get_fhir_slots,
    format_datetime
)


# =====================================================
# SPRINT 1 - EXISTING UNIT TESTS
# =====================================================

class TestPatientScheduling(unittest.TestCase):

    def setUp(self):
        self.current_time = datetime.now().replace(
            second=0, microsecond=0
        )

        self.patient = SimpleNamespace(no_show_count_12m=0)
        self.patients = {"PAT001": self.patient}

        self.provider = Provider(
            "PR101", "Dr. Kumar", "cardiology", "CL001"
        )
        self.providers = [self.provider]
        self.provider_lookup = {
            self.provider.provider_id: self.provider
        }

        self.slot = Slot(
            self.provider.provider_id,
            self.current_time + timedelta(days=2),
            self.current_time + timedelta(days=2, minutes=15)
        )

        self.slots = [self.slot]
        self.appointments = {}
        self.idempotency_records = {}

        self.waitlist = Waitlist(
            self.patients,
            self.provider_lookup,
            self.slots,
            self.appointments,
            self.idempotency_records
        )

    def test_booking_success(self):
        appointment = book_appointment(
            "PAT001", self.slot.slot_id, "new", "portal",
            self.patients, self.slots, self.appointments,
            self.idempotency_records, "KEY001", self.current_time
        )

        self.assertEqual(appointment["status"], "booked")
        self.assertEqual(self.slot.status, "booked")

    def test_idempotency_same_key(self):
        first_appointment = book_appointment(
            "PAT001", self.slot.slot_id, "new", "portal",
            self.patients, self.slots, self.appointments,
            self.idempotency_records, "KEY001", self.current_time
        )

        second_appointment = book_appointment(
            "PAT001", self.slot.slot_id, "new", "portal",
            self.patients, self.slots, self.appointments,
            self.idempotency_records, "KEY001", self.current_time
        )

        self.assertEqual(
            first_appointment["appt_id"],
            second_appointment["appt_id"]
        )
        self.assertEqual(len(self.appointments), 1)

    def test_cancel_appointment_reopens_slot(self):
        appointment = book_appointment(
            "PAT001", self.slot.slot_id, "new", "portal",
            self.patients, self.slots, self.appointments,
            self.idempotency_records, "KEY001", self.current_time
        )

        cancel_patient_appointment(
            "PAT001", appointment["appt_id"],
            self.appointments, self.slots, self.current_time
        )

        self.assertEqual(appointment["status"], "cancelled")
        self.assertEqual(self.slot.status, "open")

    def test_search_slots_sorted(self):
        second_slot = Slot(
            self.provider.provider_id,
            self.current_time + timedelta(days=3),
            self.current_time + timedelta(days=3, minutes=15)
        )

        found_slots = search_slots(
            [second_slot, self.slot],
            self.providers,
            date_from=self.current_time,
            date_to=self.current_time + timedelta(days=30)
        )

        self.assertEqual(found_slots[0].slot_id, self.slot.slot_id)
        self.assertEqual(len(found_slots), 2)

    def test_search_more_than_60_days(self):
        with self.assertRaises(ValueError):
            search_slots(
                self.slots,
                self.providers,
                date_from=self.current_time,
                date_to=self.current_time + timedelta(days=61)
            )

    def test_waitlist_urgent_priority(self):
        preferred_from = self.slot.start_at - timedelta(hours=1)
        preferred_to = self.slot.start_at + timedelta(hours=1)

        self.patients["PAT002"] = SimpleNamespace(
            no_show_count_12m=0
        )

        self.waitlist.join(
            "PAT001", self.provider.provider_id,
            preferred_from, preferred_to, 2, self.current_time
        )

        urgent_entry = self.waitlist.join(
            "PAT002", self.provider.provider_id,
            preferred_from, preferred_to, 1, self.current_time
        )

        offered_entry = self.waitlist.offer_reopened_slot(
            self.slot, self.current_time
        )

        self.assertEqual(
            offered_entry.entry_id,
            urgent_entry.entry_id
        )

    def test_waitlist_offer_expires(self):
        preferred_from = self.slot.start_at - timedelta(hours=1)
        preferred_to = self.slot.start_at + timedelta(hours=1)

        self.patients["PAT002"] = SimpleNamespace(
            no_show_count_12m=0
        )

        first_entry = self.waitlist.join(
            "PAT001", self.provider.provider_id,
            preferred_from, preferred_to, 1, self.current_time
        )

        second_entry = self.waitlist.join(
            "PAT002", self.provider.provider_id,
            preferred_from, preferred_to, 2, self.current_time
        )

        self.waitlist.offer_reopened_slot(
            self.slot, self.current_time
        )

        new_offers = self.waitlist.expire_offers(
            self.current_time + timedelta(minutes=10)
        )

        self.assertEqual(first_entry.status, "waiting")
        self.assertEqual(len(new_offers), 1)
        self.assertEqual(
            new_offers[0].entry_id,
            second_entry.entry_id
        )


# =====================================================
# SPRINT 2 - APPOINTMENT SERVICE TESTS
# =====================================================

class TestSprint2AppointmentService(unittest.TestCase):

    def setUp(self):
        self.patient = SimpleNamespace(patient_id="PAT001")
        self.slot = SimpleNamespace(
            slot_id="SLOT001",
            status="open"
        )

        self.session = MagicMock()
        self.session.get.side_effect = [
            None,           # Appointment ID does not exist
            self.patient,   # Patient exists
            self.slot       # Slot exists
        ]

        self.session_context = MagicMock()
        self.session_context.__enter__.return_value = self.session

        self.session_factory = MagicMock()
        self.session_factory.begin.return_value = self.session_context

        self.data = {
            "appt_id": "APT100",
            "patient_id": "PAT001",
            "slot_id": "SLOT001",
            "type": "consultation",
            "channel": "web"
        }

    @patch("api.services.appointment_service.SessionLocal")
    def test_database_booking_success(self, mock_session_local):
        mock_session_local.begin.return_value = self.session_context

        result, status_code = db_book_appointment(self.data)

        self.assertEqual(status_code, 201)
        self.assertEqual(result["status"], "booked")
        self.assertEqual(self.slot.status, "booked")
        self.session.add.assert_called_once()

    @patch("api.services.appointment_service.SessionLocal")
    def test_duplicate_appointment_id(self, mock_session_local):
        self.session.get.side_effect = [
            SimpleNamespace(appt_id="APT100")
        ]
        mock_session_local.begin.return_value = self.session_context

        result, status_code = db_book_appointment(self.data)

        self.assertEqual(status_code, 409)
        self.assertIn("error", result)

    @patch("api.services.appointment_service.SessionLocal")
    def test_patient_not_found(self, mock_session_local):
        self.session.get.side_effect = [None, None]
        mock_session_local.begin.return_value = self.session_context

        result, status_code = db_book_appointment(self.data)

        self.assertEqual(status_code, 404)
        self.assertEqual(result["error"], "Patient not found")

    @patch("api.services.appointment_service.SessionLocal")
    def test_slot_not_found(self, mock_session_local):
        self.session.get.side_effect = [
            None,
            self.patient,
            None
        ]
        mock_session_local.begin.return_value = self.session_context

        result, status_code = db_book_appointment(self.data)

        self.assertEqual(status_code, 404)
        self.assertEqual(result["error"], "Slot not found")

    @patch("api.services.appointment_service.SessionLocal")
    def test_slot_not_available(self, mock_session_local):
        self.slot.status = "booked"
        self.session.get.side_effect = [
            None,
            self.patient,
            self.slot
        ]
        mock_session_local.begin.return_value = self.session_context

        result, status_code = db_book_appointment(self.data)

        self.assertEqual(status_code, 409)
        self.assertEqual(result["error"], "Slot is not available")


# =====================================================
# SPRINT 2 - REMINDER API TESTS
# =====================================================

class TestReminderAPI(unittest.TestCase):

    def setUp(self):
        app = Flask(__name__)
        app.register_blueprint(
            reminder_bp,
            url_prefix="/api/v1/reminders"
        )
        self.client = app.test_client()

    def test_reminder_missing_required_fields(self):
        response = self.client.post(
            "/api/v1/reminders/",
            json={"reminder_id": "REM001"}
        )

        self.assertEqual(response.status_code, 400)

    def test_reminder_invalid_channel(self):
        response = self.client.post(
            "/api/v1/reminders/",
            json={
                "reminder_id": "REM001",
                "appt_id": "APT001",
                "channel": "whatsapp",
                "scheduled_at": "2026-12-25T10:00:00"
            }
        )

        self.assertEqual(response.status_code, 400)

    def test_reminder_invalid_date(self):
        response = self.client.post(
            "/api/v1/reminders/",
            json={
                "reminder_id": "REM001",
                "appt_id": "APT001",
                "channel": "email",
                "scheduled_at": "invalid-date"
            }
        )

        self.assertEqual(response.status_code, 400)

    def test_reminder_invalid_status(self):
        response = self.client.put(
            "/api/v1/reminders/REM001",
            json={"status": "completed"}
        )

        self.assertEqual(response.status_code, 400)


# =====================================================
# SPRINT 2 - FHIR TESTS
# =====================================================

class TestFHIR(unittest.TestCase):

    def setUp(self):
        self.start = datetime(2026, 12, 25, 10, 0)
        self.end = datetime(2026, 12, 25, 10, 15)

        self.appointment = SimpleNamespace(
            appt_id="APT001",
            patient_id="PAT001",
            slot_id="SLOT001",
            status="booked"
        )

        self.slot = SimpleNamespace(
            slot_id="SLOT001",
            provider_id="PROV001",
            start_at=self.start,
            end_at=self.end,
            status="open"
        )

    def test_appointment_fhir_conversion(self):
        result = appointment_to_fhir(
            self.appointment,
            self.slot
        )

        self.assertEqual(result["resourceType"], "Appointment")
        self.assertEqual(result["id"], "APT001")
        self.assertEqual(result["status"], "booked")
        self.assertEqual(
            result["participant"][0]["actor"]["reference"],
            "Patient/PAT001"
        )

    def test_cancelled_appointment_fhir_status(self):
        self.appointment.status = "cancelled"

        result = appointment_to_fhir(
            self.appointment,
            self.slot
        )

        self.assertEqual(result["status"], "cancelled")

    def test_no_show_fhir_status(self):
        self.appointment.status = "no_show"

        result = appointment_to_fhir(
            self.appointment,
            self.slot
        )

        self.assertEqual(result["status"], "noshow")

    def test_completed_fhir_status(self):
        self.appointment.status = "completed"

        result = appointment_to_fhir(
            self.appointment,
            self.slot
        )

        self.assertEqual(result["status"], "fulfilled")

    def test_invalid_appointment_status(self):
        self.appointment.status = "unknown"

        with self.assertRaises(ValueError):
            appointment_to_fhir(
                self.appointment,
                self.slot
            )

    def test_slot_fhir_conversion(self):
        result = slot_to_fhir(self.slot)

        self.assertEqual(result["resourceType"], "Slot")
        self.assertEqual(result["id"], "SLOT001")
        self.assertEqual(result["status"], "free")

    def test_booked_slot_fhir_status(self):
        self.slot.status = "booked"

        result = slot_to_fhir(self.slot)

        self.assertEqual(result["status"], "busy")

    def test_fhir_appointment_lookup(self):
        result = get_fhir_appointment(
            "APT001",
            {"APT001": self.appointment},
            {"SLOT001": self.slot}
        )

        self.assertEqual(result["id"], "APT001")

    def test_fhir_appointment_not_found(self):
        with self.assertRaises(ValueError):
            get_fhir_appointment(
                "APT999",
                {},
                {}
            )

    def test_fhir_slots_provider_filter(self):
        another_slot = SimpleNamespace(
            slot_id="SLOT002",
            provider_id="PROV002",
            start_at=self.start,
            end_at=self.end,
            status="booked"
        )

        result = get_fhir_slots(
            "PROV001",
            [self.slot, another_slot]
        )

        self.assertEqual(result["resourceType"], "Bundle")
        self.assertEqual(result["total"], 1)
        self.assertEqual(
            result["entry"][0]["resource"]["id"],
            "SLOT001"
        )

    def test_fhir_datetime_format(self):
        result = format_datetime(self.start)

        self.assertIn("2026-12-25T10:00:00", result)
        self.assertIn("+05:30", result)

    def test_invalid_fhir_datetime(self):
        with self.assertRaises(ValueError):
            format_datetime("not-a-date")


if __name__ == "__main__":
    unittest.main()
