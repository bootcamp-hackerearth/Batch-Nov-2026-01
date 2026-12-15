# F-06
# Depends on other files:
#   slots.py   -> SchedulingError, SlotManager.get_slot() / get_doctor(),
#                 Slot (slot_id, doctor_id, start_at, status)
#   booking.py -> BookingService.get_patient(), book(), add_audit()
# Used by:
#   changes.py -> calls offer_reopened_slot() after a cancel / reschedule
#   jobs/offer_expiry.py -> calls expire_offers()
from datetime import datetime, timedelta

from domain.slots import SchedulingError

OFFER_HOLD_MINUTES = 10  # R-06: an offer is held for 10 minutes


class WaitlistEntry:  # same fields as the waitlist_entry table in the document

    def __init__(self, entry_id, patient_id, provider_id, preferred_from, preferred_to, priority, created_at):
        self.entry_id = entry_id
        self.patient_id = patient_id
        self.provider_id = provider_id  # slots.py calls the same thing doctor_id
        self.preferred_from = preferred_from
        self.preferred_to = preferred_to
        self.priority = priority  # 1 = urgent, 2 = standard
        self.created_at = created_at
        self.status = "waiting"  # waiting, offered, booked, removed
        self.offer_expires_at = None
        self.offered_slot_id = None  # extra: remembers which slot was offered
        self.tried_slots = []  # extra: slots already offered to this entry


class Waitlist:

    def __init__(self, booking_service):
        self.booking = booking_service  # booking.py (also gives access to slots.py)
        self.entries = []  # oldest first, so list order = created_at order
        self.notifications = []  # messages "sent" to patients

    def _get_entry(self, entry_id):
        for entry in self.entries:
            if entry.entry_id == entry_id:
                return entry
        raise SchedulingError("Waitlist entry not found", 404)

    def _matches(self, entry, slot):
        # same conditions as the WHERE part of the algorithm in the document
        return (entry.status == "waiting" and entry.provider_id == slot.doctor_id
                and entry.preferred_from <= slot.start_at <= entry.preferred_to
                and slot.slot_id not in entry.tried_slots)

    def join(self, patient_id, provider_id, preferred_from, preferred_to, priority=2, now=None):
        self.booking.get_patient(patient_id)  # booking.py: error 404 if unknown
        self.booking.slot_manager.get_doctor(provider_id)  # slots.py: error 404 if unknown
        if priority not in [1, 2]:
            raise SchedulingError("priority must be 1 (urgent) or 2 (standard)", 422)
        if preferred_from >= preferred_to:
            raise SchedulingError("Preferred window is invalid", 422)
        entry = WaitlistEntry(f"W{len(self.entries) + 1}", patient_id, provider_id,
                              preferred_from, preferred_to, priority, now or datetime.now())
        self.entries.append(entry)
        return entry

    def offer_reopened_slot(self, slot, now):
        for priority in [1, 2]:  # urgent first, then standard
            for entry in self.entries:  # oldest first
                if entry.priority == priority and self._matches(entry, slot):
                    entry.status = "offered"
                    entry.offered_slot_id = slot.slot_id
                    entry.offer_expires_at = now + timedelta(minutes=OFFER_HOLD_MINUTES)
                    entry.tried_slots.append(slot.slot_id)
                    self.booking.add_audit("system", "offer", "waitlist", entry.entry_id, now)
                    self.notifications.append(
                        f"[SMS to {entry.patient_id}] Slot {slot.slot_id} ({slot.start_at:%d-%b %H:%M}) is free. "
                        f"Accept before {entry.offer_expires_at:%H:%M} ({entry.entry_id})")
                    return entry
        return None

    def expire_offers(self, now=None):
        now = now or datetime.now()
        new_offers = []
        for entry in self.entries:
            if entry.status == "offered" and now >= entry.offer_expires_at:
                entry.status = "waiting"
                slot = self.booking.slot_manager.get_slot(entry.offered_slot_id)
                next_entry = self.offer_reopened_slot(slot, now) if slot.status == "open" else None
                if next_entry:
                    new_offers.append(next_entry)
        return new_offers

    def accept_offer(self, entry_id, slot_id, now=None):
        now = now or datetime.now()
        entry = self._get_entry(entry_id)
        if entry.status != "offered" or entry.offered_slot_id != slot_id or now >= entry.offer_expires_at:
            raise SchedulingError("Offer expired or slot taken", 409)
        # the document gives only slot_id, so type "new" and channel "portal" are assumed here
        code, appt = self.booking.book(entry.patient_id, slot_id, "new", "portal",
                                       f"waitlist-{entry_id}-{slot_id}", now=now)
        entry.status = "booked"
        self.booking.add_audit("patient", "accept", "waitlist", entry_id, now)
        return code, appt


if __name__ == "__main__":
    from datetime import date
    from domain.booking import BookingService, Patient #patient.py is in allan's code.
    from domain.changes import ChangeService  # changes.py triggers the backfill on cancel
    from domain.slots import Doctor, SlotManager

    slots = SlotManager()
    slots.add_doctor(Doctor("D1", "Dr. Anita Rao", "cardiology", "CL1"))
    slots.generate_slots("D1", date(2026, 12, 1), "09:00", "09:15")  # one slot: S1
    booking = BookingService(slots)
    for patient_id in ["P1", "P2", "P3"]:
        booking.add_patient(Patient(patient_id, "Patient " + patient_id, "+919800000000", None))
    waitlist = Waitlist(booking)
    changes = ChangeService(booking, waitlist)

    now = datetime(2026, 11, 29, 10, 0)
    window_from, window_to = datetime(2026, 12, 1, 8, 0), datetime(2026, 12, 1, 12, 0)
    booking.book("P1", "S1", "new", "portal", "key-1", now=now)  # P1 takes the only slot
    waitlist.join("P2", "D1", window_from, window_to, 2, now=now)  # W1: standard, joined first
    waitlist.join("P3", "D1", window_from, window_to, 1, now=now)  # W2: urgent, joined later

    changes.cancel("A1", "other", "staff", now=now)  # slot reopens -> offer
    print("After cancel     :", [(e.patient_id, e.status) for e in waitlist.entries])
    later = now + timedelta(minutes=10)
    waitlist.expire_offers(later)  # nobody answered
    print("After 10 minutes :", [(e.patient_id, e.status) for e in waitlist.entries])
    try:
        waitlist.accept_offer("W2", "S1", now=later)  # P3 answers too late
    except SchedulingError as error:
        print(f"Late accept      : ERROR {error.status_code}: {error}")
    code, appt = waitlist.accept_offer("W1", "S1", now=later)
    print("P2 accepts       :", code, appt.appt_id)