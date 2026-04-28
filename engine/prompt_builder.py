# engine/prompt_builder.py

from dataclasses import dataclass
from typing import Optional

from db.client import get_service_client
from engine.transcript_fetcher import TranscriptResult
from config.logging_setup import get_logger


# =========================
# LOGGER
# =========================

logger = get_logger(__name__)


# =========================
# OUTPUT STRUCTURE
# =========================

@dataclass
class PromptBuildResult:
    mode_key: str
    output_type: str
    prompt_template_version: int
    final_prompt: str


# =========================
# MAIN FUNCTION
# =========================

def build_prompt(
    mode_key: str,
    transcript: TranscriptResult,
    custom_prompt_text: Optional[str] = None,
) -> PromptBuildResult:

    logger.info(f"Building prompt | mode={mode_key} | video_id={transcript.video_id}")

    client = get_service_client()

    # =========================
    # 1. VALIDATE MODE
    # =========================
    logger.debug("Fetching mode configuration from DB")

    mode_res = (
        client.table("note_modes")
        .select("*")
        .eq("mode_key", mode_key)
        .limit(1)
        .execute()
    )

    if not mode_res.data:
        logger.error(f"Invalid mode_key: {mode_key}")
        raise ValueError(f"Invalid mode_key: {mode_key}")

    mode = mode_res.data[0]

    output_type = mode["output_type"]
    allows_custom = mode["allows_custom_prompt"]

    logger.info(f"Mode validated | output_type={output_type} | allows_custom={allows_custom}")

    # Validate custom prompt usage
    if custom_prompt_text and not allows_custom:
        logger.warning(f"Custom prompt not allowed for mode={mode_key}")
        raise ValueError(f"Mode '{mode_key}' does not allow custom prompts.")

    # =========================
    # 2. FETCH ACTIVE PROMPT TEMPLATE
    # =========================
    logger.debug("Fetching active prompt template")

    template_res = (
        client.table("prompt_templates")
        .select("*")
        .eq("mode_key", mode_key)
        .eq("is_active", True)
        .order("version", desc=True)
        .limit(1)
        .execute()
    )

    if not template_res.data:
        logger.error(f"No active prompt template found | mode={mode_key}")
        raise ValueError(f"No active prompt template found for mode: {mode_key}")

    template = template_res.data[0]

    base_prompt = template["prompt_text"].strip()
    version = template["version"]

    logger.info(f"Prompt template loaded | version={version}")

    # =========================
    # 3. BUILD FINAL PROMPT
    # =========================
    logger.debug("Constructing final prompt")

    final_prompt_parts = [
        base_prompt,
        "",
        "VIDEO METADATA:",
        f"- Channel: {transcript.channel_name}",
        f"- Title: {transcript.video_title}",
        f"- URL: {transcript.video_url}",
        "",
        "TRANSCRIPT:",
        transcript.transcript_text,
    ]

    # Add custom instruction if allowed and present
    if custom_prompt_text and allows_custom:
        logger.info("Applying custom prompt instruction")
        final_prompt_parts.extend([
            "",
            "CUSTOM INSTRUCTION:",
            custom_prompt_text.strip(),
        ])

    final_prompt = "\n".join(final_prompt_parts)

    logger.info(
        f"Prompt built successfully | mode={mode_key} | length={len(final_prompt)} chars"
    )

    # =========================
    # 4. RETURN STRUCTURED RESULT
    # =========================

    return PromptBuildResult(
        mode_key=mode_key,
        output_type=output_type,
        prompt_template_version=version,
        final_prompt=final_prompt,
    )