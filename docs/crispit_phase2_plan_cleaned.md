# Crispit — Phase 2: Manual Summarisation Pipeline

> **Who this is for:** You have completed Phase 1. All Supabase tables exist, seed data is loaded, tests pass, and Flask starts. Now you build the core feature: a summarisation pipeline you can run from a script that accepts a YouTube URL and produces a validated summary output.

> **End state of Phase 2:** A standalone script `test_summarise.py` that you run as `python test_summarise.py <youtube_url> --mode pdf_medium` and receive a correctly formatted, validated JSON summary (and optionally a rendered PDF) for all 5 modes.

---

## Table of Contents

1. Phase 2 Scope
2. Prerequisites Check - Are You Ready?
3. Codebase Cleanup - Legacy and Misplaced Files
4. What to Keep, Move, or Delete
5. Architecture Recap for Phase 2
6. What to Borrow from the LangChain Example
7. Final Pre-Implementation Audit
8. Clean the Active Codebase
9. Create the Phase 2 Engine Files
10. Transcript Fetcher
11. Prompt Builder
12. LLM Client Factory
13. Output Validator
14. Summariser Orchestrator
15. PDF Renderer
16. Supabase Output Saving
17. Manual Test Script
18. Summary Worker Stub
19. Testing Plan
20. Error Handling Rules
21. Phase 2 File-by-File Implementation Order
22. Phase 2 Completion Checklist
23. What Comes After Phase 2
24. Recommended Phase 2 Commit

---

## 1. Phase 2 Scope

Phase 2 is about one thing: building the summarisation pipeline end to end as a standalone, testable unit.

You are NOT building:
- The Telegram bot interaction flow (Phase 3)
- The Flask website (Phase 4)
- The automatic tracking engine (Phase 5)
- Daily summaries (Phase 6)

You ARE building:
- A function that takes a YouTube URL and extracts a clean transcript text string
- A function that builds the correct prompt for any of the 5 modes, loading it from Supabase
- A LangChain-based LLM client factory that works with Gemini and Groq
- A function that calls the LLM, validates the JSON output, and retries on failure
- A PDF renderer that converts JSON output to a formatted PDF file
- A test script that wires all of this together and proves it works
- A Supabase writer that saves completed outputs to the summary_outputs table
- A stub summary_worker.py that shows how the full worker will call the pipeline

---

## 2. Prerequisites Check — Are You Ready?

Before writing a single line of Phase 2 code, verify that Phase 1 is fully complete. Run all of these checks in order.

### 2.1 Activate the Virtual Environment

```powershell
# From the project root
venv\Scripts\Activate.ps1
```

Your terminal prompt should show `(venv)`. If it does not, you are not in the virtual environment and package imports will fail.

### 2.2 Verify All Required Packages Are Installed

```powershell
python -c "import flask, supabase, langchain, cryptography, youtube_transcript_api, reportlab; print('All packages OK')"
```

If any package is missing:
```powershell
pip install -r requirements.txt
```

### 2.3 Verify LangChain Provider Packages

Phase 2 specifically needs these LangChain provider packages:

```powershell
python -c "from langchain_google_genai import ChatGoogleGenerativeAI; print('Gemini OK')"
python -c "from langchain_groq import ChatGroq; print('Groq OK')"
```

If either fails:
```powershell
pip install langchain-google-genai langchain-groq
```

### 2.4 Verify Your API Keys Work

```powershell
python -c "
from config.settings import settings
print('GEMINI_API_KEY set:', bool(settings.GEMINI_API_KEY))
print('GROQ_API_KEY set:', bool(settings.GROQ_API_KEY))
"
```

Both must show `True`. If not, open your `.env` file and add your developer keys.

