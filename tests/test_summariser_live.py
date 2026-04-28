"""
Live summariser integration tests.

These tests call real YouTube URLs and real LLM providers, so they are skipped
unless RUN_LIVE_SUMMARISER_TESTS is set to True below.

How to run:
    pytest tests/test_summariser_live.py -s --tb=short

Before running, set GEMINI_API_KEY and/or GROQ_API_KEY in your .env file.
"""

import os

import pytest

from config.settings import settings
from engine.summariser import LlmProviderConfig, summarise_youtube_url


# Flip this to True when you intentionally want live, quota-using tests.
RUN_LIVE_SUMMARISER_TESTS = True


# Keep URLs here so the file is self-documenting and easy to edit.
# Replace these with videos you personally use for repeatable manual testing.

# LIVE_YOUTUBE_OK_URL = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"

LIVE_YOUTUBE_OK_URL = "https://youtu.be/nlPAfxKtaCY?si=MoT7pINhXNZqVsgF"
LIVE_YOUTUBE_NO_TRANSCRIPT_URL = "https://youtu.be/YcTCIMKeiNQ?si=-M-jus55n6CkNHqI"
LIVE_YOUTUBE_UNAVAILABLE_URL = "https://www.youtube.com/watch?v=REPLACE_WITH_PRIVATE_OR_DELETED_VIDEO"


PRIMARY_PROVIDER = "gemini"
PRIMARY_API_KEY = settings.GEMINI_API_KEY
FALLBACK_PROVIDER = "groq"
FALLBACK_API_KEY = settings.GROQ_API_KEY


pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        not RUN_LIVE_SUMMARISER_TESTS,
        reason="Set RUN_LIVE_SUMMARISER_TESTS=True in this file to run live tests.",
    ),
]


def _require(value: str, name: str):
    if not value or "REPLACE_WITH" in value:
        pytest.skip(f"Set {name} in tests/test_summariser_live.py")
    return value


def _require_api_key(value: str, name: str):
    if not value:
        pytest.skip(f"Set {name} in your .env file")
    return value


@pytest.fixture(autouse=True)
def print_case_docstring(request):
    doc = getattr(request.node.function, "__doc__", None)
    if doc:
        print("\n" + doc.strip())


def test_live_text_crisp_happy_path():
    """
    Edge case: normal public YouTube video with a usable transcript.

    How to trigger:
    Set LIVE_YOUTUBE_OK_URL above to a public YouTube video with captions.

    Expected behavior:
    The full summarisation path succeeds:
    transcript fetch -> prompt build -> provider call -> JSON validation.
    """

    result = summarise_youtube_url(
        url=_require(LIVE_YOUTUBE_OK_URL, "LIVE_YOUTUBE_OK_URL"),
        mode_key="text_crisp",
        provider=PRIMARY_PROVIDER,
        api_key=_require_api_key(PRIMARY_API_KEY, "GEMINI_API_KEY"),
    )

    import json
    print(json.dumps(result.output_json, indent=2, ensure_ascii=False))


    assert result.provider_used == PRIMARY_PROVIDER
    assert result.output_type == "text"
    assert result.output_json["mode"] == "text_crisp"
    assert result.transcript_word_count > 0
    assert result.pdf_path is None


def test_live_pdf_medium_happy_path():
    """
    Edge case: PDF rendering after a valid summary.

    How to trigger:
    Set LIVE_YOUTUBE_OK_URL above to a public YouTube video with captions.

    Expected behavior:
    The summariser validates the JSON and then writes a PDF file.
    """

    result = summarise_youtube_url(
        url=_require(LIVE_YOUTUBE_OK_URL, "LIVE_YOUTUBE_OK_URL"),
        mode_key="pdf_medium",
        provider=PRIMARY_PROVIDER,
        api_key=_require_api_key(PRIMARY_API_KEY, "GEMINI_API_KEY"),
    )

    assert result.provider_used == PRIMARY_PROVIDER
    assert result.output_type == "pdf"
    assert result.output_json["mode"] == "pdf_medium"
    assert result.pdf_path is not None
    assert os.path.exists(result.pdf_path)


