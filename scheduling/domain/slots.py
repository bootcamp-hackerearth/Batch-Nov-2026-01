
from datetime import date, datetime, time, timedelta
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from scheduling.extensions import db
from scheduling.models import (
    SlotModel,
    ScheduleTemplateModel,
    ProviderModel,
)


# =====================================================
# CONSTANTS
# =====================================================

ALLOWED_SLOT_MINUTES = {5, 10, 15, 20, 30, 60}
DEFAULT_SLOT_MINUTES = 15
SLOT_HORIZON_DAYS = 90
MAX_SEARCH_DAYS = 60


# =====================================================
# F-01: GENERATE PROVIDER SLOTS
# =====================================================

def generate_slots(start_date=None):

    if start_date is None:
        start_date = date.today()

    if isinstance(start_date, datetime):
        start_date = start_date.date()

    horizon_end = start_date + timedelta(days=SLOT_HORIZON_DAYS)

    templates = db.session.execute(
        select(ScheduleTemplateModel).where(
            ScheduleTemplateModel.effective_from <= horizon_end,
            ScheduleTemplateModel.effective_to >= start_date
        )
    ).scalars().all()

    generated_count = 0

    try:
        for template in templates:

            if template.slot_minutes not in ALLOWED_SLOT_MINUTES:
                continue

            current_day = max(start_date, template.effective_from)
            last_day = min(horizon_end, template.effective_to)

            while current_day <= last_day:

                if current_day.isoweekday() == template.weekday:

                    current_time = template.start_time

                    while True:
                        slot_start = datetime.combine(
                            current_day, current_time
                        )

                        slot_end = slot_start + timedelta(
                            minutes=template.slot_minutes
                        )

                        if slot_end > datetime.combine(
                            current_day, template.end_time
                        ):
                            break

                        existing = db.session.execute(
                            select(SlotModel.slot_id).where(
                                SlotModel.provider_id == template.provider_id,
                                SlotModel.start_at == slot_start
                            )
                        ).scalar_one_or_none()

                        if existing is None:
                            slot = SlotModel(
                                slot_id=str(uuid4()),
                                provider_id=template.provider_id,
                                template_id=template.template_id,
                                start_at=slot_start,
                                end_at=slot_end,
                                status="open"
                            )

                            db.session.add(slot)
                            generated_count += 1

                        current_time = slot_end.time()

                current_day += timedelta(days=1)

        db.session.commit()

    except IntegrityError:
        db.session.rollback()
        raise ValueError(
            "A duplicate slot was detected. Please retry generation."
        )

    except Exception:
        db.session.rollback()
        raise

    return {
        "message": "Slot generation completed",
        "generated_count": generated_count,
        "from_date": start_date.isoformat(),
        "to_date": horizon_end.isoformat()
    }


# =====================================================
# F-02: SEARCH AVAILABLE SLOTS
# =====================================================

def search_slots(
    specialty=None,
    clinic_id=None,
    provider_id=None,
    date_from=None,
    date_to=None
):

    if not date_from or not date_to:
        raise ValueError("Both start and end dates are required.")

    if isinstance(date_from, datetime):
        date_from = date_from.date()

    if isinstance(date_to, datetime):
        date_to = date_to.date()

    if date_to < date_from:
        raise ValueError("End date must be after start date.")

    if (date_to - date_from).days > MAX_SEARCH_DAYS:
        raise ValueError("Search range cannot exceed 60 days.")

    start_datetime = datetime.combine(date_from, time.min)
    end_datetime = datetime.combine(
        date_to + timedelta(days=1), time.min
    )

    query = (
        select(SlotModel)
        .join(
            ProviderModel,
            SlotModel.provider_id == ProviderModel.provider_id
        )
        .where(
            SlotModel.status == "open",
            SlotModel.start_at >= start_datetime,
            SlotModel.start_at < end_datetime,
            ProviderModel.active.is_(True)
        )
    )

    if specialty:
        query = query.where(
            ProviderModel.specialty == specialty
        )

    if clinic_id:
        query = query.where(
            ProviderModel.clinic_id == clinic_id
        )

    if provider_id:
        query = query.where(
            ProviderModel.provider_id == provider_id
        )

    query = query.order_by(SlotModel.start_at)

    return db.session.execute(query).scalars().all()