Your Gemini key: [aistudio.google.com](https://aistudio.google.com) -> Get API key
Your Groq key: [console.groq.com](https://console.groq.com) -> API Keys -> Create

### 2.5 Verify Supabase Seed Data Exists

```powershell
python -m tests.test_db_connection
```

All 3 checks must pass. If prompt_templates are missing, re-run:
```powershell
python -m db.seed
```

### 2.6 Verify the Flask App Starts

```powershell
python run.py
```

You should see Flask start on port 5000 with no errors. Stop it with Ctrl+C.

> **If any check above fails, do not proceed.** Fix it first. Phase 2 builds on top of Phase 1. A broken foundation will cause confusing failures later.

---

## 3. Codebase Cleanup — Legacy and Misplaced Files

When you restructured the project from Crispit 2.2 to 3.0, some files from the old architecture were migrated into the new folder but do not belong there. Before building Phase 2, clean these up so the codebase matches the intended architecture.

### 3.1 What Crispit 2.2 Was

The `Crispit 2.2` folder at the project root is the complete old version of the application. It used:
- SQLite as the database (local file `crispit.db`)
- A single monolithic Flask app with the bot embedded inside the `app/` folder
- Direct Gemini SDK calls (not LangChain)
- File-based transcript storage (`data/transcripts/`)
- File-based notes storage (`data/notes/`)
- No BYOK model — the API key was a single global `.env` variable

None of this belongs in the 3.0 architecture. The 2.2 folder is kept only as a reference.

### 3.2 The `Crispit 2.2` Folder — Keep or Delete?

**Decision: Keep it, but do not touch it.**

The `Crispit 2.2` folder is a working reference implementation. It proves the core transcript + summarise loop works. Do not delete it. Do not import from it. Simply leave it as-is at the project root. In a future cleanup phase you can archive it or move it to `legacy/`.

Add this line to your `.gitignore` if you do not want it committed:
```
Crispit 2.2/
```

### 3.3 The `app/services/` Subdirectory — Keep or Migrate?

The `app/services/` folder contains files migrated from Crispit 2.2 that now live in the wrong place:

| File | Status | Reason |
|------|--------|--------|
| `app/services/transcriptor.py` | **Migrate to engine/** | Transcript logic belongs in the engine layer, not the Flask app |
| `app/services/youtube_data.py` | **Migrate to engine/** | YouTube URL parsing belongs in the engine layer |
| `app/services/input_validator.py` | **Migrate to engine/** | Input validation belongs in the engine layer |
| `app/services/gemini_notes.py` | **Delete** | Replaced entirely by the new LangChain-based summariser |
| `app/services/notes_processor.py` | **Delete** | Old orchestration stub, replaced by engine/summariser.py |

**Migration plan:**
- The logic inside `transcriptor.py` and `youtube_data.py` is useful and battle-tested. You will rewrite it cleanly into `engine/transcript_fetcher.py` using that proven logic as a reference, but removing all old imports (`app.db.base`, `app.db.models`, `app.config.logging`) that reference the old architecture.
- The `app/services/gemini_notes.py` uses the raw `google-genai` SDK, hardcodes the model, saves output to files, and has no retry, no validation, and no structured output. It is fully replaced.

**After migrating the logic, delete `app/services/` entirely.**

### 3.4 The `app/bot/` Subdirectory — Keep or Move?

The `app/bot/` folder is a legacy artefact. In the new architecture, the bot lives at `bot/`, not inside the Flask app. The old `app/bot/` contains handlers, keyboards, jobs, and router files from Crispit 2.2.

**Decision: Delete `app/bot/` entirely.** The new `bot/` folder at the root is where all bot code will live in Phase 3. There is no reason to keep the old bot inside the Flask app.

### 3.5 The `app/config/` and `app/utils/` Subdirectories

| Directory | Status | Reason |
|-----------|--------|--------|
| `app/config/logging.py` | **Delete** | Replaced by Python's standard `logging` module configured in `config/settings.py`. The new architecture does not need a separate logging config in the app layer. |
| `app/utils/text_splitter.py` | **Evaluate** | Contains text chunking logic. Review before deleting — this may be useful during Phase 2 for long transcript handling. If so, move to `engine/`. |

### 3.6 The `data/` Directory

The root-level `data/` directory was created by Crispit 2.2 to store transcript files and notes files on disk. In 3.0, transcripts are stored in Supabase, not on disk.

**Decision: Delete the `data/` directory** after confirming it contains no files you need. Add it to `.gitignore` to prevent it from being recreated by accident:
```
data/
```

### 3.7 The `app/db/` Subdirectory (Inside `app/`)

The `app/db/` directory with `base.py` (SQLAlchemy SessionLocal) was from 2.2. In 3.0, the database layer lives at `db/` (root level), not inside `app/`.

**Decision: Delete `app/db/` entirely.**

### 3.8 Summary of Cleanup Actions

Before starting Phase 2 implementation, perform these steps in order:

```
STEP A: Migrate useful logic
  - Read app/services/transcriptor.py and youtube_data.py
  - Write new engine/transcript_fetcher.py using that logic (see Step 7 below)
  - Note app/utils/text_splitter.py chunking logic (reference for Step 7)

STEP B: Delete legacy subdirectories from app/
  - Delete app/services/  (all 5 files)
  - Delete app/bot/       (all subdirectories and files)
  - Delete app/config/    (logging.py)
  - Delete app/utils/     (text_splitter.py, after migrating logic if needed)

STEP C: Delete old database layer
  - Delete app/db/        (base.py and any SQLAlchemy files)

STEP D: Delete data directory
  - Delete data/          (transcript and notes files from 2.2)

STEP E: Update app/__init__.py
  - Confirm it only imports from app/routes/ and config/settings
  - No imports from app/services, app/bot, app/config, or app/db

STEP F: Confirm the Flask app still starts after cleanup
  - python run.py
```

---

## 4. What to Keep, Move, or Delete — Complete Reference

Here is the full picture for every directory in the project after Phase 2 cleanup:

| Directory / File | Action | Notes |
|-----------------|--------|-------|
| `app/__init__.py` | Keep, clean | Remove any imports of old modules |
| `app/routes/` | Keep | Stub routes from Phase 1, untouched until Phase 4 |
| `app/templates/` | Keep | Empty until Phase 4 |
| `app/static/` | Keep | Empty until Phase 4 |
| `app/services/` | **Delete** | Logic migrated to engine/ |
| `app/bot/` | **Delete** | Replaced by root-level bot/ |
| `app/config/` | **Delete** | Replaced by config/settings.py |
| `app/utils/` | **Delete** | Logic migrated to engine/ if needed |
| `app/db/` | **Delete** | Replaced by root-level db/ |
| `bot/__init__.py` | Keep | Empty stub |
| `bot/telegram_bot.py` | Keep | Empty stub, filled in Phase 3 |
| `bot/handlers/` | Keep | Empty stubs, filled in Phase 3 |
| `engine/__init__.py` | Keep | |
| `engine/tracker.py` | Keep (empty) | Filled in Phase 5 |
| `engine/summariser.py` | **Fill in Phase 2** | Core pipeline orchestrator |
| `engine/pdf_renderer.py` | **Fill in Phase 2** | Renders JSON to PDF |
| `engine/transcript_fetcher.py` | **Create in Phase 2** | Fetches YouTube transcripts |
| `engine/prompt_builder.py` | **Create in Phase 2** | Builds prompts from DB |
| `engine/llm_client.py` | **Create in Phase 2** | LangChain client factory |
| `engine/output_validator.py` | **Create in Phase 2** | Validates LLM JSON output |
| `db/` | Keep all | Phase 1 complete |
| `workers/summary_worker.py` | **Stub in Phase 2** | Will be filled in Phase 5 |
| `workers/tracking_worker.py` | Keep (empty) | Filled in Phase 5 |
| `config/settings.py` | Keep | Phase 1 complete |
| `tests/` | Keep + add | Add test_summarise_pipeline.py |
| `legacy/` | Keep | Reference only, never import from |
| `Crispit 2.2/` | Keep | Reference only, never import from |
| `data/` | **Delete** | File-based storage not used in 3.0 |

---

## 5. Architecture Recap for Phase 2

This diagram shows how the Phase 2 components connect. Everything here runs synchronously in a single script call during development. The worker infrastructure to run this automatically comes in Phase 5.

```
test_summarise.py  (your test driver)
         |
         â–¼
engine/summariser.py  (orchestrator — the main pipeline function)
         |
         |----> engine/transcript_fetcher.py
         |         \---- Fetches transcript from YouTube
         |             Returns: clean string of transcript text
         |
         |----> engine/prompt_builder.py
         |         \---- Loads base prompt from Supabase prompt_templates
         |             Appends custom prompt if provided
         |             Returns: final prompt string
         |
         |----> engine/llm_client.py
         |         \---- Builds LangChain LLM object for gemini or groq
         |             Returns: ChatGoogleGenerativeAI or ChatGroq instance
         |
         |----> LLM API call
         |         \---- Sends prompt + transcript to LLM
         |             Returns: raw text response
         |
         |----> engine/output_validator.py
         |         \---- Strips markdown fences if LLM added them
         |             Parses JSON
         |             Validates structure against expected schema for the mode
         |             Returns: validated Python dict OR raises ValueError
         |
         \----> engine/pdf_renderer.py  (only for pdf modes)
                   \---- Takes validated JSON dict
                       Renders a formatted PDF using reportlab
                       Returns: path to the saved PDF file
```

The database write happens after validation. The summariser saves to `summary_outputs` in Supabase only after the output passes validation.

---

## 6. What to Borrow from the LangChain Example

The `legacy/langchain example/` folder contains a multi-provider research agent built to demonstrate LangChain patterns. It is a completely different use case (company research) but several patterns are directly useful for Crispit's summariser.

### 6.1 The Self-Healing Retry Pattern

**File:** `_common.py` (referenced by researcher_agent.py as `run_with_retry`)

**What it does:** Wraps a generation function. If the function raises an exception (failed validation, bad JSON, API error), it catches the error, passes the error message as feedback to the next attempt, and retries up to a maximum number of attempts.

**Why it matters for Crispit:** Your LLM will sometimes return malformed JSON, miss a required field, or time out. Without a retry loop, one bad response fails the entire job. With this pattern, the engine silently retries up to 3 times, passing the specific error back to the model so it can fix it on the next attempt.

**What you will borrow:** The exact retry pattern. You will implement this in `engine/output_validator.py` as a `run_with_retry` function adapted to Crispit's needs.

### 6.2 The Markdown Fence Stripper

**File:** `researcher_agent.py` — the `_strip_fences()` function

**What it does:** Models often wrap JSON output in triple-backtick fences (` ```json ... ``` `) even when told not to. This function strips them before parsing.

**Why it matters for Crispit:** Your prompts say "Output ONLY valid JSON. No markdown fences." But models ignore this instruction regularly. You need this exact utility.

**What you will borrow:** The `_strip_fences()` function verbatim. It lives in your `engine/output_validator.py`.

### 6.3 The Provider-Keyed LLM Builder Pattern

**File:** `_common.py` — the `build_llm()` function

**What it does:** Takes a provider string ("groq", "google", etc.) and returns the correct LangChain LLM object with the appropriate API key and model name.

**Why it matters for Crispit:** Your summariser must support both Gemini and Groq, and must rotate between them on failure. Having a single `build_llm(provider, api_key)` function keeps all provider-specific code in one place.

**What you will borrow:** The pattern, adapted to Crispit. Crispit's version accepts an `api_key` parameter (the BYOK model) instead of always reading from `.env`.

### 6.4 The Pydantic Schema Validation Pattern

**File:** `schemas.py` — Pydantic models with strict field validation

**What it does:** Defines the expected output structure as a Pydantic model. When the LLM returns JSON, it is validated by calling `Model.model_validate_json(raw)`. If any required field is missing or the wrong type, Pydantic raises a validation error with a specific message describing exactly what is wrong.

**Why it matters for Crispit:** You need strict output validation for all 5 modes. Each mode has a different JSON structure. Pydantic validation catches structural errors before bad data reaches your database.

**What you will borrow:** The validation pattern. You will create 5 Pydantic output models in `engine/output_validator.py`, one per mode.

### 6.5 What NOT to Borrow

| Feature | Reason to Skip |
|---------|----------------|
| Multi-provider fan-out (3 providers, same prompt) | Crispit uses one provider per job, not parallel calls |
| Consolidator agent logic | Not applicable — Crispit has one summary per video |
| Company research schema fields | Completely different domain |
| The `cerebras` provider | Not in Crispit's requirements |
| File-based output system | Crispit writes to Supabase, not local JSON files |

---

> **Repo note:** The current copied `legacy/langchain example/` tree does not include the shared `_common.py` file that some example agents reference. That is fine. Do not import from the legacy example. Recreate the useful patterns directly inside Crispit's `engine/` modules.

---

## 7. Final Pre-Implementation Audit

Before creating any Phase 2 files, run a short audit. This prevents you from building the new summarisation pipeline on top of old Crispit 2.2 imports by accident.

### 7.1 Check the Current Tree

Run:

```powershell
rg --files
```

You should expect to see the new Phase 1 folders:

```text
app/
bot/
config/
db/
engine/
workers/
tests/
docs/
legacy/
```

You will also currently see older folders such as:

```text
Crispit 2.2/
app/services/
app/bot/
app/config/
app/utils/
data/
```

That is okay before cleanup. By the end of Phase 2, active code should not import from any of those legacy paths.

### 7.2 Check for Old Imports

Run:

```powershell
rg "app\.services|app\.bot|app\.config|app\.db|SessionLocal|ReusableRequests|google.genai|genai" .
```

Use the result like this:

| Result Location | Meaning | Action |
|-----------------|---------|--------|
| Inside `Crispit 2.2/` | Old reference code | Ignore |
| Inside `legacy/` | Example code | Ignore |
| Inside `app/services/` or `app/bot/` | Old active-tree code | Migrate or delete |
| Inside root `engine/`, `workers/`, `bot/`, `db/`, `config/` | Problem | Remove before continuing |

### 7.3 Check `db/models.py`

Important: the current `db/models.py` still contains old SQLAlchemy models from Crispit 2.2. Phase 1's architecture uses Supabase through `db/client.py`, not SQLAlchemy sessions.

Decision:

- Do not use the current `db/models.py` in Phase 2.
- Replace it with lightweight dataclasses later only if needed.
- For Phase 2, interact with Supabase directly through `db/client.py`.

This matters because importing `db.models` currently pulls from `db.base`, which belongs to the old SQLite/SQLAlchemy architecture.

### 7.4 Check `.gitignore`

Add these entries before cleanup:

```gitignore
# Legacy reference folders
Crispit 2.2/

# Local/generated data
data/
generated_pdfs/
*.pdf

# Logs
logs/
```

Why:

- `Crispit 2.2/` is useful locally as a reference, but should not be part of the clean 3.0 app.
- `data/` is old file-based storage.
- generated PDFs are output artifacts, not source code.
- logs should never be committed.

### 7.5 Prerequisite Completion Gate

Do not start implementation until all of these are true:

- [ ] `python -m tests.test_crypto` passes
- [ ] `python -m db.seed` completes
- [ ] `python -m tests.test_db_connection` passes
- [ ] `python run.py` starts the Flask app
- [ ] `GEMINI_API_KEY` or `GROQ_API_KEY` is present locally for development testing
- [ ] `rg` shows no active root-level imports from old `app.services`, `app.bot`, `app.db`, or `app.config`

---

## 8. Clean the Active Codebase

This step removes old code from the active 3.0 tree while keeping reference material available.

### 8.1 What to Keep

Keep these folders:

```text
app/
bot/
config/
db/
engine/
workers/
tests/
docs/
legacy/
Crispit 2.2/
```

But remember:

- `legacy/` is reference only.
- `Crispit 2.2/` is reference only.
- Nothing in active code should import from either folder.

### 8.2 What to Delete From the Active App Tree

After migrating useful logic into `engine/`, delete:

```text
app/services/
app/bot/
app/config/
app/utils/
data/
```

Use PowerShell only after confirming the paths:

```powershell
Get-ChildItem -LiteralPath app
Get-ChildItem -LiteralPath data
```

Then delete:

```powershell
Remove-Item -LiteralPath "app/services" -Recurse
Remove-Item -LiteralPath "app/bot" -Recurse
Remove-Item -LiteralPath "app/config" -Recurse
Remove-Item -LiteralPath "app/utils" -Recurse
Remove-Item -LiteralPath "data" -Recurse
```

Do not delete:

```text
app/routes/
app/__init__.py
bot/
engine/
db/
config/
workers/
```

### 8.3 Keep the Root `app/` Folder

The root `app/` folder is not legacy. It is the Flask web application for Phase 4.

Keep:

```text
app/__init__.py
app/routes/
app/templates/
app/static/
```

Delete only the old service/bot/config/utils subfolders inside it.

### 8.4 Keep the Root `bot/` Folder

The root `bot/` folder is the new bot architecture for Phase 3.

Keep:

```text
bot/telegram_bot.py
bot/handlers/
```

The old `app/bot/` folder should be deleted because it belongs to the old architecture.

### 8.5 Verify Cleanup

Run:

```powershell
rg "app\.services|app\.bot|app\.config|app\.db|SessionLocal|ReusableRequests" app bot config db engine workers tests
```

Expected result:

```text
No results
```

Then run:

```powershell
python run.py
```

Expected result:

- Flask starts.
- No import errors.
- No missing `app.services` or `app.bot` errors.

Stop the server with `Ctrl+C`.

---

## 9. Create the Phase 2 Engine Files

Create these files:

```text
engine/transcript_fetcher.py
engine/prompt_builder.py
engine/llm_client.py
engine/output_validator.py
engine/summariser.py
engine/pdf_renderer.py
test_summarise.py
tests/test_output_validator.py
```

The pipeline should be split this way so each part can be tested independently.

| File | Responsibility |
|------|----------------|
| `engine/transcript_fetcher.py` | Validate YouTube URL, extract video id, fetch transcript text and metadata |
| `engine/prompt_builder.py` | Load active prompt template from Supabase and combine it with transcript |
| `engine/llm_client.py` | Build LangChain clients for Gemini and Groq |
| `engine/output_validator.py` | Strip markdown fences, parse JSON, validate mode-specific schema |
| `engine/summariser.py` | Orchestrate the full pipeline |
| `engine/pdf_renderer.py` | Render validated PDF-mode JSON into a PDF file |
| `test_summarise.py` | Manual command-line test driver |
| `tests/test_output_validator.py` | Unit tests for JSON validation and fence stripping |

---

## 10. Transcript Fetcher

Create:

```text
engine/transcript_fetcher.py
```

### 10.1 What This Module Must Do

It should expose one main function:

```python
def fetch_youtube_transcript(url: str) -> TranscriptResult:
    ...
```

It should return:

```python
@dataclass
class TranscriptResult:
    video_id: str
    video_url: str
    video_title: str
    channel_name: str
    transcript_text: str
    word_count: int
    language: str
```

### 10.2 Logic to Borrow From `app/services/youtube_data.py`

Borrow:

- YouTube URL validation
- `youtu.be` URL support
- `youtube.com/watch?v=` support
- `youtube.com/live/` support
- regex fallback for 11-character video IDs
- oEmbed title/uploader lookup

Improve:

- Return lowercase, predictable field names.
- Raise clear `ValueError` messages.
- Use either `requests` or `urllib`, but keep it simple.

### 10.3 Logic to Borrow From `app/services/transcriptor.py`

Borrow:

- Prefer manual English captions.
- Fall back to manual non-English captions.
- Fall back to autogenerated captions.
- Raise a clear error if no transcript exists.

Do not borrow:

- file writing to `data/transcripts/`
- `SessionLocal`
- `ReusableRequests`
- old logging imports

### 10.4 Transcript Formatting

For summarisation, the transcript should be plain text, not timestamp-heavy text.

Recommended:

```text
First transcript sentence.
Second transcript sentence.
Third transcript sentence.
```

Avoid:

```text
00:00:01 : First transcript sentence.
00:00:05 : Second transcript sentence.
```

Why:

- timestamps add noise
- timestamps consume tokens
- timestamps usually do not improve summary quality

### 10.5 Acceptance Check

Run:

```powershell
python -c "from engine.transcript_fetcher import fetch_youtube_transcript; r = fetch_youtube_transcript('https://www.youtube.com/watch?v=VIDEO_ID'); print(r.video_title); print(r.word_count); print(r.transcript_text[:500])"
```

Expected result:

- title prints
- word count is greater than 0
- transcript text prints

---

## 11. Prompt Builder

Create:

```text
engine/prompt_builder.py
```

### 11.1 What This Module Must Do

Expose:

```python
def build_prompt(
    mode_key: str,
    transcript: TranscriptResult,
    custom_prompt_text: str | None = None,
) -> PromptBuildResult:
    ...
```

Return:

```python
@dataclass
class PromptBuildResult:
    mode_key: str
    output_type: str
    prompt_template_version: int
    final_prompt: str
```

### 11.2 Load the Active Prompt Template

Use:

```python
from db.client import get_service_client
```

Query `prompt_templates` for:

- `mode_key == requested mode`
- `is_active == true`

Order by latest `version` first.

Also query `note_modes` to confirm:

- the mode exists
- output type is `text` or `pdf`
- custom prompt is allowed if `custom_prompt_text` was supplied

### 11.3 Final Prompt Shape

The final prompt should contain:

```text
[BASE PROMPT FROM DATABASE]

VIDEO METADATA:
- Channel: ...
- Title: ...
- URL: ...

TRANSCRIPT:
...

CUSTOM INSTRUCTION:
...
```

Only include `CUSTOM INSTRUCTION` when it is present and allowed for that mode.

### 11.4 Why Prompt Building Is Separate

Keeping prompt construction separate makes it easy to:

- test prompt loading without calling an LLM
- version prompts in Supabase
- add custom user prompts later
- keep the summariser orchestrator readable

### 11.5 Acceptance Check

Run:

```powershell
python -c "from engine.transcript_fetcher import fetch_youtube_transcript; from engine.prompt_builder import build_prompt; t = fetch_youtube_transcript('https://www.youtube.com/watch?v=VIDEO_ID'); p = build_prompt('text_crisp', t); print(p.output_type); print(p.prompt_template_version); print(p.final_prompt[:1000])"
```

Expected result:

- output type prints as `text`
- version prints as `1`
- prompt includes metadata and transcript

---

## 12. LLM Client Factory

Create:

```text
engine/llm_client.py
```

### 12.1 What This Module Must Do

Expose:

```python
def build_llm(provider: str, api_key: str, model_name: str | None = None):
    ...
```

This factory should remain deliberately simple. It builds one LangChain client from the exact provider, key, and optional model name it is given. It should not decide fallback providers, rotate keys, read user keys from the database, or retry failed calls.

Supported providers in Phase 2:

```text
gemini
groq
```

Optional later:

```text
openrouter
```

### 12.2 Gemini Client

Use:

```python
from langchain_google_genai import ChatGoogleGenerativeAI
```

Recommended default model:

```text
gemini-1.5-flash
```

Set:

- low temperature
- reasonable timeout
- JSON-friendly prompt instructions in the prompt itself

The Gemini API key must be passed through the `google_api_key` / API-key argument supported by `ChatGoogleGenerativeAI`.

### 12.3 Groq Client

Use:

```python
from langchain_groq import ChatGroq
```

Recommended default model:

```text
llama-3.1-8b-instant
```

If you later want higher quality, test:

```text
llama-3.3-70b-versatile
```

The Groq API key must be passed through the `groq_api_key` / API-key argument supported by `ChatGroq`.

### 12.4 BYOK Requirement

The client factory must accept `api_key` as an argument.

Do not hardcode this inside `build_llm()`:

```python
settings.GEMINI_API_KEY
```

Why:

- Phase 2 uses your dev key from `.env`.
- Phase 3 and Phase 5 pass the user's decrypted key from Supabase.
- The summariser should not care where the key came from.

Fallback and key selection happen above this module, not inside it.

### 12.5 Acceptance Check

Run:

```powershell
python -c "from engine.llm_client import build_llm; from config.settings import settings; print(build_llm('gemini', settings.GEMINI_API_KEY).__class__.__name__)"
```

Expected:

```text
ChatGoogleGenerativeAI
```

Also test Groq locally if `GROQ_API_KEY` is configured:

```powershell
python -c "from engine.llm_client import build_llm; from config.settings import settings; print(build_llm('groq', settings.GROQ_API_KEY).__class__.__name__)"
```

Expected:

```text
ChatGroq
```

---

## 13. Output Validator

Create:

```text
engine/output_validator.py
```

### 13.1 What This Module Must Do

Expose:

```python
def strip_markdown_fences(text: str) -> str:
    ...

def validate_summary_output(raw_text: str, mode_key: str) -> dict:
    ...

def run_with_retry(generate_once, max_attempts: int = 3) -> dict:
    ...
```

This module is responsible for output cleanup, JSON parsing, schema validation, and same-provider correction retries. It should not choose providers or fallback keys.

### 13.2 Strip Markdown Fences

Borrow the pattern from:

```text
legacy/langchain example/07 - Researcher Agent/researcher_agent.py
```

It should convert:

````text
```json
{"mode": "text_crisp", "points": ["..."]}
```
````

into:

```json
{"mode": "text_crisp", "points": ["..."]}
```

### 13.3 Pydantic Models

Create one model per output shape.

Text modes:

```python
class TextSummary(BaseModel):
    channel_name: str
    video_title: str
    mode: Literal["text_crisp", "text_short"]
    points: list[str]
```

PDF crisp:

```python
class PdfCrispSummary(BaseModel):
    channel_name: str
    video_title: str
    video_url: str
    mode: Literal["pdf_crisp"]
    points: list[str]
```

PDF medium/detailed:

```python
class SummarySection(BaseModel):
    title: str
    points: list[str]

class PdfStructuredSummary(BaseModel):
    channel_name: str
    video_title: str
    video_url: str
    mode: Literal["pdf_medium", "pdf_detailed"]
    sections: list[SummarySection]
    key_takeaways: list[str]
```

### 13.4 Add Practical Validation Rules

Use Pydantic validators or normal Python checks after model validation.

| Mode | Rule |
|------|------|
| `text_crisp` | 3 to 10 points |
| `text_short` | 8 to 15 points |
| `pdf_crisp` | 5 to 10 points |
| `pdf_medium` | 2 to 5 sections, 2 to 4 takeaways |
| `pdf_detailed` | 3 to 7 sections, 3 to 5 takeaways |

Do not make validation so strict that a useful summary fails for harmless wording differences. The goal is to catch malformed output, not punish style.

### 13.5 Retry Pattern

`run_with_retry()` should:

1. Call `generate_once(feedback=None)`.
2. If output validation fails, capture the exception message.
3. Call `generate_once(feedback="previous error message")`.
4. Retry up to 3 attempts.
5. Raise the final error if all attempts fail.

The summariser will pass feedback into the next LLM prompt like this:

```text
PREVIOUS ATTEMPT FAILED:
The JSON was invalid because: ...

Return corrected JSON only.
```

Keep this retry loop focused on fixing malformed model output:

- invalid JSON
- markdown fences around JSON
- missing required fields
- wrong mode
- incorrect point/section counts

Do not spend all validator retries on obvious provider availability problems such as rate limits, exhausted quota, invalid API keys, or provider outages. Those errors should bubble up to the summariser so provider fallback can happen.

### 13.6 Unit Tests

Create:

```text
tests/test_output_validator.py
```

Test:

- valid text summary passes
- markdown fenced JSON passes
- missing `points` fails
- wrong mode fails
- invalid JSON fails
- too many `text_crisp` points fails

Run:

```powershell
pytest tests/test_output_validator.py
```

---

## 14. Summariser Orchestrator

Update:

```text
engine/summariser.py
```

### 14.0 Implementation Slices and Checkpoints

Implement the summariser orchestrator in small slices. Stop at each checkpoint and verify the slice before adding the next behavior. This prevents provider fallback, validation retry, PDF rendering, and database saving from being debugged all at once.

#### Slice 1: Public Contract and Local Result Object

Build only the public data structures and a placeholder orchestration shell:

- add `LlmProviderConfig`
- add `SummaryResult`
- add `summarise_youtube_url(...)` with the final public signature
- add internal helper boundaries, even if they are thin wrappers at first:
  - `_fetch_transcript_and_metadata(...)`
  - `_build_prompt(...)`
  - `_build_provider_chain(...)`
  - `_build_llm(...)`
  - `_invoke_llm(...)`
  - `_validate_output(...)`
  - `_render_pdf_if_needed(...)`
  - `_save_summary_output(...)`

Checkpoint:

- `python -m pytest tests/test_summariser.py -q` can import `engine.summariser`
- a test can instantiate `LlmProviderConfig` and `SummaryResult`
- no real YouTube, Supabase, Gemini, or Groq calls happen during import

#### Slice 2: Single-Provider Happy Path for Text Modes

Implement the smallest useful pipeline:

1. fetch transcript and metadata through `_fetch_transcript_and_metadata`
2. build the prompt through `_build_prompt`
3. build one provider from the primary `provider`, `api_key`, and `model_name`
4. invoke the fake or real LLM once
5. validate JSON once
6. return `SummaryResult`

Do not add fallback, validator retry, PDF rendering, or Supabase saving yet.

Checkpoint:

- `primary provider succeeds` test passes with a fake LLM returning valid JSON
- `result.provider_used` is the primary provider
- `result.fallback_attempted is False`
- `result.pdf_path is None` for text modes
- no Supabase save function is called

#### Slice 3: Same-Provider Validation Retry

Add malformed-output retry on the same provider. The summariser owns the retry loop and the validator owns validation.

Rules:

- validate every LLM attempt immediately
- on `ValueError`, append feedback to the next prompt
- retry only up to `VALIDATOR_MAX_ATTEMPTS`
- raise `ValidatorRetryExhausted` after the final failed validation
- do not try another provider for malformed JSON or schema mismatch

Checkpoint:

- `malformed JSON then repaired` passes
- the same fake LLM is invoked twice
- the second prompt contains `PREVIOUS ATTEMPT FAILED:`
- the second prompt contains the first validation error
- `malformed JSON exhausted` raises `ValidatorRetryExhausted`
- fallback is not attempted for validation failures

#### Slice 4: Provider Error Classification

Implement `engine/llm_errors.py` before wiring fallback into the summariser.

Add:

- `LlmProviderError`
- `RateLimitError`
- `QuotaExhaustedError`
- `ProviderTemporaryError`
- `InvalidApiKeyError`
- `SummaryProviderFallbackError`
- `classify_llm_exception(...)`
- `is_fallback_eligible(...)`

Checkpoint:

- `python -m pytest tests/test_llm_errors.py -q` passes
- markers for `429`, `rate limit`, `quota`, `resource exhausted`, `timeout`, `503`, `502`, `500`, `401`, `403`, `invalid api key`, and `unauthorized` classify as expected
- validation, PDF, and database errors are not treated as fallback-eligible provider availability errors

#### Slice 5: Provider Chain and Fallback

Wire provider fallback into the outer summariser flow. Keep it separate from validation retry.

Rules:

- build `provider_chain` from the primary provider plus `fallback_providers`
- fallback only for classified provider availability/config errors
- invalid API key fails immediately when no fallback providers were explicitly supplied
- invalid API key can try the next provider when fallback providers were explicitly supplied
- if all providers fail with fallback-eligible errors, raise `SummaryProviderFallbackError`
- do not wrap validation, PDF, or database failures in `SummaryProviderFallbackError`

Checkpoint:

- `rate limit falls back` passes
- `timeout falls back` passes
- `no fallback configured` raises the classified provider error with provider context
- `invalid API key without fallback` fails immediately
- `invalid API key with explicit fallback` succeeds on the fallback provider
- fallback result reports the actual `provider_used`, `model_used`, `fallback_attempted=True`, and a useful `fallback_reason`

#### Slice 6: PDF Rendering After Validation

Add PDF rendering only after a provider has returned validated JSON.

Rules:

- render only when the validated output type is `pdf`
- write local PDFs under `generated_pdfs/`
- if PDF rendering fails, raise the original PDF error
- do not fallback to another provider for PDF failures
- do not save to Supabase after a PDF failure

Checkpoint:

- `python -m pytest tests/test_pdf_renderer.py tests/test_summariser.py -q` passes
- `PDF render failure` raises the original renderer exception
- fake Supabase save was not called after renderer failure
- successful PDF modes return a non-empty `pdf_path`

#### Slice 7: Optional Supabase Save

Add saving as the final step, guarded by `save_to_supabase`.

Rules:

- default behavior is local-only
- if `save_to_supabase=False`, do not require `job_id`, `user_id`, or `video_db_id`
- if `save_to_supabase=True`, require real `job_id`, `user_id`, and `video_db_id`
- `video_db_id` must be the Supabase `videos.id` UUID, not the YouTube video id
- save only after JSON validation and PDF rendering have succeeded
- if Supabase saving fails, raise the original database/client error

Checkpoint:

- `DB save failure` raises the database error after validation/rendering
- `do not save broken output` proves fake save was not called
- text-mode local run still works without Supabase IDs
- save-enabled tests fail fast when required IDs are missing

#### Slice 8: Manual CLI Proof

After unit tests pass, wire `test_summarise.py` to the final function.

Checkpoint:

- `python test_summarise.py "<youtube_url>" --mode text_crisp --provider gemini` prints validated JSON
- `python test_summarise.py "<youtube_url>" --mode text_short --provider groq` prints validated JSON
- `python test_summarise.py "<youtube_url>" --mode pdf_medium --provider gemini` creates a local PDF under `generated_pdfs/`
- failures print a friendly message and exit non-zero

### 14.1 Main Function

Focus first on a local, deterministic summarisation engine that returns a `SummaryResult`. Do not make Supabase writes part of the happy path until transcript fetching, prompt building, LLM calling, validation retry, and PDF rendering work from the command line.

This is the right Phase 2 boundary:

- text modes print validated JSON in the console
- PDF modes generate a local PDF under `generated_pdfs/`
- Supabase saving exists, but is opt-in and requires real IDs
- bot and worker code can call the same function later without rewriting the engine
- the webapp should not own summarisation logic; at most it creates jobs, displays outputs, and manages user settings

The bot will probably be the first real caller because it has the manual summarisation flow. The worker in Phase 5 will become the durable background caller. The webapp can reuse saved outputs, but it should not directly know how provider fallback, retries, PDF rendering, or transcript fetching work.

Expose:

```python
@dataclass
class LlmProviderConfig:
    provider: str
    api_key: str
    model_name: str | None = None
```

Main function:

```python
def summarise_youtube_url(
    url: str,
    mode_key: str,
    provider: str,
    api_key: str,
    model_name: str | None = None,
    fallback_providers: list[LlmProviderConfig] | None = None,
    custom_prompt_text: str | None = None,
    job_id: str | None = None,
    user_id: str | None = None,
    video_db_id: str | None = None,
    save_to_supabase: bool = False,
) -> SummaryResult:
    ...
```

The `provider` and `api_key` arguments are the primary provider. `fallback_providers` is optional. If omitted, Phase 2 behaves like a single-provider pipeline.

Return:

```python
@dataclass
class SummaryResult:
    mode_key: str
    output_type: str
    provider_used: str
    model_used: str
    output_json: dict
    pdf_path: str | None
    transcript_word_count: int
    prompt_template_version: int
    fallback_attempted: bool = False
    fallback_reason: str | None = None
```

Implementation note: `video_db_id` is the Supabase `videos.id` UUID. It is different from the YouTube video id. If `save_to_supabase=True`, require `job_id`, `user_id`, and `video_db_id`. Do not insert the YouTube id into UUID columns.

Keep the function dependency-injection friendly for tests. You do not need to expose every test hook in the public signature, but the implementation should isolate these boundaries behind small helper functions that tests can monkeypatch:

- transcript fetching
- prompt building
- LLM factory
- LLM invocation
- output validation
- PDF rendering
- Supabase saving

### 14.2 Orchestration Order

The function should do this in order:

1. Fetch transcript and metadata.
2. Build prompt from Supabase.
3. Build a provider chain from the primary provider plus any `fallback_providers`.
4. For each provider config in order:
   - Build the LangChain LLM using `build_llm(provider, api_key, model_name)`.
   - Call the LLM with the final prompt.
   - Validate the returned JSON.
   - Retry malformed output with feedback up to the validator retry limit.
   - If the provider hits a rate limit or temporary provider failure, try the next provider if one exists.
5. Render PDF if output type is `pdf`.
6. Optionally save output to Supabase.
7. Return `SummaryResult` with the actual `provider_used` and `model_used`.

Recommended internal shape:

```python
provider_chain = [
    LlmProviderConfig(provider=provider, api_key=api_key, model_name=model_name),
    *(fallback_providers or []),
]

for index, provider_config in enumerate(provider_chain):
    try:
        return _run_provider_attempt(...)
    except LlmProviderError as exc:
        classified = classify_llm_exception(exc)
        if should_try_next_provider(classified, index, provider_chain):
            continue
        raise
```

Inside `_run_provider_attempt()`, keep validation retry on the same provider:

1. Build `llm = build_llm(...)`.
2. Invoke the LLM with the normal prompt.
3. Validate the raw output.
4. If validation fails, retry the same provider with feedback.
5. Stop after the validator retry limit.
6. If validation succeeds, return the validated JSON to the outer pipeline.

This separation is important: provider fallback and malformed-output retry are different mechanisms. A bad JSON response should not automatically spend another provider's quota.

Fallback should be attempted only for provider/service availability failures, such as:

- rate limit / HTTP 429
- quota temporarily exhausted
- provider timeout
- temporary provider outage

Fallback should not be used for:

- invalid JSON that can be repaired with feedback
- Pydantic validation errors after retries are exhausted
- wrong output schema caused by a bad prompt
- PDF rendering failures
- database save failures
- invalid API key, unless a fallback provider was explicitly configured and should still be tried

Invalid API key handling in Phase 2:

- If there is no fallback provider, fail immediately with `InvalidApiKeyError`.
- If fallback providers were explicitly passed, it is acceptable to try the next provider because the caller intentionally supplied alternatives.
- Still mark the fallback reason as an auth/config failure so the bot or worker can tell the user which provider key failed later.

If all providers fail due to fallback-eligible provider errors, raise `SummaryProviderFallbackError` with:

- attempted provider names
- final provider name
- final classified error type
- final error message
- whether the failure is probably retryable later

Do not wrap validation failures, PDF failures, or database failures in `SummaryProviderFallbackError`.

### 14.3 LangChain Message Format

Use:

```python
from langchain_core.messages import HumanMessage
```

Call:

```python
response = llm.invoke([HumanMessage(content=final_prompt)])
```

Read:

```python
raw_text = str(response.content)
```

### 14.4 Feedback on Same-Provider Retry

When retry feedback exists, append it after the normal prompt:

```text
PREVIOUS ATTEMPT FAILED:
...

Fix the issue and return only valid JSON in the required schema.
```

This gives the model a specific correction target instead of asking it to guess.

The retry loop should be owned by the summariser, while the validator owns validation. Use a simple flow:

```python
last_validation_error = None

for attempt in range(1, VALIDATOR_MAX_ATTEMPTS + 1):
    raw_text = invoke_llm(final_prompt, feedback=last_validation_error)

    try:
        return validate_summary_output(raw_text, mode_key)
    except ValueError as exc:
        last_validation_error = str(exc)

raise ValidatorRetryExhausted(...)
```

This fixes an easy mistake: do not return raw LLM text from `run_with_retry()` and validate only once after the retry loop. Each attempt must call the model, validate, and either return validated JSON or produce feedback for the next attempt.

### 14.5 Basic Error Classification

Create lightweight provider error classification in the summariser or a small helper module such as:

```text
engine/llm_errors.py
```

Recommended error classes:

```python
class LlmProviderError(Exception): ...
class RateLimitError(LlmProviderError): ...
class QuotaExhaustedError(RateLimitError): ...
class ProviderTemporaryError(LlmProviderError): ...
class InvalidApiKeyError(LlmProviderError): ...
class SummaryProviderFallbackError(LlmProviderError): ...
```

Recommended helper functions:

```python
def classify_llm_exception(exc: Exception) -> LlmProviderError:
    ...

def is_fallback_eligible(exc: Exception, fallback_was_explicit: bool = False) -> bool:
    ...
```

For Phase 2, the classifier can be practical and text/status based. Detect common markers such as:

```text
429
rate limit
quota
resource exhausted
timeout
temporarily unavailable
401
403
invalid api key
unauthorized
```

Use this classification to decide whether to try the next provider or fail immediately. Keep it conservative: fallback is for availability problems, not for bad summaries.

Suggested classification rules:

| Marker | Error class | Fallback? |
|--------|-------------|-----------|
| `429`, `rate limit` | `RateLimitError` | Yes |
| `quota`, `resource exhausted` | `QuotaExhaustedError` | Yes |
| `timeout`, `timed out` | `ProviderTemporaryError` | Yes |
| `temporarily unavailable`, `503`, `502`, `500` | `ProviderTemporaryError` | Yes |
| `401`, `403`, `invalid api key`, `unauthorized` | `InvalidApiKeyError` | Only if fallback providers were explicitly configured |
| validation/schema/bad JSON errors | normal validation exception | No |
| PDF/database errors | original exception | No |

Prefer checking structured attributes first when they exist, then fallback to text matching:

```python
status_code = getattr(exc, "status_code", None) or getattr(exc, "status", None)
message = str(exc).lower()
```

### 14.6 Optional Provider Fallback Example

Example call:

```python
result = summarise_youtube_url(
    url=url,
    mode_key="text_crisp",
    provider="gemini",
    api_key=settings.GEMINI_API_KEY,
    fallback_providers=[
        LlmProviderConfig(
            provider="groq",
            api_key=settings.GROQ_API_KEY,
        ),
    ],
)
```

If Gemini is rate-limited and Groq succeeds, the result should report:

```python
result.provider_used == "groq"
result.model_used == "llama-3.1-8b-instant"
result.fallback_attempted is True
```

Do not implement persistent cooldowns or same-provider key rotation in Phase 2. Those belong in the later BYOK/provider-routing layer.

### 14.7 Do Not Save Broken Output

Only write to Supabase after:

- JSON parses
- Pydantic validation passes
- PDF rendering succeeds for PDF modes

Bad output should fail the job, not pollute the database.

This means the write order is:

1. Get transcript and metadata.
2. Build prompt.
3. Generate output through primary/fallback provider chain.
4. Validate JSON and business rules.
5. Render PDF if `output_type == "pdf"`.
6. Save to Supabase only if every previous step succeeded.
7. Return `SummaryResult`.

If Supabase saving fails after everything else succeeded, raise the database error. Do not silently return success, because the future worker needs to know the durable save failed. The caller can decide whether to retry the job.

### 14.8 Summariser Unit Testing Strategy

Create:

```text
tests/test_summariser.py
tests/test_llm_errors.py
```

Do not call real YouTube, Supabase, Gemini, or Groq in these tests. Use fake objects and monkeypatching.

Use a fake LLM:

```python
class FakeResponse:
    def __init__(self, content: str):
        self.content = content


class FakeLlm:
    def __init__(self, outputs):
        self.outputs = list(outputs)
        self.prompts = []

    def invoke(self, messages):
        self.prompts.append(messages[0].content)
        next_output = self.outputs.pop(0)
        if isinstance(next_output, Exception):
            raise next_output
        return FakeResponse(next_output)
```

Core summariser tests:

| Test | Setup | Expected |
|------|-------|----------|
| primary provider succeeds | fake LLM returns valid JSON | `provider_used` is primary, no fallback |
| rate limit falls back | primary fake raises `RateLimitError`, fallback returns valid JSON | `provider_used` is fallback, `fallback_attempted=True` |
| timeout falls back | primary raises timeout-like exception | fallback provider is tried |
| no fallback configured | primary raises `RateLimitError` | error is raised with provider context |
| invalid API key without fallback | primary raises invalid-key error | fail immediately |
| invalid API key with explicit fallback | primary raises invalid-key error, fallback succeeds | fallback succeeds and reason mentions auth/config |
| malformed JSON then repaired | same fake provider returns bad JSON, then valid JSON | same provider invoked twice, no fallback |
| malformed JSON exhausted | same fake provider returns bad JSON every time | `ValidatorRetryExhausted`, no fallback |
| schema mismatch exhausted | output has wrong mode/key after retries | validation error, no fallback |
| PDF render failure | valid PDF JSON, fake renderer raises | original PDF error, no fallback, no Supabase save |
| DB save failure | valid output, fake save raises | DB error raised after validation/rendering |
| do not save broken output | validator fails | fake save function was not called |

For the retry-feedback test, assert the second prompt contains:

```text
PREVIOUS ATTEMPT FAILED:
```

and contains the validation error from the first attempt.

---

## 15. PDF Renderer

Update:

```text
engine/pdf_renderer.py
```

### 15.1 What This Module Must Do

Expose:

```python
def render_summary_pdf(output_json: dict, output_dir: str = "generated_pdfs") -> str:
    ...
```

It should:

- create `generated_pdfs/` if missing
- generate a safe filename
- render title, channel name, and video URL
- render points for `pdf_crisp`
- render sections and key takeaways for `pdf_medium` and `pdf_detailed`
- return the local PDF path

The renderer should receive already-validated JSON. Do not make it responsible for schema validation. It may defensively handle missing optional values, but if a required field is missing that is a validator bug or caller bug.

Filename rules:

- build from `video_title` and `mode`
- lowercase
- replace spaces with hyphens
- remove path separators and unsafe characters
- limit length so Windows paths stay practical
- append a short hash if needed to avoid collisions

### 15.2 Recommended Library

Use:

```python
reportlab
```

Keep the first version simple:

- page title
- subtitle metadata
- section headings
- bullet points
- page numbers optional

Do not spend Phase 2 over-designing PDFs. The important thing is that structured output turns into a readable document.

### 15.3 PDF Output Is Local in Phase 2

In Phase 2, `pdf_path` can be a local path:

```text
generated_pdfs/video-title-pdf-medium.pdf
```

Later, in Phase 5 or Phase 6, you can move PDFs to:

- Supabase Storage
- Render disk
- another object storage provider

For now, local PDF generation is enough to prove the pipeline works.

### 15.4 PDF Renderer Tests

Create:

```text
tests/test_pdf_renderer.py
```

Use `tmp_path` so tests do not write into the real `generated_pdfs/` folder.

Test cases:

| Test | Input | Expected |
|------|-------|----------|
| creates output directory | valid `pdf_crisp` JSON and missing temp dir | directory and PDF file exist |
| safe filename | title contains slashes, punctuation, long text | returned path stays inside output dir |
| pdf_crisp renders | valid points list | non-empty `.pdf` file |
| pdf_medium renders | sections and key takeaways | non-empty `.pdf` file |
| pdf_detailed renders | more sections and takeaways | non-empty `.pdf` file |

Do not snapshot exact PDF bytes. ReportLab metadata can vary. Assert practical properties:

- path ends with `.pdf`
- file exists
- file size is greater than zero
- first bytes start with `%PDF`

---

## 16. Supabase Output Saving

Phase 2 should support saving validated outputs, but treat it as optional and second priority. Build the local engine first.

Recommended order:

1. Implement local summarisation and JSON return.
2. Implement local PDF rendering.
3. Implement fallback/error utilities.
4. Add unit tests with fake LLMs and fake storage.
5. Only then add guarded Supabase saving.

This keeps the system easy to glue into the bot later. The bot should be able to call:

```python
result = summarise_youtube_url(
    url=url,
    mode_key=mode_key,
    provider=user_provider,
    api_key=decrypted_user_key,
    fallback_providers=optional_fallbacks,
    save_to_supabase=False,
)
```

In Phase 5, the worker can call the same function with real job/user/video IDs and `save_to_supabase=True`.

### 16.1 Why Save Outputs in Phase 2

Saving outputs proves that:

- the schema supports generated summaries
- `summary_outputs.output_json` works
- cache keys can be used later
- Phase 5 workers can reuse this pipeline

### 16.2 Manual Job Creation

For manual testing, create helper functions in `engine/summariser.py` or a small `engine/storage.py` later.

Recommended functions:

```python
def create_manual_summary_job(...):
    ...

def save_summary_output(...):
    ...
```

Phase 2 does not need a polished storage abstraction. Keep it simple until the worker phase.

Recommended signatures:

```python
def create_input_fingerprint(
    youtube_video_id: str,
    mode_key: str,
    prompt_template_version: int,
    custom_prompt_text: str | None = None,
) -> str:
    ...


def save_summary_output(
    *,
    job_id: str,
    user_id: str,
    video_db_id: str,
    mode_key: str,
    custom_prompt_text: str | None,
    prompt_template_version: int,
    input_fingerprint: str,
    output_json: dict,
    pdf_path: str | None,
    model_used: str,
    provider_used: str,
) -> None:
    ...
```

Put these in `engine/summariser.py` for now or in `engine/storage.py` if the summariser file starts getting crowded. Do not build a large repository layer in Phase 2.

### 16.3 Input Fingerprint

Create a deterministic fingerprint from:

- YouTube video id
- mode key
- prompt template version
- custom prompt text, if present

Recommended:

```python
hashlib.sha256(raw_string.encode("utf-8")).hexdigest()
```

This fingerprint lets you avoid regenerating the same summary later.

Use a stable separator and include an empty string for missing custom prompts:

```python
raw = "|".join([
    youtube_video_id,
    mode_key,
    str(prompt_template_version),
    custom_prompt_text or "",
])
```

Use the YouTube video id in the fingerprint, not the Supabase UUID. The same video should hash the same way across environments.

### 16.4 Save to `summary_outputs`

Insert:

```text
job_id
user_id
video_id
mode_key
custom_prompt_text
prompt_template_version
input_fingerprint
output_json
pdf_path
model_used
provider_used
```

Only do this when you have real IDs from Supabase. For simple local testing without users/jobs, keep `save_to_supabase=False`.

Also insert `custom_prompt_id` later if the job has one. It can be omitted in the first local version if the summariser only receives `custom_prompt_text`.

Before saving, enforce:

```python
if save_to_supabase and not (job_id and user_id and video_db_id):
    raise ValueError("save_to_supabase=True requires job_id, user_id, and video_db_id")
```

### 16.5 Do Not Fake Production User IDs

If you do not yet have a real Supabase Auth user:

- do not invent random `user_id` values
- do not force database inserts
- run the pipeline locally without saving

The script can still fully prove transcript fetching, prompting, LLM calling, JSON validation, and PDF rendering.

### 16.6 Supabase Saving Tests

Unit-test the storage behavior without hitting Supabase:

| Test | Setup | Expected |
|------|-------|----------|
| fingerprint stable | same inputs twice | same hash |
| fingerprint changes with prompt | different custom prompt | different hash |
| fingerprint ignores Supabase UUID | same YouTube id and mode | same hash even if DB id differs |
| save requires IDs | `save_to_supabase=True` with missing `video_db_id` | `ValueError` |
| save called after validation | fake validator succeeds | fake insert called once |
| no save after validation failure | fake validator raises | fake insert not called |
| no save after PDF failure | fake renderer raises | fake insert not called |

Integration testing against real Supabase can wait until manual summarisation works. When you do test it, use a real `summary_jobs` row and real `videos.id`; do not invent UUIDs by hand.

---

## 17. Manual Test Script

Create:

```text
test_summarise.py
```

### 17.1 Command Format

Target command:

```powershell
python test_summarise.py "https://www.youtube.com/watch?v=VIDEO_ID" --mode pdf_medium --provider gemini
```

Optional:

```powershell
python test_summarise.py "https://youtu.be/VIDEO_ID" --mode text_crisp --provider groq
python test_summarise.py "https://youtu.be/VIDEO_ID" --mode pdf_detailed --provider gemini --custom-prompt "Focus on startup advice"
```

### 17.2 Script Responsibilities

The script should:

1. Parse arguments with `argparse`.
2. Pick the correct dev API key from `.env`.
3. Call `summarise_youtube_url()`.
4. Print validated JSON nicely.
5. Print the PDF path if one was created.
6. Exit with a non-zero code if summarisation fails.

### 17.3 Provider Key Selection

Use:

```python
if provider == "gemini":
    api_key = settings.GEMINI_API_KEY
elif provider == "groq":
    api_key = settings.GROQ_API_KEY
else:
    raise ValueError(...)
```

If the key is missing, print a clear message:

```text
GEMINI_API_KEY is missing from .env. Add it before testing provider=gemini.
```

### 17.4 Test Every Mode

Run:

```powershell
python test_summarise.py "https://www.youtube.com/watch?v=VIDEO_ID" --mode text_crisp --provider gemini
python test_summarise.py "https://www.youtube.com/watch?v=VIDEO_ID" --mode text_short --provider gemini
python test_summarise.py "https://www.youtube.com/watch?v=VIDEO_ID" --mode pdf_crisp --provider gemini
python test_summarise.py "https://www.youtube.com/watch?v=VIDEO_ID" --mode pdf_medium --provider gemini
python test_summarise.py "https://www.youtube.com/watch?v=VIDEO_ID" --mode pdf_detailed --provider gemini
```

Then repeat at least one text mode and one PDF mode with Groq.

---

## 18. Summary Worker Stub

Update:

```text
workers/summary_worker.py
```

In Phase 2, this should be a stub that documents the future worker flow. Do not build the full background worker yet.

### 18.1 What the Stub Should Do

It can contain:

```python
def process_one_pending_job():
    """
    Phase 5 implementation:
    1. Fetch one pending summary_jobs row.
    2. Mark it processing.
    3. Fetch transcript for the video.
    4. Decrypt the user's provider API key.
    5. Call engine.summariser.summarise_youtube_url().
    6. Save summary_outputs row.
    7. Mark job completed.
    8. Create delivery_jobs row.
    """
    raise NotImplementedError("Implemented in Phase 5")
```

### 18.2 Why Stub It Now

This helps future you see exactly how Phase 2 connects to Phase 5 without mixing manual pipeline work with background scheduling too early.

---

## 19. Testing Plan

Testing happens in layers. Do not jump directly to a long YouTube video.

### 19.1 Layer 1 - Static Validator Tests

Run:

```powershell
pytest tests/test_output_validator.py
```

This should not call YouTube, Supabase, Gemini, or Groq.

### 19.2 Layer 2 - Supabase Prompt Loading

Run:

```powershell
python -m tests.test_db_connection
```

Then manually test `build_prompt()` with one real video.

### 19.3 Layer 3 - Transcript Fetching

Test three URL shapes:

```text
https://www.youtube.com/watch?v=VIDEO_ID
https://youtu.be/VIDEO_ID
https://www.youtube.com/live/VIDEO_ID
```

At least one should be a normal public video with English captions.

### 19.4 Layer 4 - One Small LLM Test

Start with:

```powershell
python test_summarise.py "https://www.youtube.com/watch?v=VIDEO_ID" --mode text_crisp --provider gemini
```

Use a short video first. A 5-minute video is ideal.

### 19.5 Layer 5 - PDF Rendering

Run:

```powershell
python test_summarise.py "https://www.youtube.com/watch?v=VIDEO_ID" --mode pdf_medium --provider gemini
```

Confirm:

- a PDF file appears in `generated_pdfs/`
- it opens correctly
- headings and bullets are readable

### 19.6 Layer 6 - Retry Behavior

Test retry behavior with fake LLM outputs first. Do not change Supabase prompts just to trigger failures.

Confirm:

- the first validation error is captured
- the retry includes feedback
- final failure message is clear if all attempts fail
- fallback is not attempted for validation failures

Recommended unit tests:

```powershell
pytest tests/test_output_validator.py
pytest tests/test_summariser.py
```

Use a fake LLM that returns:

1. invalid JSON on attempt 1
2. valid JSON on attempt 2

Assert:

- the same provider is used for both attempts
- the second prompt includes `PREVIOUS ATTEMPT FAILED:`
- the final result contains validated JSON

Then add an exhausted retry test where every fake output is invalid and assert `ValidatorRetryExhausted`.

### 19.7 Layer 7 - Provider Fallback Behavior

Test fallback with fake LLMs and fake exceptions. Do not wait for a real provider to rate-limit you.

Run:

```powershell
pytest tests/test_llm_errors.py
pytest tests/test_summariser.py
```

Required fallback scenarios:

| Scenario | Expected |
|----------|----------|
| primary raises rate limit, fallback succeeds | result uses fallback provider |
| primary raises quota exhausted, fallback succeeds | result uses fallback provider |
| primary raises timeout, fallback succeeds | result uses fallback provider |
| primary raises temporary outage, fallback succeeds | result uses fallback provider |
| primary raises invalid API key, no fallback configured | fail immediately |
| primary raises invalid API key, explicit fallback configured | fallback may be tried |
| primary returns bad JSON repeatedly | no fallback, validation failure |
| fallback provider also fails | raise `SummaryProviderFallbackError` with attempted providers |

### 19.8 Layer 8 - Local PDF Renderer Tests

Run:

```powershell
pytest tests/test_pdf_renderer.py
```

Use `tmp_path` and validated sample JSON. Confirm local PDF generation without calling the summariser or LLM.

### 19.9 Layer 9 - Optional Supabase Save Test

Only after the local manual script works, test `save_to_supabase=True` with real IDs:

- real `summary_jobs.id`
- real `users.id`
- real `videos.id`

Do not invent fake production IDs. For normal manual testing, keep `save_to_supabase=False`.

---

## 20. Error Handling Rules

Use clear exceptions. Do not silently return `None` from core pipeline functions.

| Situation | Raise |
|-----------|-------|
| Invalid YouTube URL | `ValueError` |
| No transcript exists | `ValueError` |
| YouTube transcript API failure | `ConnectionError` or `RuntimeError` |
| Unknown mode key | `ValueError` |
| Missing API key | `ValueError` |
| LLM returns invalid JSON after retries | `ValidatorRetryExhausted` |
| LLM rate limit | `RateLimitError`, or fallback if configured |
| LLM quota temporarily exhausted | `QuotaExhaustedError`, or fallback if configured |
| LLM provider timeout/outage | `ProviderTemporaryError`, or fallback if configured |
| Invalid API key | `InvalidApiKeyError`, unless explicit fallback is configured |
| All fallback providers fail | `SummaryProviderFallbackError` |
| LLM returns wrong schema after retries | `ValidatorRetryExhausted` |
| PDF rendering fails | `RuntimeError` |
| Supabase save fails | original database/client exception |

The manual script should catch these and print a friendly message. The engine should raise them so workers can mark jobs as failed later.

Retryability guidance for future bot/worker behavior:

| Error type | Retry later? |
|------------|--------------|
| rate limit/quota/timeout/temporary outage | Yes |
| invalid API key | No, ask user to update key |
| validation retry exhausted | No, prompt/schema bug or model behavior issue |
| PDF rendering failure | No, code/data bug |
| database save failure | Yes, if database is temporarily unavailable |

---

## 21. Phase 2 File-by-File Implementation Order

Follow this order and stop at each checkpoint before moving on.

### 21.1 Foundation Checkpoint

1. Update `.gitignore`.
2. Create or verify `engine/transcript_fetcher.py`.
3. Create or verify `engine/prompt_builder.py`.
4. Create or verify `engine/llm_client.py`.

Checkpoint:

- transcript fetching can be tested independently
- prompt building can load an active prompt template
- LLM client construction is isolated behind `build_llm(...)`
- no summariser orchestration logic has to know provider-specific client details

### 21.2 Validator Checkpoint

1. Create or verify `engine/output_validator.py`.
2. Create or update `tests/test_output_validator.py`.
3. Confirm all five modes validate independently.

Checkpoint:

- `python -m pytest tests/test_output_validator.py -q` passes
- bad JSON, wrong mode keys, and schema mismatches fail before any PDF or database work exists

### 21.3 Error Classification Checkpoint

1. Create or verify `engine/llm_errors.py`.
2. Create or update `tests/test_llm_errors.py`.
3. Confirm provider availability/config errors are classified separately from validation, PDF, and database errors.

Checkpoint:

- `python -m pytest tests/test_llm_errors.py -q` passes
- rate limit, quota, timeout, temporary outage, and invalid-key cases classify as expected

### 21.4 PDF Checkpoint

1. Update `engine/pdf_renderer.py`.
2. Create or update `tests/test_pdf_renderer.py`.

Checkpoint:

- `python -m pytest tests/test_pdf_renderer.py -q` passes
- PDFs are written only to the requested local output directory
- generated files are non-empty and use safe filenames

### 21.5 Summariser Checkpoint A: Public Contract and Single Provider

1. Update `engine/summariser.py` with `LlmProviderConfig`, `SummaryResult`, and the final `summarise_youtube_url(...)` signature.
2. Create or update `tests/test_summariser.py` with fake LLMs and monkeypatched helper boundaries.
3. Implement the text-mode single-provider happy path only.

Checkpoint:

- `python -m pytest tests/test_summariser.py -q` passes for the primary-provider happy path
- no fallback, PDF rendering, or Supabase saving is active yet

### 21.6 Summariser Checkpoint B: Validation Retry

1. Add same-provider malformed-output retry.
2. Add retry feedback to the next prompt.
3. Add `ValidatorRetryExhausted` handling if it is not already exposed by the validator.

Checkpoint:

- repaired malformed JSON succeeds on the same provider
- exhausted malformed JSON raises `ValidatorRetryExhausted`
- validation failures do not trigger provider fallback

### 21.7 Summariser Checkpoint C: Provider Fallback

1. Add provider-chain construction.
2. Add fallback decisions using `classify_llm_exception(...)` and `is_fallback_eligible(...)`.
3. Add `SummaryProviderFallbackError` when all fallback-eligible providers fail.

Checkpoint:

- rate limit and timeout can fall back to the next fake provider
- invalid API key fails without explicit fallback
- invalid API key can fall back when fallback providers were explicitly supplied
- validation, PDF, and database errors are not wrapped as provider fallback failures

### 21.8 Summariser Checkpoint D: PDF and Optional Save

1. Connect PDF rendering after validation.
2. Connect optional Supabase saving as the final step.
3. Require `job_id`, `user_id`, and `video_db_id` only when `save_to_supabase=True`.

Checkpoint:

- PDF render failure raises the original renderer error and does not save
- database save failure raises the original database/client error
- broken output is never saved
- successful local text and PDF modes return `SummaryResult`

### 21.9 Manual CLI Checkpoint

1. Create or update `test_summarise.py`.
2. Print validated JSON for text modes.
3. Print generated PDF path for PDF modes.
4. Exit non-zero on summarisation failure.

Checkpoint:

- `python test_summarise.py "https://www.youtube.com/watch?v=VIDEO_ID" --mode text_crisp --provider gemini` works with a real key
- `python test_summarise.py "https://www.youtube.com/watch?v=VIDEO_ID" --mode pdf_medium --provider gemini` creates a PDF under `generated_pdfs/`
- at least one mode is manually tested with Gemini
- at least one mode is manually tested with Groq

### 21.10 Worker Stub and Cleanup Checkpoint

1. Update `workers/summary_worker.py` with a Phase 5 stub.
2. Delete old active-tree folders only after useful logic has been migrated.
3. Run all verification commands.

Checkpoint:

- worker stub documents that it will call `engine.summariser.summarise_youtube_url(...)`
- no active imports remain from old 2.2 modules
- full targeted Phase 2 test suite passes

Why this order:

- transcript and prompt building are testable before LLM calls
- validation is testable without spending API calls
- error classification is testable without real provider failures
- PDF rendering depends on validated JSON
- summariser becomes mostly orchestration once the smaller parts work
- cleanup happens after useful old logic has been migrated

---

## 22. Phase 2 Completion Checklist

Phase 2 is complete only when every item below is checked.

**Cleanup**

- [ ] `Crispit 2.2/` kept only as local reference or ignored by git
- [ ] `legacy/` kept only as reference
- [ ] `app/services/` deleted after useful logic migrated
- [ ] `app/bot/` deleted
- [ ] `app/config/` deleted
- [ ] `app/utils/` deleted after any useful text splitting logic is moved or deferred
- [ ] `data/` deleted or ignored
- [ ] no active imports from old 2.2 modules

**Prerequisites**

- [ ] virtual environment activates
- [ ] `pip install -r requirements.txt` completed
- [ ] `python -m tests.test_crypto` passes
- [ ] `python -m db.seed` completes
- [ ] `python -m tests.test_db_connection` passes
- [ ] Flask starts with `python run.py`
- [ ] at least one dev LLM key is present in `.env`

**Engine**

- [ ] `engine/transcript_fetcher.py` fetches transcript text and metadata
- [ ] `engine/prompt_builder.py` loads active Supabase prompts
- [ ] `engine/llm_client.py` builds Gemini and Groq clients using passed API keys
- [ ] `engine/output_validator.py` validates all 5 modes
- [ ] `engine/llm_errors.py` classifies rate limit, quota, timeout, outage, and invalid-key errors
- [ ] `engine/summariser.py` runs the full local pipeline
- [ ] `engine/summariser.py` retries malformed JSON on the same provider with feedback
- [ ] `engine/summariser.py` falls back only for provider availability/config failures
- [ ] `engine/summariser.py` returns `SummaryResult` with actual provider/model used
- [ ] `engine/pdf_renderer.py` generates readable PDFs
- [ ] Supabase saving is optional and guarded by real `job_id`, `user_id`, and `video_db_id`

**Testing**

- [ ] validator unit tests pass
- [ ] error classification unit tests pass
- [ ] PDF renderer unit tests pass
- [ ] summariser unit tests pass with fake LLMs
- [ ] rate-limit fallback behavior tested without real API calls
- [ ] malformed JSON same-provider retry behavior tested
- [ ] validation failure does not trigger fallback
- [ ] PDF failure does not trigger fallback or Supabase save
- [ ] database save failure happens only after valid output and PDF rendering
- [ ] `text_crisp` works with a real YouTube URL
- [ ] `text_short` works with a real YouTube URL
- [ ] `pdf_crisp` works and creates a PDF
- [ ] `pdf_medium` works and creates a PDF
- [ ] `pdf_detailed` works and creates a PDF
- [ ] at least one mode tested with Gemini
- [ ] at least one mode tested with Groq

**Database Readiness**

- [ ] prompt templates load from Supabase
- [ ] manual output can be saved only when real `job_id`, `user_id`, and `video_db_id` exist
- [ ] no fake production IDs inserted into Supabase

---

## 23. What Comes After Phase 2

Phase 2 gives you a proven summarisation engine.

Phase 3 uses that engine inside the Telegram bot:

```text
Telegram user sends YouTube URL
        |
bot reads user mode
        |
bot fetches/decrypts user API key
        |
bot calls engine.summariser.summarise_youtube_url()
        |
bot sends text or PDF back to user
```

The important design win is that Phase 3 should not need to rewrite summarisation. It should only provide:

- user-selected mode
- YouTube URL
- decrypted user API key
- delivery method

Everything else belongs to the Phase 2 engine.

---

## 24. Recommended Phase 2 Commit

After all checks pass:

```powershell
git status
git add .
git commit -m "Phase 2: manual summarisation pipeline plan and engine implementation"
```

Before committing, review:

```powershell
git diff --stat
git diff
```

Make sure no secrets, generated PDFs, logs, or local data files are included.
