import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from scheduling/.env
ENV_FILE = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=ENV_FILE)


class Config:
    JWT_SECRET_KEY = os.getenv('SECRET_KEY', 'dev-only-insecure-key')


class DevelopmentConfig(Config):
    DEBUG = True
    DATABASE_URL = os.getenv('DATABASE_URL')


class TestConfig(Config):
    TESTING = True


class ProductionConfig(Config):
    DEBUG = False
    DATABASE_URL = os.environ['DATABASE_URL']


config = {
    "dev": DevelopmentConfig,
    "test": TestConfig,
    "prod": ProductionConfig
}