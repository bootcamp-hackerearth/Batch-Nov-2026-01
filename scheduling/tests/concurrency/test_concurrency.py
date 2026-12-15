import unittest
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from types import SimpleNamespace

from domain.slots import Slot
from domain.booking import book_appointment


class TestConcurrentBooking(unittest.TestCase):

    def test_two_users_book_same_slot(self):
        current_time = datetime.now().replace(second=0, microsecond=0)
        slots = [Slot(
    "PROV001",
    current_time + timedelta(days=2),
    current_time + timedelta(days=2, minutes=15)
)]
        patients = {
            "PAT001": SimpleNamespace(no_show_count_12m=0),
            "PAT002": SimpleNamespace(no_show_count_12m=0)
        }
        appointments = {}
        idempotency_records = {}
        start_together = Barrier(2)

        def make_booking(patient_id, idempotency_key):
            start_together.wait()
            try:
                book_appointment(
                    patient_id, slots[0].slot_id, "new", "portal",
                    patients, slots, appointments,
                    idempotency_records, idempotency_key, current_time
                )
                return "success"
            except ValueError:
                return "conflict"

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(
                lambda values: make_booking(values[0], values[1]),
                [("PAT001", "KEY001"), ("PAT002", "KEY002")]
            ))

        self.assertEqual(results.count("success"), 1)
        self.assertEqual(results.count("conflict"), 1)
        self.assertEqual(len(appointments), 1)


if __name__ == "__main__":
    unittest.main()
