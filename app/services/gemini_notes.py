"""
app/services/gemini_notes.py
LLM-based note generation using Google Gemini API
"""

import os
from google import genai
from google.genai import types
from pathlib import Path
from dotenv import load_dotenv
from app.config.logging import logger

# API Setup
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
if api_key:
    client = genai.Client(api_key=api_key)

async def get_notes(transcript: str, prompt: str, filename: str, title=None, url=None):
    """Generate notes from transcript using Gemini API"""
    
    # Initialize the header text for the prompt
    header = ""

    # Add data
    if title:
        header = header + f"Title = {title}\n"
    if url:
        header = header + f"url = {url}\n"

    # Set the prompt
    full_prompt = header + prompt

    # Set the data to send to LLM
    data = full_prompt + "\n\n" + transcript

    try:
        # Get the response from LLM
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[data],
            config=types.GenerateContentConfig(thinking_config=types.ThinkingConfig(thinking_budget=0))
        )
        
        # Save the notes
        notes_dir = Path(f"data/notes")
        notes_dir.mkdir(parents=True, exist_ok=True)
        notes_path = Path(f"{notes_dir}/{filename}.txt")

        with open(notes_path, 'w', encoding='utf-8') as f:
            f.write(response.text)

        logger.info(f"Notes generated and saved to {notes_path}")
        return str(notes_path)
    
    except Exception as e:
        logger.exception(f"Error generating notes: {e}")
        raise Exception(f"Failed to generate notes: {e}")
