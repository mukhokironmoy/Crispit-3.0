"""
app/services/youtube_data.py
YouTube data extraction and validation utilities
"""

import json
import urllib.parse
import urllib.request
import re

def validate_url(url: str):
    """Validate if URL is a proper YouTube URL"""
    parsed = urllib.parse.urlparse(url)
    if not parsed.scheme or not parsed.netloc:
        raise ValueError("Invalid or malformed URL. Please enter a valid link.")
    
    valid_domains = ["youtube.com", "youtu.be"]
    if not any(domain in parsed.netloc for domain in valid_domains):
        raise ValueError("Only supported YouTube links are allowed.")

def get_yt_data(url: str) -> dict:
    """Extract title and uploader from YouTube URL using oembed"""
    o = f"https://www.youtube.com/oembed?url={urllib.parse.quote(url)}&format=json"
    with urllib.request.urlopen(o, timeout=5) as r:
        data = json.loads(r.read().decode("utf-8"))
        clean_title = data.get("title", "").replace("\xa0", " ")
    return {
        "Title": clean_title,
        "Uploader": data.get("author_name"),
    }

def get_video_id(url):
    """Extract video ID from YouTube URL"""
    validate_url(url)
    if "watch?v=" in url:
        return url.split("watch?v=")[-1].split("&")[0]
    elif "youtu.be/" in url:
        return url.split("youtu.be/")[-1].split("?")[0]
    elif "youtube.com/live/" in url:
        return url.split("youtube.com/live/")[-1].split("?")[0]

    match = re.search(r"(?:v=|\/)([0-9A-Za-z_-]{11})", url)
    if match:
        return match.group(1)

    raise ValueError("Invalid YouTube URL format!")
