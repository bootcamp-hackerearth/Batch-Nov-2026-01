import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scheduling.api import create_app

environment = os.getenv('APP_ENV', "dev")

app = create_app(environment)
celery_app = app.extensions["celery"]
PORT = os.getenv('PORT', 5000)



if __name__ == "__main__":
    app.run(debug=True, port=PORT)
    print("Api server running at port:", PORT)