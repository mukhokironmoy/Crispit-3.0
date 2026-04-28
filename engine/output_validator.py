# engine/output_validator.py

from __future__ import annotations

import json
import re
from typing import Callable, Any, Optional, Literal

from pydantic import BaseModel, ValidationError


# =========================
# 1. MARKDOWN CLEANUP
# =========================

def strip_markdown_fences(text: str) -> str:
    """
    Removes ```json ... ``` or ``` ... ``` fences from LLM output.
    """
    text = text.strip()

    # Match ```json ... ``` OR ``` ... ```
    pattern = r"^```(?:json)?\s*(.*?)\s*```$"
    match = re.match(pattern, text, re.DOTALL | re.IGNORECASE)

    if match:
        return match.group(1).strip()

    return text


# =========================
# 2. PYDANTIC MODELS
# =========================

class TextSummary(BaseModel):
    channel_name: str
    video_title: str
    mode: Literal["text_crisp", "text_short"]
    points: list[str]


class PdfCrispSummary(BaseModel):
    channel_name: str
    video_title: str
    video_url: str
    mode: Literal["pdf_crisp"]
    points: list[str]


class SummarySection(BaseModel):
    title: str
    points: list[str]


class PdfStructuredSummary(BaseModel):
    channel_name: str
    video_title: str
    video_url: str
    mode: Literal["pdf_medium", "pdf_detailed"]
    sections: list[SummarySection]
    key_takeaways: list[str]


# =========================
# 3. VALIDATION LOGIC
# =========================

def _validate_business_rules(data: dict) -> None:
    """
    Applies mode-specific constraints AFTER schema validation.
    """

    mode = data.get("mode")

    if mode == "text_crisp":
        if not (3 <= len(data["points"]) <= 10):
            raise ValueError("text_crisp must have 3–10 points")

    elif mode == "text_short":
        if not (8 <= len(data["points"]) <= 15):
            raise ValueError("text_short must have 8–15 points")

    elif mode == "pdf_crisp":
        if not (5 <= len(data["points"]) <= 10):
            raise ValueError("pdf_crisp must have 5–10 points")

    elif mode == "pdf_medium":
        sections = data["sections"]
        takeaways = data["key_takeaways"]

        if not (2 <= len(sections) <= 5):
            raise ValueError("pdf_medium must have 2–5 sections")

        if not (2 <= len(takeaways) <= 4):
            raise ValueError("pdf_medium must have 2–4 key_takeaways")

    elif mode == "pdf_detailed":
        sections = data["sections"]
        takeaways = data["key_takeaways"]

        if not (3 <= len(sections) <= 7):
            raise ValueError("pdf_detailed must have 3–7 sections")

        if not (3 <= len(takeaways) <= 5):
            raise ValueError("pdf_detailed must have 3–5 key_takeaways")

    else:
        raise ValueError(f"Unknown mode: {mode}")


def validate_summary_output(raw_text: str, mode_key: str) -> dict:
    """
    Full pipeline:
    1. Strip markdown fences
    2. Parse JSON
    3. Validate schema
    4. Apply business rules
    """

    cleaned = strip_markdown_fences(raw_text)

    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON: {e}")

    # =========================
    # SCHEMA VALIDATION
    # =========================

    try:
        if mode_key in ["text_crisp", "text_short"]:
            obj = TextSummary(**parsed)

        elif mode_key == "pdf_crisp":
            obj = PdfCrispSummary(**parsed)

        elif mode_key in ["pdf_medium", "pdf_detailed"]:
            obj = PdfStructuredSummary(**parsed)

        else:
            raise ValueError(f"Unsupported mode_key: {mode_key}")

    except ValidationError as e:
        raise ValueError(f"Schema validation failed: {e}")

    # =========================
    # MODE MATCH CHECK
    # =========================

    if obj.mode != mode_key:
        raise ValueError(f"Mode mismatch: expected {mode_key}, got {obj.mode}")

    # =========================
    # BUSINESS RULES
    # =========================

    _validate_business_rules(parsed)

    return parsed


# =========================
# 4. RETRY LOOP
# =========================

class ValidatorRetryExhausted(RuntimeError):
    pass


def run_with_retry(
    generate_once: Callable[[Optional[str]], str],
    max_attempts: int = 3,
) -> dict:
    """
    Retry loop for correcting malformed LLM output.

    generate_once(feedback) → raw LLM string output
    """

    last_error: Optional[str] = None

    for attempt in range(1, max_attempts + 1):
        try:
            raw_output = generate_once(last_error)
            return raw_output  # NOTE: validation should be done inside generate_once

        except Exception as exc:
            last_error = f"{type(exc).__name__}: {exc}"

            if attempt == max_attempts:
                raise ValidatorRetryExhausted(
                    f"Validation failed after {max_attempts} attempts. "
                    f"Last error: {last_error}"
                ) from exc

    raise ValidatorRetryExhausted("Unreachable")