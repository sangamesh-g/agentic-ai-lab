from core.config import settings
import logging

class ColoredFormatter(logging.Formatter):
    RESET = "\033[0m"

    COLORS = {
        logging.DEBUG: "\033[36m",     # Cyan
        logging.INFO: "\033[94m",      # Bright Blue
        logging.WARNING: "\033[93m",   # Yellow
        logging.ERROR: "\033[91m",     # Bright Red
        logging.CRITICAL: "\033[95m",  # Magenta
    }

    def format(self, record: logging.LogRecord) -> str:
        color = self.COLORS.get(record.levelno, self.RESET)

        # Keep original level name
        original_levelname = record.levelname

        # Color only the level name
        record.levelname = (
            f"{color}{original_levelname:<8}{self.RESET}"
        )

        message = super().format(record)

        # Restore level name (important!)
        record.levelname = original_levelname

        return message


def configure_logging() -> None:
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)

    console_handler = logging.StreamHandler()

    formatter = ColoredFormatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console_handler.setFormatter(formatter)

    root_logger.handlers.clear()
    root_logger.addHandler(console_handler)

    #
    # Silence noisy libraries
    #
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("huggingface_hub").setLevel(logging.WARNING)
    logging.getLogger("sentence_transformers").setLevel(logging.WARNING)
    logging.getLogger("transformers").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("qdrant_client").setLevel(logging.WARNING)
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