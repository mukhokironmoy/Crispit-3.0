"""
Manual Phase 2 summarisation driver.

Examples:
    python test_summarise.py "https://youtu.be/VIDEO_ID" --mode text_crisp --provider gemini
    python test_summarise.py "https://youtu.be/VIDEO_ID" --mode pdf_medium --provider groq
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from config.settings import settings
from engine.summariser import LlmProviderConfig, SummaryResult, summarise_youtube_url


TEXT_OUTPUT_LOG = Path("logs") / "manual_text_summaries.jsonl"


def _api_key_for_provider(provider: str) -> str:
    provider = provider.lower().strip()

    if provider in ("gemini", "google"):
        key = settings.GEMINI_API_KEY
        env_name = "GEMINI_API_KEY"
    elif provider == "groq":
        key = settings.GROQ_API_KEY
        env_name = "GROQ_API_KEY"
    else:
        raise ValueError(f"Unsupported provider: {provider}")

    if not key:
        raise ValueError(f"{env_name} is missing from .env")

    return key


def _append_text_output_log(result: SummaryResult) -> None:
    if result.output_type != "text":
        return

    TEXT_OUTPUT_LOG.parent.mkdir(parents=True, exist_ok=True)

    row = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "mode_key": result.mode_key,
        "provider_used": result.provider_used,
        "model_used": result.model_used,
        "transcript_word_count": result.transcript_word_count,
        "prompt_template_version": result.prompt_template_version,
        "fallback_attempted": result.fallback_attempted,
        "fallback_reason": result.fallback_reason,
        "output_json": result.output_json,
    }

    with TEXT_OUTPUT_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run a live Crispit summary.")
    parser.add_argument("url", help="YouTube URL to summarise")
    parser.add_argument(
        "--mode",
        default="text_crisp",
        choices=["text_crisp", "text_short", "pdf_crisp", "pdf_medium", "pdf_detailed"],
        help="Summary mode to generate",
    )
    parser.add_argument(
        "--provider",
        default="gemini",
        choices=["gemini", "groq"],
        help="Primary LLM provider",
    )
    parser.add_argument(
        "--fallback-provider",
        choices=["gemini", "groq"],
        help="Optional fallback provider to try for provider failures",
    )
    parser.add_argument(
        "--custom-prompt",
        help="Optional custom instruction appended by prompt_builder when mode allows it",
    )
    parser.add_argument(
        "--no-text-log",
        action="store_true",
        help="Do not append text-mode outputs to logs/manual_text_summaries.jsonl",
    )
    return parser


def main() -> int:
    args = _build_parser().parse_args()

    fallback_providers = None
    if args.fallback_provider:
        fallback_providers = [
            LlmProviderConfig(
                provider=args.fallback_provider,
                api_key=_api_key_for_provider(args.fallback_provider),
            )
        ]

    try:
        result = summarise_youtube_url(
            url=args.url,
            mode_key=args.mode,
            provider=args.provider,
            api_key=_api_key_for_provider(args.provider),
            fallback_providers=fallback_providers,
            custom_prompt_text=args.custom_prompt,
            save_to_supabase=False,
        )
    except Exception as exc:
        print(f"Summarisation failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(result.output_json, indent=2, ensure_ascii=False))
    print()
    print(f"provider_used: {result.provider_used}")
    print(f"model_used: {result.model_used}")
    print(f"transcript_word_count: {result.transcript_word_count}")

    if result.pdf_path:
        print(f"pdf_path: {result.pdf_path}")

    if not args.no_text_log:
        _append_text_output_log(result)
        if result.output_type == "text":
            print(f"text_output_log: {TEXT_OUTPUT_LOG}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
