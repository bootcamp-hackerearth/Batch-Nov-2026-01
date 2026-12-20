from scripts.init_database import init_database
from dotenv import load_dotenv
import os

load_dotenv()

if __name__ == "__main__":

    url = os.getenv("DATABASE_URL")

    init_database(url)