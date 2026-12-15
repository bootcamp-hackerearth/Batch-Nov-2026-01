from flask import Flask
from scheduling.api.auth import init_auth
from scheduling.api.database import init_database
from scheduling.api.errors import register_error_handlers
from scheduling.api.routes.auth import auth_bp
from scheduling.api.routes.appointments import appointment_bp
from scheduling.api.routes.clinics import clinic_bp
from scheduling.api.routes.patients import patient_bp
from scheduling.api.routes.providers import provider_bp
from scheduling.api.routes.slots import slot_bp
from scheduling.config import config
from scheduling.jobs.celery_app import celery_init_app


def create_app(config_name="dev") -> Flask:
    app = Flask(__name__)
    app.config.from_object(config[config_name])

    init_database(app)
    init_auth(app)
    register_error_handlers(app)

    app.register_blueprint(appointment_bp, url_prefix='/api/v1/appointments')
    app.register_blueprint(auth_bp, url_prefix='/api/v1/auth')
    app.register_blueprint(clinic_bp, url_prefix='/api/v1/clinics')
    app.register_blueprint(patient_bp, url_prefix='/api/v1/patients')
    app.register_blueprint(provider_bp, url_prefix='/api/v1/providers')
    app.register_blueprint(slot_bp, url_prefix='/api/v1/slots')
    celery_init_app(app)

    return app