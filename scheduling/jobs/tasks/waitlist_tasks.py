import logging
from datetime import datetime

from scheduling.database.connection import SessionLocal
from scheduling.api.routes.waitlist import expire_offers


logger = logging.getLogger(__name__)


def process_expired_offers():

    session = SessionLocal()

    try:
        now = datetime.now()

        # Process expired waitlist offers
        new_offers = expire_offers(session, now)

        session.commit()

        logger.info(
            "Waitlist expiry completed. New offers created: %s",
            len(new_offers)
        )

        return {
            "expired_check_completed": True,
            "new_offers_created": len(new_offers)
        }

    except Exception:
        session.rollback()

        logger.exception("Failed to process expired waitlist offers")

        raise

    finally:
        session.close()