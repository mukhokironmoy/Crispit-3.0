"""
engine/transcript_fetcher.py

Fetch YouTube transcript + metadata in a clean, summarization-ready format.
"""

# engine/transcript_fetcher.py

from dataclasses import dataclass
import urllib.parse
import urllib.request
import json
import re

from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    TranscriptsDisabled,
    NoTranscriptFound,
    VideoUnavailable,
)

from config.logging_setup import get_logger

logger = get_logger(__name__)


# =========================
# DATA STRUCTURE
# =========================

@dataclass
class TranscriptResult:
    video_id: str
    video_url: str
    video_title: str
    channel_name: str
    transcript_text: str
    word_count: int
    language: str


# =========================
# URL VALIDATION
# =========================

def _validate_url(url: str):
    parsed = urllib.parse.urlparse(url)

    if not parsed.scheme or not parsed.netloc:
        logger.warning("Invalid URL format")
        raise ValueError("Invalid URL format.")

    if not any(domain in parsed.netloc for domain in ["youtube.com", "youtu.be"]):
        logger.warning("Non-YouTube URL provided")
        raise ValueError("Only YouTube URLs are supported.")


def _extract_video_id(url: str) -> str:
    _validate_url(url)

    if "watch?v=" in url:
        return url.split("watch?v=")[-1].split("&")[0]

    if "youtu.be/" in url:
        return url.split("youtu.be/")[-1].split("?")[0]

    if "youtube.com/live/" in url:
        return url.split("youtube.com/live/")[-1].split("?")[0]

    match = re.search(r"(?:v=|\/)([0-9A-Za-z_-]{11})", url)
    if match:
        return match.group(1)

    logger.warning("Failed to extract video ID")
    raise ValueError("Could not extract video ID from URL.")


# =========================
# METADATA
# =========================

def _get_video_metadata(url: str):
    oembed_url = f"https://www.youtube.com/oembed?url={urllib.parse.quote(url)}&format=json"

    try:
        with urllib.request.urlopen(oembed_url, timeout=5) as r:
            data = json.loads(r.read().decode("utf-8"))

        title = data.get("title", "").replace("\xa0", " ")
        channel = data.get("author_name", "")

        return title, channel

    except Exception as e:
        logger.exception("Failed to fetch metadata")
        raise ValueError("Failed to fetch video metadata.")


# =========================
# TRANSCRIPT SELECTION
# =========================

def _choose_best_transcript(video_id: str):
    from xml.etree.ElementTree import ParseError

    api = YouTubeTranscriptApi()

    try:
        transcript_list = api.list(video_id)
    except (TranscriptsDisabled, NoTranscriptFound, VideoUnavailable):
        logger.warning(f"No transcripts available | video_id={video_id}")
        raise ValueError("No transcripts available for this video.")
    except Exception as e:
        logger.exception("Transcript API failure")
        raise ConnectionError(f"Transcript API failure: {e}")

    manual = None
    auto = None

    for t in transcript_list:
        if not t.is_generated:
            if t.language_code.startswith("en"):
                return t
            if manual is None:
                manual = t
        else:
            if auto is None:
                auto = t

    if manual:
        return manual
    if auto:
        return auto

    raise ValueError("No usable transcript found.")


# =========================
# FORMAT TRANSCRIPT
# =========================

def _format_transcript(entries):
    lines = []

    for entry in entries:
        text = getattr(entry, "text", "").strip()

        if text:
            lines.append(text)

    return "\n".join(lines)


# =========================
# MAIN FUNCTION
# =========================

def fetch_youtube_transcript(url: str) -> TranscriptResult:
    logger.info(f"Fetching transcript | url={url}")

    video_id = _extract_video_id(url)

    title, channel = _get_video_metadata(url)

    transcript_obj = _choose_best_transcript(video_id)

    try:
        entries = transcript_obj.fetch()
    except Exception as e:
        logger.exception("Transcript fetch failed")
        raise ValueError(f"Failed to fetch transcript: {e}")

    if not entries:
        logger.warning("Transcript empty")
        raise ValueError("Transcript is empty.")

    transcript_text = _format_transcript(entries)
    word_count = len(transcript_text.split())

    logger.info(f"Transcript fetched successfully | words={word_count}")

    return TranscriptResult(
        video_id=video_id,
        video_url=url,
        video_title=title,
        channel_name=channel,
        transcript_text=transcript_text,
        word_count=word_count,
        language=transcript_obj.language_code,
    )

# Test
"""
python -c "from engine.transcript_fetcher import fetch_youtube_transcript; r = fetch_youtube_transcript('https://youtu.be/4gr5m1xz0Ds?si=G3M2OleBgV-U7civ'); print(r.video_title); print(r.word_count); print(r.transcript_text[:500])"
"""