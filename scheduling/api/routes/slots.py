from datetime import datetime, timedelta
from uuid import uuid4

from flask import Blueprint, jsonify, request

from scheduling.api.auth import role_required
from scheduling.api.database import get_session
from scheduling.api.errors import ApiError
from scheduling.api.models.slot import Slot
from scheduling.api.services.slot_service import SlotService
from scheduling.api.serialization import serialize_model


slot_bp = Blueprint("slots", __name__)


def _parse_datetime(value, field_name):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).replace(tzinfo=None)
    except ValueError as error:
        raise ApiError(f"{field_name} must be an ISO-8601 date or datetime") from error


@slot_bp.get("")
@role_required("admin", "patient", "provider")
def get_slots():
    start_from = _parse_datetime(request.args.get("from"), "from")
    end_to = _parse_datetime(request.args.get("to"), "to")
    if start_from and end_to and end_to <= start_from:
        raise ApiError("to must be later than from")
    if start_from and end_to and end_to - start_from > timedelta(days=60):
        raise ApiError("Slot search range cannot exceed 60 days")
    session = get_session()
    try:
        slots = SlotService(session).list(
            provider_id=request.args.get("provider_id"),
            start_from=start_from,
            end_to=end_to,
        )
        return jsonify([serialize_model(slot) for slot in slots])
    finally:
        session.close()


@slot_bp.get("/<slot_id>")
@role_required("admin", "patient", "provider")
def get_slot_details(slot_id):
    session = get_session()
    try:
        slot = SlotService(session).get(slot_id)
        if slot is None:
            raise ApiError("Slot not found", 404)
        return jsonify(serialize_model(slot))
    finally:
        session.close()


@slot_bp.post("")
@role_required("admin")
def create_slot():
    payload = request.get_json(silent=True) or {}
    required = ("provider_id", "start_at", "end_at")
    if any(field not in payload for field in required):
        raise ApiError("provider_id, start_at, and end_at are required")
    slot = Slot(
        slot_id=str(uuid4()),
        provider_id=payload["provider_id"],
        template_id=payload.get("template_id"),
        start_at=_parse_datetime(payload["start_at"], "start_at"),
        end_at=_parse_datetime(payload["end_at"], "end_at"),
        status=payload.get("status", "open"),
    )
    session = get_session()
    try:
        created = SlotService(session).create(slot)
        return jsonify(serialize_model(created)), 201
    finally:
        session.close()


@slot_bp.patch("/<slot_id>")
@role_required("admin")
def update_slot(slot_id):
    payload = request.get_json(silent=True) or {}
    if "start_at" in payload:
        payload["start_at"] = _parse_datetime(payload["start_at"], "start_at")
    if "end_at" in payload:
        payload["end_at"] = _parse_datetime(payload["end_at"], "end_at")
    session = get_session()
    try:
        slot = SlotService(session).update(slot_id, **payload)
        if slot is None:
            raise ApiError("Slot not found", 404)
        return jsonify(serialize_model(slot))
    finally:
        session.close()


@slot_bp.delete("/<slot_id>")
@role_required("admin")
def delete_slot(slot_id):
    session = get_session()
    try:
        if not SlotService(session).delete(slot_id):
            raise ApiError("Slot not found", 404)
        return "", 204
    finally:
        session.close()
