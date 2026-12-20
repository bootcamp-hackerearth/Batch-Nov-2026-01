import os
from datetime import timedelta

from dotenv import load_dotenv

load_dotenv()

class Config:
    ENVIRONMENT = os.getenv("APP_ENV")
    SECRET_KEY = os.getenv("SECRET_KEY")
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'dev-only-insecure-key')
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=1)
    JWT_TOKEN_LOCATION = ['headers']

    # Flask Session Configuration
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    GOOGLE_CLIENT_CONFIG = {
        "web" : {
            "client_id": os.getenv("GOOGLE_CLIENT_ID"),
            "client_secret": os.getenv("GOOGLE_CLIENT_SECRET"),
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [
                os.getenv("GOOGLE_REDIRECT_URI")
            ]
        }
    }

    GOOGLE_REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI")

    CELERY = {
        "broker_url": os.getenv("CELERY_BROKER_URL"),
        "result_backend": os.getenv("CELERY_RESULT_BACKEND"),
        "task_serializer": "json",
        "accept_content": ["json"],
        "result_serializer": "json",
        "timezone": "Asia/Kolkata",
        "enable_utc": True,
        "beat_schedule": {
            "process-due-reminders": {
                "task": "scheduling.jobs.tasks.reminder_tasks.process_due_reminders",
                "schedule": 60.0,
            },
        },
    }

class DevelopmentConfig(Config):
    DEBUG = True
    DATABASE_URL = os.getenv('DATABASE_URL')

    SESSION_COOKIE_SECURE = False

class TestConfig(Config):
    TESTING = True
    DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite://')

class ProductionConfig(Config):
    DEBUG = False
    DATABASE_URL = os.getenv('DATABASE_URL')

    SESSION_COOKIE_SECURE = True

config = {
    "dev": DevelopmentConfig,
    "test": TestConfig,
    "prod": ProductionConfig
}