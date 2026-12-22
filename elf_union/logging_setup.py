"""Stage-only logging helpers that keep private invite data out of logs."""

import logging
import uuid


def get_logger(name: str) -> logging.Logger:
    """Return a standard named logger for one application module."""
    return logging.getLogger(name)


def new_correlation_id() -> str:
    """Create an eight-character ID for joining safe stage log records."""
    return uuid.uuid4().hex[:8]


def log_stage(logger: logging.Logger, stage: str, correlation_id: str, **safe_fields: str | int | float | bool) -> None:
    """Log only a stage name, correlation ID, and caller-approved safe fields."""
    # RULE 8: callers must pass structured metadata only, never raw text or secrets.
    logger.info("%s correlation_id=%s %s", stage, correlation_id, " ".join(f"{key}={value}" for key, value in safe_fields.items()))
