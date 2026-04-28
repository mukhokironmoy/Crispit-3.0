"""
config/logging_setup.py
Centralized logging configuration for Crispit
Works across Flask app, Telegram bot, and workers.
"""

import logging
import logging.handlers
from pathlib import Path
from datetime import datetime
from config.settings import settings


def setup_logging(context: str = "app"):
    """
    Initialize centralized logging for any context (app, bot, worker, etc.)
    
    Args:
        context: One of 'app' (Flask), 'bot' (Telegram), 'worker' (background jobs), or 'test'
    """
    
    # Create logs directory
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    # Set up root logger
    root_logger = logging.getLogger()
    
    # Avoid duplicate handlers on reimport
    if root_logger.hasHandlers():
        for handler in root_logger.handlers[:]:
            root_logger.removeHandler(handler)
    
    # Determine log level from environment
    log_level = logging.INFO
    if settings.FLASK_ENV == "development":
        log_level = logging.DEBUG
    elif settings.FLASK_ENV == "testing":
        log_level = logging.DEBUG
    
    root_logger.setLevel(log_level)
    
    # Log format: timestamp | context | level | logger name | message
    formatter = logging.Formatter(
        "%(asctime)s | %(name)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    
    # ============================================
    # File Handler - All Logs
    # ============================================
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    file_path = log_dir / f"crispit_{timestamp}.log"
    
    file_handler = logging.FileHandler(
        file_path,
        encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)
    
    # ============================================
    # File Handler - Errors Only (Separate File)
    # ============================================
    error_file_path = log_dir / f"crispit_errors_{timestamp}.log"
    error_handler = logging.FileHandler(
        error_file_path,
        encoding="utf-8"
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(formatter)
    root_logger.addHandler(error_handler)
    
    # ============================================
    # Console Handler - Development Only
    # ============================================
    if settings.FLASK_ENV in ("development", "testing"):
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)
    
    # ============================================
    # Suppress Noisy Third-Party Logs
    # ============================================
    
    # Google API client is very verbose
    logging.getLogger("google.api_core").setLevel(logging.WARNING)
    logging.getLogger("google.auth").setLevel(logging.WARNING)
    logging.getLogger("google.oauth2").setLevel(logging.WARNING)
    
    # HTTP stack (VERY IMPORTANT)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("hpack").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    
    # Telegram bot
    logging.getLogger("telegram.request").setLevel(logging.WARNING)
    logging.getLogger("telegram.ext").setLevel(logging.INFO)
    
    # LangChain
    logging.getLogger("langchain").setLevel(logging.WARNING)
    
    # Flask
    logging.getLogger("flask").setLevel(logging.INFO)
    logging.getLogger("werkzeug").setLevel(logging.INFO)
    
    # Supabase
    logging.getLogger("postgrest").setLevel(logging.WARNING)
    
    # YouTube API
    logging.getLogger("youtube_transcript_api").setLevel(logging.INFO)
    
    return root_logger


def get_logger(name: str) -> logging.Logger:
    """
    Get a module-specific logger.
    
    Usage in any module:
        from config.logging_setup import get_logger
        logger = get_logger(__name__)
        logger.info("Something happened")
    
    Args:
        name: Module name (typically __name__)
    
    Returns:
        logging.Logger instance
    """
    return logging.getLogger(name)


# ============================================
# Context-Specific Loggers
# ============================================

def get_app_logger():
    """Logger for Flask application"""
    return logging.getLogger("crispit.app")


def get_bot_logger():
    """Logger for Telegram bot"""
    return logging.getLogger("crispit.bot")


def get_worker_logger():
    """Logger for background workers"""
    return logging.getLogger("crispit.worker")


def get_engine_logger():
    """Logger for summarisation engine"""
    return logging.getLogger("crispit.engine")


def get_db_logger():
    """Logger for database operations"""
    return logging.getLogger("crispit.db")
