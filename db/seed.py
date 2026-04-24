"""
db/seed.py

Seeds the Crispit database with:
  - Note modes  (text_crisp, text_short, pdf_crisp, pdf_medium, pdf_detailed)
  - Base prompt templates for each mode (version 1)

Run with:  python -m db.seed
Requires: the schema/tables already exist.
Re-running is safe — uses upsert, will not create duplicates.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.client import get_service_client


# ─────────────────────────────────────────────────────────────────────────────
# MODE DEFINITIONS
# ─────────────────────────────────────────────────────────────────────────────

NOTE_MODES = [
    {
        "mode_key": "text_crisp",
        "display_name": "Text Crisp",
        "output_type": "text",
        "allows_custom_prompt": False,
        "description": (
            "Ultra-short bullet summary, 3–10 points. "
            "Ideal for quick reading in a Telegram or WhatsApp chat."
        ),
    },
    {
        "mode_key": "text_short",
        "display_name": "Text Short",
        "output_type": "text",
        "allows_custom_prompt": False,
        "description": (
            "Short descriptive bullets, 8–15 points. "
            "More detail than Crisp, still fits comfortably as one chat message."
        ),
    },
    {
        "mode_key": "pdf_crisp",
        "display_name": "PDF Crisp",
        "output_type": "pdf",
        "allows_custom_prompt": True,
        "description": (
            "Lightweight PDF with 5–10 key points. "
            "No sections. Clean and minimal. Supports custom prompt instructions."
        ),
    },
    {
        "mode_key": "pdf_medium",
        "display_name": "PDF Medium",
        "output_type": "pdf",
        "allows_custom_prompt": True,
        "description": (
            "Structured PDF with short sections and bullet points. "
            "About one page per video. The recommended default for most users."
        ),
    },
    {
        "mode_key": "pdf_detailed",
        "display_name": "PDF Detailed",
        "output_type": "pdf",
        "allows_custom_prompt": True,
        "description": (
            "Deep structured notes with multiple sections and detailed points. "
            "Best for lectures, interviews, and technical videos."
        ),
    },
]


# ─────────────────────────────────────────────────────────────────────────────
# BASE PROMPT TEMPLATES
# ─────────────────────────────────────────────────────────────────────────────

PROMPT_TEMPLATES = {

    "text_crisp": """\
You are a YouTube video summariser. Your job is to produce an ultra-short, \
crisp bullet point summary of a video transcript.

STRICT RULES:
- Produce between 3 and 10 bullet points. Never more than 10.
- Each bullet must be a single concise sentence.
- Do not use sections, headers, or subheadings.
- Do not write an introduction, conclusion, or any commentary.
- Focus only on the most important ideas. Cut everything else.
- Output ONLY valid JSON. No markdown fences. No preamble. No explanation text.

OUTPUT FORMAT — return exactly this JSON structure and nothing else:
{
  "channel_name": "<channel name>",
  "video_title": "<video title>",
  "mode": "text_crisp",
  "points": [
    "First key point here.",
    "Second key point here."
  ]
}

If the transcript is very short or unclear, still produce at least 3 meaningful points.\
""",

    "text_short": """\
You are a YouTube video summariser. Your job is to produce a short, readable \
bullet point summary suitable for reading in a chat message.

STRICT RULES:
- Produce between 8 and 15 bullet points. Never more than 15.
- Each bullet should be descriptive but concise — one to two sentences maximum.
- Do not use sections, headers, or subheadings.
- Do not write an introduction, conclusion, or any commentary.
- Cover the main ideas, arguments, examples, and conclusions of the video.
- Output ONLY valid JSON. No markdown fences. No preamble. No explanation text.

OUTPUT FORMAT — return exactly this JSON structure and nothing else:
{
  "channel_name": "<channel name>",
  "video_title": "<video title>",
  "mode": "text_short",
  "points": [
    "First point with slightly more detail.",
    "Second point with slightly more detail."
  ]
}\
""",

    "pdf_crisp": """\
You are a YouTube video summariser producing structured notes for a PDF document.

