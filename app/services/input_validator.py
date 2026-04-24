"""
app/services/input_validator.py
Input validation utilities
"""

from app.services.youtube_data import get_video_id
from app.config.logging import logger

def validate_input(input_text, user):
    """Validate multiple YouTube URLs from user input"""
    # Split the input into urls
    urls = [url.strip() for url in input_text.split("\n") if url.strip()]

    # Initialize the output dictionary
    valid_url_data = []
    invalid_urls = []

    for url in urls:
        # Get video id
        try:
            video_id = get_video_id(url)
            valid_url_data.append({"url": url, "video_id": video_id})  

        except Exception as e:
            logger.exception(f"user_id={user.id} username={user.username} | Invalid URL sent by user: {url}")
            invalid_urls.append(f"{url} - {str(e)}")       

    return valid_url_data, invalid_urls
