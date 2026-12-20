
from datetime import datetime, timedelta

from scheduling.extensions import db
from scheduling.models import WaitlistEntryModel, SlotModel


OFFER_HOLD_MINUTES = 10


def offer_reopened_slot(slot, now=None):
    now = now or datetime.now()

    if slot.status != "open" or slot.start_at <= now:
        return None

    entries = db.session.execute(
        db.select(WaitlistEntryModel)
        .where(
            WaitlistEntryModel.status == "waiting",
            WaitlistEntryModel.provider_id == slot.provider_id,
            WaitlistEntryModel.preferred_from <= slot.start_at,
            WaitlistEntryModel.preferred_to >= slot.start_at,
        )
        .order_by(
            WaitlistEntryModel.priority.asc(),
            WaitlistEntryModel.created_at.asc()
        )
        .with_for_update()
    ).scalars().all()

    if not entries:
        return None

    entry = entries[0]

    entry.status = "offered"
    entry.offered_slot_id = slot.slot_id
    entry.offer_expires_at = now + timedelta(
        minutes=OFFER_HOLD_MINUTES
    )

    slot.status = "offered"

    return entry



def expire_waitlist_offers(now=None):
    now = now or datetime.now()
    expired_count = 0

    expired_entries = db.session.execute(
        db.select(WaitlistEntryModel)
        .where(
            WaitlistEntryModel.status == "offered",
            WaitlistEntryModel.offer_expires_at <= now
        )
        .with_for_update()
    ).scalars().all()

    for entry in expired_entries:
        old_slot_id = entry.offered_slot_id

        entry.status = "waiting"
        entry.offered_slot_id = None
        entry.offer_expires_at = None

        if old_slot_id:
            slot = db.session.execute(
                db.select(SlotModel)
                .where(SlotModel.slot_id == old_slot_id)
                .with_for_update()
            ).scalar_one_or_none()

            if slot and slot.status == "offered":
                slot.status = "open"

                next_entry = offer_reopened_slot(slot, now)

                if next_entry:
                    db.session.flush()

        expired_count += 1

    db.session.commit()
    return expired_count

def process_reopened_slot(slot_id):
    slot = db.session.get(SlotModel, slot_id)

    if slot is None:
        raise ValueError("Slot not found")

    if slot.status != "open":
        raise ValueError("Slot is not open")

    entry = offer_reopened_slot(slot)
    db.session.commit()

    return entry

