"""Logging setup.

Everything the app does is written to logs/media_review.log (not to the
screen), so the CLI output stays clean but we can still see what happened.
"""
import logging
import os
from logging.handlers import RotatingFileHandler

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_DIR = os.path.join(BASE_DIR, "logs")
LOG_FILE = os.path.join(LOG_DIR, "media_review.log")

_configured = False


def _configure():
    global _configured
    if _configured:
        return
    _configured = True

    root = logging.getLogger("media_review")
    root.setLevel(logging.DEBUG)
    root.propagate = False

    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        # rotates at ~1 MB and keeps 3 old files, so the log never grows forever
        handler = RotatingFileHandler(LOG_FILE, maxBytes=1_000_000,
                                      backupCount=3, encoding="utf-8")
    except OSError:
        handler = logging.NullHandler()

    handler.setFormatter(logging.Formatter(
        "%(asctime)s | %(levelname)-7s | %(threadName)s | %(name)s | %(message)s"))
    root.addHandler(handler)


def get_logger(name):
    _configure()
    return logging.getLogger(f"media_review.{name}")
