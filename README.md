# Crispit 3.0 — Your Daily Dose of Clarity

**Crispit** is an AI-powered content summarization platform that transforms lengthy YouTube videos into concise, customizable summaries delivered directly to Telegram.

## 🎯 Project Status

### ✅ Currently Functional (v2.2 Integration)

- **Telegram Bot**: Fully operational with command-based interactions
  - `/start` - Initialize bot and register user
  - Get YouTube video transcripts on demand
  - Generate AI-powered summaries using Google Gemini
  - Support for text and PDF output formats
- **Services**:
  - YouTube metadata extraction (titles, channels, video IDs)
  - Transcript fetching from YouTube using multiple languages/sources
  - AI summarization via Google Gemini API
  - File caching to avoid redundant API calls

- **Database**:
  - User profile management
  - Video request history tracking
  - Note mode customization (text/PDF, crisp/detailed)
  - Processing mode selection (single/batch)

### 🚧 In Development (v3.0 Architecture)

- Supabase migration from SQLite
- Web dashboard for channel management
- Automated tracking engine
- Daily digest compilation
- Channel preference system
- Custom prompt templates

### ❌ Not Yet Implemented

- WhatsApp integration
- Advanced PDF rendering
- Scheduled delivery
- Multi-language support
- Advanced analytics

---

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- Telegram Bot Token (from @BotFather)
- Google Gemini API Key
- Git

### 1. Clone & Setup

```bash
git clone <your-repo-url>
cd Crispit_3.0

# Create and activate virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1  # Windows PowerShell
# or: source venv/bin/activate  # Linux/macOS

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

Create a `.env` file in the project root:

```env
# Telegram Bot
TELEGRAM_BOT_TOKEN=your_bot_token_here

# Google Gemini API
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash-lite

# Optional: Other LLM providers
GROQ_API_KEY=
GROQ_MODEL=llama-3.3-70b-versatile
OPENROUTER_API_KEY=

# Flask (for web dashboard, currently not used)
FLASK_SECRET_KEY=your-secret-key-here
FLASK_ENV=development
FLASK_DEBUG=true

# Supabase (for v3.0 - currently using SQLite)
SUPABASE_URL=
SUPABASE_ANON_KEY=
SUPABASE_SERVICE_ROLE_KEY=
ENCRYPTION_KEY=
```

### 3. Initialize Database

```bash
python -c "from db.base import engine, Base; Base.metadata.create_all(engine)"
```

### 4. Run the Bot

```bash
python run.py
```

The bot will:

1. Connect to Telegram
2. Start polling for incoming messages
3. Log all activity to `logs/` directory
4. Listen for `/start` command to register users

---

## 📋 How to Use the Bot

### Starting the Bot

```
/start
```

Registers you in the system and shows the main menu.

### Getting a Transcript

1. Click "🖨️ Get Transcript"
2. Send a YouTube URL (e.g., `https://www.youtube.com/watch?v=...`)
3. Bot fetches and sends the transcript as a text file

### Getting Summarized Notes

1. Click "📝 Get Notes"
2. Send one or more YouTube URLs (separated by newlines)
3. Choose output format (Text/PDF)
4. Choose mode:
   - **Text Crisp**: Quick bullet points (~5-7 points)
   - **PDF Fit to 1 page**: Structured notes (300-500 words)
   - **PDF Detailed**: Comprehensive notes (full coverage)
5. Bot generates and sends the summary

---

## 📁 Project Structure

```
Crispit_3.0/
├── app/
│   ├── bot/                       # Telegram bot implementation
│   │   ├── app.py                 # Bot factory & initialization
│   │   ├── router.py              # Message/callback router
│   │   ├── state_management.py    # Conversation state machine
│   │   ├── callbacks.py           # Callback constants
│   │   ├── handlers/              # Command & message handlers
│   │   │   ├── home.py           # /start & home screen
│   │   │   ├── transcript.py      # Transcript extraction
│   │   │   └── notes.py           # Note generation
│   │   ├── keyboards/             # Telegram button layouts
│   │   │   ├── home_kb.py
│   │   │   ├── notes_kb.py
│   │   │   └── transcript_kb.py
│   │   └── jobs/                  # Background tasks (WIP)
│   ├── routes/                    # Flask web routes (WIP)
│   ├── services/                  # Business logic
│   │   ├── youtube_data.py        # YouTube API utilities
│   │   ├── transcriptor.py        # Transcript fetching
│   │   ├── gemini_notes.py        # LLM integration
│   │   ├── input_validator.py     # URL validation
│   │   └── notes_processor.py     # Note generation pipeline
│   ├── static/                    # Web assets (WIP)
│   ├── templates/                 # Web templates (WIP)
│   ├── config/
│   │   ├── settings.py            # Configuration management
│   │   └── logging.py             # Logging setup
│   └── __init__.py
├── db/
│   ├── base.py                    # SQLAlchemy setup
│   ├── models.py                  # ORM Models
│   ├── migrations/                # Schema changes (WIP)
│   └── __init__.py
├── workers/                       # Background job workers (WIP)
├── engine/                        # Summarization engine (WIP)
├── legacy/                        # Previous Crispit 2.2 (reference)
├── data/
│   ├── transcripts/               # Cached transcript files
│   ├── notes/                     # Generated note files
│   └── prompts/                   # LLM prompt templates
├── logs/                          # Application logs
├── docs/                          # Project documentation
├── tests/                         # Test suite (WIP)
├── run.py                         # Application entry point
├── requirements.txt               # Python dependencies
├── .env.example                   # Environment template
├── README.md                      # This file
└── Procfile                       # Deployment configuration
```

