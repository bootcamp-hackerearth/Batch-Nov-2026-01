from flask import Blueprint, jsonify, request
from sqlalchemy import func

from scheduling.database.connection import SessionLocal
from scheduling.database.models import Appointment, Provider, Slot


admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/appointment-statistics", methods=["GET"])
def appointment_statistics():

    db = SessionLocal()

    try:
        # Overall appointment count
        total_appointments = db.query(
            func.count(Appointment.appt_id)
        ).scalar() or 0

        # Appointment count grouped by status
        status_results = (
            db.query(
                Appointment.status,
                func.count(Appointment.appt_id)
            )
            .group_by(Appointment.status)
            .all()
        )

        status_statistics = {
            status or "unknown": count
            for status, count in status_results
        }

        # Appointment count grouped by type
        type_results = (
            db.query(
                Appointment.type,
                func.count(Appointment.appt_id)
            )
            .group_by(Appointment.type)
            .all()
        )

        type_statistics = {
            appointment_type or "unknown": count
            for appointment_type, count in type_results
        }

        # Appointment count grouped by booking channel
        channel_results = (
            db.query(
                Appointment.channel,
                func.count(Appointment.appt_id)
            )
            .group_by(Appointment.channel)
            .all()
        )

        channel_statistics = {
            channel or "unknown": count
            for channel, count in channel_results
        }

        # Provider-wise appointment statistics
        provider_results = (
            db.query(
                Provider.provider_id,
                Provider.name,
                func.count(Appointment.appt_id)
            )
            .join(Slot, Slot.provider_id == Provider.provider_id)
            .join(Appointment, Appointment.slot_id == Slot.slot_id)
            .group_by(Provider.provider_id, Provider.name)
            .all()
        )

        provider_statistics = [
            {
                "provider_id": provider_id,
                "provider_name": name,
                "appointment_count": count
            }
            for provider_id, name, count in provider_results
        ]

        return jsonify({
            "status": "success",
            "statistics": {
                "total_appointments": total_appointments,
                "by_status": status_statistics,
                "by_type": type_statistics,
                "by_channel": channel_statistics,
                "by_provider": provider_statistics
            }
        }), 200

    except Exception:
        db.rollback()
        return jsonify({
            "status": "error",
            "message": "Unable to retrieve appointment statistics"
        }), 500

    finally:
        db.close()