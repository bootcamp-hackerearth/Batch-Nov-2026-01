# F-06

from datetime import datetime, timedelta
from uuid import uuid4

from scheduling.domain.slots import SchedulingError


OFFER_HOLD_MINUTES = 10


class WaitlistEntry:

    def __init__(
        self,
        entry_id,
        patient_id,
        provider_id,
        preferred_from,
        preferred_to,
        priority,
        created_at
    ):
        self.entry_id = entry_id
        self.patient_id = patient_id
        self.provider_id = provider_id
        self.preferred_from = preferred_from
        self.preferred_to = preferred_to
        self.priority = priority
        self.created_at = created_at
        self.status = "waiting"
        self.offer_expires_at = None
        self.offered_slot_id = None
        self.tried_slots = []


class Waitlist:

    def __init__(
        self,
        patients,
        provider_lookup,
        slots,
        appointments,
        idempotency_records
    ):
        self.patients = patients
        self.provider_lookup = provider_lookup
        self.slots = slots
        self.appointments = appointments
        self.idempotency_records = idempotency_records
        self.entries = []
        self.notifications = []

    def _get_entry(self, entry_id):

        for entry in self.entries:
            if entry.entry_id == entry_id:
                return entry

        raise SchedulingError("Waitlist entry not found", 404)

    def _matches(self, entry, slot):

        return (
            entry.status == "waiting"
            and entry.provider_id == slot.provider_id
            and entry.preferred_from <= slot.start_at <= entry.preferred_to
            and slot.slot_id not in entry.tried_slots
        )

    def join(
        self,
        patient_id,
        provider_id,
        preferred_from,
        preferred_to,
        priority=2,
        now=None
    ):

        if patient_id not in self.patients:
            raise SchedulingError("Patient not found", 404)

        if provider_id not in self.provider_lookup:
            raise SchedulingError("Provider not found", 404)

        if priority not in [1, 2]:
            raise SchedulingError(
                "Priority must be 1 (urgent) or 2 (standard)",
                422
            )

        if preferred_from >= preferred_to:
            raise SchedulingError("Preferred window is invalid", 422)

        entry = WaitlistEntry(
            str(uuid4()),
            patient_id,
            provider_id,
            preferred_from,
            preferred_to,
            priority,
            now or datetime.now()
        )

        self.entries.append(entry)

        return entry

    def offer_reopened_slot(self, slot, now=None):

        now = now or datetime.now()

        for priority in [1, 2]:

            for entry in self.entries:

                if entry.priority == priority and self._matches(entry, slot):
                    entry.status = "offered"
                    entry.offered_slot_id = slot.slot_id
                    entry.offer_expires_at = (
                            now + timedelta(minutes=OFFER_HOLD_MINUTES)
                    )

                    entry.tried_slots.append(slot.slot_id)

                    slot.status = "offered"

                    self.notifications.append(
                        f"Slot {slot.slot_id} offered to {entry.patient_id}"
                    )

                    return entry

        return None

    def expire_offers(self, now=None):

        now = now or datetime.now()

        new_offers = []

        for entry in self.entries:

            if (
                entry.status == "offered"
                and now >= entry.offer_expires_at
            ):

                entry.status = "waiting"

                slot = next(
                    (
                        s for s in self.slots
                        if s.slot_id == entry.offered_slot_id
                    ),
                    None
                )

                if slot is not None:

                    slot.status = "open"

                    next_entry = self.offer_reopened_slot(slot, now)

                    if next_entry:
                        new_offers.append(next_entry)

        return new_offers

    def accept_offer(self, entry_id, slot_id, now=None):

        from scheduling.domain.booking import book_appointment

        now = now or datetime.now()

        entry = self._get_entry(entry_id)

        if (
            entry.status != "offered"
            or entry.offered_slot_id != slot_id
            or now >= entry.offer_expires_at
        ):
            raise SchedulingError("Offer expired or slot taken", 409)

        appointment = book_appointment(
            entry.patient_id,
            slot_id,
            "new",
            "portal",
            self.patients,
            self.slots,
            self.appointments,
            self.idempotency_records,
            f"waitlist-{entry_id}-{slot_id}",
            current_time=now,
            allow_waitlist_offer=True
        )

        entry.status = "booked"

        return appointment