def test_live_no_transcript_or_disabled_captions():
    """
    Edge case: video exists, but transcript is unavailable.

    How to trigger:
    Set LIVE_YOUTUBE_NO_TRANSCRIPT_URL above to a video with captions disabled,
    no transcript, or no transcript available to youtube-transcript-api.

    Expected behavior:
    The summariser fails before calling the LLM provider.
    """

    with pytest.raises(ValueError, match="transcript|Transcript|No usable|No transcripts"):
        summarise_youtube_url(
            url=_require(
                LIVE_YOUTUBE_NO_TRANSCRIPT_URL,
                "LIVE_YOUTUBE_NO_TRANSCRIPT_URL",
            ),
            mode_key="text_crisp",
            provider=PRIMARY_PROVIDER,
            api_key=_require_api_key(PRIMARY_API_KEY, "GEMINI_API_KEY"),
        )


# def test_live_unavailable_or_private_video():
#     """
#     Edge case: private, deleted, unavailable, or region-blocked video.

#     How to trigger:
#     Set LIVE_YOUTUBE_UNAVAILABLE_URL above to a private/deleted/unavailable URL.

#     Expected behavior:
#     Metadata or transcript fetching fails before summarisation.
#     """

#     with pytest.raises((ValueError, ConnectionError)):
#         summarise_youtube_url(
#             url=_require(
#                 LIVE_YOUTUBE_UNAVAILABLE_URL,
#                 "LIVE_YOUTUBE_UNAVAILABLE_URL",
#             ),
#             mode_key="text_crisp",
#             provider=PRIMARY_PROVIDER,
#             api_key=_require_api_key(PRIMARY_API_KEY, "GEMINI_API_KEY"),
#         )


def test_live_invalid_url_rejected():
    """
    Edge case: malformed or non-YouTube URL.

    How to trigger:
    No setup needed.

    Expected behavior:
    URL validation rejects the input before transcript or LLM work.
    """

    with pytest.raises(ValueError):
        summarise_youtube_url(
            url="https://example.com/not-youtube",
            mode_key="text_crisp",
            provider=PRIMARY_PROVIDER,
            api_key=_require_api_key(PRIMARY_API_KEY, "GEMINI_API_KEY"),
        )


def test_live_invalid_primary_key_can_fallback_to_groq():
    """
    Edge case: primary provider auth failure with explicit fallback.

    How to trigger:
    Set LIVE_YOUTUBE_OK_URL above and set GROQ_API_KEY in your .env file.
    This intentionally sends a bad Gemini key, then checks whether Groq is used.

    Expected behavior:
    The summariser classifies the provider failure and uses the fallback provider.
    """

    result = summarise_youtube_url(
        url=_require(LIVE_YOUTUBE_OK_URL, "LIVE_YOUTUBE_OK_URL"),
        mode_key="text_crisp",
        provider=PRIMARY_PROVIDER,
        api_key="definitely-invalid-gemini-key",
        fallback_providers=[
            LlmProviderConfig(
                provider=FALLBACK_PROVIDER,
                api_key=_require_api_key(FALLBACK_API_KEY, "GROQ_API_KEY"),
            )
        ],
    )

    assert result.provider_used == FALLBACK_PROVIDER
    assert result.fallback_attempted is True
    assert result.fallback_reason is not None


def test_live_invalid_groq_key_can_fallback_to_gemini():
    """
    Edge case: Groq primary provider auth failure with explicit Gemini fallback.

    How to trigger:
    Set LIVE_YOUTUBE_OK_URL above and set GEMINI_API_KEY in your .env file.
    This intentionally sends a bad Groq key, then checks whether Gemini is used.

    Expected behavior:
    The summariser treats Groq as the primary provider, classifies the provider
    failure, and then uses Gemini from the explicit fallback provider list.
    """

    result = summarise_youtube_url(
        url=_require(LIVE_YOUTUBE_OK_URL, "LIVE_YOUTUBE_OK_URL"),
        mode_key="text_crisp",
        provider="groq",
        api_key="definitely-invalid-groq-key",
        fallback_providers=[
            LlmProviderConfig(
                provider="gemini",
                api_key=_require_api_key(settings.GEMINI_API_KEY, "GEMINI_API_KEY"),
            )
        ],
    )

    assert result.provider_used == "gemini"
    assert result.fallback_attempted is True
    assert result.fallback_reason is not None
