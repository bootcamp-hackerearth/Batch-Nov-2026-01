from dotenv import load_dotenv
import os

# Load .env file
load_dotenv()

# Check whether DATABASE_URL is loaded
print("DATABASE_URL loaded:", bool(os.getenv("DATABASE_URL")))

from scheduling.database.connection import test_db_connection

# Test MySQL connection
test_db_connection()