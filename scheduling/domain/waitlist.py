# F-06

from datetime import datetime, timedelta
from uuid import uuid4

from domain.booking import book_appointment, cancel_patient_appointment
from domain.no_show import needs_staff_confirmation


# Constants
OFFER_HOLD_MINUTES = 10
PRIORITIES = {1: "urgent", 2: "standard"}


# Waitlist Entry Class

class WaitlistEntry:

    def __init__(self, patient_id, provider_id, preferred_from, preferred_to, priority, created_at):
        self._entry_id = str(uuid4())
        self.patient_id = patient_id
        self.provider_id = provider_id
        self.preferred_from = preferred_from
        self.preferred_to = preferred_to
        self.priority = priority
        self.status = "waiting"
        self.offer_expires_at = None
        self.created_at = created_at
        self.offered_slot_id = None
        self.tried_slots = []

    def __str__(self):
        return f"\nEntry Id: {self._entry_id}\nPatient Id: {self.patient_id}\nProvider Id: {self.provider_id}\nPriority: {PRIORITIES[self.priority]}\nStatus: {self.status}"

    @property
    def entry_id(self):
        return self._entry_id


# Join the waitlist

def join_waitlist(
    patient_id,
    provider_id,
    preferred_from,
    preferred_to,
    priority,
    patients,
    providers,
    waitlist,
    current_time=None
):
    if current_time is None:
        current_time = datetime.now()

    if patient_id not in patients:
        raise ValueError("Patient not found.")

    if provider_id not in providers or not providers[provider_id].active:
        raise ValueError("Provider not found or not active.")

    if priority not in PRIORITIES:
        raise ValueError("Priority must be 1 (urgent) or 2 (standard).")

    if preferred_from >= preferred_to:
        raise ValueError("Preferred window is invalid.")

    entry = WaitlistEntry(
        patient_id, provider_id, preferred_from, preferred_to, priority, current_time
    )

    waitlist[entry.entry_id] = entry

    return entry


# View the logged-in patient's waitlist entries

def view_patient_waitlist(patient_id, waitlist):
    print("\n--- My Waitlist ---")

    my_entries = [
        entry
        for entry in waitlist.values()
        if entry.patient_id == patient_id
    ]

    if not my_entries:
        print("You are not on any waitlist.")
        return

    for entry in my_entries:
        print(entry)


# Offer a reopened slot to the best waiting patient

def offer_slot(slot, waitlist, current_time=None):
    if current_time is None:
        current_time = datetime.now()

    # Urgent (1) first, then standard (2). Inside a priority the oldest entry comes first.
    for priority in PRIORITIES:
        candidates = [
            entry for entry in waitlist.values()
            if (
                entry.status == "waiting"
                and entry.priority == priority
                and entry.provider_id == slot.provider_id
                and entry.preferred_from <= slot.start_at <= entry.preferred_to
                and slot.slot_id not in entry.tried_slots
            )
        ]
        candidates.sort(key=lambda entry: entry.created_at)

        for entry in candidates:
                entry.status = "offered"
                entry.offered_slot_id = slot.slot_id
                entry.offer_expires_at = current_time + timedelta(minutes=OFFER_HOLD_MINUTES)
                entry.tried_slots.append(slot.slot_id)

                print(
                    f"Offer sent to patient {entry.patient_id}: slot {slot.slot_id} "
                    f"({slot.start_at:%d-%b %H:%M}) is free. "
                    f"Accept before {entry.offer_expires_at:%H:%M}."
                )
                return entry

    return None


# Cancel a patient's appointment, then offer the freed slot (BR-03)

def cancel_and_offer(
    patient_id,
    appointment_id,
    appointments,
    slots,
    waitlist,
    current_time=None
):
    cancel_patient_appointment(patient_id, appointment_id, appointments, slots, current_time)

    slot_id = appointments[appointment_id]["slot_id"]
    slot = next((s for s in slots if s.slot_id == slot_id), None)

    if slot is not None:
        offer_slot(slot, waitlist, current_time)


