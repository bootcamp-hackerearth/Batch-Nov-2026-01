import unittest
import time
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor

from scheduling.domain.slots import Slot, search_slots
from scheduling.domain.provider import Provider


class TestSlotSearchLoad(unittest.TestCase):

    def test_500_concurrent_slot_searches(self):
        current_time = datetime.now().replace(second=0, microsecond=0)
        provider = Provider("PR101", "Dr. Kumar", "cardiology", "CL001")
        providers = [provider]
        slots = []

        # Create slots across the next 30 days.
        for day in range(1, 31):
            slot_start = current_time + timedelta(days=day)
            slots.append(Slot(
            provider.provider_id,
            slot_start,
            slot_start + timedelta(minutes=15)
))

        def run_search(search_number):
            search_start = time.perf_counter()
            result = search_slots(
            slots, providers,
            date_from=current_time,
            date_to=current_time + timedelta(days=30)
)
            search_time = time.perf_counter() - search_start
            return result, search_time

        start_time = time.perf_counter()

        with ThreadPoolExecutor(max_workers=500) as executor:
            results = list(executor.map(run_search, range(500)))

        total_time = time.perf_counter() - start_time
        response_times = sorted(result[1] for result in results)
        percentile_95 = response_times[int(0.95 * len(response_times)) - 1]

        self.assertEqual(len(results), 500)
        self.assertTrue(all(len(result[0]) == 30 for result in results))

        print("\n500 slot searches completed.")
        print(f"Total time: {total_time:.4f} seconds")
        print(f"Average time per search: {total_time / 500:.6f} seconds")
        print(f"Approximate 95th percentile: {percentile_95:.6f} seconds")
        print("Document target: 95th percentile under 2 seconds.")
        self.assertLess(percentile_95, 2.0)


if __name__ == "__main__":
    unittest.main()
