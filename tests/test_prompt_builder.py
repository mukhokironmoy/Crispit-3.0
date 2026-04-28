# test_prompt_builder.py

import os
import sys

# Allow imports from project root
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.logging_setup import setup_logging
from engine.transcript_fetcher import fetch_youtube_transcript
from engine.prompt_builder import build_prompt


# =========================
# SETUP LOGGING
# =========================

setup_logging(context="test")


# =========================
# TEST FUNCTION
# =========================

# Step 1: Fetch transcript (same as your existing test)
t = fetch_youtube_transcript("https://youtu.be/4gr5m1xz0Ds")

# Step 2: Build prompt
p = build_prompt("pdf_medium", t)

# =========================
# PRINT OUTPUT
# =========================

print("\n=== MODE INFO ===")
print("Mode Key:", p.mode_key)
print("Output Type:", p.output_type)
print("Template Version:", p.prompt_template_version)

print("\n=== PROMPT PREVIEW ===")
print(p.final_prompt[:1000])  # First 1000 chars for sanity check
# print(p.final_prompt)  