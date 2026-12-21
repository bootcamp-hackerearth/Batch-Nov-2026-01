import sys
from pathlib import Path

# Add the main scheduling folder to Python's import path
project_root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(project_root))

# Your existing imports
from models.sprint2_models import (
    Base,
    AuditLog,
    Patient,
    Provider,
    Slot,
    Appointment
)

if __name__ == "__main__":
    print("Database models loaded successfully!")

    print("\nTables recognized by SQLAlchemy:")
    for table_name in Base.metadata.tables:
        print(table_name)