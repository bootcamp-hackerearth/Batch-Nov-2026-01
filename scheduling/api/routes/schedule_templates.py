from datetime import date, time
from uuid import uuid4

from flask import Blueprint, jsonify, request

from scheduling.api.auth import role_required
from scheduling.api.database import get_session
from scheduling.api.errors import ApiError
from scheduling.api.models.schedule_template import ScheduleTemplate
from scheduling.api.services.schedule_template_service import ScheduleTemplateService
from scheduling.api.serialization import serialize_model


schedule_template_bp = Blueprint("schedule_templates", __name__)


@schedule_template_bp.get("")
@role_required("admin", "patient", "provider")
def list_schedule_templates():
    session = get_session()
    try:
        templates = ScheduleTemplateService(session).list(
            provider_id=request.args.get("provider_id")
        )
        return jsonify([serialize_model(template) for template in templates])
    finally:
        session.close()


@schedule_template_bp.post("")
@role_required("admin")
def create_schedule_template():
    payload = request.get_json(silent=True) or {}
    required = ("provider_id", "clinic_id", "weekday", "start_time",
                "end_time", "effective_from")
    if any(field not in payload for field in required):
        raise ApiError("Missing required schedule template fields")
    template = ScheduleTemplate(
        template_id=str(uuid4()),
        provider_id=payload["provider_id"],
        clinic_id=payload["clinic_id"],
        weekday=int(payload["weekday"]),
        start_time=time.fromisoformat(payload["start_time"]),
        end_time=time.fromisoformat(payload["end_time"]),
        slot_minutes=int(payload.get("slot_minutes", 15)),
        effective_from=date.fromisoformat(payload["effective_from"]),
        effective_to=(
            date.fromisoformat(payload["effective_to"])
            if payload.get("effective_to")
            else None
        ),
    )
    session = get_session()
    try:
        created = ScheduleTemplateService(session).create(template)
        return jsonify(serialize_model(created)), 201
    finally:
        session.close()


@schedule_template_bp.patch("/<template_id>")
@role_required("admin")
def update_schedule_template(template_id):
    payload = request.get_json(silent=True) or {}
    if "start_time" in payload:
        payload["start_time"] = time.fromisoformat(payload["start_time"])
    if "end_time" in payload:
        payload["end_time"] = time.fromisoformat(payload["end_time"])
    if "effective_from" in payload:
        payload["effective_from"] = date.fromisoformat(payload["effective_from"])
    if "effective_to" in payload and payload["effective_to"]:
        payload["effective_to"] = date.fromisoformat(payload["effective_to"])
    session = get_session()
    try:
        template = ScheduleTemplateService(session).update(template_id, **payload)
        if template is None:
            raise ApiError("Schedule template not found", 404)
        return jsonify(serialize_model(template))
    finally:
        session.close()


@schedule_template_bp.delete("/<template_id>")
@role_required("admin")
def delete_schedule_template(template_id):
    session = get_session()
    try:
        if not ScheduleTemplateService(session).delete(template_id):
            raise ApiError("Schedule template not found", 404)
        return "", 204
    finally:
        session.close()
