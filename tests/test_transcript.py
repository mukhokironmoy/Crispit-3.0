# test_transcript.py

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.logging_setup import setup_logging
from engine.transcript_fetcher import fetch_youtube_transcript

setup_logging(context="test")

r = fetch_youtube_transcript("https://youtu.be/4gr5m1xz0Ds")

print(r.video_title)
print(r.word_count)
print(r.transcript_text[:500])