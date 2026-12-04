# F-01, F-02

from datetime import date, datetime, time, timedelta
from types import SimpleNamespace


# =====================================================
# CONSTANTS
# =====================================================

ALLOWED_SLOT_MINUTES = {5, 10, 15, 20, 30, 60}
DEFAULT_SLOT_MINUTES = 15
SLOT_HORIZON_DAYS = 90
MAX_SEARCH_DAYS = 60

slot_id_counter = 1
 
def generate_slot_id():
    global slot_id_counter
 
    slot_id = f"SLOT{slot_id_counter:03d}"
    slot_id_counter += 1
 
    return slot_id


# Slot Class

class Slot:
    def __init__(self, provider_id, start_at, end_at, status="open"):
        self.slot_id = generate_slot_id()
        self.provider_id = provider_id
        self.start_at = start_at
        self.end_at = end_at
        self.status = status

    def __str__(self):
        return f"Slot Details\n Slot Id: {self.slot_id}\nProvider: {self.provider_id}\nStart Time: {self.start_at}\nEnd Time: {self.end_at}\nStatus: {self.status}"



def view_available_slots(slots):
    print("\n--- Available Appointment Slots ---")

    available_slots = [
        slot for slot in slots
        if slot.status == "open"
    ]

    available_slots.sort(key=lambda slot: slot.start_at)

    if not available_slots:
        print("No available slots found.")
        return

    for slot in available_slots:
        print(f"\nSlot ID: {slot.slot_id}")
        print(f"Provider ID: {slot.provider_id}")
        print(f"Date: {slot.start_at.date()}")
        print(f"Start Time: {slot.start_at.time()}")
        print(f"End Time: {slot.end_at.time()}")

# =====================================================
# F-01: GENERATE PROVIDER SLOTS
# =====================================================

def generate_slots(templates, existing_slots, start_date=None):

    if start_date is None:
        start_date = date.today()

    horizon_end = start_date + timedelta(days=SLOT_HORIZON_DAYS)

    existing_keys = {
        (slot.provider_id, slot.start_at)
        for slot in existing_slots
    }

    generated_slots = []

    for template in templates:

        if (
            template.effective_from > horizon_end
            or template.effective_to < start_date
        ):
            continue

        current_day = max(start_date, template.effective_from)
        last_day = min(horizon_end, template.effective_to)

        while current_day <= last_day:

            if current_day.isoweekday() == template.weekday:

                current_time = template.start_time

                while (
                    datetime.combine(current_day, current_time)
                    + timedelta(minutes=template.slot_minutes)
                    <= datetime.combine(current_day, template.end_time)
                ):

                    slot_start = datetime.combine(
                        current_day, current_time
                    )

                    slot_end = slot_start + timedelta(
                        minutes=template.slot_minutes
                    )

                    key = (template.provider_id, slot_start)

                    if key not in existing_keys:

                        new_slot = Slot(
                            provider_id=template.provider_id,
                            start_at=slot_start,
                            end_at=slot_end,
                            status="open"
                        )

                        generated_slots.append(new_slot)
                        existing_keys.add(key)

                    current_time = (
                        datetime.combine(current_day, current_time)
                        + timedelta(minutes=template.slot_minutes)
                    ).time()

            current_day += timedelta(days=1)

    return generated_slots


# =====================================================
# F-02: SEARCH AVAILABLE SLOTS
# =====================================================

def search_slots(
    slots,
    providers,
    specialty=None,
    clinic_id=None,
    provider_id=None,
    date_from=None,
    date_to=None
):

    if date_from is None or date_to is None:
        raise ValueError("Both start and end dates are required.")

    if date_to < date_from:
        raise ValueError("End date must be after start date.")

    if date_to - date_from > timedelta(days=60):
        raise ValueError("Search range cannot exceed 60 days.")

    provider_lookup = {
        provider.provider_id: provider
        for provider in providers
    }

    matching_slots = []

    for slot in slots:

        if slot.status != "open":
            continue

        if not (date_from <= slot.start_at <= date_to):
            continue

        provider = provider_lookup.get(slot.provider_id)

        if provider is None:
            continue

        if specialty and provider.specialty != specialty:
            continue

        if clinic_id and provider.clinic_id != clinic_id:
            continue

        if provider_id and provider.provider_id != provider_id:
            continue

        matching_slots.append(slot)

    matching_slots.sort(key=lambda slot: slot.start_at)

    return matching_slots


def view_available_slots(slots):
    print("\n--- Available Appointment Slots ---")

    available_slots = [
        slot for slot in slots
        if slot.status == "open"
    ]

    available_slots.sort(key=lambda slot: slot.start_at)

    if not available_slots:
        print("No available slots found.")
        return

    for slot in available_slots:
        print(f"\nSlot ID: {slot.slot_id}")
        print(f"Provider ID: {slot.provider_id}")
        print(f"Date: {slot.start_at.date()}")
        print(f"Start Time: {slot.start_at.time()}")
        print(f"End Time: {slot.end_at.time()}")

# =====================================================
# TESTING SECTION: F-01 AND F-02
# =====================================================

