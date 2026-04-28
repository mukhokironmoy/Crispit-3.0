# engine/llm_errors.py

from typing import Optional


# =========================
# 1. BASE ERROR CLASSES
# =========================

class LlmProviderError(Exception):
    """Base class for all provider-related errors."""
    pass


class RateLimitError(LlmProviderError):
    pass


class QuotaExhaustedError(RateLimitError):
    pass


class ProviderTemporaryError(LlmProviderError):
    pass


class InvalidApiKeyError(LlmProviderError):
    pass


class SummaryProviderFallbackError(LlmProviderError):
    """
    Raised when all providers fail during fallback attempts.
    """
    def __init__(
        self,
        message: str,
        attempted_providers: list[str],
        final_provider: str,
        original_error: Exception,
    ):
        super().__init__(message)
        self.attempted_providers = attempted_providers
        self.final_provider = final_provider
        self.original_error = original_error


# =========================
# 2. CLASSIFICATION
# =========================

def classify_llm_exception(exc: Exception) -> LlmProviderError:
    """
    Convert raw exception into a classified provider error.
    """

    # Try structured attributes first
    status_code = getattr(exc, "status_code", None) or getattr(exc, "status", None)

    message = str(exc).lower()

    # ---- RATE LIMIT ----
    if status_code == 429 or "rate limit" in message:
        return RateLimitError(str(exc))

    # ---- QUOTA ----
    if "quota" in message or "resource exhausted" in message:
        return QuotaExhaustedError(str(exc))

    # ---- TEMPORARY / NETWORK ----
    if (
        status_code in (500, 502, 503)
        or "timeout" in message
        or "timed out" in message
        or "temporarily unavailable" in message
        or "connection error" in message
        or "connection refused" in message
        or "connection reset" in message
        or "network error" in message
        or "dns" in message
        or "ssl" in message
    ):
        return ProviderTemporaryError(str(exc))

    # ---- AUTH ----
    if (
        status_code in (401, 403)
        or "invalid api key" in message
        or "api key not valid" in message
        or "api_key_invalid" in message
        or "unauthorized" in message
    ):
        return InvalidApiKeyError(str(exc))

    # ---- DEFAULT ----
    return LlmProviderError(str(exc))


# =========================
# 3. FALLBACK DECISION
# =========================

def is_fallback_eligible(
    exc: Exception,
    fallback_was_explicit: bool = False,
) -> bool:
    """
    Decide whether we should try the next provider.
    """

    classified = (
        exc if isinstance(exc, LlmProviderError)
        else classify_llm_exception(exc)
    )

    # ---- ALWAYS ELIGIBLE ----
    if isinstance(classified, (RateLimitError, QuotaExhaustedError, ProviderTemporaryError)):
        return True

    # ---- AUTH ----
    if isinstance(classified, InvalidApiKeyError):
        return fallback_was_explicit

    # ---- EVERYTHING ELSE ----
    return False
