"""
run.py — Crispit Development Entry Point (Web Only)
"""

import os
from dotenv import load_dotenv

load_dotenv()

# =========================
# ENV CONFIG
# =========================
MODE = os.getenv("MODE", "app").lower()
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

# =========================
# LOGGING
# =========================
from config.logging_setup import setup_logging, get_logger

setup_logging(context="app")
logger = get_logger(__name__)

logger.info(f"Starting Crispit | mode={MODE} | log_level={LOG_LEVEL}")

# =========================
# RUN WEB APP
# =========================
from app import create_app

app = create_app()

if __name__ == "__main__":
    if MODE != "app":
        logger.warning(f"MODE='{MODE}' not implemented. Defaulting to web app.")

    logger.info("🌐 Running Flask Web App on port 5000")
    app.run(
        debug=(LOG_LEVEL == "DEBUG"),
        use_reloader=(LOG_LEVEL == "DEBUG"),
        port=5000
    )