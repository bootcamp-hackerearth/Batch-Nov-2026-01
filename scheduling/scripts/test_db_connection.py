import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(project_root))

from database.connection import test_connection

if __name__ == "__main__":
    test_connection()