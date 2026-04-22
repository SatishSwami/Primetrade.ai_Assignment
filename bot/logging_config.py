"""
Logging configuration for the Binance Futures Trading Bot.
Sets up structured logging to both console and file.
"""

import logging
import sys
from pathlib import Path


LOG_DIR = Path("logs")
LOG_FILE = LOG_DIR / "trading_bot.log"

LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def setup_logging(log_level: str = "INFO", log_dir: str | None = None) -> logging.Logger:
    """
    Configure root logger with a file handler and a console handler.

    Args:
        log_level: Logging level string (DEBUG, INFO, WARNING, ERROR, CRITICAL).
        log_dir: Optional directory for log files (default: "logs").

    Returns:
        The configured logger instance.
    """
    log_path = Path(log_dir) if log_dir else LOG_DIR
    log_file = log_path / "trading_bot.log"
    log_path.mkdir(parents=True, exist_ok=True)

    numeric_level = getattr(logging, log_level.upper(), logging.INFO)

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)  # capture everything; handlers filter

    # ── File handler (DEBUG and above → full detail) ──────────────────────────
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT))

    # ── Console handler (user-chosen level) ───────────────────────────────────
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(numeric_level)
    console_handler.setFormatter(logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT))

    # Avoid duplicate handlers on repeated calls (e.g. in tests)
    if root_logger.handlers:
        root_logger.handlers.clear()

    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)

    logging.getLogger("urllib3").setLevel(logging.WARNING)   # reduce noise
    logging.getLogger("requests").setLevel(logging.WARNING)

    return logging.getLogger(__name__)


# Alias for backward compatibility
setup_logger = setup_logging