---

## 🔧 Key Components

### Bot Application Flow

```
User Message
    ↓
[Router] Determines message type
    ├─→ Command (/start) → Home Handler
    ├─→ Callback Button → Button Router
    └─→ Text Message → State-based Router
         ├─→ AWAITING_TRANSCRIPT_URL → Transcript Handler
         └─→ AWAITING_NOTES_URL → Notes Handler
```

### Data Models

- **User**: Telegram user profiles, preferences, mode selections
- **DefaultNotesModes**: Built-in summarization templates (text crisp, PDF page, PDF detailed)
- **NotesModes**: User-customized note generation modes
- **ProcessingModes**: Single vs batch video processing
- **VideoRequests**: History of all video processing requests
- **ReusableRequests**: Cache of transcripts and notes by video ID

---

## 📚 API Keys & Services

### Required

- **Telegram Bot Token**: Get from [@BotFather](https://t.me/botfather)
- **Google Gemini API Key**: Get from [Google AI Studio](https://aistudio.google.com/app/apikey)

### Optional

- **Groq API**: Alternative LLM provider
- **OpenRouter API**: Unified LLM interface
- **Supabase**: Cloud database (planned for v3.0)

---

## 📊 Database Schema

### Key Tables

| Table               | Purpose                      | Status     |
| ------------------- | ---------------------------- | ---------- |
| users               | User profiles & preferences  | ✅ Working |
| default_notes_modes | Built-in summarization modes | ✅ Working |
| notes_modes         | User custom modes            | ✅ Working |
| video_requests      | Request history              | ✅ Working |
| reusable_requests   | Transcript/note cache        | ✅ Working |
| processing_modes    | Single/batch modes           | ✅ Working |

Database: SQLite (crispit.db)

---

## 🐛 Troubleshooting

### Bot not responding

1. Check Telegram Bot Token in `.env`
2. Verify bot is running: `python run.py`
3. Check logs: `tail -f logs/crispit_*.log`

### API errors

- **"GEMINI_API_KEY is missing"**: Add key to `.env`
- **"No transcripts available"**: Video may not have captions; try a different video
- **Rate limiting**: Wait a moment before retrying

### Database errors

- **SQLite locked**: Close other processes accessing `crispit.db`
- **Schema mismatch**: Delete `crispit.db` and reinitialize

---

## 📈 Performance Notes

- Transcript fetching: 2-5 seconds (depends on length)
- Note generation (Gemini): 5-15 seconds
- PDF rendering: 2-3 seconds
- File caching reduces repeated requests to near-instant

---

## 🔐 Security Considerations

- API keys stored locally in `.env` (never commit to git)
- SQLite database (not recommended for production)
- No user data encryption (v3.0 planned feature)
- Transcripts/notes stored locally in `data/` directory

---

## 🚀 Future Roadmap (v3.0+)

1. **Web Dashboard**: Channel management, preference settings, analytics
2. **Tracking Engine**: Automatic new video detection from followed channels
3. **Scheduled Delivery**: Daily digests at user-selected times
4. **Supabase Migration**: Cloud database for scalability
5. **WhatsApp Integration**: Deliver summaries via WhatsApp
6. **Advanced PDF Rendering**: Custom branding, watermarks, formatting
7. **Multi-language Support**: Auto-detect and translate summaries
8. **Prompt Customization**: User-defined summarization instructions

---

## 🤝 Contributing

This is a personal project currently under active development. Refer to the project documentation in `/docs` for architecture details.

---

## 📄 License

[Your License Here]

---

## 🎓 Project Documentation

- Full architecture: `/docs/crispit_project_documentation.md`
- Setup guide: This README
- Legacy code reference: `/legacy/` (v2.2 implementation)

---

## 📞 Support

For issues, questions, or suggestions, check the logs first:

```bash
tail -f logs/crispit_*.log
```

---

**Made with ❤️ to help you watch less, know more.**
