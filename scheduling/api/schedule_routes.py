
from datetime import date, time

from flask import Blueprint, request
from sqlalchemy.exc import IntegrityError

from scheduling.extensions import db
from scheduling.models import ProviderModel, ScheduleTemplateModel


schedule_bp = Blueprint(
    "schedules",
    __name__,
    url_prefix="/api/v1/providers"
)


# CREATE SCHEDULE TEMPLATE
@schedule_bp.post("/<string:provider_id>/schedule-templates")
def create_schedule_template(provider_id):

    data = request.get_json(silent=True)

    if not data:
        return {"error": "JSON request body is required"}, 400

    provider = db.session.get(ProviderModel, provider_id)

    if provider is None:
        return {"error": "Provider not found"}, 404

    required_fields = [
        "weekday",
        "start_time",
        "end_time",
        "slot_minutes",
        "clinic_id",
        "effective_from",
        "effective_to"
    ]

    for field in required_fields:
        if field not in data or data[field] is None:
            return {"error": f"{field} is required"}, 400

    try:
        weekday = int(data["weekday"])
        slot_minutes = int(data["slot_minutes"])

        start_time = time.fromisoformat(data["start_time"])
        end_time = time.fromisoformat(data["end_time"])

        effective_from = date.fromisoformat(data["effective_from"])
        effective_to = date.fromisoformat(data["effective_to"])

    except (ValueError, TypeError):
        return {"error": "Invalid date, time, weekday or slot duration"}, 400

    if not 0 <= weekday <= 6:
        return {"error": "Weekday must be between 0 and 6"}, 400

    if start_time >= end_time:
        return {"error": "End time must be after start time"}, 400

    if slot_minutes not in {5, 10, 15, 20, 30, 60}:
        return {"error": "Invalid slot duration"}, 400

    if effective_from > effective_to:
        return {"error": "Invalid effective date range"}, 400

    if data["clinic_id"] != provider.clinic_id:
        return {"error": "Clinic does not match provider clinic"}, 400

    is_urgent = data.get("is_urgent", False)

    if not isinstance(is_urgent, bool):
        return {"error": "is_urgent must be true or false"}, 400

    template = ScheduleTemplateModel(
        provider_id=provider_id,
        weekday=weekday,
        start_time=start_time,
        end_time=end_time,
        slot_minutes=slot_minutes,
        clinic_id=data["clinic_id"],
        effective_from=effective_from,
        effective_to=effective_to,
        is_urgent=is_urgent
    )

    try:
        db.session.add(template)
        db.session.commit()

        return {
            "message": "Schedule template created successfully",
            "template_id": template.template_id,
            "provider_id": provider_id
        }, 201

    except IntegrityError:
        db.session.rollback()
        return {"error": "Unable to create schedule template"}, 409

    except Exception:
        db.session.rollback()
        return {"error": "Internal server error"}, 500


# GET PROVIDER SCHEDULE TEMPLATES
@schedule_bp.get("/<string:provider_id>/schedule-templates")
def get_schedule_templates(provider_id):

    provider = db.session.get(ProviderModel, provider_id)

    if provider is None:
        return {"error": "Provider not found"}, 404

    templates = db.session.execute(
        db.select(ScheduleTemplateModel).where(
            ScheduleTemplateModel.provider_id == provider_id
        )
    ).scalars().all()

    return {
        "provider_id": provider_id,
        "templates": [
            {
                "template_id": t.template_id,
                "weekday": t.weekday,
                "start_time": t.start_time.isoformat(),
                "end_time": t.end_time.isoformat(),
                "slot_minutes": t.slot_minutes,
                "clinic_id": t.clinic_id,
                "effective_from": t.effective_from.isoformat(),
                "effective_to": t.effective_to.isoformat(),
                "is_urgent": t.is_urgent
            }
            for t in templates
        ]
    }, 200
