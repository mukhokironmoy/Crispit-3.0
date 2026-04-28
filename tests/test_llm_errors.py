import pytest

from engine.llm_errors import (
    classify_llm_exception,
    is_fallback_eligible,
    RateLimitError,
    QuotaExhaustedError,
    ProviderTemporaryError,
    InvalidApiKeyError,
)


# =========================
# CLASSIFICATION TESTS
# =========================

def test_rate_limit_classification():
    exc = Exception("429 rate limit exceeded")
    classified = classify_llm_exception(exc)
    assert isinstance(classified, RateLimitError)


def test_quota_classification():
    exc = Exception("quota exhausted")
    classified = classify_llm_exception(exc)
    assert isinstance(classified, QuotaExhaustedError)


def test_timeout_classification():
    exc = Exception("request timed out")
    classified = classify_llm_exception(exc)
    assert isinstance(classified, ProviderTemporaryError)


def test_server_error_classification():
    class FakeExc(Exception):
        status_code = 503

    classified = classify_llm_exception(FakeExc("server down"))
    assert isinstance(classified, ProviderTemporaryError)


def test_invalid_key_classification():
    exc = Exception("invalid api key")
    classified = classify_llm_exception(exc)
    assert isinstance(classified, InvalidApiKeyError)


def test_gemini_invalid_key_classification():
    exc = Exception("API key not valid. Please pass a valid API key. API_KEY_INVALID")
    classified = classify_llm_exception(exc)
    assert isinstance(classified, InvalidApiKeyError)


# =========================
# FALLBACK ELIGIBILITY
# =========================

def test_rate_limit_allows_fallback():
    exc = Exception("rate limit exceeded")
    assert is_fallback_eligible(exc) is True


def test_quota_allows_fallback():
    exc = Exception("quota exhausted")
    assert is_fallback_eligible(exc) is True


def test_timeout_allows_fallback():
    exc = Exception("timed out")
    assert is_fallback_eligible(exc) is True


def test_invalid_key_no_fallback_by_default():
    exc = Exception("invalid api key")
    assert is_fallback_eligible(exc, fallback_was_explicit=False) is False


def test_invalid_key_with_explicit_fallback():
    exc = Exception("invalid api key")
    assert is_fallback_eligible(exc, fallback_was_explicit=True) is True


def test_unknown_error_no_fallback():
    exc = Exception("some random error")
    assert is_fallback_eligible(exc) is False

def test_network_error_allows_fallback():
    exc = Exception("connection refused")
    assert is_fallback_eligible(exc) is True
