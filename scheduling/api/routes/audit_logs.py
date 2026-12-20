from flask import Blueprint, jsonify, request

from scheduling.api.auth import role_required
from scheduling.api.database import get_session
from scheduling.api.services.audit_log_service import AuditLogService
from scheduling.api.serialization import serialize_model


audit_log_bp = Blueprint("audit_logs", __name__)


@audit_log_bp.get("")
@role_required("admin")
def list_audit_logs():
    session = get_session()
    try:
        logs = AuditLogService(session).list(
            entity=request.args.get("entity"),
            entity_id=request.args.get("entity_id"),
        )
        return jsonify([serialize_model(log) for log in logs])
    finally:
        session.close()
