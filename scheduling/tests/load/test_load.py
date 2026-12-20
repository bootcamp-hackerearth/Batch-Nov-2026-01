
import unittest
import time
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor

from domain.slots import Slot, search_slots
from domain.provider import Provider


# =====================================================
# SPRINT 1 - SLOT SEARCH LOAD TEST
# =====================================================

class TestSlotSearchLoad(unittest.TestCase):

    def test_500_concurrent_slot_searches(self):

        current_time = datetime.now().replace(
            second=0, microsecond=0
        )

        provider = Provider(
            "PR101", "Dr. Kumar", "cardiology", "CL001"
        )

        providers = [provider]
        slots = []

        # Create 30 slots across the next 30 days.
        for day in range(1, 31):

            slot_start = current_time + timedelta(days=day)

            slots.append(
                Slot(
                    provider.provider_id,
                    slot_start,
                    slot_start + timedelta(minutes=15)
                )
            )

        def run_search(search_number):

            search_start = time.perf_counter()

            result = search_slots(
                slots,
                providers,
                date_from=current_time,
                date_to=current_time + timedelta(days=30)
            )

            search_time = time.perf_counter() - search_start

            return result, search_time

        start_time = time.perf_counter()

        with ThreadPoolExecutor(max_workers=50) as executor:

            results = list(
                executor.map(run_search, range(500))
            )

        total_time = time.perf_counter() - start_time

        response_times = sorted(
            result[1] for result in results
        )

        percentile_95 = response_times[
            int(0.95 * len(response_times)) - 1
        ]

        self.assertEqual(len(results), 500)

        self.assertTrue(
            all(len(result[0]) == 30 for result in results)
        )

        print("\n========== SPRINT 1 LOAD TEST ==========")
        print("500 slot searches completed.")
        print(f"Total time: {total_time:.4f} seconds")
        print(
            f"Average time: {total_time / 500:.6f} seconds"
        )
        print(
            f"95th percentile: {percentile_95:.6f} seconds"
        )

        self.assertLess(percentile_95, 2.0)


# =====================================================
# SPRINT 2 - APPOINTMENT SERVICE LOAD TEST
# =====================================================


class TestAppointmentServiceLoad(unittest.TestCase):

    def test_100_appointment_service_calls(self):

        from unittest.mock import MagicMock, patch

        from api.services.appointment_service import (
            book_appointment
        )

        response_times = []

        start_time = time.perf_counter()

        for number in range(1, 101):

            patient = MagicMock()
            slot = MagicMock()
            slot.status = "open"

            session = MagicMock()

            session.get.side_effect = [
                None,
                patient,
                slot
            ]

            session_context = MagicMock()
            session_context.__enter__.return_value = session

            session_factory = MagicMock()
            session_factory.begin.return_value = session_context

            data = {
                "appt_id": f"APT{number:03d}",
                "patient_id": "PAT001",
                "slot_id": f"SLOT{number:03d}",
                "type": "consultation",
                "channel": "web"
            }

            request_start = time.perf_counter()

            with patch(
                "api.services.appointment_service.SessionLocal",
                session_factory
            ):
                result, status_code = book_appointment(data)

            elapsed = time.perf_counter() - request_start

            self.assertEqual(status_code, 201)
            self.assertEqual(result["status"], "booked")

            response_times.append(elapsed)

        total_time = time.perf_counter() - start_time

        response_times.sort()

        percentile_95 = response_times[
            int(0.95 * len(response_times)) - 1
        ]

        print("\n========== SPRINT 2 SERVICE LOAD TEST ==========")
        print("100 appointment service calls completed.")
        print(f"Total time: {total_time:.4f} seconds")
        print(f"Average time: {total_time / 100:.6f} seconds")
        print(f"95th percentile: {percentile_95:.6f} seconds")



if __name__ == "__main__":
    unittest.main()
