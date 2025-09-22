import io
import json
import logging

from chatshop.logging.config import configure_logging, get_logger


def test_configure_logging_text_formatting():
    stream = io.StringIO()
    logger = configure_logging(level="DEBUG", structured=False, stream=stream)
    logger = get_logger("chatshop.test")
    logger.info("hello world")

    out = stream.getvalue().strip()
    assert "INFO" in out
    assert "hello world" in out
    # Ensure it's not JSON (no surrounding braces at start)
    assert not out.lstrip().startswith("{")


def test_configure_logging_json_formatting_includes_fields():
    stream = io.StringIO()
    root = configure_logging(level="INFO", structured=True, stream=stream)
    log = get_logger("chatshop.test.json")
    log = logging.LoggerAdapter(log, extra={"request_id": "req-123", "user_id": "u-456"})  # type: ignore[arg-type]
    log.info("json line")

    line = stream.getvalue().strip()
    payload = json.loads(line)
    assert payload["level"] == "INFO"
    assert payload["logger"] == "chatshop.test.json"
    assert payload["message"] == "json line"
    assert payload["request_id"] == "req-123"
    assert payload["user_id"] == "u-456"
    assert "timestamp" in payload


def test_configure_logging_idempotent_handlers():
    stream = io.StringIO()
    root1 = configure_logging(level="WARNING", structured=False, stream=stream)
    # Add a log line
    get_logger("x").warning("one")

    # Configure again; should still have a single handler
    root2 = configure_logging(level="WARNING", structured=False, stream=stream)
    get_logger("x").warning("two")

    assert root1 is root2
    assert len(root2.handlers) == 1

    out = stream.getvalue()
    assert "one" in out and "two" in out


def test_unknown_level_defaults_to_info():
    stream = io.StringIO()
    configure_logging(level="not-a-level", structured=False, stream=stream)
    log = get_logger("lvl")
    # Should log INFO by default
    log.info("info message")
    assert "info message" in stream.getvalue()