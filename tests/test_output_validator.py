# tests/test_output_validator.py

import pytest

from engine.output_validator import (
    validate_summary_output,
    strip_markdown_fences,
)


# =========================
# 1. VALID CASES
# =========================

def test_valid_text_summary():
    raw = """
    {
        "channel_name": "Test",
        "video_title": "Video",
        "mode": "text_crisp",
        "points": ["a", "b", "c"]
    }
    """
    result = validate_summary_output(raw, "text_crisp")
    assert result["mode"] == "text_crisp"


def test_markdown_fenced_json():
    raw = """```json
    {
        "channel_name": "Test",
        "video_title": "Video",
        "mode": "text_crisp",
        "points": ["a", "b", "c"]
    }
    ```"""
    result = validate_summary_output(raw, "text_crisp")
    assert result["mode"] == "text_crisp"


# =========================
# 2. FAILURE CASES
# =========================

def test_missing_points():
    raw = """
    {
        "channel_name": "Test",
        "video_title": "Video",
        "mode": "text_crisp"
    }
    """
    with pytest.raises(ValueError):
        validate_summary_output(raw, "text_crisp")


def test_wrong_mode():
    raw = """
    {
        "channel_name": "Test",
        "video_title": "Video",
        "mode": "text_short",
        "points": ["a","b","c"]
    }
    """
    with pytest.raises(ValueError):
        validate_summary_output(raw, "text_crisp")


def test_invalid_json():
    raw = "{ invalid json }"
    with pytest.raises(ValueError):
        validate_summary_output(raw, "text_crisp")


def test_too_many_text_crisp_points():
    raw = """
    {
        "channel_name": "Test",
        "video_title": "Video",
        "mode": "text_crisp",
        "points": ["1","2","3","4","5","6","7","8","9","10","11"]
    }
    """
    with pytest.raises(ValueError):
        validate_summary_output(raw, "text_crisp")


# =========================
# 3. PDF CASES
# =========================

def test_valid_pdf_medium():
    raw = """
    {
        "channel_name": "Test",
        "video_title": "Video",
        "video_url": "url",
        "mode": "pdf_medium",
        "sections": [
            {"title": "S1", "points": ["a","b"]},
            {"title": "S2", "points": ["c","d"]}
        ],
        "key_takeaways": ["t1", "t2"]
    }
    """
    result = validate_summary_output(raw, "pdf_medium")
    assert result["mode"] == "pdf_medium"


def test_invalid_pdf_medium_sections():
    raw = """
    {
        "channel_name": "Test",
        "video_title": "Video",
        "video_url": "url",
        "mode": "pdf_medium",
        "sections": [],
        "key_takeaways": ["t1", "t2"]
    }
    """
    with pytest.raises(ValueError):
        validate_summary_output(raw, "pdf_medium")