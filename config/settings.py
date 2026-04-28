"""
config/settings.py

Loads all environment variables and exposes them as a typed settings object.
Import anywhere: from config.settings import settings
"""

import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    # ── Supabase ──────────────────────────────────────────────────
    SUPABASE_URL:              str = os.getenv("SUPABASE_URL", "")
    SUPABASE_ANON_KEY:         str = os.getenv("SUPABASE_ANON_KEY", "")
    SUPABASE_SERVICE_ROLE_KEY: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")

    # ── Flask ─────────────────────────────────────────────────────
    FLASK_SECRET_KEY: str  = os.getenv("FLASK_SECRET_KEY", "dev-secret-change-me")
    FLASK_ENV:        str  = os.getenv("FLASK_ENV", "development")
    FLASK_DEBUG:      bool = os.getenv("FLASK_DEBUG", "true").lower() == "true"

    # ── Encryption ────────────────────────────────────────────────
    ENCRYPTION_KEY: str = os.getenv("ENCRYPTION_KEY", "")

    # ── Telegram ──────────────────────────────────────────────────
    TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")

    # ── Developer API Keys (local testing only) ───────────────────
    GEMINI_API_KEY:     str = os.getenv("GEMINI_API_KEY", "")
    GROQ_API_KEY:       str = os.getenv("GROQ_API_KEY", "")
    OPENROUTER_API_KEY: str = os.getenv("OPENROUTER_API_KEY", "")

    # Developer model overrides (local testing only).
    # GOOGLE_MODEL is supported as an alias because many LangChain examples use it.
    GEMINI_MODEL: str = os.getenv(
        "GEMINI_MODEL",
        os.getenv("GOOGLE_MODEL", "gemini-2.5-flash-lite"),
    )
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

    # ── Optional / Future ─────────────────────────────────────────
    YOUTUBE_DATA_API_KEY:     str = os.getenv("YOUTUBE_DATA_API_KEY", "")
    WHATSAPP_API_KEY:         str = os.getenv("WHATSAPP_API_KEY", "")
    WHATSAPP_PHONE_NUMBER_ID: str = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
    WHATSAPP_VERIFY_TOKEN:    str = os.getenv("WHATSAPP_VERIFY_TOKEN", "")

    def validate(self):
        """
        Called at startup to catch missing required variables early.
        Raises EnvironmentError listing everything that is missing.
        """
        required = [
            ("SUPABASE_URL",              self.SUPABASE_URL),
            ("SUPABASE_ANON_KEY",         self.SUPABASE_ANON_KEY),
            ("SUPABASE_SERVICE_ROLE_KEY", self.SUPABASE_SERVICE_ROLE_KEY),
            ("FLASK_SECRET_KEY",          self.FLASK_SECRET_KEY),
            ("ENCRYPTION_KEY",            self.ENCRYPTION_KEY),
            ("TELEGRAM_BOT_TOKEN",        self.TELEGRAM_BOT_TOKEN),
        ]
        missing = [name for name, val in required if not val]
        if missing:
            raise EnvironmentError(
                f"\n\nMissing required environment variables:\n"
                + "\n".join(f"  - {name}" for name in missing)
                + "\n\nCheck your .env file against .env.example\n"
            )


settings = Settings()
