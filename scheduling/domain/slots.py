# F-01, F-02

from uuid import uuid4


class SchedulingError(Exception):
    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.status_code = status_code


class Slot:

    def __init__(
        self,
        provider_id,
        start_at,
        end_at,
        status="open",
        slot_id=None
    ):
        self.slot_id = slot_id or str(uuid4())
        self.provider_id = provider_id
        self.start_at = start_at
        self.end_at = end_at
        self.status = status

    def __str__(self):
        return (
            f"Slot Details\n"
            f" Slot Id: {self.slot_id}\n"
            f"Provider: {self.provider_id}\n"
            f"Start Time: {self.start_at}\n"
            f"End Time: {self.end_at}\n"
            f"Status: {self.status}"
        )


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


def search_slots(slots, providers, date_from, date_to):

    if date_to < date_from:
        raise ValueError("End date cannot be before start date.")

    if date_to - date_from > __import__("datetime").timedelta(days=60):
        raise ValueError("Slot search cannot exceed 60 days.")

    provider_ids = {
        provider.provider_id
        for provider in providers
    }

    found_slots = [
        slot for slot in slots
        if slot.provider_id in provider_ids
        and slot.status == "open"
        and date_from <= slot.start_at <= date_to
    ]

    found_slots.sort(key=lambda slot: slot.start_at)

    return found_slots