# Job: offers that were not accepted in 10 minutes go to the next patient

def expire_offers(waitlist, slots, current_time=None):
    if current_time is None:
        current_time = datetime.now()

    new_offers = []

    for entry in waitlist.values():
        if entry.status == "offered" and current_time >= entry.offer_expires_at:
            entry.status = "waiting"

            slot = next((s for s in slots if s.slot_id == entry.offered_slot_id), None)

            if slot is not None and slot.status == "open":
                next_entry = offer_slot(slot, waitlist, current_time)

                if next_entry is not None:
                    new_offers.append(next_entry)

    return new_offers


# Accept an offered slot

def accept_offer(
    entry_id,
    slot_id,
    waitlist,
    patients,
    slots,
    appointments,
    idempotency_records,
    current_time=None,
    staff_confirmed=False
):
    if current_time is None:
        current_time = datetime.now()

    entry = waitlist.get(entry_id)

    if entry is None:
        raise ValueError("Waitlist entry not found.")

    if (
        entry.status != "offered"
        or entry.offered_slot_id != slot_id
        or current_time >= entry.offer_expires_at
    ):
        raise ValueError("Offer expired or slot taken.")

    if needs_staff_confirmation(entry.patient_id, patients) and not staff_confirmed:
        raise ValueError("Staff confirmation is required (3 no-shows in 12 months).")

    # The document gives only the slot, so type "new" and channel "portal" are used
    appointment = book_appointment(
        entry.patient_id,
        slot_id,
        "new",
        "portal",
        patients,
        slots,
        appointments,
        idempotency_records,
        f"waitlist-{entry_id}-{slot_id}",
        current_time
    )

    entry.status = "booked"

    return appointment


if __name__ == "__main__":
    # Demo. Run from the project folder:   python -m domain.waitlist
    from domain.patient import Patient
    from domain.provider import Provider
    from domain.slots import Slot

    current_time = datetime(2026, 11, 29, 10, 0)

    provider = Provider("Dr. Anita Rao", "cardiology", "CL1")
    providers = {provider.provider_id: provider}

    patients = {}
    for name in ["Ravi Kumar", "Sneha Iyer", "Karthik Raj"]:
        patient = Patient(name, "1990-05-20", "+919800000000")
        patients[patient.patient_id] = patient
    ravi, sneha, karthik = patients.values()

    slots = [Slot("S001", provider.provider_id, datetime(2026, 12, 1, 9, 0), datetime(2026, 12, 1, 9, 15))]
    appointments = {}
    idempotency_records = {}
    waitlist = {}

    window_from, window_to = datetime(2026, 12, 1, 8, 0), datetime(2026, 12, 1, 12, 0)

    appointment = book_appointment(ravi.patient_id, "S001", "new", "portal", patients, slots,
                                   appointments, idempotency_records, "key-1", current_time)
    sneha_entry = join_waitlist(sneha.patient_id, provider.provider_id, window_from, window_to, 2,
                                patients, providers, waitlist, current_time)
    karthik_entry = join_waitlist(karthik.patient_id, provider.provider_id, window_from, window_to, 1,
                                  patients, providers, waitlist, current_time)

    cancel_and_offer(ravi.patient_id, appointment["appt_id"], appointments, slots, waitlist, current_time)
    print("After cancel     :", sneha_entry.status, "/", karthik_entry.status, "(Sneha / Karthik)")

    later = current_time + timedelta(minutes=10)
    expire_offers(waitlist, slots, later)
    print("After 10 minutes :", sneha_entry.status, "/", karthik_entry.status, "(Sneha / Karthik)")

    try:
        accept_offer(karthik_entry.entry_id, "S001", waitlist, patients, slots,
                     appointments, idempotency_records, later)
    except ValueError as error:
        print("Late accept      : Error:", error)

    appointment = accept_offer(sneha_entry.entry_id, "S001", waitlist, patients, slots,
                               appointments, idempotency_records, later)
    print("Sneha accepts    :", appointment["status"])