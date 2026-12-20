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
