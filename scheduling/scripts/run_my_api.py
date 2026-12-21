import sys
from pathlib import Path
from flask import Flask

# Get the main scheduling project folder
project_root = Path(__file__).resolve().parents[1]

# Add project folder to Python import path
sys.path.insert(0, str(project_root))

# Check folder locations
print("Project root:", project_root)
print("Services folder exists:", (project_root / "api" / "services").is_dir())
print("Services init exists:", (project_root / "api" / "services" / "__init__.py").is_file())

# Import all blueprints
from api.routes.fhir import fhir_bp
from api.routes.appointment_booking import booking_bp
from api.routes.changes_api import changes_api
from api.routes.patient import patient_bp
from api.routes.provider import provider_bp
from api.routes.slots import slot_bp
from api.routes.waitlist import waitlist_bp
from api.routes.reminders import reminder_bp
from api.routes.admin import admin_bp
from api.routes.auth import auth_bp

app = Flask(__name__)

# Register all blueprints
app.register_blueprint(changes_api)
app.register_blueprint(auth_bp, url_prefix="/api/v1/auth")
app.register_blueprint(fhir_bp, url_prefix="/api/v1/fhir")
app.register_blueprint(patient_bp, url_prefix="/api/v1/patients")
app.register_blueprint(provider_bp, url_prefix="/api/v1/providers")
app.register_blueprint(slot_bp, url_prefix="/api/v1/slots")
app.register_blueprint(waitlist_bp, url_prefix="/api/v1/waitlist")
app.register_blueprint(reminder_bp, url_prefix="/api/v1/reminders")
app.register_blueprint(admin_bp, url_prefix="/api/v1/admin")
app.register_blueprint(booking_bp, url_prefix="/api/v1/appointments")

if __name__ == "__main__":
    app.run(debug=True, port=5001)