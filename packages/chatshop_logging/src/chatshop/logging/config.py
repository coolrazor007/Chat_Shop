import json
import logging
import sys
from datetime import datetime, timezone
from typing import Optional, TextIO


class JSONFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        # Include extra fields if present
        for key in ("request_id", "user_id"):
            if hasattr(record, key):
                payload[key] = getattr(record, key)
        return json.dumps(payload, ensure_ascii=False)


def _level_from_string(level: str) -> int:
    try:
        return getattr(logging, level.upper())
    except AttributeError:
        return logging.INFO


def configure_logging(level: str = "INFO", structured: bool = False, stream: Optional[TextIO] = None) -> logging.Logger:
    """
    Configure root logger with a single StreamHandler.

    - level: string level like "DEBUG", "INFO", etc.
    - structured: if True, emit JSON lines; otherwise human-readable text.
    - stream: optional text stream (defaults to sys.stdout). Useful for tests.
    """
    logger = logging.getLogger()
    logger.setLevel(_level_from_string(level))

    # Ensure idempotency: clear existing handlers we control
    logger.handlers = []

    handler = logging.StreamHandler(stream or sys.stdout)

    if structured:
        handler.setFormatter(JSONFormatter())
    else:
        fmt = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
        datefmt = "%Y-%m-%dT%H:%M:%S%z"
        handler.setFormatter(logging.Formatter(fmt=fmt, datefmt=datefmt))

    logger.addHandler(handler)
    logger.propagate = False  # Avoid double logging if root propagates elsewhere

    return logger


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)