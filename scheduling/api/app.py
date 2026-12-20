
from flask import Flask
from sqlalchemy import text
from scheduling.api.patient_routes import patient_bp
from scheduling.extensions import db, migrate
from scheduling.config import Config
from scheduling import models
from scheduling.domain.slots import generate_slots
from scheduling.api.schedule_routes import schedule_bp
from scheduling.api.slot_routes import slot_bp
from scheduling.api.appointment_routes import appointment_bp
from scheduling.api.provider_routes import provider_bp
from scheduling.api.waitlist_routes import waitlist_bp
from scheduling.api.no_show_routes import no_show_bp
from scheduling.api.reminder_routes import reminder_bp
from scheduling.api.fhir_routes import fhir_bp
from scheduling.jobs.celery_app import celery_init_app
from scheduling.api.admin_routes import admin_bp

def create_app():
    app = Flask(__name__)
    app.register_blueprint(schedule_bp)
    app.register_blueprint(slot_bp)
    app.register_blueprint(provider_bp)
    app.register_blueprint(waitlist_bp)
    app.register_blueprint(no_show_bp)
    app.register_blueprint(reminder_bp)
    app.register_blueprint(fhir_bp)
    app.register_blueprint(admin_bp)
    app.config.from_object(Config)
    celery_init_app(app)



    db.init_app(app)
    migrate.init_app(app, db)
    app.register_blueprint(patient_bp)
    app.register_blueprint(appointment_bp)

    @app.get("/health")
    def health_check():
        return {"status": "healthy"}

    @app.get("/db-health")
    def database_health():
        try:
            db.session.execute(text("SELECT 1"))
            return {"database": "connected"}, 200
        except Exception:
            db.session.rollback()
            return {"database": "connection failed"}, 500
        from scheduling.domain.slots import generate_slots

    @app.cli.command("generate-slots")
    def generate_slots_command():
        result = generate_slots()
        print(result)

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True)
