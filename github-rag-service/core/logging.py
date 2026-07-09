from core.config import settings
import logging


def configure_logging() -> None:

    root_logger = logging.getLogger()

    root_logger.setLevel(logging.INFO)

    console_handler = logging.StreamHandler()

    formatter = logging.Formatter(
        "%(asctime)s - %(levelname)s - %(name)s - %(message)s"
    )

    console_handler.setFormatter(formatter)

    #
    # Prevent duplicate handlers during reloads
    #
    root_logger.handlers.clear()

    root_logger.addHandler(console_handler)
# this file should be imported orelse logging works with defalt config
'''
DEBUG
INFO
WARNING
ERROR
CRITICAL
'''
# we can also add multiple console handlers or file handlers if needed
# logger.addHandler(console1)
# logger.addHandler(console2)
# [INFO] Server started
# 2026-07-09 12:45:01 - app - Server started

from http import HTTPStatus

from openai import APIError

def error_summary(
    error: Exception,
) -> str:
    """
    Return a short, human-readable summary of an exception.

    Examples:
        Too Many Requests (429)
        Unauthorized (401)
        ConnectionError
        TimeoutError
        ValueError
    """

    if isinstance(error, APIError):

        status_code = getattr(
            error,
            "status_code",
            None,
        )

        if status_code is not None:

            try:

                status = HTTPStatus(
                    status_code
                )

                return (
                    f"{status.phrase} "
                    f"({status_code})"
                )

            except ValueError:

                return (
                    f"HTTP Error "
                    f"({status_code})"
                )

    return type(error).__name__