from datetime import datetime
from uuid import uuid4

from flask import Blueprint, jsonify, request

from scheduling.api.auth import role_required
from scheduling.api.database import get_session
from scheduling.api.errors import ApiError
from scheduling.api.models.waitlist_entry import WaitlistEntry
from scheduling.api.services.waitlist_service import WaitlistService
from scheduling.api.serialization import serialize_model


waitlist_bp = Blueprint("waitlist", __name__)


@waitlist_bp.get("")
@role_required("admin", "patient", "provider")
def list_waitlist_entries():
    session = get_session()
    try:
        entries = WaitlistService(session).list(
            patient_id=request.args.get("patient_id")
        )
        return jsonify([serialize_model(entry) for entry in entries])
    finally:
        session.close()


@waitlist_bp.post("")
@role_required("patient", "admin")
def create_waitlist_entry():
    payload = request.get_json(silent=True) or {}
    required = ("patient_id", "provider_id", "preferred_from", "preferred_to")
    if any(field not in payload for field in required):
        raise ApiError("patient_id, provider_id, preferred_from, preferred_to are required")
    entry = WaitlistEntry(
        entry_id=str(uuid4()),
        patient_id=payload["patient_id"],
        provider_id=payload["provider_id"],
        preferred_from=datetime.fromisoformat(payload["preferred_from"]),
        preferred_to=datetime.fromisoformat(payload["preferred_to"]),
        priority=int(payload.get("priority", 2)),
        status=payload.get("status", "waiting"),
    )
    session = get_session()
    try:
        created = WaitlistService(session).create(entry)
        return jsonify(serialize_model(created)), 201
    finally:
        session.close()


@waitlist_bp.patch("/<entry_id>")
@role_required("admin", "provider")
def update_waitlist_entry(entry_id):
    payload = request.get_json(silent=True) or {}
    for field in ("preferred_from", "preferred_to", "offer_expires_at"):
        if payload.get(field):
            payload[field] = datetime.fromisoformat(payload[field])
    session = get_session()
    try:
        entry = WaitlistService(session).update(entry_id, **payload)
        if entry is None:
            raise ApiError("Waitlist entry not found", 404)
        return jsonify(serialize_model(entry))
    finally:
        session.close()


@waitlist_bp.delete("/<entry_id>")
@role_required("admin", "patient")
def delete_waitlist_entry(entry_id):
    session = get_session()
    try:
        if not WaitlistService(session).delete(entry_id):
            raise ApiError("Waitlist entry not found", 404)
        return "", 204
    finally:
        session.close()
