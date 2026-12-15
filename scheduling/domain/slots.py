# F-01, F-02


class Slot:
    def __init__(self, slot_id, provider_id, start_at, end_at, status="open"):
        self.slot_id = slot_id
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