"""
app/utils/text_splitter.py
Text splitting utilities for Telegram message limits
"""

def split_text_for_telegram(text: str, max_length: int = 4096) -> list:
    """
    Split text into chunks that fit Telegram's message length limit.
    Tries to split at newlines to preserve formatting.
    """
    if len(text) <= max_length:
        return [text]
    
    chunks = []
    current_chunk = ""
    
    # Try to split by paragraphs first
    paragraphs = text.split("\n")
    
    for paragraph in paragraphs:
        # If a single paragraph is too long, split it by sentences
        if len(paragraph) > max_length:
            sentences = paragraph.split(". ")
            for sentence in sentences:
                if len(current_chunk) + len(sentence) + 2 > max_length:
                    if current_chunk:
                        chunks.append(current_chunk.strip())
                    current_chunk = sentence
                else:
                    current_chunk += (". " if current_chunk else "") + sentence
        else:
            # If adding this paragraph exceeds limit, start new chunk
            if len(current_chunk) + len(paragraph) + 1 > max_length:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = paragraph
            else:
                current_chunk += ("\n" if current_chunk else "") + paragraph
    
    if current_chunk:
        chunks.append(current_chunk.strip())
    
    return chunks
