
import sys
from pathlib import Path
from flask import Flask
from importlib.util import spec_from_file_location, module_from_spec

# Find the scheduling project directory
project_root = Path(__file__).resolve().parent.parent

# Allow Python to find database, models and domain packages
sys.path.insert(0, str(project_root))

# Load your API file directly
api_file = project_root / "api" / "routes" / "changes_api.py"

spec = spec_from_file_location("my_changes_api", api_file)
module = module_from_spec(spec)
spec.loader.exec_module(module)

# Create Flask application
app = Flask(__name__)
app.register_blueprint(module.changes_api)

if __name__ == "__main__":
    app.run(debug=True, port=5001)
