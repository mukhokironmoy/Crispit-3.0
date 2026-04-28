# engine/summariser.py

from dataclasses import dataclass
from typing import Optional, List, Dict, Any

from langchain_core.messages import HumanMessage

from config.logging_setup import get_logger
from engine.llm_client import build_llm, get_llm_model_name
from engine.transcript_fetcher import fetch_youtube_transcript
from engine.prompt_builder import build_prompt
from engine.output_validator import validate_summary_output, ValidatorRetryExhausted
from engine.llm_errors import (
    classify_llm_exception,
    is_fallback_eligible,
    SummaryProviderFallbackError,
)

logger = get_logger(__name__)

VALIDATOR_MAX_ATTEMPTS = 3


# =========================
# 1. PUBLIC DATA STRUCTURES
# =========================

@dataclass
class LlmProviderConfig:
    provider: str
    api_key: str
    model_name: Optional[str] = None


@dataclass
class SummaryResult:
    mode_key: str
    output_type: str
    provider_used: str
    model_used: str
    output_json: Dict[str, Any]
    pdf_path: Optional[str]
    transcript_word_count: int
    prompt_template_version: int
    fallback_attempted: bool = False
    fallback_reason: Optional[str] = None


# =========================
# 2. MAIN ENTRYPOINT
# =========================

def summarise_youtube_url(
    url: str,
    mode_key: str,
    provider: str,
    api_key: str,
    model_name: Optional[str] = None,
    fallback_providers: Optional[List[LlmProviderConfig]] = None,
    custom_prompt_text: Optional[str] = None,
    job_id: Optional[str] = None,
    user_id: Optional[str] = None,
    video_db_id: Optional[str] = None,
    save_to_supabase: bool = False,
) -> SummaryResult:

    logger.info("Starting summarisation | url=%s | mode=%s", url, mode_key)

    if save_to_supabase and not (job_id and user_id and video_db_id):
        raise ValueError(
            "save_to_supabase=True requires job_id, user_id, and video_db_id"
        )

    transcript = _fetch_transcript_and_metadata(url)

    prompt_result = _build_prompt(
        mode_key,
        transcript,
        custom_prompt_text,
    )

    provider_chain = _build_provider_chain(
        provider,
        api_key,
        model_name,
        fallback_providers,
    )

    fallback_attempted = False
    fallback_reason = None
    attempted_providers = []
    fallback_was_explicit = bool(fallback_providers)

    for index, provider_config in enumerate(provider_chain):
        attempted_providers.append(provider_config.provider)

        try:
            logger.info(
                "Trying provider | provider=%s | attempt=%d",
                provider_config.provider,
                index + 1,
            )

            llm = _build_llm(provider_config)

            last_error = None

            for attempt in range(1, VALIDATOR_MAX_ATTEMPTS + 1):

                if last_error:
                    logger.warning(
                        "Validation failed, retrying | provider=%s | attempt=%d | error=%s",
                        provider_config.provider,
                        attempt,
                        last_error,
                    )

                    prompt = (
                        prompt_result.final_prompt
                        + "\n\nPREVIOUS ATTEMPT FAILED:\n"
                        + last_error
                        + "\n\nFix the issue and return only valid JSON in the required schema."
                    )
                else:
                    prompt = prompt_result.final_prompt

                raw_output = _invoke_llm(llm, prompt)

                try:
                    output_json = _validate_output(raw_output, mode_key)
                except ValueError as exc:
                    last_error = str(exc)

                    if attempt == VALIDATOR_MAX_ATTEMPTS:
                        logger.error(
                            "Validation failed after max attempts | provider=%s | attempts=%d | last_error=%s",
                            provider_config.provider,
                            VALIDATOR_MAX_ATTEMPTS,
                            last_error,
                        )

                        raise ValidatorRetryExhausted(
                            f"Validation failed after {VALIDATOR_MAX_ATTEMPTS} attempts. "
                            f"Last error: {last_error}"
                        ) from exc

                    continue

                logger.info(
                    "Validation succeeded | provider=%s | attempt=%d",
                    provider_config.provider,
                    attempt,
                )

                pdf_path = _render_pdf_if_needed(
                    output_json,
                    prompt_result.output_type,
                )

                model_used = get_llm_model_name(llm)

                if save_to_supabase:
                    _save_summary_output(
                        output_json=output_json,
                        pdf_path=pdf_path,
                        job_id=job_id,
                        user_id=user_id,
                        video_db_id=video_db_id,
                        mode_key=mode_key,
                        custom_prompt_text=custom_prompt_text,
                        prompt_template_version=prompt_result.prompt_template_version,
                        provider_used=provider_config.provider,
                        model_used=model_used,
                    )

                return SummaryResult(
                    mode_key=mode_key,
                    output_type=prompt_result.output_type,
                    provider_used=provider_config.provider,
                    model_used=model_used,
                    output_json=output_json,
                    pdf_path=pdf_path,
                    transcript_word_count=transcript.word_count,
                    prompt_template_version=prompt_result.prompt_template_version,
                    fallback_attempted=fallback_attempted,
                    fallback_reason=fallback_reason,
                )

        except ValidatorRetryExhausted:
            raise

        except Exception as exc:
            classified = classify_llm_exception(exc)

            logger.warning(
                "Provider failed | provider=%s | error=%s",
                provider_config.provider,
                classified,
            )

            should_fallback = is_fallback_eligible(
                classified,
                fallback_was_explicit=fallback_was_explicit,
            )

            is_last_provider = index == len(provider_chain) - 1

            if should_fallback and not is_last_provider:
                fallback_attempted = True
                fallback_reason = str(classified)

                logger.warning(
                    "Falling back to next provider | reason=%s",
                    fallback_reason,
                )

                continue

            if is_last_provider and should_fallback:
                raise SummaryProviderFallbackError(
                    message="All providers failed",
                    attempted_providers=attempted_providers,
                    final_provider=provider_config.provider,
                    original_error=classified,
                ) from classified

            raise classified

    raise SummaryProviderFallbackError(
        message="No provider produced a valid summary",
        attempted_providers=attempted_providers,
        final_provider=attempted_providers[-1] if attempted_providers else provider,
        original_error=RuntimeError("Provider chain exhausted"),
    )


