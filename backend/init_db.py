"""Wait for PostgreSQL, then create the tables. Runs once before gunicorn."""
import logging
import sys
import time

from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app import create_app
from app import models  # noqa: F401  (registers the tables on db.metadata)
from app.extensions import db

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger("init_db")

LOCK_ID = 727274  # any fixed number, shared by every replica


def init_db(attempts=60, delay=2):
    for attempt in range(1, attempts + 1):
        try:
            with db.engine.begin() as connection:
                # Several replicas start together. The lock lets one create the
                # tables while the others wait instead of clashing.
                connection.execute(
                    text("SELECT pg_advisory_xact_lock(:id)"), {"id": LOCK_ID}
                )
                db.metadata.create_all(bind=connection)
            log.info("Database is ready")
            return True
        except OperationalError as error:
            # Show why: "connection refused" passes, a wrong password does not.
            reason = str(error.orig).strip().splitlines()[-1]
            log.info("Waiting for the database (%d/%d): %s", attempt, attempts, reason)
            time.sleep(delay)
    log.error("Database did not become available")
    return False


if __name__ == "__main__":
    with create_app().app_context():
        sys.exit(0 if init_db() else 1)
