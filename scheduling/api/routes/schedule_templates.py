from datetime import date, time

from flask import Blueprint, request, jsonify
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from scheduling.database.connection import SessionLocal
from scheduling.database.models import ScheduleTemplate

schedule_template_bp = Blueprint("schedule_template", __name__)


# CREATE Schedule Template
@schedule_template_bp.route("/", methods=["POST"])
def create_schedule_template():
    db = SessionLocal()

    try:
        data = request.get_json()

        if not data:
            return jsonify({"error": "Request body is required"}), 400

        required_fields = [
            "template_id", "provider_id", "weekday",
            "start_time", "end_time", "slot_minutes"
        ]

        for field in required_fields:
            if field not in data or data[field] is None:
                return jsonify({"error": f"{field} is required"}), 400

        try:
            start_time = time.fromisoformat(data["start_time"])
            end_time = time.fromisoformat(data["end_time"])

            effective_from = (
                date.fromisoformat(data["effective_from"])
                if data.get("effective_from") else None
            )

            effective_to = (
                date.fromisoformat(data["effective_to"])
                if data.get("effective_to") else None
            )

        except (ValueError, TypeError):
            return jsonify({"error": "Invalid date or time format"}), 400

        template = ScheduleTemplate(
            template_id=data["template_id"],
            provider_id=data["provider_id"],
            weekday=data["weekday"],
            start_time=start_time,
            end_time=end_time,
            slot_minutes=data["slot_minutes"],
            effective_from=effective_from,
            effective_to=effective_to
        )

        db.add(template)
        db.commit()

        return jsonify({
            "message": "Schedule template created successfully",
            "template_id": template.template_id
        }), 201

    except IntegrityError:
        db.rollback()
        return jsonify({"error": "Duplicate template or invalid provider"}), 409

    except SQLAlchemyError:
        db.rollback()
        return jsonify({"error": "Database error"}), 500

    finally:
        db.close()


# GET ALL Schedule Templates
@schedule_template_bp.route("/", methods=["GET"])
def get_schedule_templates():
    db = SessionLocal()

    try:
        templates = db.query(ScheduleTemplate).all()

        result = []

        for template in templates:
            result.append({
                "template_id": template.template_id,
                "provider_id": template.provider_id,
                "weekday": template.weekday,
                "start_time": str(template.start_time),
                "end_time": str(template.end_time),
                "slot_minutes": template.slot_minutes,
                "effective_from": str(template.effective_from) if template.effective_from else None,
                "effective_to": str(template.effective_to) if template.effective_to else None
            })

        return jsonify(result), 200

    finally:
        db.close()


# GET Schedule Template BY ID
@schedule_template_bp.route("/<template_id>", methods=["GET"])
def get_schedule_template(template_id):
    db = SessionLocal()

    try:
        template = db.query(ScheduleTemplate).filter_by(
            template_id=template_id
        ).first()

        if not template:
            return jsonify({"error": "Schedule template not found"}), 404

        return jsonify({
            "template_id": template.template_id,
            "provider_id": template.provider_id,
            "weekday": template.weekday,
            "start_time": str(template.start_time),
            "end_time": str(template.end_time),
            "slot_minutes": template.slot_minutes,
            "effective_from": str(template.effective_from) if template.effective_from else None,
            "effective_to": str(template.effective_to) if template.effective_to else None
        }), 200

    finally:
        db.close()


# UPDATE Schedule Template
@schedule_template_bp.route("/<template_id>", methods=["PUT"])
def update_schedule_template(template_id):
    db = SessionLocal()

    try:
        template = db.query(ScheduleTemplate).filter_by(
            template_id=template_id
        ).first()

        if not template:
            return jsonify({"error": "Schedule template not found"}), 404

        data = request.get_json()

        if not data:
            return jsonify({"error": "Request body is required"}), 400

        try:
            if "start_time" in data:
                template.start_time = time.fromisoformat(data["start_time"])

            if "end_time" in data:
                template.end_time = time.fromisoformat(data["end_time"])

            if "effective_from" in data:
                template.effective_from = (
                    date.fromisoformat(data["effective_from"])
                    if data["effective_from"] else None
                )

            if "effective_to" in data:
                template.effective_to = (
                    date.fromisoformat(data["effective_to"])
                    if data["effective_to"] else None
                )

        except (ValueError, TypeError):
            return jsonify({"error": "Invalid date or time format"}), 400

        for field in ["provider_id", "weekday", "slot_minutes"]:
            if field in data:
                setattr(template, field, data[field])

        db.commit()

        return jsonify({
            "message": "Schedule template updated successfully"
        }), 200

    except IntegrityError:
        db.rollback()
        return jsonify({"error": "Invalid provider or database constraint"}), 409

    except SQLAlchemyError:
        db.rollback()
        return jsonify({"error": "Database error"}), 500

    finally:
        db.close()


# DELETE Schedule Template
@schedule_template_bp.route("/<template_id>", methods=["DELETE"])
def delete_schedule_template(template_id):
    db = SessionLocal()

    try:
        template = db.query(ScheduleTemplate).filter_by(
            template_id=template_id
        ).first()

        if not template:
            return jsonify({"error": "Schedule template not found"}), 404

        db.delete(template)
        db.commit()

        return jsonify({
            "message": "Schedule template deleted successfully"
        }), 200

    except IntegrityError:
        db.rollback()
        return jsonify({"error": "Cannot delete this template"}), 409

    finally:
        db.close()