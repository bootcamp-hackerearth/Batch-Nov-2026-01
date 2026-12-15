import os
from datetime import timedelta

from dotenv import load_dotenv

load_dotenv()

class Config:
    JWT_SECRET_KEY = os.getenv('SECRET_KEY', 'dev-only-insecure-key')
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=1)
    JWT_TOKEN_LOCATION = ['headers']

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

class TestConfig(Config):
    TESTING = True
    DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite://')

class ProductionConfig(Config):
    DEBUG = False
    DATABASE_URL = os.environ['DATABASE_URL']

config = {
    "dev": DevelopmentConfig,
    "test": TestConfig,
    "prod": ProductionConfig
}