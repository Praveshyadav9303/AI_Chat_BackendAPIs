import logging
import sys


def configure_logging() -> None:
    formatter = logging.Formatter("%(levelname)s:%(name)s:%(message)s")
    root_logger = logging.getLogger()

    if not root_logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(formatter)
        root_logger.addHandler(handler)

    root_logger.setLevel(logging.INFO)
    logging.getLogger("app").setLevel(logging.INFO)
    logging.getLogger("app.services.email_service").setLevel(logging.INFO)
    logging.getLogger("app.services.sms_service").setLevel(logging.INFO)
