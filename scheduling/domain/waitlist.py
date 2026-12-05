import logging
import threading
from datetime import datetime, timedelta
from uuid import uuid4

from domain.booking import (
    APPOINTMENT_CHANNELS,
    APPOINTMENT_TYPES,
    book_appointment,
)


OFFER_HOLD_MINUTES = 10
WAITING = "waiting"
OFFERED = "offered"
BOOKED = "booked"
REMOVED = "removed"

logger = logging.getLogger(__name__)


class WaitlistEntry:
    def __init__(
        self,
        entry_id,
        patient_id,
        provider_id,
        preferred_from,
        preferred_to,
        priority,
        created_at,
        appointment_type,
        channel,
    ):
        self.entry_id = entry_id
        self.patient_id = patient_id
        self.provider_id = provider_id
        self.preferred_from = preferred_from
        self.preferred_to = preferred_to
        self.priority = priority
        self.created_at = created_at
        self.appointment_type = appointment_type
        self.channel = channel
        self.status = WAITING
        self.offer_expires_at = None
        self.offered_slot_id = None
        self.tried_slots = []


class Waitlist:
    def __init__(
        self,
        patients,
        providers,
        slots,
        appointments,
        idempotency_records,
        entries=None,
    ):
        self.patients = patients
        self.providers = providers
        self.slots = slots
        self.appointments = appointments
        self.idempotency_records = idempotency_records
        self.entries = entries if entries is not None else []
        self.notifications = []
        self._lock = threading.RLock()

    def _get_entry(self, entry_id):
        entry = next(
            (item for item in self.entries if item.entry_id == entry_id),
            None,
        )
        if entry is None:
            raise ValueError(f"Waitlist entry {entry_id} was not found.")
        return entry

    def _get_slot(self, slot_id):
        slot = next((item for item in self.slots if item.slot_id == slot_id), None)
        if slot is None:
            raise ValueError(f"Slot {slot_id} was not found.")
        return slot

    def _matches(self, entry, slot):
        return (
            entry.status == WAITING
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
        now=None,
        appointment_type="new",
        channel="portal",
    ):
        if patient_id not in self.patients:
            raise ValueError("Patient not found.")

        provider = self.providers.get(provider_id)
        if provider is None or not getattr(provider, "active", True):
            raise ValueError("Active provider not found.")
        if priority not in (1, 2):
            raise ValueError("Priority must be 1 (urgent) or 2 (standard).")
        if appointment_type not in APPOINTMENT_TYPES.values():
            raise ValueError("Invalid appointment type.")
        if channel not in APPOINTMENT_CHANNELS.values():
            raise ValueError("Invalid booking channel.")
        if preferred_from >= preferred_to:
            raise ValueError("Preferred window must have a start before its end.")

        now = now if now is not None else datetime.now()
        with self._lock:
            duplicate = any(
                entry.patient_id == patient_id
                and entry.provider_id == provider_id
                and entry.preferred_from == preferred_from
                and entry.preferred_to == preferred_to
                and entry.status in (WAITING, OFFERED)
                for entry in self.entries
            )
            if duplicate:
                raise ValueError("You already have an active entry for this window.")

            entry = WaitlistEntry(
                f"W-{uuid4()}",
                patient_id,
                provider_id,
                preferred_from,
                preferred_to,
                priority,
                now,
                appointment_type,
                channel,
            )
            self.entries.append(entry)
            return entry

    def offer_reopened_slot(self, slot, now=None):
        now = now if now is not None else datetime.now()
        with self._lock:
            if slot.status != "open" or slot.start_at <= now:
                return None

            for priority in (1, 2):
                for entry in self.entries:
                    if entry.priority != priority or not self._matches(entry, slot):
                        continue

                    entry.status = OFFERED
                    entry.offered_slot_id = slot.slot_id
                    entry.offer_expires_at = now + timedelta(
                        minutes=OFFER_HOLD_MINUTES
                    )
                    entry.tried_slots.append(slot.slot_id)
                    slot.status = "offered"

                    message = (
                        f"Slot {slot.slot_id} ({slot.start_at:%d-%b %H:%M}) "
                        f"is offered to patient {entry.patient_id}. "
                        f"Accept before {entry.offer_expires_at:%H:%M}."
                    )
                    self.notifications.append(message)
                    logger.info("Waitlist offer %s created for slot %s", entry.entry_id, slot.slot_id)
                    return entry

        return None

    def expire_offers(self, now=None):
        now = now if now is not None else datetime.now()
        new_offers = []

        with self._lock:
            for entry in list(self.entries):
                if (
                    entry.status != OFFERED
                    or entry.offer_expires_at is None
                    or now < entry.offer_expires_at
                ):
                    continue

                slot = self._get_slot(entry.offered_slot_id)
                entry.status = WAITING
                entry.offer_expires_at = None
                entry.offered_slot_id = None

                if slot.status == "offered":
                    slot.status = "open"
                    next_entry = self.offer_reopened_slot(slot, now)
                    if next_entry is not None:
                        new_offers.append(next_entry)

        return new_offers

    def get_offers_for_patient(self, patient_id, now=None):
        now = now if now is not None else datetime.now()
        self.expire_offers(now)
        with self._lock:
            return [
                entry
                for entry in self.entries
                if entry.patient_id == patient_id and entry.status == OFFERED
            ]

    def accept_offer(self, entry_id, slot_id, now=None):
        now = now if now is not None else datetime.now()
        self.expire_offers(now)

        with self._lock:
            entry = self._get_entry(entry_id)
            if (
                entry.status != OFFERED
                or entry.offered_slot_id != slot_id
                or entry.offer_expires_at is None
                or now >= entry.offer_expires_at
            ):
                raise ValueError("Waitlist offer expired or is no longer active.")

            slot = self._get_slot(slot_id)
            if slot.status != "offered":
                raise ValueError("The offered slot is no longer available.")

            appointment = book_appointment(
                entry.patient_id,
                slot_id,
                entry.appointment_type,
                entry.channel,
                self.patients,
                self.slots,
                self.appointments,
                self.idempotency_records,
                f"waitlist-{entry.entry_id}-{slot_id}",
                current_time=now,
                allow_waitlist_offer=True,
            )
            entry.status = BOOKED
            entry.offer_expires_at = None
            self.notifications.append(
                f"Patient {entry.patient_id} accepted slot {slot_id}."
            )
            return appointment
