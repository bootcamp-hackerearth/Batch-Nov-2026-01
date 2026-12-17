
import unittest
from datetime import datetime, timedelta
from types import SimpleNamespace

from scheduling.domain.slots import Slot, search_slots
from scheduling.domain.booking import book_appointment, cancel_patient_appointment
from scheduling.domain.provider import Provider
from scheduling.domain.waitlist import Waitlist


class TestPatientScheduling(unittest.TestCase):

    def setUp(self):
        self.current_time = datetime.now().replace(second=0, microsecond=0)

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


if __name__ == "__main__":
    unittest.main()
