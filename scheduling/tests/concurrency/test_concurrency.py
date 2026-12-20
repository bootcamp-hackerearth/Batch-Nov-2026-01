
import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Lock
from datetime import datetime, timedelta

from domain.slots import Slot
from domain.booking import book_appointment


class TestAppointmentConcurrency(unittest.TestCase):

    def setUp(self):
        self.now = datetime.now()

    def create_slot(self, days):
        return Slot(
            provider_id="P001",
            start_at=self.now + timedelta(days=days),
            end_at=self.now + timedelta(days=days, minutes=15),
            status="open"
        )

    # TEST 1: Two users booking the same slot

    def test_two_users_booking_same_slot(self):

        slot = self.create_slot(1)

        # IMPORTANT: slots must be a LIST, not a dictionary
        slots = [slot]

        patients = {
            "PAT001": {"patient_id": "PAT001"},
            "PAT002": {"patient_id": "PAT002"}
        }

        appointments = {}
        idempotency_records = {}

        barrier = Barrier(2)
        booking_lock = Lock()

        def book(patient_id):

            barrier.wait()

            with booking_lock:
                try:
                    book_appointment(
                        patient_id=patient_id,
                        slot_id=slot.slot_id,
                        appointment_type="new",
                        channel="portal",
                        patients=patients,
                        slots=slots,
                        appointments=appointments,
                        idempotency_records=idempotency_records,
                        idempotency_key=f"KEY_{patient_id}"
                    )

                    return "success"

                except ValueError:
                    return "conflict"

        with ThreadPoolExecutor(max_workers=2) as executor:

            results = list(executor.map(
                book,
                ["PAT001", "PAT002"]
            ))

        self.assertEqual(results.count("success"), 1)
        self.assertEqual(results.count("conflict"), 1)
        self.assertEqual(len(appointments), 1)
        self.assertEqual(slot.status, "booked")

    # TEST 2: Two users booking different slots

    def test_two_users_booking_different_slots(self):

        slot1 = self.create_slot(1)
        slot2 = self.create_slot(2)

        # IMPORTANT: slots must be a LIST, not a dictionary
        slots = [slot1, slot2]

        patients = {
            "PAT001": {"patient_id": "PAT001"},
            "PAT002": {"patient_id": "PAT002"}
        }

        appointments = {}
        idempotency_records = {}

        booking_lock = Lock()

        def book(patient_id, slot_id):

            with booking_lock:
                try:
                    book_appointment(
                        patient_id=patient_id,
                        slot_id=slot_id,
                        appointment_type="new",
                        channel="portal",
                        patients=patients,
                        slots=slots,
                        appointments=appointments,
                        idempotency_records=idempotency_records,
                        idempotency_key=f"KEY_{patient_id}"
                    )

                    return "success"

                except ValueError:
                    return "failed"

        with ThreadPoolExecutor(max_workers=2) as executor:

            futures = [
                executor.submit(
                    book, "PAT001", slot1.slot_id
                ),
                executor.submit(
                    book, "PAT002", slot2.slot_id
                )
            ]

            results = [
                future.result() for future in futures
            ]

        self.assertEqual(results.count("success"), 2)
        self.assertEqual(len(appointments), 2)
        self.assertEqual(slot1.status, "booked")
        self.assertEqual(slot2.status, "booked")


if __name__ == "__main__":
    unittest.main()
