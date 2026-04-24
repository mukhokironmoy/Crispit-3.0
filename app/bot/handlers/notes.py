"""
app/bot/handlers/notes.py
Notes/summarization handler for the Telegram bot
"""

import asyncio
from pathlib import Path
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CommandHandler, CallbackQueryHandler, MessageHandler, filters
from telegram.constants import ParseMode
from telegram.helpers import escape_markdown

from app.bot.handlers.home import show_home
from app.bot.keyboards.home_kb import nav_home_keyboard
from app.bot.keyboards.notes_kb import *
from app.bot.state_management import *
from app.bot.callbacks import *
from app.config.logging import logger
from app.services.youtube_data import *
from app.services.transcriptor import *
from app.services.notes_processor import *
from app.services.input_validator import validate_input
from app.db.base import SessionLocal
from app.db.models import *

async def ask_notes_url(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Ask user for YouTube URL to summarize"""
    session = SessionLocal()

    try:
        user_id = update.effective_user.id
        user = session.query(User).filter(User.id == user_id).first()
        current_mode = NotesModes.get_name_for_callback(session, user_id=user.id, callback_data=user.current_mode_callback)
        current_processing = user.current_processing
        output_type = NotesModes.get_output_for_callback(session, user_id=user.id, callback_data=user.current_mode_callback)

    except Exception as e:
        logger.exception(f" DB | Fatal error in fetching user\n{e}")
        error_text = "⚠️ *Something went wrong while fetching the user.*\n\nPlease try again in a moment."
        await update.callback_query.message.edit_text(error_text, reply_markup=nav_home_keyboard(), parse_mode=ParseMode.MARKDOWN)
        return
    
    finally:
        session.close()  

    # Return notes menu and prompt for url
    await update.callback_query.message.edit_text(
        f"📝 -- NOTES MODE -- 📝\n\n⏳ Processing Mode:- {current_processing}\n⚙️ Notes Mode:- {current_mode} (Output = {output_type})\n\n🔗 Please send the YouTube link(s) you want notes of:",
        reply_markup=notes_main_kb()
    )

async def notes_url_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle notes URL submission"""
    # Verify state
    state = get_state(context)
    user = update.effective_user

    if state != AWAITING_NOTES_URL:
        logger.info(f" STATE | user_id={user.id} username={user.username} | Access from illegal state")
        await show_home(update, context)
        return
    
    # Get valid and invalid URLs
    input_text = update.message.text
    valid_url_data, invalid_urls = validate_input(input_text, user)

    # Fetch the processing mode
    session = SessionLocal()

    try:
        user_id = update.effective_user.id
        user = session.query(User).filter(User.id == user_id).first()
        current_processing = user.current_processing

    except Exception as e:
        logger.exception(f" DB | Fatal error in fetching user\n{e}")
        error_text = "⚠️ *Something went wrong while fetching the user.*\n\nPlease try again in a moment."
        await update.message.reply_text(error_text, reply_markup=nav_home_keyboard(), parse_mode=ParseMode.MARKDOWN)
        return
    
    finally:
        session.close()

    set_state(update, context, GENERATING_NOTES)

    # Return response to update user
    await update.message.reply_text("⌛ Generating notes now...")

    # Generate notes (simplified single processor for now)
    notes_job_results = []
    for valid_url in valid_url_data:
        result = await single_processor(user, valid_url)
        notes_job_results.append(result)

    logger.info(f"user_id={user.id} username={user.username} | Notes job results received")

    # Send the notes
    set_state(update, context, SENDING_NOTES)
    await send_notes(update, context, notes_job_results, invalid_urls)
    return

async def single_processor(user, valid_url_data: dict) -> dict:
    """Process a single video URL to generate notes"""
    session = SessionLocal()
    
    url = valid_url_data["url"]
    video_id = valid_url_data["video_id"]

    result = {
        "url": url,
        "video_id": video_id,
        "title": None,
        "notes_path": None,
        "completed": False,
        "reason": None
    }

    # 1) Get the transcript data
    try:
        transcript_path = await fetch_transcript_for_notes(user, video_id)
        if transcript_path is None:
            result["reason"] = "No transcripts available for this video."
            return result
            
        with open(transcript_path, 'r', encoding='utf-8') as f:
            transcript = f.read()
    except Exception as e:
        logger.exception(f"user_id={user.id} username={user.username} | {e}")
        result["reason"] = str(e)
        return result

    # 2) Get the prompt
    prompt = NotesModes.get_prompt_for_callback(session, user.id, user.current_mode_callback)
    logger.info(f"user_id={user.id} username={user.username} | Prompt fetched for mode.")
    
    # 3) Set filename
    import hashlib
    notes_mode_name = NotesModes.get_name_for_callback(session, user.id, user.current_mode_callback)
    prompt_hash = hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:12]
    filename = f"{video_id}_{notes_mode_name}_{prompt_hash}"

    session.close()

    # 4) Get title
    try:
        youtube_data = get_yt_data(url)
        title = youtube_data["Title"]
        result["title"] = title
    except Exception as e:
        logger.exception(f"user_id={user.id} username={user.username} | Failed to fetch title info: {e}")
        result["title"] = "Unknown Title"

    # Generate notes from LLM
    try:
        notes_path = await get_notes(transcript, prompt, filename, title, url)
        logger.info(f"user_id={user.id} username={user.username} | Notes received from LLM.")
        result["notes_path"] = notes_path
    
    except Exception as e:
        logger.exception(f"user_id={user.id} username={user.username} | Error while getting notes from LLM: \n{e}")
        result["reason"] = "LLM generation error"
        return result

    # Save to db
    session = SessionLocal()
    try:
        new_notes_request = VideoRequests(user_id=user.id, video_id=video_id, transcript_path=str(transcript_path), notes_path=str(notes_path), completed=True)
        session.add(new_notes_request)
        session.commit()
        logger.info(f"DB | user_id={user.id} username={user.username} | Notes request saved to db.")
        result["completed"] = True
        
    except Exception as e:
        session.rollback()
        logger.exception(f"DB | user_id={user.id} username={user.username} | Error while saving notes request to db.")
        result["reason"] = "DB Error"
        return result
        
    finally:
        session.close() 

    logger.info(f"user_id={user.id} username={user.username} | Notes completed for {video_id} successfully")
    return result

