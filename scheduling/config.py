import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    SQLALCHEMY_DATABASE_URI = "mysql+pymysql://root:%23Maanasamc%4011@localhost:3306/healthcare_scheduling"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
    CELERY = {
        "broker_url": os.getenv(
            "CELERY_BROKER_URL",
            "redis://localhost:6379/0"
        ),
        "result_backend": os.getenv(
            "CELERY_RESULT_BACKEND",
            "redis://localhost:6379/0"
        ),
        "task_serializer": "json",
        "accept_content": ["json"],
        "result_serializer": "json",
        "timezone": "Asia/Kolkata",
        "enable_utc": True,

        "beat_schedule": {
    "process-email-reminders": {
        "task": "scheduling.jobs.tasks.email_tasks.process_email_reminders",
        "schedule": 60.0,
    },
    "process-sms-reminders": {
        "task": "scheduling.jobs.tasks.sms_tasks.process_sms_reminders",
        "schedule": 60.0,
    },
},
    }