if __name__ == "__main__":

    today = date.today()

    # -------------------------------------------------
    # TEST 1: SLOT GENERATION FOR ALL DURATIONS
    # -------------------------------------------------

    print("\n========== TEST 1: SLOT GENERATION ==========")

    durations = {
        5: 12,
        10: 6,
        15: 4,
        20: 3,
        30: 2,
        60: 1
    }

    for duration, expected_count in durations.items():

        template = SimpleNamespace(
            provider_id="P101",
            weekday=today.isoweekday(),
            start_time=time(9, 0),
            end_time=time(10, 0),
            slot_minutes=duration,
            effective_from=today,
            effective_to=today
        )

        generated = generate_slots(
            templates=[template],
            existing_slots=[]
        )

        print(
            f"{duration} minutes: "
            f"{len(generated)} slots generated"
        )

        assert len(generated) == expected_count

    print("All slot duration tests passed!")

    # -------------------------------------------------
    # TEST 2: DUPLICATE SLOT PREVENTION
    # -------------------------------------------------

    print("\n========== TEST 2: DUPLICATE PREVENTION ==========")

    template = SimpleNamespace(
        provider_id="P101",
        weekday=today.isoweekday(),
        start_time=time(9, 0),
        end_time=time(10, 0),
        slot_minutes=30,
        effective_from=today,
        effective_to=today
    )

    generated = generate_slots(
        templates=[template],
        existing_slots=[]
    )

    duplicate_test = generate_slots(
        templates=[template],
        existing_slots=generated
    )

    assert len(duplicate_test) == 0

    print("Duplicate prevention test passed!")

    # -------------------------------------------------
    # SAMPLE PROVIDER
    # -------------------------------------------------

    provider = SimpleNamespace(
        provider_id="P101",
        specialty="Cardiology",
        clinic_id="C101"
    )

    date_from = datetime.combine(today, time.min)
    date_to = datetime.combine(today, time.max)

    # -------------------------------------------------
    # TEST 3: SEARCH BY SPECIALTY
    # -------------------------------------------------

    print("\n========== TEST 3: SPECIALTY SEARCH ==========")

    results = search_slots(
        slots=generated,
        providers=[provider],
        specialty="Cardiology",
        date_from=date_from,
        date_to=date_to
    )

    assert len(results) == 2

    print("Specialty search test passed!")

    # -------------------------------------------------
    # TEST 4: SEARCH BY CLINIC
    # -------------------------------------------------

    print("\n========== TEST 4: CLINIC SEARCH ==========")

    results = search_slots(
        slots=generated,
        providers=[provider],
        clinic_id="C101",
        date_from=date_from,
        date_to=date_to
    )

    assert len(results) == 2

    print("Clinic search test passed!")

    # -------------------------------------------------
    # TEST 5: SEARCH BY PROVIDER
    # -------------------------------------------------

    print("\n========== TEST 5: PROVIDER SEARCH ==========")

    results = search_slots(
        slots=generated,
        providers=[provider],
        provider_id="P101",
        date_from=date_from,
        date_to=date_to
    )

    assert len(results) == 2

    print("Provider search test passed!")

    # -------------------------------------------------
    # TEST 6: ONLY OPEN SLOTS SHOULD BE RETURNED
    # -------------------------------------------------

    print("\n========== TEST 6: OPEN SLOT FILTER ==========")

    booked_slot = Slot(
        provider_id="P101",
        start_at=datetime.combine(today, time(10, 0)),
        end_at=datetime.combine(today, time(10, 30)),
        status="booked"
    )

    all_slots = generated + [booked_slot]

    results = search_slots(
        slots=all_slots,
        providers=[provider],
        date_from=date_from,
        date_to=date_to
    )

    assert len(results) == 2

    print("Open slot filtering test passed!")

    # -------------------------------------------------
    # TEST 7: RESULTS MUST BE SORTED BY START TIME
    # -------------------------------------------------

    print("\n========== TEST 7: SORTING ==========")

    reversed_slots = generated[::-1]

    results = search_slots(
        slots=reversed_slots,
        providers=[provider],
        date_from=date_from,
        date_to=date_to
    )

    assert results == sorted(
        results,
        key=lambda slot: slot.start_at
    )

    print("Slot sorting test passed!")

    # -------------------------------------------------
    # TEST 8: SEARCH RANGE LIMIT
    # -------------------------------------------------

    print("\n========== TEST 8: 60-DAY SEARCH LIMIT ==========")

    try:

        search_slots(
            slots=generated,
            providers=[provider],
            date_from=date_from,
            date_to=datetime.combine(
                today + timedelta(days=61),
                time.max
            )
        )

        assert False, "Expected ValueError was not raised."

    except ValueError:
        print("60-day search limit test passed!")

    # -------------------------------------------------
    # TEST 9: INVALID DATE RANGE
    # -------------------------------------------------

    print("\n========== TEST 9: INVALID DATE RANGE ==========")

    try:

        search_slots(
            slots=generated,
            providers=[provider],
            date_from=date_to,
            date_to=date_from
        )

        assert False, "Expected ValueError was not raised."

    except ValueError:
        print("Invalid date range test passed!")

    # -------------------------------------------------
    # FINAL RESULT
    # -------------------------------------------------

    print("\n====================================")
    print("ALL BASIC TESTS PASSED SUCCESSFULLY!")
    print("====================================")