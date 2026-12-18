from flask import Flask
#from scheduling.api.routes.appointments import appointment_bp
"""from scheduling.config import config
from scheduling.jobs.celery_app import celery_init_app"""


def create_app(config_name="dev") -> Flask:
    app = Flask(__name__)
    app.config.from_object(config[config_name])

    # Blueprints
    app.register_blueprint(appointment_bp, url_prefix='/api/v1/appointments')
    celery_init_app(app)

