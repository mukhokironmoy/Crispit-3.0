# engine/llm_client.py

import os
from typing import Optional

from config.logging_setup import get_logger

# Providers
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from tenacity import stop_after_attempt


# =========================
# LOGGER
# =========================

logger = get_logger(__name__)


DEFAULT_GEMINI_MODEL = "gemini-2.5-flash-lite"
DEFAULT_GROQ_MODEL = "llama-3.3-70b-versatile"


def _env_model(*names: str, default: str) -> str:
    for name in names:
        value = os.getenv(name)
        if value:
            return value.strip()
    return default


def get_llm_model_name(llm) -> str:
    return str(getattr(llm, "model_name", getattr(llm, "model", "")))


# =========================
# FACTORY FUNCTION
# =========================

def build_llm(
    provider: str,
    api_key: str,
    model_name: Optional[str] = None,
):
    """
    Build and return a LangChain LLM client.

    This function ONLY constructs a client.
    It does NOT:
    - Rotate keys
    - Handle fallback
    - Fetch keys from DB
    - Retry calls
    """

    provider = provider.lower().strip()

    logger.info(f"Building LLM client | provider={provider}")

    # =========================
    # GEMINI
    # =========================
    if provider in ("gemini", "google"):
        model = model_name or _env_model(
            "GEMINI_MODEL",
            "GOOGLE_MODEL",
            default=DEFAULT_GEMINI_MODEL,
        )

        logger.debug(f"Using Gemini model: {model}")

        llm = ChatGoogleGenerativeAI(
            model=model,
            google_api_key=api_key,
            temperature=0.2,
            timeout=30,
            max_retries=1,
            retry_config={
                "stop": stop_after_attempt(1)
            }
        )

        logger.info("Gemini client created successfully")
        return llm

    # =========================
    # GROQ
    # =========================
    elif provider == "groq":
        model = model_name or _env_model("GROQ_MODEL", default=DEFAULT_GROQ_MODEL)

        logger.debug(f"Using Groq model: {model}")

        llm = ChatGroq(
            model=model,
            groq_api_key=api_key,
            temperature=0.2,
            timeout=60,
        )

        logger.info("Groq client created successfully")
        return llm

    # =========================
    # UNKNOWN PROVIDER
    # =========================
    else:
        logger.error(f"Unsupported provider: {provider}")
        raise ValueError(f"Unsupported provider: {provider}")
