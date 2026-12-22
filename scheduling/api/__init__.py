from flask import Flask
import os

from dotenv import load_dotenv
from scheduling.api.auth import init_auth
from scheduling.api.database import init_database
from scheduling.api.errors import register_error_handlers
from scheduling.api.routes.auth import auth_bp
from scheduling.api.routes.appointments import appointment_bp
from scheduling.api.routes.patients import patient_bp
from scheduling.api.routes.providers import provider_bp
from scheduling.api.routes.slots import slot_bp
from scheduling.api.routes.schedule_templates import schedule_template_bp
from scheduling.api.routes.waitlist import waitlist_bp
from scheduling.api.routes.reminders import reminder_bp
from scheduling.api.routes.audit_logs import audit_log_bp
from scheduling.api.routes.google_oauth import google_oauth_bp
from scheduling.api.routes.dev_routes import dev_bp
from scheduling.api.routes.fhir import fhir_bp
from scheduling.config import config
from scheduling.jobs.celery_app import celery_init_app


def create_app(config_name=None) -> Flask:
    load_dotenv()
    if config_name is None:
        config_name = os.getenv("APP_ENV", "dev")

    config_name = str(config_name).strip().strip('"').strip("'").lower()
    config_aliases = {
        "development": "dev",
        "production": "prod",
        "testing": "test",
    }
    config_name = config_aliases.get(config_name, config_name)
    if config_name not in config:
        config_name = "dev"

    app = Flask(__name__)
    app.config.from_object(config[config_name])
    app.config["ENVIRONMENT"] = config_name

    runtime_database_url = os.getenv("DATABASE_URL")
    if runtime_database_url:
        app.config["DATABASE_URL"] = runtime_database_url
        
    runtime_secret = os.getenv("SECRET_KEY") or os.getenv("JWT_SECRET_KEY")
    if runtime_secret:
        app.config["SECRET_KEY"] = runtime_secret
        app.config["JWT_SECRET_KEY"] = runtime_secret

    init_database(app)
    init_auth(app)
    register_error_handlers(app)

    app.register_blueprint(appointment_bp, url_prefix='/api/v1/appointments')
    app.register_blueprint(auth_bp, url_prefix='/api/v1/auth')
    app.register_blueprint(patient_bp, url_prefix='/api/v1/patients')
    app.register_blueprint(provider_bp, url_prefix='/api/v1/providers')
    app.register_blueprint(slot_bp, url_prefix='/api/v1/slots')
    app.register_blueprint(schedule_template_bp, url_prefix='/api/v1/schedule-templates')
    app.register_blueprint(waitlist_bp, url_prefix='/api/v1/waitlist')
    app.register_blueprint(reminder_bp, url_prefix='/api/v1/reminders')
    app.register_blueprint(audit_log_bp, url_prefix='/api/v1/audit-logs')

    app.register_blueprint(google_oauth_bp, url_prefix='/oauth/google')
    app.register_blueprint(fhir_bp, url_prefix='/fhir')

    if app.config.get("ENVIRONMENT") == "dev":
        app.register_blueprint(dev_bp, url_prefix="/api/dev")

    celery_init_app(app)

    return app