async def send_notes(update, context, results, invalid_urls):
    """Send generated notes to user"""
    logger.info("Entered send notes handler")
    session = SessionLocal()

    target = update.message or update.callback_query.message

    try:
        user = session.query(User).filter(User.id == update.effective_user.id).first()
        output_type = NotesModes.get_output_for_callback(session, user_id=user.id, callback_data=user.current_mode_callback)
        logger.info(f"Output type extracted as: {output_type}")

    except Exception as e:
        logger.exception(f"DB | Fatal error in fetching user\n{e}")
        await target.reply_text(
            "⚠️ Something went wrong while fetching user preferences.",
            reply_markup=nav_home_keyboard(),
            parse_mode=ParseMode.MARKDOWN
        )
        return
    
    finally:
        session.close()

    state = get_state(context)
    if state != SENDING_NOTES:
        logger.info(f"STATE | Access from illegal state")
        await show_home(update, context)
        return

    # Send notes
    if output_type == "txt":
        logger.info(f"user_id={user.id} username={user.username} | Sending notes as text")

        for entry in results:
            logger.info(f"send_notes | processing video_id={entry.get('video_id')}")

            if entry.get("completed") is True:
                try:
                    with open(Path(entry["notes_path"]), "r", encoding="utf-8") as f:
                        notes = f.read()

                    # Split long notes into chunks
                    from app.utils.text_splitter import split_text_for_telegram
                    chunks = split_text_for_telegram(notes, max_length=4000)
                    
                    if chunks:
                        chunks[0] = f"**{entry['title']}**\n\n{chunks[0]}"

                    for idx, chunk in enumerate(chunks):
                        try:
                            await target.reply_text(chunk, parse_mode=ParseMode.MARKDOWN)
                            await asyncio.sleep(0.3)
                        except Exception as chunk_e:
                            logger.exception(f"send_notes | Error sending chunk {idx}\n{chunk_e}")
                            await target.reply_text(f"⚠️ Failed to send part of the notes for {entry['url']}.")
                            break

                    logger.info(f"user_id={user.id} username={user.username} | Notes sent for {entry['video_id']} in {len(chunks)} chunks")

                except Exception as e:
                    logger.exception(f"send_notes | Error sending notes\n{e}")
                    await target.reply_text(f"⚠️ Failed to send notes for {entry['url']}")

            else:
                await target.reply_text(
                    f"⚠️ Could not generate notes for {entry['url']}.\nReason: {entry.get('reason')}",
                    reply_markup=back_to_notes_kb()
                )

    # Send invalid URLs warning
    if invalid_urls:
        invalid_text = "\n".join(invalid_urls)
        await target.reply_text(
            f"⚠️ Notes could not be generated for the following invalid URLs:\n{invalid_text}"
        )

    # Follow-up options
    await target.reply_text(
        "💡 What would you like to do next?",
        reply_markup=notes_next_options_kb()
    )
    logger.info(f"user_id={user.id} username={user.username} | Next options sent to user.")

async def choose_processing_mode(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Let user choose processing mode"""
    current_state = get_state(context)
    user = update.effective_user

    if current_state != CHOOSING_PROCESSING_MODE:
        logger.info(f" STATE | user_id={user.id} username={user.username} | Access from illegal state")
        set_state(update, context, AWAITING_NOTES_URL)
        await ask_notes_url(update, context)
        return

    await update.callback_query.message.edit_text(
        "Please choose the type of processing you want:", reply_markup=choose_processing_modes_kb(), parse_mode=ParseMode.MARKDOWN
    )

async def choose_output_type(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Let user choose output type"""
    current_state = get_state(context)
    user = update.effective_user

    if current_state != CHOSSING_OUTPUT_TYPE:
        logger.info(f" STATE | user_id={user.id} username={user.username} | Access from illegal state")
        await show_home(update, context)
        return

    await update.callback_query.message.edit_text(
        "Choose output type:", reply_markup=choose_output_type_kb(), parse_mode=ParseMode.MARKDOWN
    )

# Register handlers
def register(app):
    pass
