from scheduling.api.routes.admin import admin_bp
from scheduling.api.routes.waitlist import waitlist_bp
from scheduling.api.routes.slots import slot_bp
from scheduling.api.routes.schedule_templates import schedule_template_bp
from scheduling.api.routes.patient import patient_bp
from scheduling.api.routes.provider import provider_bp
from scheduling.api.routes.fhir import fhir_bp
from scheduling.api.routes.dashboard import dashboard_bp

from flask import Flask, jsonify
from sqlalchemy import text

from scheduling.api.routes.appointments import appointment_bp
from scheduling.config import config
from scheduling.database.connection import engine


def create_app(config_name="dev") -> Flask:
    app = Flask(
        __name__,
        template_folder="../templates",
        static_folder="../static"
    )
    app.config.from_object(config[config_name])

    # Register Blueprints
    app.register_blueprint(
        appointment_bp,
        url_prefix='/api/v1/appointments'
    )

    app.register_blueprint(
        patient_bp,
        url_prefix='/api/v1/patients'
    )

    app.register_blueprint(
        provider_bp,
        url_prefix='/api/v1/providers'
    )

    app.register_blueprint(
        schedule_template_bp,
        url_prefix='/api/v1/schedule-templates'
    )

    app.register_blueprint(
        slot_bp,
        url_prefix='/api/v1/slots'
    )

    app.register_blueprint(
        waitlist_bp,
        url_prefix='/api/v1/waitlist'
    )

    # FHIR Blueprint
    app.register_blueprint(
        fhir_bp,
        url_prefix='/fhir/R4'
    )
    # Appointment Statistics Blueprint
    app.register_blueprint(
        admin_bp,
        url_prefix='/api/v1/admin'
    )
    # Admin Dashboard Blueprint
    app.register_blueprint(
        dashboard_bp
    )

    # Database Health Check
    @app.route("/api/v1/health/database", methods=["GET"])
    def database_health():

        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))

            return jsonify({
                "status": "success",
                "message": "Flask connected to MySQL successfully"
            }), 200

        except Exception:
            app.logger.exception("Database health check failed")

            return jsonify({
                "status": "error",
                "message": "Database connection failed"
            }), 500

    return app