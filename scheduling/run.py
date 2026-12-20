import os
import sys
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv(PROJECT_ROOT / ".env")

from scheduling.api import create_app

environment = os.getenv("APP_ENV", "dev").strip().strip('"').strip("'").lower()

app = create_app(environment)
celery_app = app.extensions["celery"]
PORT = int(os.getenv("PORT", "5000"))



if __name__ == "__main__":
    app.run(debug=bool(app.config["DEBUG"]), port=PORT)