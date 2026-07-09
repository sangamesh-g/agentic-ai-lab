import logging
from core.config import settings
logger = logging.getLogger(settings.app_name)

logger.setLevel(logging.INFO)

console_handler = logging.StreamHandler()

formatter = logging.Formatter(
    "%(asctime)s - %(levelname)s - %(name)s - %(message)s"
)

console_handler.setFormatter(formatter)

logger.addHandler(console_handler)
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