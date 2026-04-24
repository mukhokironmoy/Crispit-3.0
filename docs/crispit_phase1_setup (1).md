# Crispit — Phase 1: Project Setup & Supabase Implementation Plan

> **Who this is for:** This guide assumes you know basic Python and have used the terminal before, but have not set up a production-grade project structure or Supabase before. Every step is explained clearly. This document is the single source of truth for Phase 1. Follow it in order, top to bottom, without skipping steps.

> **API Model:** Crispit uses a **Bring Your Own Key (BYOK)** model. Users register their own free API keys (Gemini, Groq) during onboarding. Crispit stores those keys encrypted in the database and uses them on the user's behalf when generating summaries. This means Crispit has zero LLM API costs at any scale. Your own API keys in `.env` are used only during your personal development and testing — never in production for other users.

---

## Table of Contents

1. [What Phase 1 Covers](#1-what-phase-1-covers)
2. [How Hosting Works — The Full Picture](#2-how-hosting-works--the-full-picture)
3. [Prerequisites — What You Need Before Starting](#3-prerequisites)
4. [Project Folder Structure](#4-project-folder-structure)
5. [Setting Up the Python Virtual Environment](#5-setting-up-the-python-virtual-environment)
6. [Installing All Dependencies](#6-installing-all-dependencies)
7. [Environment Variables Setup](#7-environment-variables-setup)
8. [Supabase Project Setup](#8-supabase-project-setup)
9. [Supabase Database Schema](#9-supabase-database-schema)
10. [Transcript Storage Strategy (Free Tier Safe)](#10-transcript-storage-strategy-free-tier-safe)
11. [Database Seed File](#11-database-seed-file)
12. [Base Prompts for Each Mode](#12-base-prompts-for-each-mode)
13. [Encryption Utility for API Keys](#13-encryption-utility-for-api-keys)
14. [Flask App Configuration](#14-flask-app-configuration)
15. [Supabase Python Client Setup](#15-supabase-python-client-setup)
16. [Render Deployment Configuration](#16-render-deployment-configuration)
17. [WhatsApp Scalability Notes](#17-whatsapp-scalability-notes)
18. [Verifying Your Setup](#18-verifying-your-setup)
19. [Phase 1 Completion Checklist](#19-phase-1-completion-checklist)
20. [What Comes Next — Phase Roadmap](#20-what-comes-next--phase-roadmap)

---

## 1. What Phase 1 Covers

Phase 1 is purely about **setup**. You are not building any features yet. You are building the foundation that every other component will depend on.

By the end of Phase 1 you will have:

- A clean, scalable folder structure for the entire project
- A Python virtual environment with all required packages installed
- A `.env` file with all required secrets documented and filled in
- A Supabase project with every database table created, including the encrypted API key storage table
- An encryption utility that protects user API keys stored in the database
- A seed file that populates the database with mode definitions and base prompts
- A minimal Flask app that connects to Supabase and confirms the connection works
- A `render.yaml` deployment configuration that handles the web app, bot, and background workers as separate services from one codebase
- A structure that accommodates a WhatsApp bot later without rewriting anything

---

## 2. How Hosting Works — The Full Picture

Read this section before writing a single line of code. Understanding the deployment model upfront explains every structural decision in the project.

### 2.1 Why You Cannot Run Everything in One Process

Your project has three fundamentally different kinds of processes:

**The Flask website** responds to HTTP requests. A user opens a browser, your server handles the request and responds. It needs to be always on and respond in under a second. If it is busy, users see a slow or broken site.

**The Telegram bot** listens for incoming messages, either by polling Telegram's servers or by receiving webhook calls. It also needs to be always on.

**The tracking engine and summary workers** are background jobs. They never respond to browser requests. They run on a loop — checking YouTube for new videos, processing pending summary jobs, sending completed deliveries. They can be slow without affecting user experience because they run independently.

If you put all of this into one Python process, a 10-second LLM API call would freeze your entire website for every user during that time. This is called blocking, and it breaks real applications.

### 2.2 How Render Solves This

Render lets you define multiple **services** in one `render.yaml` file. They all deploy from the same Git repository — the same codebase — but Render runs each service as a completely independent container with its own process, memory, and restart policy.

```
Your GitHub repository (one codebase, one git push)
         │
         ├── Render Web Service          → Runs gunicorn + Flask
         │                                 Handles all browser requests
         │                                 Always on, fast responses
         │
         ├── Render Worker: bot          → Runs bot/telegram_bot.py
         │                                 Always-on Telegram listener
         │
         ├── Render Worker: summary      → Runs workers/summary_worker.py
         │                                 Calls user LLM APIs, stores results
         │                                 Slow is fine — runs in background
         │
         └── Render Worker: tracking     → Runs workers/tracking_worker.py
                                           Polls YouTube for new videos
                                           Checks transcript availability
                                           Creates summary jobs
```

All four services share **one Supabase database** as their coordination layer. They never talk to each other directly. The website writes user preferences. The tracking worker reads preferences and creates jobs. The summary worker reads jobs and writes outputs. The bot reads delivery jobs and sends messages. The database is the message bus.

### 2.3 Concurrency — How Multiple Users Are Handled

**For the web service:** Gunicorn spawns multiple worker processes. The standard formula is `(2 × CPU cores) + 1`. On Render's free tier with 1 CPU, that means 3 Gunicorn workers — 3 requests handled simultaneously. This is sufficient for a portfolio project with dozens of users.

**For the background workers:** Your summary worker fetches a batch of `pending` jobs, immediately marks them `processing` in the database, then handles them. If two worker instances ever run simultaneously, they each grab different jobs because of the status lock — they naturally divide work without conflicting.

**For the bot:** Python-telegram-bot uses Python's asyncio to handle concurrent updates. Multiple users can interact with the bot simultaneously from a single bot process.

### 2.4 One Deployment, Four Services

When you push to GitHub, Render detects `render.yaml`, builds your code once, and starts each defined service independently. You get separate logs, separate restart policies, and the ability to scale any one service independently later. One `git push` updates everything.

---

## 3. Prerequisites

### 3.1 Required Tools

| Tool | Why You Need It | How to Check |
|------|----------------|--------------|
| Python 3.9.x | The pinned dependencies in this guide install reliably on Python 3.9. Newer versions such as Python 3.14 may fail because some packages in `requirements.txt` do not yet publish compatible wheels. | `python --version` |
| pip | Python package manager | `pip --version` |
| Git | Version control | `git --version` |
| VS Code | Recommended editor | — |

### 3.2 Accounts to Create Before Starting

Create free accounts on all of these before you begin. Have the tabs open while working through this guide.

**Required immediately:**
- **Supabase** — [supabase.com](https://supabase.com) — Your database
- **Render** — [render.com](https://render.com) — Deployment platform
- **Telegram** — Create a bot via [@BotFather](https://t.me/BotFather) on Telegram and save the token

**Required for your development API keys** (you use these only while testing locally — real users provide their own):
- **Google AI Studio** — [aistudio.google.com](https://aistudio.google.com) — Free Gemini API key
- **Groq** — [console.groq.com](https://console.groq.com) — Free Groq API key

> **Why you still need your own keys:** During Phase 2 development, when you test the summarisation pipeline locally, you will use your own Gemini and Groq keys. Real users will provide theirs through the onboarding flow built in Phase 4. Your keys never go to production for other users.

> **No payment required.** Every service above has a free tier sufficient for development and small-scale use.

---

## 4. Project Folder Structure

Create the following folder structure exactly. The `db/crypto.py` file is new compared to a basic Flask project — it handles encryption of user API keys and is a core part of the BYOK model.

```
crispit/
│
├── app/                          # Flask web application
│   ├── __init__.py               # App factory (creates the Flask app)
│   ├── routes/                   # One file per feature group
│   │   ├── __init__.py
│   │   ├── auth.py               # Register, login, logout
│   │   ├── channels.py           # Channel management
│   │   ├── dashboard.py          # Dashboard
│   │   └── settings.py           # User settings including API key management
│   ├── templates/                # Jinja2 HTML templates
│   │   ├── base.html
│   │   └── dashboard.html
│   └── static/                   # CSS, JS, images
│
├── bot/                          # Telegram bot (and later WhatsApp)
│   ├── __init__.py
│   ├── telegram_bot.py           # Telegram bot entry point
│   └── handlers/                 # One file per bot interaction type
│       ├── __init__.py
│       ├── delivery.py           # Sends completed summaries to users
│       └── interaction.py        # Handles user commands and video links
│
├── engine/                       # Core processing engines
│   ├── __init__.py
│   ├── tracker.py                # Tracks YouTube channels for new videos
│   ├── summariser.py             # Generates summaries using LangChain + LLMs
│   └── pdf_renderer.py           # Renders PDFs from JSON summary output
│
├── db/                           # Database layer
│   ├── __init__.py
│   ├── client.py                 # Supabase client initialisation
│   ├── crypto.py                 # Encrypts/decrypts user API keys — BYOK core
│   ├── models.py                 # Python dataclasses matching DB tables
│   └── seed.py                   # Seeds the DB with modes and base prompts
│
├── workers/                      # Background task runners
│   ├── __init__.py
│   ├── tracking_worker.py        # Runs the tracker on a schedule
│   └── summary_worker.py         # Processes pending summary jobs
│
├── config/                       # Configuration management
│   ├── __init__.py
│   └── settings.py               # Loads .env and exposes config values
│
├── tests/
│   ├── test_db_connection.py     # Verifies Supabase connection and seed data
│   └── test_crypto.py            # Verifies encryption/decryption works correctly
│
├── .env                          # Secret keys — NEVER commit this file
├── .env.example                  # Template showing every required key
├── .gitignore
├── requirements.txt              # All Python dependencies
├── render.yaml                   # Render deployment config (all 4 services)
├── Procfile                      # Process definitions (fallback)
└── README.md
```

### 4.1 How to Create the Structure

Run these commands from the folder where you want to create the project:

```bash
mkdir crispit && cd crispit

# Create all directories
mkdir -p app/routes app/templates app/static
mkdir -p bot/handlers
mkdir -p engine
mkdir -p db
mkdir -p workers
mkdir -p config
mkdir -p tests

# Create all __init__.py files
touch app/__init__.py app/routes/__init__.py
touch bot/__init__.py bot/handlers/__init__.py
touch engine/__init__.py
touch db/__init__.py
touch workers/__init__.py
touch config/__init__.py

# Create all source files
touch app/routes/auth.py app/routes/channels.py app/routes/dashboard.py app/routes/settings.py
touch bot/telegram_bot.py bot/handlers/delivery.py bot/handlers/interaction.py
touch engine/tracker.py engine/summariser.py engine/pdf_renderer.py
touch db/client.py db/crypto.py db/models.py db/seed.py
touch workers/tracking_worker.py workers/summary_worker.py
touch config/settings.py
touch tests/test_db_connection.py tests/test_crypto.py
touch .env .env.example .gitignore requirements.txt render.yaml Procfile README.md

# Initialise git
git init
```

---

## 5. Setting Up the Python Virtual Environment

A virtual environment keeps your project's packages isolated from other Python projects on your machine. Always use one.

```bash
# Make sure you are inside the crispit/ folder
cd crispit

# Create the virtual environment
python -m venv venv

# Activate it — use the correct command for your OS:

# macOS / Linux:
source venv/bin/activate

# Windows (Command Prompt):
venv\Scripts\activate.bat

# Windows (PowerShell):
venv\Scripts\Activate.ps1
```

After activating, your terminal prompt will show `(venv)` at the start. This confirms it is working.

> **Important:** Every time you open a new terminal to work on this project, you must activate the venv again before running any Python commands.

---

## 6. Installing All Dependencies

### 6.1 Write requirements.txt

Open `requirements.txt` and add the following:

```txt
# ── Web Framework ─────────────────────────────────────────────────
flask==3.0.3
flask-login==0.6.3
flask-wtf==1.2.1
gunicorn==22.0.0

# ── Supabase Client ───────────────────────────────────────────────
supabase==2.5.0

# ── Telegram Bot ──────────────────────────────────────────────────
python-telegram-bot==21.3

# ── LangChain + LLM Providers ─────────────────────────────────────
langchain==0.2.6
langchain-google-genai==1.0.7
langchain-groq==0.1.6
langchain-openai==0.1.14

# ── YouTube Transcript + Channel Detection ────────────────────────
youtube-transcript-api==0.6.2
yt-dlp==2024.5.27

# ── PDF Generation ────────────────────────────────────────────────
reportlab==4.2.2
Pillow==10.3.0

# ── Encryption (for storing user API keys securely) ───────────────
cryptography==42.0.8

# ── Environment and Config ────────────────────────────────────────
python-dotenv==1.0.1

# ── Utilities ─────────────────────────────────────────────────────
requests==2.32.3
httpx==0.27.0
pydantic==2.8.0
tenacity==8.3.0
apscheduler==3.10.4

# ── Testing ───────────────────────────────────────────────────────
pytest==8.2.2
```

### 6.2 Install Everything

```bash
pip install -r requirements.txt
```

This may take 1–2 minutes. If you see errors, confirm your venv is activated (you should see `(venv)` in your prompt).

> **Python version note:** If `pip install -r requirements.txt` fails on a very new Python release, use Python 3.9 for this phase. The dependency set in this guide is pinned to older package versions, and some of them may try to build from source or fail entirely on Python 3.14.

---

## 7. Environment Variables Setup

### 7.1 Understanding the Two Types of Secrets

**Server secrets** live in your `.env` file and on Render. These include your Supabase keys, Flask secret key, Telegram bot token, and critically — the `ENCRYPTION_KEY` that protects all user API keys. These never change after setup and are never visible to users.

**User secrets** are the API keys your users provide (Gemini, Groq). These are stored encrypted in your Supabase database using `ENCRYPTION_KEY` as the encryption master key. Even if someone obtained a full dump of your database, all user API keys would be unreadable ciphertext without `ENCRYPTION_KEY`.

### 7.2 Create .env.example

This file is safe to commit to Git. It documents every variable without revealing real values. Open `.env.example` and write:

```env
# ═══════════════════════════════════════════════════════════════════
# CRISPIT — Environment Variables Template
# Copy this file to .env and fill in your real values.
# .env is gitignored and must NEVER be committed.
# ═══════════════════════════════════════════════════════════════════

# ── Supabase ──────────────────────────────────────────────────────
# Found at: Supabase Dashboard → Project Settings → API
SUPABASE_URL=https://your-project-ref.supabase.co
SUPABASE_ANON_KEY=your-anon-key-here
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key-here
SUPABASE_DB_URL=postgresql://postgres:your-percent-encoded-password@db.your-project-ref.supabase.co:5432/postgres

# ── Flask ─────────────────────────────────────────────────────────
# Generate with: python -c "import secrets; print(secrets.token_hex(32))"
FLASK_SECRET_KEY=your-random-secret-key-here
FLASK_ENV=development
FLASK_DEBUG=true

# ── Encryption ────────────────────────────────────────────────────
# Encrypts and decrypts user API keys stored in the database.
# Generate with: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
#
# CRITICAL RULES:
#   1. Generate this ONCE and never change it after users have saved keys.
#      Changing it makes all stored user API keys permanently unreadable.
#   2. Never commit this to Git.
#   3. Back this up in a password manager immediately after generating it.
ENCRYPTION_KEY=your-fernet-encryption-key-here

# ── Telegram ──────────────────────────────────────────────────────
# Get from @BotFather on Telegram
TELEGRAM_BOT_TOKEN=your-telegram-bot-token-here

# ── Your Development API Keys ─────────────────────────────────────
# YOUR personal keys for local development and testing ONLY.
# Real users provide their own keys via the onboarding UI (Phase 4).
# These are NOT used in production for other users.
#
# Gemini: https://aistudio.google.com → Get API key
GEMINI_API_KEY=your-gemini-api-key-here
#
# Groq: https://console.groq.com → API Keys → Create
GROQ_API_KEY=your-groq-api-key-here
#
# OpenRouter (optional fallback): https://openrouter.ai
OPENROUTER_API_KEY=

# ── Optional / Future Use ─────────────────────────────────────────
YOUTUBE_DATA_API_KEY=
WHATSAPP_API_KEY=
WHATSAPP_PHONE_NUMBER_ID=
WHATSAPP_VERIFY_TOKEN=
```

### 7.3 Create Your Actual .env File

```bash
cp .env.example .env
```

Now fill in your real values. Here is exactly where to find each one:

**Supabase keys:**
1. Log in at [supabase.com](https://supabase.com) and open your project
2. Click **Project Settings** (gear icon, bottom of left sidebar)
3. Click **API**
4. Copy **Project URL** → paste as `SUPABASE_URL`
5. Copy the **anon / public** key → paste as `SUPABASE_ANON_KEY`
6. Copy the **service_role / secret** key → paste as `SUPABASE_SERVICE_ROLE_KEY`

**Supabase Postgres URL for migrations / direct SQL tools:**
1. Click **Connect** at the top of the Supabase project
2. Choose **Direct connection** if your network supports IPv6
3. If Direct connection does not work, choose **Session pooler** instead
4. Copy the Postgres connection string and paste it as `SUPABASE_DB_URL`
5. Replace `[YOUR-PASSWORD]` with your real database password
6. If the password contains special characters, percent-encode them before placing them in the URL

Common encodings:
- `@` → `%40`
- `:` → `%3A`
- `/` → `%2F`
- `?` → `%3F`
- `#` → `%23`

Examples:
- Password `54@Yomnorik@20` becomes `54%40Yomnorik%4020`
- Password `my:db/pass#1` becomes `my%3Adb%2Fpass%231`

Final format:
```env
SUPABASE_DB_URL=postgresql://postgres:your-percent-encoded-password@db.your-project-ref.supabase.co:5432/postgres
```

> ⚠️ The `service_role` key bypasses all Row Level Security. It is only used by backend workers and seed scripts. Never send it to a browser or include it in frontend code.

**Flask secret key** — run this and copy the output:
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

**Encryption key** — run this and copy the output:
```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

The output looks like: `dGhpcyBpcyBhIHRlc3Qga2V5IGZvciBkZW1v...=`

> ⚠️ Save this key in a password manager immediately. If you lose it and users have already saved API keys, those keys become permanently unreadable. If you change it later, all stored user keys will break.

**Telegram bot token:**
1. Open Telegram and search for `@BotFather`
2. Send `/newbot` and follow the prompts
3. Copy the token it provides (format: `123456789:ABCdef...`)

**Gemini API key:**
1. Go to [aistudio.google.com](https://aistudio.google.com)
2. Click **Get API key** → **Create API key**
3. Copy the key

**Groq API key:**
1. Go to [console.groq.com](https://console.groq.com)
2. Click **API Keys** in the sidebar → **Create API Key**
3. Copy the key

### 7.4 Add .env to .gitignore

Open `.gitignore` and write:

```gitignore
# Virtual environment
venv/
__pycache__/
*.pyc
*.pyo
.pytest_cache/

# Environment secrets — NEVER commit
.env

# Local development artifacts
*.sqlite3
*.db
instance/

# Generated output files
generated_pdfs/
*.pdf

# OS files
.DS_Store
Thumbs.db
```

Confirm `.env` is ignored:
```bash
git status
# .env must NOT appear in the output
```

---

## 8. Supabase Project Setup

### 8.1 Create Your Supabase Project

1. Log in at [supabase.com](https://supabase.com)
2. Click **New project**
3. Name it `crispit-dev`
4. Set a strong database password and save it in your password manager
5. Choose the region closest to you (Singapore or Mumbai for India)
6. Click **Create new project** and wait approximately 2 minutes

### 8.2 Understanding Row Level Security (RLS)

Row Level Security lets you attach permission rules directly to database tables. When a user sends a request through the Supabase client with their auth token, RLS automatically filters rows to only those belonging to that user. Your backend workers use the service role key which bypasses RLS entirely, giving them access to all rows.

In Crispit:
- Tables storing **user data** (profiles, tracked channels, API keys, outputs) have RLS **enabled**
- Tables storing **shared reference data** (note modes, prompt templates, YouTube channel metadata) have RLS **disabled** — all services need to read them
- Tables only **backend workers** write to (videos, transcripts, summary jobs, delivery jobs) have RLS **disabled** — no end user queries these directly

---

## 9. Supabase Database Schema

Open the **SQL Editor** in your Supabase dashboard (left sidebar). Run each block below in order. Paste one section at a time and click **Run**. If any block fails, read the error — it will tell you exactly what is wrong.

### 9.1 Enable UUID Extension

```sql
create extension if not exists "uuid-ossp";
```

### 9.2 Users Table

```sql
-- Extends Supabase's built-in auth.users with Crispit-specific profile data.
-- The trigger at the end automatically creates a row here when someone registers.
create table public.users (
  id                            uuid primary key references auth.users(id) on delete cascade,
  email                         text not null unique,
  telegram_chat_id              bigint unique,
  telegram_linked_at            timestamptz,
  telegram_link_code            text unique,
  telegram_link_code_expires_at timestamptz,
  daily_delivery_time           time default '08:00',
  timezone                      text default 'Asia/Kolkata',
  is_active                     boolean default true,
  created_at                    timestamptz default now(),
  updated_at                    timestamptz default now()
);

alter table public.users enable row level security;

create policy "Users can view own profile"
  on public.users for select
  using (auth.uid() = id);

create policy "Users can update own profile"
  on public.users for update
  using (auth.uid() = id);

-- Automatically insert a users row when someone registers via Supabase Auth
create or replace function public.handle_new_user()
returns trigger as $$
begin
  insert into public.users (id, email)
  values (new.id, new.email);
  return new;
end;
$$ language plpgsql security definer;

create trigger on_auth_user_created
  after insert on auth.users
  for each row execute procedure public.handle_new_user();
```

### 9.3 User API Keys Table

This is the BYOK table. Your Python code encrypts API keys before inserting them. Supabase only ever stores ciphertext — it never sees the real keys.

```sql
-- Stores user-provided LLM API keys, encrypted before storage.
-- The ENCRYPTION_KEY server environment variable is required to decrypt these.
-- A full database dump is useless to an attacker without that key.
create table public.user_api_keys (
  id            uuid primary key default uuid_generate_v4(),
  user_id       uuid not null references public.users(id) on delete cascade,
  provider      text not null
                  check (provider in ('gemini', 'groq', 'openrouter', 'whatsapp')),
  encrypted_key text not null,
  key_hint      text,             -- Last 4 chars of original key, shown in UI
  is_active     boolean default true,
  created_at    timestamptz default now(),
  updated_at    timestamptz default now(),

  unique(user_id, provider)       -- One active key per provider per user
);

alter table public.user_api_keys enable row level security;

create policy "Users can manage own API keys"
  on public.user_api_keys for all
  using (auth.uid() = user_id);
```

### 9.4 Note Modes Table

```sql
-- Reference table: all available summarisation modes.
-- Populated by the seed script. Users cannot create or modify modes.
create table public.note_modes (
  id                   serial primary key,
  mode_key             text not null unique,
  display_name         text not null,
  output_type          text not null check (output_type in ('text', 'pdf')),
  allows_custom_prompt boolean default false,
  description          text,
  created_at           timestamptz default now()
);

-- No RLS — public reference data read by all backend services
```

### 9.5 Prompt Templates Table

```sql
-- Versioned base prompts for each mode.
-- Populated by the seed script. Only updated by developers, never by users.
create table public.prompt_templates (
  id          serial primary key,
  mode_key    text not null references public.note_modes(mode_key) on delete cascade,
  version     integer not null default 1,
  prompt_text text not null,
  is_active   boolean default true,
  created_at  timestamptz default now(),

  unique(mode_key, version)
);

-- No RLS — backend service role manages this
```

### 9.6 YouTube Channels Table

```sql
-- Shared metadata about YouTube channels.
-- One row per channel, shared across all users who track it.
create table public.youtube_channels (
  id              uuid primary key default uuid_generate_v4(),
  channel_id      text not null unique,   -- YouTube's own channel ID e.g. UCxxxxxx
  channel_name    text not null,
  channel_url     text not null,
  last_checked_at timestamptz,
  created_at      timestamptz default now()
);

-- No RLS — shared metadata managed by backend
```

### 9.7 Tracked Channels Table

```sql
-- Each row = one user following one YouTube channel with their preferences.
create table public.tracked_channels (
  id                        uuid primary key default uuid_generate_v4(),
  user_id                   uuid not null references public.users(id) on delete cascade,
  channel_id                uuid not null references public.youtube_channels(id) on delete cascade,
  delivery_frequency        text not null default 'per_video'
                              check (delivery_frequency in ('per_video', 'daily')),
  output_type               text not null default 'text'
                              check (output_type in ('text', 'pdf')),
  mode_key                  text not null default 'text_crisp'
                              references public.note_modes(mode_key),
  include_in_combined_daily boolean default false,
  custom_prompt_id          uuid,           -- FK added after custom_prompts table
  is_paused                 boolean default false,
  created_at                timestamptz default now(),
  updated_at                timestamptz default now(),

  unique(user_id, channel_id)
);

alter table public.tracked_channels enable row level security;

create policy "Users can manage own tracked channels"
  on public.tracked_channels for all
  using (auth.uid() = user_id);
```

### 9.8 Custom Prompts Table

```sql
-- User-created style/tone instructions applied on top of base prompts.
-- Only allowed for PDF output modes.
create table public.custom_prompts (
  id          uuid primary key default uuid_generate_v4(),
  user_id     uuid not null references public.users(id) on delete cascade,
  title       text not null,
  prompt_text text not null,
  created_at  timestamptz default now(),
  updated_at  timestamptz default now()
);

alter table public.custom_prompts enable row level security;

create policy "Users can manage own custom prompts"
  on public.custom_prompts for all
  using (auth.uid() = user_id);

-- Add the FK from tracked_channels now that custom_prompts exists
alter table public.tracked_channels
  add constraint tracked_channels_custom_prompt_id_fkey
  foreign key (custom_prompt_id)
  references public.custom_prompts(id)
  on delete set null;
```

### 9.9 Videos Table

```sql
-- A detected YouTube video. One row per video globally (not per user).
create table public.videos (
  id                        uuid primary key default uuid_generate_v4(),
  youtube_video_id          text not null unique,
  channel_id                uuid not null references public.youtube_channels(id) on delete cascade,
  title                     text not null,
  video_url                 text not null,
  published_at              timestamptz,
  transcript_status         text not null default 'pending'
                              check (transcript_status in ('pending', 'available', 'unavailable', 'fetching')),
  transcript_check_count    integer default 0,
  first_transcript_check_at timestamptz,
  last_transcript_check_at  timestamptz,
  transcript_available_at   timestamptz,
  created_at                timestamptz default now()
);

-- No RLS — backend service manages this table
```

### 9.10 Transcripts Table

```sql
-- Stores video transcript text directly as a DB column (not a file).
-- See Section 10 for the cleanup strategy that keeps storage usage low.
create table public.transcripts (
  id                uuid primary key default uuid_generate_v4(),
  video_id          uuid not null unique references public.videos(id) on delete cascade,
  transcript_text   text,
  word_count        integer,
  language          text default 'en',
  source            text default 'youtube' check (source in ('youtube', 'whisper')),
  summary_generated boolean default false,  -- Set true after successful summary job
  can_be_deleted    boolean default false,  -- Set true by weekly cleanup job
  created_at        timestamptz default now()
);

-- No RLS — backend service manages this table
```

### 9.11 Summary Jobs Table

```sql
-- A task telling the summarisation engine what to generate.
-- Preferences are snapshotted at creation time so that changing preferences
-- later does not affect already-queued jobs. We store both:
--   1. A foreign key to the saved custom prompt (for traceability)
--   2. A text snapshot of the exact prompt used (for historical accuracy)
-- The fingerprint is derived from the effective generation inputs and is used
-- to decide whether a previous output can be safely reused.
create table public.summary_jobs (
  id                      uuid primary key default uuid_generate_v4(),
  user_id                 uuid not null references public.users(id) on delete cascade,
  video_id                uuid not null references public.videos(id) on delete cascade,
  output_type             text not null check (output_type in ('text', 'pdf')),
  mode_key                text not null,
  custom_prompt_id        uuid references public.custom_prompts(id) on delete set null,
  custom_prompt_text      text,     -- Immutable snapshot of prompt text at job creation time
  prompt_template_version integer,  -- Which base prompt version was used
  input_fingerprint       text not null,  -- Hash/cache key of the effective inputs used
  source                  text not null default 'tracking'
                            check (source in ('tracking', 'manual')),
  status                  text not null default 'pending'
                            check (status in ('pending', 'processing', 'completed', 'failed', 'cancelled')),
  retry_count             integer default 0,
  error_message           text,
  created_at              timestamptz default now(),
  started_at              timestamptz,
  completed_at            timestamptz
);

create index idx_summary_jobs_status  on public.summary_jobs(status);
create index idx_summary_jobs_user_id on public.summary_jobs(user_id);
create index idx_summary_jobs_fingerprint on public.summary_jobs(input_fingerprint);

-- No RLS — backend worker manages this table
```

### 9.12 Summary Outputs Table

```sql
-- The final structured JSON output from the summarisation engine.
-- JSON is the canonical durable artifact. PDFs are rendered from this JSON.
-- If you choose to persist a rendered PDF temporarily, pdf_path acts only as
-- an optional cached artifact pointer — not the source of truth.
create table public.summary_outputs (
  id            uuid primary key default uuid_generate_v4(),
  job_id        uuid not null unique references public.summary_jobs(id) on delete cascade,
  user_id       uuid not null references public.users(id) on delete cascade,
  video_id      uuid not null references public.videos(id) on delete cascade,
  mode_key      text not null,
  custom_prompt_id uuid references public.custom_prompts(id) on delete set null,
  custom_prompt_text text,
  prompt_template_version integer,
  input_fingerprint text not null,  -- Used to look up identical prior outputs for reuse/re-render
  output_json   jsonb not null,
  pdf_path      text,           -- Optional relative path to a cached rendered PDF artifact
  model_used    text,           -- Which model produced this output (for debugging)
  provider_used text,           -- Which provider was used (for debugging)
  created_at    timestamptz default now()
);

create unique index uq_summary_outputs_cache_key
  on public.summary_outputs(user_id, video_id, input_fingerprint);

alter table public.summary_outputs enable row level security;

create policy "Users can view own outputs"
  on public.summary_outputs for select
  using (auth.uid() = user_id);
```

### 9.13 Delivery Jobs Table

```sql
-- Tells the bot what to send, to whom, and when.
-- The 'channel' column already supports 'whatsapp' — no schema change needed later.
create table public.delivery_jobs (
  id                  uuid primary key default uuid_generate_v4(),
  user_id             uuid not null references public.users(id) on delete cascade,
  output_id           uuid references public.summary_outputs(id) on delete set null,
  channel             text not null default 'telegram'
                        check (channel in ('telegram', 'whatsapp')),
  is_daily_combined   boolean default false,
  combined_output_ids uuid[],     -- Array of output IDs for combined daily PDFs
  status              text not null default 'pending'
                        check (status in ('pending', 'sending', 'delivered', 'failed')),
  retry_count         integer default 0,
  error_message       text,
  scheduled_for       timestamptz,
  created_at          timestamptz default now(),
  delivered_at        timestamptz
);

create index idx_delivery_jobs_status    on public.delivery_jobs(status);
create index idx_delivery_jobs_scheduled on public.delivery_jobs(scheduled_for);

-- No RLS — backend bot process manages this table
```

---

## 10. Transcript Storage Strategy (Free Tier Safe)

Supabase's free tier provides **500 MB of database storage**. Transcripts can be large — a 1-hour video can produce 20,000–50,000 words of text.

### 10.1 Why Store as Text in the DB (Not a Storage Bucket)

- Supabase compresses text rows efficiently
- Average transcript is 10,000–25,000 characters ≈ 10–25 KB per video
- 500 MB ÷ 17 KB average = roughly 30,000 transcripts before hitting limits
- For a portfolio or early-stage project this is months of normal use
- Querying is faster than fetching files from Storage
- No extra Storage API calls or bucket management needed

### 10.2 Cleanup Policy

Once a summary job completes successfully, the engine sets `summary_generated = true` on the transcript row. A weekly cleanup script (added in Phase 5) deletes transcripts where `summary_generated = true` AND the transcript is older than 7 days. The JSON output in `summary_outputs` is 5–10x smaller than the raw transcript and is the canonical artifact needed for delivery and re-rendering. If you ever store a PDF file, treat it as a disposable cached render, not the source of truth.

### 10.3 Estimated Usage

| Scenario | Estimated DB Size |
|----------|------------------|
| 1 transcript | ~17 KB average |
| 100 transcripts | ~1.7 MB |
| 1,000 transcripts | ~17 MB (3.4% of free tier) |
| After weekly cleanup | ~1–3 MB of active unprocessed transcripts |

With the cleanup policy in place you will realistically never approach the 500 MB limit.

---

## 11. Database Seed File

The seed file inserts only **reference data** into the database. It does **not**
create or alter tables. The schema must already exist through your SQL setup /
migration flow before you run this.

For the current schema, the seed file should populate:
- `note_modes`
- `prompt_templates`

It should **not** try to seed runtime tables such as `summary_jobs`,
`summary_outputs`, `delivery_jobs`, `videos`, or `transcripts`. Those tables
store live application data and now include job-specific fields like prompt
snapshots and input fingerprints that are created dynamically at runtime.

Run the seed file once after the schema is in place. Re-running it is safe
because it uses `upsert` and will not create duplicates.

Open `db/seed.py` and write:

```python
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
```

---

## 12. Base Prompts for Each Mode

The prompts live in `db/seed.py`. This section explains the key design decisions so you understand them when revisiting this code in later phases.

**Why JSON output is enforced in every prompt.** The summarisation engine must validate the structure before doing anything with it. If the LLM returns prose, the engine has no reliable way to extract structured data. Enforcing JSON makes the pipeline deterministic — if the model returns anything that fails JSON parsing, the engine rejects it and retries.

**Why the format instruction is always placed at the end of the prompt.** Language models weight the end of their input most heavily when generating output. Placing the output format specification last — after all rules and context — maximises the chance the model follows it precisely.

**Why custom prompts are sandboxed.** When a user provides a custom prompt, the engine appends it after the base prompt but before the transcript content. The model sees: rules → format → custom instruction → transcript. This preserves the required structure while allowing style flexibility.

**Why prompts are versioned.** When you improve a prompt later, you insert a version 2 row and set it as active. The summarisation engine always uses the active version. Each `summary_jobs` row records which version was used, so you can always trace why any particular output looks the way it does.

---

## 13. Encryption Utility for API Keys

This module protects user API keys. It must exist and pass its tests before any other code touches the `user_api_keys` table.

### 13.1 db/crypto.py

```python
"""
db/crypto.py

Encrypts and decrypts user-provided API keys before they are stored in
or retrieved from the database.

The ENCRYPTION_KEY environment variable is the master secret. It must:
  - Be generated once using Fernet.generate_key()
  - Never change after users have stored keys (changing it makes stored keys unreadable)
  - Never be committed to Git
  - Be backed up in a password manager

Usage:
  from db.crypto import encrypt_key, decrypt_key, get_key_hint

  # Before inserting into user_api_keys:
  encrypted = encrypt_key(plaintext_key)
  hint      = get_key_hint(plaintext_key)

  # Before making an API call with the user's stored key:
  plaintext = decrypt_key(encrypted_key_from_db)
  # Use plaintext immediately, do not store or log it
"""

from cryptography.fernet import Fernet, InvalidToken
from config.settings import settings


def _get_fernet() -> Fernet:
    if not settings.ENCRYPTION_KEY:
        raise EnvironmentError(
            "ENCRYPTION_KEY is not set. "
            "Generate one with: python -c \"from cryptography.fernet import Fernet; "
            "print(Fernet.generate_key().decode())\""
        )
    return Fernet(settings.ENCRYPTION_KEY.encode())


def encrypt_key(plaintext_key: str) -> str:
    """
    Encrypts a plaintext API key for safe storage in the database.
    Each call produces unique ciphertext (Fernet uses a random IV).
    Returns the encrypted string.
    """
    if not plaintext_key or not plaintext_key.strip():
        raise ValueError("Cannot encrypt an empty API key.")
    f = _get_fernet()
    return f.encrypt(plaintext_key.strip().encode()).decode()


def decrypt_key(encrypted_key: str) -> str:
    """
    Decrypts a stored API key for use in an API call.
    Never log, print, or persist the return value of this function.
    Raises ValueError if decryption fails (wrong key or corrupted data).
    """
    if not encrypted_key:
        raise ValueError("No encrypted key provided.")
    try:
        f = _get_fernet()
        return f.decrypt(encrypted_key.encode()).decode()
    except InvalidToken:
        raise ValueError(
            "Failed to decrypt API key. "
            "This usually means ENCRYPTION_KEY has changed since the key was stored."
        )


def get_key_hint(plaintext_key: str) -> str:
    """
    Returns the last 4 characters of a plaintext key for display in the UI.
    The full key is never sent back to the browser after initial submission.
    """
    key = plaintext_key.strip()
    if len(key) < 4:
        return "????"
    return key[-4:]
```

### 13.2 tests/test_crypto.py

```python
"""
tests/test_crypto.py

Verifies that encryption and decryption work correctly with your ENCRYPTION_KEY.
Run with: python -m tests.test_crypto
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.crypto import encrypt_key, decrypt_key, get_key_hint


def test_crypto():
    print("Testing encryption utility...")

    fake_key = "AIzaSyExampleFakeKeyForTestingOnly1234"

    encrypted = encrypt_key(fake_key)
    assert encrypted != fake_key, "Encrypted value should differ from plaintext"
    assert len(encrypted) > 0
    print(f"  ✓ Encryption produces ciphertext (length: {len(encrypted)})")

    decrypted = decrypt_key(encrypted)
    assert decrypted == fake_key, f"Decrypted '{decrypted}' does not match original"
    print(f"  ✓ Decryption recovers original value exactly")

    hint = get_key_hint(fake_key)
    assert hint == fake_key[-4:]
    print(f"  ✓ Key hint is correct: '...{hint}'")

    encrypted_again = encrypt_key(fake_key)
    assert encrypted_again != encrypted, "Each encryption call should produce unique ciphertext"
    assert decrypt_key(encrypted_again) == fake_key
    print(f"  ✓ Each encryption is unique (random IV) but decrypts correctly")

    print("\nAll encryption tests passed.\n")


if __name__ == "__main__":
    test_crypto()
```

---

## 14. Flask App Configuration

### 14.1 config/settings.py

```python
"""
config/settings.py

Loads all environment variables and exposes them as a typed settings object.
Import anywhere: from config.settings import settings
"""

import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    # ── Supabase ──────────────────────────────────────────────────
    SUPABASE_URL:              str = os.getenv("SUPABASE_URL", "")
    SUPABASE_ANON_KEY:         str = os.getenv("SUPABASE_ANON_KEY", "")
    SUPABASE_SERVICE_ROLE_KEY: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")

    # ── Flask ─────────────────────────────────────────────────────
    FLASK_SECRET_KEY: str  = os.getenv("FLASK_SECRET_KEY", "dev-secret-change-me")
    FLASK_ENV:        str  = os.getenv("FLASK_ENV", "development")
    FLASK_DEBUG:      bool = os.getenv("FLASK_DEBUG", "true").lower() == "true"

    # ── Encryption ────────────────────────────────────────────────
    ENCRYPTION_KEY: str = os.getenv("ENCRYPTION_KEY", "")

    # ── Telegram ──────────────────────────────────────────────────
    TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")

    # ── Developer API Keys (local testing only) ───────────────────
    GEMINI_API_KEY:     str = os.getenv("GEMINI_API_KEY", "")
    GROQ_API_KEY:       str = os.getenv("GROQ_API_KEY", "")
    OPENROUTER_API_KEY: str = os.getenv("OPENROUTER_API_KEY", "")

    # ── Optional / Future ─────────────────────────────────────────
    YOUTUBE_DATA_API_KEY:     str = os.getenv("YOUTUBE_DATA_API_KEY", "")
    WHATSAPP_API_KEY:         str = os.getenv("WHATSAPP_API_KEY", "")
    WHATSAPP_PHONE_NUMBER_ID: str = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
    WHATSAPP_VERIFY_TOKEN:    str = os.getenv("WHATSAPP_VERIFY_TOKEN", "")

    def validate(self):
        """
        Called at startup to catch missing required variables early.
        Raises EnvironmentError listing everything that is missing.
        """
        required = [
            ("SUPABASE_URL",              self.SUPABASE_URL),
            ("SUPABASE_ANON_KEY",         self.SUPABASE_ANON_KEY),
            ("SUPABASE_SERVICE_ROLE_KEY", self.SUPABASE_SERVICE_ROLE_KEY),
            ("FLASK_SECRET_KEY",          self.FLASK_SECRET_KEY),
            ("ENCRYPTION_KEY",            self.ENCRYPTION_KEY),
            ("TELEGRAM_BOT_TOKEN",        self.TELEGRAM_BOT_TOKEN),
        ]
        missing = [name for name, val in required if not val]
        if missing:
            raise EnvironmentError(
                f"\n\nMissing required environment variables:\n"
                + "\n".join(f"  - {name}" for name in missing)
                + "\n\nCheck your .env file against .env.example\n"
            )


settings = Settings()
```

### 14.2 app/\_\_init\_\_.py

```python
"""
app/__init__.py — Flask application factory
"""

from flask import Flask
from config.settings import settings


def create_app():
    app = Flask(__name__)
    app.secret_key = settings.FLASK_SECRET_KEY
    app.config["ENV"]   = settings.FLASK_ENV
    app.config["DEBUG"] = settings.FLASK_DEBUG

    # Validate all required env variables at startup.
    # This fails loudly immediately rather than silently mid-request later.
    settings.validate()

    from app.routes.auth      import auth_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.channels  import channels_bp
    from app.routes.settings  import settings_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(channels_bp)
    app.register_blueprint(settings_bp)

    return app
```

### 14.3 Minimal Route Stubs

These exist so the app starts without import errors. You fill them out in Phase 4.

**app/routes/auth.py:**
```python
from flask import Blueprint
auth_bp = Blueprint("auth", __name__, url_prefix="/auth")

@auth_bp.route("/login")
def login():
    return "Login — implemented in Phase 4"

@auth_bp.route("/register")
def register():
    return "Register — implemented in Phase 4"
```

**app/routes/dashboard.py:**
```python
from flask import Blueprint
dashboard_bp = Blueprint("dashboard", __name__)

@dashboard_bp.route("/")
def index():
    return "Dashboard — implemented in Phase 4"
```

**app/routes/channels.py:**
```python
from flask import Blueprint
channels_bp = Blueprint("channels", __name__, url_prefix="/channels")

@channels_bp.route("/")
def list_channels():
    return "Channel management — implemented in Phase 4"
```

**app/routes/settings.py:**
```python
from flask import Blueprint
settings_bp = Blueprint("settings", __name__, url_prefix="/settings")

@settings_bp.route("/")
def user_settings():
    return "Settings — implemented in Phase 4"

@settings_bp.route("/api-keys")
def api_keys():
    return "API key onboarding — implemented in Phase 4"
```

### 14.4 run.py

Create `run.py` in the project root:

```python
"""
run.py — Local development server entry point.
Production uses gunicorn pointing at this same 'app' object.
"""
from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True, port=5000)
```

---

## 15. Supabase Python Client Setup

### 15.1 db/client.py

```python
"""
db/client.py

Two Supabase clients with different permission levels:

  get_client()
    Uses the anon key. Respects Row Level Security.
    Use for user-facing web routes after the user has authenticated.

  get_service_client()
    Uses the service role key. Bypasses RLS entirely.
    Use ONLY in backend workers, seed scripts, and admin tasks.
    NEVER expose this client to browser-facing code.
"""

from supabase import create_client, Client
from config.settings import settings


def get_client() -> Client:
    return create_client(settings.SUPABASE_URL, settings.SUPABASE_ANON_KEY)


def get_service_client() -> Client:
    return create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY)
```

### 15.2 tests/test_db_connection.py

```python
"""
tests/test_db_connection.py

Verifies Supabase connection, seed data, and BYOK table existence.
Run with: python -m tests.test_db_connection
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.client import get_service_client

EXPECTED_MODES = {"text_crisp", "text_short", "pdf_crisp", "pdf_medium", "pdf_detailed"}


def test_connection():
    print("Testing Supabase connection and seed data...")
    print()
    client = get_service_client()
    all_passed = True

    # Test 1: note_modes table
    result = client.table("note_modes").select("mode_key, display_name, output_type").execute()
    modes = result.data
    found_keys = {m["mode_key"] for m in modes}

    if found_keys == EXPECTED_MODES:
        print(f"✓ note_modes: found all {len(modes)} expected modes")
        for m in modes:
            print(f"    {m['mode_key']:15s}  {m['output_type']:5s}  {m['display_name']}")
    else:
        missing = EXPECTED_MODES - found_keys
        print(f"✗ note_modes: missing modes: {missing}")
        print("  → Run: python -m db.seed")
        all_passed = False

    print()

    # Test 2: prompt_templates table
    result = client.table("prompt_templates").select("mode_key, version, is_active").execute()
    prompts = result.data
    prompt_keys = {p["mode_key"] for p in prompts}

    if prompt_keys == EXPECTED_MODES:
        print(f"✓ prompt_templates: found all {len(prompts)} expected templates")
        for p in prompts:
            status = "active" if p["is_active"] else "inactive"
            print(f"    {p['mode_key']:15s}  v{p['version']}  ({status})")
    else:
        missing = EXPECTED_MODES - prompt_keys
        print(f"✗ prompt_templates: missing templates: {missing}")
        all_passed = False

    print()

    # Test 3: user_api_keys table (BYOK)
    try:
        client.table("user_api_keys").select("id").limit(1).execute()
        print("✓ user_api_keys table exists and is accessible")
    except Exception as e:
        print(f"✗ user_api_keys table error: {e}")
        print("  → Re-run the SQL from Section 9.3 in Supabase SQL Editor")
        all_passed = False

    print()

    if all_passed:
        print("=" * 50)
        print("All checks passed. Supabase setup is correct.")
        print("=" * 50)
    else:
        print("=" * 50)
        print("Some checks failed. See messages above.")
        print("=" * 50)

    return all_passed


if __name__ == "__main__":
    test_connection()
```

---

## 16. Render Deployment Configuration

### 16.1 What Each Service Does

| Service | Type | Runs | Purpose |
|---------|------|------|---------|
| `crispit-web` | Web | `gunicorn run:app` | Handles all browser/HTTP requests |
| `crispit-bot` | Worker | `python -m bot.telegram_bot` | Always-on Telegram listener |
| `crispit-summary-worker` | Worker | `python -m workers.summary_worker` | Processes LLM summary jobs in background |
| `crispit-tracking-worker` | Worker | `python -m workers.tracking_worker` | Polls YouTube, creates jobs |

All four run from the same repository and share environment variables via Render's dashboard.

### 16.2 render.yaml

```yaml
services:
  # ── Flask Web Application ────────────────────────────────────────
  - type: web
    name: crispit-web
    env: python
    buildCommand: pip install -r requirements.txt
    startCommand: gunicorn --workers 3 --threads 2 --bind 0.0.0.0:$PORT run:app
    envVars:
      - key: SUPABASE_URL
        sync: false
      - key: SUPABASE_ANON_KEY
        sync: false
      - key: SUPABASE_SERVICE_ROLE_KEY
        sync: false
      - key: FLASK_SECRET_KEY
        sync: false
      - key: FLASK_ENV
        value: production
      - key: FLASK_DEBUG
        value: "false"
      - key: ENCRYPTION_KEY
        sync: false
      - key: TELEGRAM_BOT_TOKEN
        sync: false

  # ── Telegram Bot ─────────────────────────────────────────────────
  - type: worker
    name: crispit-bot
    env: python
    buildCommand: pip install -r requirements.txt
    startCommand: python -m bot.telegram_bot
    envVars:
      - key: SUPABASE_URL
        sync: false
      - key: SUPABASE_SERVICE_ROLE_KEY
        sync: false
      - key: ENCRYPTION_KEY
        sync: false
      - key: TELEGRAM_BOT_TOKEN
        sync: false

  # ── Summary Worker ───────────────────────────────────────────────
  # Note: No GEMINI_API_KEY or GROQ_API_KEY here.
  # In production, this worker decrypts each user's own keys from the
  # database at runtime using ENCRYPTION_KEY. That is the BYOK model.
  - type: worker
    name: crispit-summary-worker
    env: python
    buildCommand: pip install -r requirements.txt
    startCommand: python -m workers.summary_worker
    envVars:
      - key: SUPABASE_URL
        sync: false
      - key: SUPABASE_SERVICE_ROLE_KEY
        sync: false
      - key: ENCRYPTION_KEY
        sync: false

  # ── Tracking Worker ──────────────────────────────────────────────
  - type: worker
    name: crispit-tracking-worker
    env: python
    buildCommand: pip install -r requirements.txt
    startCommand: python -m workers.tracking_worker
    envVars:
      - key: SUPABASE_URL
        sync: false
      - key: SUPABASE_SERVICE_ROLE_KEY
        sync: false
      - key: ENCRYPTION_KEY
        sync: false
```

> **Key point about the workers:** The summary and tracking workers intentionally have no `GEMINI_API_KEY` or `GROQ_API_KEY` in their Render environment. They decrypt each user's keys from `user_api_keys` using `ENCRYPTION_KEY` at job runtime. This is the BYOK model working as designed — zero LLM API costs for you in production, regardless of how many users you have.

### 16.3 Procfile

```
web: gunicorn --workers 3 --threads 2 --bind 0.0.0.0:$PORT run:app
worker: python -m workers.summary_worker
```

### 16.4 Connecting Render to GitHub

When ready to deploy for the first time:

1. Push your project to a GitHub repository
2. Go to [render.com](https://render.com) → **New** → **Blueprint**
3. Connect your GitHub account and select your repository
4. Render detects `render.yaml` and shows all four services
5. For each `sync: false` variable, enter the real value in Render's dashboard
6. Click **Apply** — Render builds and starts all services

From that point, every `git push` to your main branch automatically redeploys all services.

---

## 17. WhatsApp Scalability Notes

The entire project structure is already prepared for WhatsApp. When you are ready to add it, here is exactly what changes versus what does not.

**Database — no changes needed.** The `delivery_jobs` table already has `check (channel in ('telegram', 'whatsapp'))`. The `user_api_keys` table already includes `'whatsapp'` in its provider check constraint. You start inserting rows with those values and nothing else changes.

**Code — additions only.** Add `bot/whatsapp_bot.py` alongside `bot/telegram_bot.py`. Add a `send_whatsapp()` function in `bot/handlers/delivery.py` next to `send_telegram()`. The delivery worker already checks the `channel` field — add a branch for `'whatsapp'`.

**Environment variables — already documented.** `WHATSAPP_API_KEY`, `WHATSAPP_PHONE_NUMBER_ID`, and `WHATSAPP_VERIFY_TOKEN` are already in `.env.example` as empty optional fields. Add one new worker entry to `render.yaml`.

Zero restructuring. Zero schema migration. Just additions.

---

## 18. Verifying Your Setup

Run these steps in order after completing every section. Do not move to Phase 2 until all steps pass.

### Step 1 — Confirm the virtual environment is active

```bash
which python
# Expected: /path/to/crispit/venv/bin/python
# If you see your system Python path, activate the venv first
```

### Step 2 — Confirm all packages installed correctly

```bash
python -c "import flask, supabase, langchain, cryptography; print('All packages OK')"
```

### Step 3 — Confirm encryption works

```bash
python -m tests.test_crypto
```

Expected output:
```
Testing encryption utility...
  ✓ Encryption produces ciphertext (length: 120)
  ✓ Decryption recovers original value exactly
  ✓ Key hint is correct: '...1234'
  ✓ Each encryption is unique (random IV) but decrypts correctly

All encryption tests passed.
```

### Step 4 — Run the seed script

```bash
python -m db.seed
```

Expected output:
```
====================================================
  Crispit Database Seeder
====================================================

Seeding note modes...
  ✓ text_crisp
  ✓ text_short
  ✓ pdf_crisp
  ✓ pdf_medium
  ✓ pdf_detailed
Note modes seeded.

Seeding prompt templates...
  ✓ text_crisp (v1)
  ✓ text_short (v1)
  ✓ pdf_crisp (v1)
  ✓ pdf_medium (v1)
  ✓ pdf_detailed (v1)
Prompt templates seeded.

====================================================
  Seeding complete!
====================================================
```

### Step 5 — Run the database connection test

```bash
python -m tests.test_db_connection
```

Expected output:
```
Testing Supabase connection and seed data...

✓ note_modes: found all 5 expected modes
    text_crisp       text   Text Crisp
    text_short       text   Text Short
    pdf_crisp        pdf    PDF Crisp
    pdf_medium       pdf    PDF Medium
    pdf_detailed     pdf    PDF Detailed

✓ prompt_templates: found all 5 expected templates
    text_crisp       v1  (active)
    text_short       v1  (active)
    pdf_crisp        v1  (active)
    pdf_medium       v1  (active)
    pdf_detailed     v1  (active)

✓ user_api_keys table exists and is accessible

==================================================
All checks passed. Supabase setup is correct.
==================================================
```

### Step 6 — Start the Flask development server

```bash
python run.py
```

Open `http://localhost:5000` in your browser. You should see `Dashboard — implemented in Phase 4`. If you see an error, read the terminal output — it will name the missing variable or import that needs fixing.

---

## 19. Phase 1 Completion Checklist

Go through every item before starting Phase 2.

**Project Structure**
- [ ] All folders created as specified in Section 4
- [ ] All Python files created, including `db/crypto.py` and `app/routes/settings.py`
- [ ] `git init` has been run

**Environment**
- [ ] Virtual environment created and activates without errors
- [ ] All packages install without errors (`pip install -r requirements.txt`)
- [ ] `.env` file exists with all required values filled in
- [ ] `.env` does NOT appear in `git status` output (confirmed gitignored)
- [ ] `ENCRYPTION_KEY` is saved in a password manager as a backup

**Supabase**
- [ ] Supabase project `crispit-dev` created
- [ ] All 13 SQL blocks from Section 9 executed in order without errors
- [ ] All tables visible in the Supabase **Table Editor** (users, user_api_keys, note_modes, prompt_templates, youtube_channels, tracked_channels, custom_prompts, videos, transcripts, summary_jobs, summary_outputs, delivery_jobs)
- [ ] The `on_auth_user_created` trigger is visible under **Database → Triggers**
- [ ] Indexes visible under **Database → Indexes**

**Tests**
- [ ] `python -m tests.test_crypto` passes all 4 checks
- [ ] `python -m db.seed` completes — 5 modes + 5 templates seeded
- [ ] `python -m tests.test_db_connection` passes all 3 checks

**Flask**
- [ ] `python run.py` starts without any errors
- [ ] `http://localhost:5000` loads in the browser

**Deployment Config**
- [ ] `render.yaml` written with all 4 services defined
- [ ] `Procfile` written
- [ ] `gunicorn` is listed in `requirements.txt`

**First Git Commit**
```bash
git add .
git commit -m "Phase 1: project setup, Supabase schema, BYOK encryption, seed data, base configuration"
```

---

## 20. What Comes Next — Phase Roadmap

### Phase 2 — Manual Summarisation Pipeline

**What you build:** A standalone Python script that accepts a YouTube URL and a mode name, fetches the transcript, loads the correct base prompt from the database, calls a Gemini or Groq API, validates the JSON output, and either prints the text summary or renders and saves a PDF.

**How BYOK fits here:** During Phase 2 tests, you pass your own dev keys directly from `settings.py`. The summariser function is written to accept an `api_key` parameter so that in Phase 3 the bot can pass the user's decrypted key from the database instead. No rewriting needed later.

**End state:** A script you run as `python test_summarise.py <youtube_url> --mode pdf_medium` that produces correct, validated output for all 5 modes.

---

### Phase 3 — Telegram Bot (Manual Interaction Flow)

**What you build:** A working Telegram bot that walks a user through selecting output type and mode via inline keyboard buttons, accepts a YouTube link, retrieves the user's stored API keys from the database using `decrypt_key()`, calls the Phase 2 summarisation pipeline with those keys, and sends back a formatted text message or a PDF file.

**Why before the website:** The bot gives you a real end-to-end demo with real users far faster than building a full website. It also validates your delivery logic with real Telegram message length constraints and file sending behaviour.

**End state:** A deployed bot where you type `/start`, configure output type and mode, send a YouTube link, and receive a formatted summary using your own stored API keys.

---

### Phase 4 — Flask Website (Auth + Onboarding + Channel Management)

**What you build:** Supabase Auth integration, login/register pages, Telegram account linking flow, an API key onboarding page where users paste their Gemini and Groq keys (stored via `encrypt_key()`), channel management CRUD, per-channel preference settings, and custom prompt management.

**The onboarding page is critical for BYOK.** This is where users paste their API keys. The route calls `encrypt_key()`, stores the result in `user_api_keys`, and shows only the `key_hint` in the UI going forward. The full key is never sent back to the browser after initial submission.

**End state:** A working website where a user can register, link Telegram, submit API keys securely, add YouTube channels, and configure preferences for each.

---

### Phase 5 — Tracking Engine + Background Workers

**What you build:** Channel video detection using `yt-dlp`, new video detection logic against the `videos` table, transcript availability polling with retry logic, automatic summary job creation, and APScheduler-based workers.

**How BYOK fits here:** The summary worker fetches each pending job, looks up the job's `user_id`, queries `user_api_keys` for that user's active Gemini or Groq key, decrypts it with `decrypt_key()`, and uses it for that job only. The decrypted key is never stored anywhere — it exists only in memory during the API call.

**End state:** Background workers that automatically detect new videos, fetch transcripts, generate summaries with each user's own keys, and deliver results through the bot with no user action required.

---

### Phase 6 — Daily Summaries + Combined PDFs

**What you build:** Per-channel daily summary aggregation, combined multi-channel daily PDF compilation, and scheduled delivery at each user's configured daily time.

**End state:** Users receive a single combined PDF at their configured time each day, containing summaries from all tracked channels — generated entirely using their own API keys, at zero cost to you.

---

> **You are ready to start Phase 2 once every item in the Section 19 checklist is checked off.**
