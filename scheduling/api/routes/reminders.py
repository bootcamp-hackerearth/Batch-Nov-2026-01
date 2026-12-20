from uuid import uuid4
from datetime import datetime

from flask import Blueprint, jsonify, request

from scheduling.api.auth import role_required
from scheduling.api.database import get_session
from scheduling.api.errors import ApiError
from scheduling.api.models.reminder import Reminder
from scheduling.api.services.reminder_service import ReminderService
from scheduling.api.serialization import serialize_model


reminder_bp = Blueprint("reminders", __name__)


@reminder_bp.get("")
@role_required("admin", "provider")
def list_reminders():
    session = get_session()
    try:
        reminders = ReminderService(session).list(request.args.get("status"))
        return jsonify([serialize_model(reminder) for reminder in reminders])
    finally:
        session.close()


@reminder_bp.post("")
@role_required("admin")
def create_reminder():
    payload = request.get_json(silent=True) or {}
    required = ("appt_id", "channel", "scheduled_at")
    if any(field not in payload for field in required):
        raise ApiError("appt_id, channel, and scheduled_at are required")
    reminder = Reminder(
        reminder_id=str(uuid4()),
        appt_id=payload["appt_id"],
        channel=payload["channel"],
        scheduled_at=datetime.fromisoformat(payload["scheduled_at"]),
        status=payload.get("status", "queued"),
        attempts=int(payload.get("attempts", 0)),
    )
    session = get_session()
    try:
        created = ReminderService(session).create(reminder)
        return jsonify(serialize_model(created)), 201
    finally:
        session.close()


@reminder_bp.patch("/<reminder_id>")
@role_required("admin")
def update_reminder(reminder_id):
    payload = request.get_json(silent=True) or {}
    if payload.get("scheduled_at"):
        payload["scheduled_at"] = datetime.fromisoformat(payload["scheduled_at"])
    if payload.get("sent_at"):
        payload["sent_at"] = datetime.fromisoformat(payload["sent_at"])
    session = get_session()
    try:
        reminder = ReminderService(session).update(reminder_id, **payload)
        if reminder is None:
            raise ApiError("Reminder not found", 404)
        return jsonify(serialize_model(reminder))
    finally:
        session.close()


@reminder_bp.delete("/<reminder_id>")
@role_required("admin")
def delete_reminder(reminder_id):
    session = get_session()
    try:
        if not ReminderService(session).delete(reminder_id):
            raise ApiError("Reminder not found", 404)
        return "", 204
    finally:
        session.close()
