"""
app/bot/keyboards/home_kb.py
Keyboard layouts for home screen
"""

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from app.bot.callbacks import *

def welcome_keyboard() -> InlineKeyboardMarkup:
    """Main welcome keyboard with primary options"""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🖨️ Get Transcript", callback_data=CB_HOME_TRANSCRIPT)],
        [InlineKeyboardButton("📝 Get Notes", callback_data=CB_HOME_NOTES)],
        [InlineKeyboardButton("ℹ️ Help", callback_data=CB_HOME_HELP)],        
    ])

def nav_home_keyboard() -> InlineKeyboardMarkup:
    """Navigation button to return home"""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("⬅️ Return to Home", callback_data=CB_NAV_HOME)]
    ])