# =========================
# 3. INTERNAL BOUNDARIES
# =========================

def _fetch_transcript_and_metadata(url: str):
    return fetch_youtube_transcript(url)


def _build_prompt(mode_key, transcript, custom_prompt_text):
    return build_prompt(
        mode_key=mode_key,
        transcript=transcript,
        custom_prompt_text=custom_prompt_text,
    )


def _build_provider_chain(provider, api_key, model_name, fallback_providers):
    chain = [
        LlmProviderConfig(
            provider=provider,
            api_key=api_key,
            model_name=model_name,
        )
    ]

    if fallback_providers:
        chain.extend(fallback_providers)

    return chain


def _build_llm(provider_config: LlmProviderConfig):
    return build_llm(
        provider_config.provider,
        provider_config.api_key,
        provider_config.model_name,
    )


def _invoke_llm(llm, prompt: str):
    response = llm.invoke([HumanMessage(content=prompt)])
    return str(response.content)


def _validate_output(raw_text: str, mode_key: str):
    return validate_summary_output(raw_text, mode_key)


from engine.pdf_renderer import render_summary_pdf

def _render_pdf_if_needed(output_json: dict, output_type: str):

    if output_type != "pdf":
        return None

    return render_summary_pdf(output_json)


def _save_summary_output(
    output_json: dict,
    pdf_path: Optional[str],
    job_id: Optional[str],
    user_id: Optional[str],
    video_db_id: Optional[str],
    mode_key: str,
    custom_prompt_text: Optional[str],
    prompt_template_version: int,
    provider_used: str,
    model_used: str,
):
    if not (job_id and user_id and video_db_id):
        raise ValueError(
            "save_to_supabase=True requires job_id, user_id, and video_db_id"
        )

    raise NotImplementedError(
        "Supabase summary_outputs saving is deferred until bot/worker integration "
        "has real job_id, user_id, and video_db_id values."
    )
