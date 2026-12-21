import logging

from scheduling.api.services.sms_service import send_sms


logger = logging.getLogger(__name__)


def send_sms_msg(recipients: list, message):
    try:
        return send_sms(
            recipients=recipients,
            message=message
        )

    except Exception:
        logger.exception("Failed to send SMS to %s", recipients)
        raise