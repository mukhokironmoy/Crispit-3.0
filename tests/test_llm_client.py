# # test_llm_client.py

import pytest
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.settings import settings
from engine.llm_client import build_llm, get_llm_model_name


def test_gemini_key_loaded_from_env():
    assert settings.GEMINI_API_KEY
    assert settings.GEMINI_API_KEY != "your-gemini-api-key-here"


def test_groq_key_loaded_from_env():
    assert settings.GROQ_API_KEY
    assert settings.GROQ_API_KEY != "your-groq-api-key-here"


def test_build_gemini_client_from_env():
    if not settings.GEMINI_API_KEY:
        pytest.skip("GEMINI_API_KEY not set")

    llm = build_llm(
        "gemini",
        settings.GEMINI_API_KEY,
        model_name=settings.GEMINI_MODEL,
    )

    assert llm.__class__.__name__ == "ChatGoogleGenerativeAI"
    assert get_llm_model_name(llm).endswith(settings.GEMINI_MODEL)


def test_build_groq_client_from_env():
    if not settings.GROQ_API_KEY:
        pytest.skip("GROQ_API_KEY not set")

    llm = build_llm(
        "groq",
        settings.GROQ_API_KEY,
        model_name=settings.GROQ_MODEL,
    )

    assert llm.__class__.__name__ == "ChatGroq"
    assert get_llm_model_name(llm) == settings.GROQ_MODEL


@pytest.mark.integration
def test_gemini_live_call():
    if not settings.GEMINI_API_KEY:
        pytest.skip("GEMINI_API_KEY not set")

    llm = build_llm(
        "gemini",
        settings.GEMINI_API_KEY,
        model_name=settings.GEMINI_MODEL,
    )
    response = llm.invoke("Reply with exactly: Gemini working")

    assert "gemini working" in str(response.content.lower())


@pytest.mark.integration
def test_groq_live_call():
    if not settings.GROQ_API_KEY:
        pytest.skip("GROQ_API_KEY not set")

    llm = build_llm(
        "groq",
        settings.GROQ_API_KEY,
        model_name=settings.GROQ_MODEL,
    )
    response = llm.invoke("Reply with exactly: Groq working")

    assert "groq working" in str(response.content.lower())

# pytest tests/test_llm_client.py
# pytest tests/test_llm_client.py -m integration