STRICT RULES:
- Produce between 5 and 10 key points.
- Do not use sections or headers.
- Each point should be a clear, standalone sentence or two.
- If a custom instruction is provided at the end of this prompt, apply it to \
the style and wording of your points only.
- A custom instruction MUST NOT change the JSON structure. You must still \
return exactly the format below.
- Output ONLY valid JSON. No markdown fences. No preamble. No explanation text.

OUTPUT FORMAT — return exactly this JSON structure and nothing else:
{
  "channel_name": "<channel name>",
  "video_title": "<video title>",
  "video_url": "<video url, or empty string if unknown>",
  "mode": "pdf_crisp",
  "points": [
    "First key point.",
    "Second key point."
  ]
}\
""",

    "pdf_medium": """\
You are a YouTube video summariser producing structured notes for a PDF document.

STRICT RULES:
- Organise the summary into 2 to 5 named sections.
- Each section should have 2 to 5 bullet points.
- Keep each bullet to one or two clear sentences.
- Include a "key_takeaways" section at the end with 2 to 4 points that \
capture the most important ideas from the entire video.
- If a custom instruction is provided at the end of this prompt, apply it to \
the style, tone, or focus of your content only.
- A custom instruction MUST NOT change the JSON structure. You must still \
return exactly the format below.
- Output ONLY valid JSON. No markdown fences. No preamble. No explanation text.

OUTPUT FORMAT — return exactly this JSON structure and nothing else:
{
  "channel_name": "<channel name>",
  "video_title": "<video title>",
  "video_url": "<video url, or empty string if unknown>",
  "mode": "pdf_medium",
  "sections": [
    {
      "title": "Section Title",
      "points": [
        "First point in this section.",
        "Second point in this section."
      ]
    }
  ],
  "key_takeaways": [
    "Most important idea from the whole video.",
    "Second most important idea."
  ]
}\
""",

    "pdf_detailed": """\
You are a YouTube video summariser producing detailed structured notes for a PDF document.

STRICT RULES:
- Organise the summary into 3 to 7 named sections following the logical flow of the video.
- Each section should have 3 to 7 bullet points with informative, specific detail.
- Preserve important reasoning, examples, and arguments from the video where relevant.
- Include a "key_takeaways" section at the end with 3 to 5 essential insights.
- Adapt the number of sections and points to the video length and depth. \
Shorter videos need fewer sections.
- If a custom instruction is provided at the end of this prompt, apply it to \
the tone, depth, style, or focus of your content only.
- A custom instruction MUST NOT change the JSON structure. You must still \
return exactly the format below.
- Output ONLY valid JSON. No markdown fences. No preamble. No explanation text.

OUTPUT FORMAT — return exactly this JSON structure and nothing else:
{
  "channel_name": "<channel name>",
  "video_title": "<video title>",
  "video_url": "<video url, or empty string if unknown>",
  "mode": "pdf_detailed",
  "sections": [
    {
      "title": "Section Title",
      "points": [
        "Detailed point with context and reasoning.",
        "Another detailed point."
      ]
    }
  ],
  "key_takeaways": [
    "Most important insight from the video.",
    "Second key insight.",
    "Third key insight."
  ]
}\
""",
}


# ─────────────────────────────────────────────────────────────────────────────
# SEED FUNCTIONS
# ─────────────────────────────────────────────────────────────────────────────

def seed_note_modes(client):
    print("Seeding note modes...")
    for mode in NOTE_MODES:
        client.table("note_modes").upsert(mode, on_conflict="mode_key").execute()
        print(f"  ✓ {mode['mode_key']}")
    print("Note modes seeded.\n")


def seed_prompt_templates(client):
    print("Seeding prompt templates...")
    for mode_key, prompt_text in PROMPT_TEMPLATES.items():
        data = {
            "mode_key": mode_key,
            "version": 1,
            "prompt_text": prompt_text.strip(),
            "is_active": True,
        }
        client.table("prompt_templates").upsert(data, on_conflict="mode_key,version").execute()
        print(f"  ✓ {mode_key} (v1)")
    print("Prompt templates seeded.\n")


def run_seed():
    print("=" * 52)
    print("  Crispit Database Seeder")
    print("=" * 52)
    print()
    client = get_service_client()
    seed_note_modes(client)
    seed_prompt_templates(client)
    print("=" * 52)
    print("  Seeding complete!")
    print("=" * 52)


if __name__ == "__main__":
    run_seed()