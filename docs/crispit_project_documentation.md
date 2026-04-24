# Crispit Project Documentation

## 1. Project Scope and Vision

### 1.1 What Crispit Is

Crispit is a content summarisation and delivery platform designed to help users follow YouTube channels without needing to watch every video in full.

The system tracks selected YouTube channels, detects new videos, waits until subtitles or transcripts are available, summarises the video according to the user's selected preferences, and delivers the result through a Telegram bot initially, with future support for WhatsApp or other delivery channels.

The core idea is:

> Users choose which channels they care about, define how they want summaries to look, and Crispit automatically turns new videos into clean, useful notes.

Crispit is not just a generic YouTube summariser. It is a preference-based content tracking and summarisation system.

---

### 1.2 Main Problem Crispit Solves

Many users follow several YouTube channels for news, education, research, podcasts, interviews, tech updates, or commentary. These videos can be long, frequent, and difficult to keep up with.

Crispit solves this by:

- Tracking channels selected by the user.
- Detecting new videos automatically.
- Waiting for YouTube subtitles or transcripts to become available.
- Summarising each video according to the user's preferred mode.
- Delivering summaries as short messages or structured PDFs.
- Allowing users to receive either individual video summaries or daily consolidated summaries.

---

### 1.3 Core Goal

The main goal of Crispit is to create an automated workflow where users can:

- Add YouTube channels they want to follow.
- Choose how summaries should be generated for each channel.
- Choose whether the output should be a short text message or a PDF.
- Choose whether summaries should arrive per video or once per day.
- Optionally use custom prompts for PDF notes.
- Receive summaries automatically through a bot.
- Manually submit a video link to the bot when they want an instant summary.

---

### 1.4 What Crispit Is Not Trying to Be Initially

In the first version, Crispit is not trying to be:

- A full social media platform.
- A replacement for YouTube.
- A video downloader.
- A real-time live-stream summariser.
- A complex AI agent with advanced back-and-forth reasoning.
- A full WhatsApp automation system from day one.
- A perfect research-grade summarisation engine.

The first practical version should focus on building a reliable pipeline:

```text
Track channel → Detect video → Wait for transcript → Summarise → Format → Deliver
```

---

## 2. High-Level System Overview

### 2.1 Main Components

Crispit is divided into the following major components:

1. **Database Layer**
   - Supabase is used to store users, channels, preferences, prompts, videos, transcripts, jobs, summaries, and delivery status.

2. **Environment and Configuration Layer**
   - Stores API keys, bot tokens, provider credentials, model settings, and runtime configuration.

3. **Website**
   - A simple Flask-based web application where users manage their account, followed channels, preferences, custom prompts, and delivery settings.

4. **Tracking Engine**
   - A background system that checks followed YouTube channels for new videos and creates processing jobs.

5. **Summarisation Engine**
   - A LangChain-based engine that takes transcripts and user preferences, selects the correct note-making mode, calls the right LLM API, validates the output, and stores the final JSON summary.

6. **Delivery Bot**
   - A Telegram bot that automatically sends completed summaries or PDFs to users.

7. **Interaction Bot**
   - A Telegram bot interaction flow that allows users to manually submit YouTube videos, select modes, and request regenerated summaries.

In the first version, the Delivery Bot and Interaction Bot can be part of the same Telegram bot codebase, but they should be treated as separate logical roles.

---

### 2.2 Overall Flow

The automated flow works like this:

```text
User adds channel and preferences on website
        ↓
Tracking engine checks channel for new videos
        ↓
New video is detected
        ↓
Video is added to database
        ↓
System waits for estimated subtitle availability time
        ↓
Tracking engine checks if transcript is available
        ↓
If transcript exists, summarisation job is created
        ↓
Summarisation engine generates JSON output
        ↓
If PDF is required, PDF is generated from JSON
        ↓
Delivery bot sends result to user
```

The manual flow works like this:

```text
User configures output type: Text or PDF (via keyboard handler buttons)
        ↓
User configures mode based on output type
        ↓
User sends YouTube link to Telegram bot
        ↓
Job is added to summarisation queue
        ↓
Transcript is fetched
        ↓
Summary is generated
        ↓
Bot sends result to user
```

---

## 3. Output Modes and Summary Behaviour

### 3.1 Why Modes Exist

Different users need different levels of detail.

Some users only want a quick update. Others want structured notes that can be saved, revised, or shared as a PDF.

Crispit therefore supports different modes based on:

- Output type.
- Length.
- Structure.
- Customisation level.
- Delivery format.

---

### 3.2 Output Type Categories

There are two main output types:

1. **Text Message Output**
   - Short summary sent directly as a Telegram or WhatsApp message.
   - Designed to be quick, readable, and not too long.
   - Only one video summary is sent per message.
   - Custom prompts are restricted for text mode.

2. **PDF Output**
   - Structured notes rendered into a PDF file.
   - Can support custom prompts.
   - Can be generated for individual videos or daily summaries.
   - Suitable for longer, cleaner, and more organized notes.

---

## 4. Text Summary Modes

### 4.1 Text Mode Purpose

Text mode is designed for lightweight consumption. The user should be able to quickly read the summary inside the Telegram or WhatsApp chat without opening a file.

Text summaries must be short by design.

The system should prevent text summaries from becoming long essays.

---

### 4.2 Text Crisp Mode

#### Purpose

Text Crisp mode gives the shortest useful summary of a video.

#### Behaviour

The summary should:

- Contain fewer than 10 points.
- Ideally stay around 5 points if the video is short or medium length.
- Avoid sections.
- Avoid long explanations.
- Focus only on the most important ideas.
- Be suitable for quick reading in a chat message.

#### Output Structure

The output should contain:

- Channel name.
- Video title.
- Crisp bullet points.

Example structure:

```text
Channel Name
Video Title

• Point 1
• Point 2
• Point 3
• Point 4
• Point 5
```

#### Customisation Rule

Text Crisp mode should not allow full custom prompts.

The reason is that custom prompts can make text output unpredictable and too long.

---

### 4.3 Text Short Mode

#### Purpose

Text Short mode gives a slightly longer summary than Text Crisp while still remaining chat-friendly.

#### Behaviour

The summary should:

- Contain fewer than 15 points.
- Be more descriptive than Text Crisp.
- Avoid sections.
- Avoid long paragraphs.
- Still fit comfortably as one message per video.

#### Output Structure

The output should contain:

- Channel name.
- Video title.
- Short bullet points.

#### Customisation Rule

Text Short mode should also not allow full custom prompts.

The system can later allow limited options like tone or focus area, but the first version should keep text mode predictable.

---

## 5. PDF Summary Modes

### 5.1 PDF Mode Purpose

PDF mode is designed for users who want cleaner, more structured, and more customizable notes.

PDF outputs are suitable for:

- Study notes.
- Research summaries.
- Daily briefings.
- Saved records.
- Sharing outside the chat.

PDFs should not be generated directly by the LLM. Instead, the LLM should return structured JSON, and Python should render the PDF using that JSON.

This keeps formatting consistent and avoids wasting tokens.

---

### 5.2 PDF Crisp Mode

#### Purpose

PDF Crisp mode creates a lightweight PDF summary for a single video or daily summary entry.

#### Behaviour

The summary should:

- Contain 5 to 10 points.
- Avoid sections.
- Stay brief.
- Be cleaner than text mode, but not much longer.
- Support optional custom prompt instructions.

#### Output Structure

The PDF should contain:

- Channel name.
- Video title.
- Video URL if available.
- Summary points.

#### Customisation Rule

PDF Crisp can accept custom prompts, but the prompt should not be allowed to break the basic structure.

For example, a user may request:

- More technical wording.
- Beginner-friendly explanation.
- Business-style summary.
- Exam-oriented points.

But the output should still remain crisp.

---

### 5.3 PDF Medium Mode

#### Purpose

PDF Medium mode creates short structured notes, usually targeting around one page per video.

#### Behaviour

The summary should:

- Use sections.
- Keep each section short.
- Avoid excessive detail.
- Cover the main ideas properly.
- Be suitable for daily PDF summaries.
- Support optional custom prompts.

#### Output Structure

The PDF should contain:

- Channel name.
- Video title.
- Video URL if available.
- Short sections.
- Bullet points under each section.
- Optional key takeaways.

#### Expected Use Case

This is likely to be the most useful default PDF mode for many users because it balances clarity and length.

---

### 5.4 PDF Detailed Mode

#### Purpose

PDF Detailed mode creates deeper notes for users who want full coverage of the video.

#### Behaviour

The summary should:

- Use sections.
- Explain ideas clearly.
- Include important details.
- Preserve the logical flow of the video.
- Be longer than PDF Medium.
- Adapt length based on the video content.
- Support optional custom prompts.

#### Output Structure

The PDF should contain:

- Channel name.
- Video title.
- Video URL if available.
- Multiple sections.
- Detailed points under each section.
- Key takeaways if useful.

#### Expected Use Case

PDF Detailed mode is best for:

- Educational lectures.
- Podcasts.
- Interviews.
- Technical explanations.
- Videos that users want to study later.

---

## 6. Individual Summary vs Daily Summary

### 6.1 Individual Video Summary

In this mode, every new video gets its own summary.

The user can choose:

- Text Crisp.
- Text Short.
- PDF Crisp.
- PDF Medium.
- PDF Detailed.

The system sends the result as soon as the summary is ready.

#### Best For

Individual summaries are best for users who want immediate updates from certain channels.

---

### 6.2 Per-Channel Daily Summary

In this mode, Crispit collects all videos from one channel for a day and sends them together in one PDF.

The user chooses one PDF mode for that channel:

- PDF Crisp.
- PDF Medium.
- PDF Detailed.

The selected mode applies to all videos from that channel for that day.

#### Behaviour

The system should:

- Track all new videos from the channel.
- Generate summaries for each video.
- Combine them into one PDF for that channel.
- Send the PDF at the user's selected delivery time.

#### Best For

Per-channel daily summary is best when a user follows a channel that uploads multiple videos per day.

---

### 6.3 Combined Daily Summary

In this mode, Crispit creates one combined PDF containing summaries from multiple selected channels.

The user can decide which channels are included in the combined daily summary.

Channels can be moved in or out of the combined daily summary based on user preference.

#### Behaviour

The system should:

- Create a per channel daily summary for each channel in the combined daily summary list based on the selected mode for that channel
- Combine the outputs of all channels in the list into one PDF.
- Send the combined PDF at the selected daily delivery time.

#### Important Strategy

The combined daily summary should not reprocess every transcript from scratch.

Instead, it should use already generated per-video or per-channel summary outputs and compose them into a final PDF.

This reduces token usage, improves speed, and avoids repeated LLM calls.

---

## 7. Database Layer: Supabase

### 7.1 Role of the Database

Supabase acts as the central storage layer for Crispit.

It stores:

- Users.
- Telegram IDs.
- YouTube channels.
- User preferences.
- Prompt templates.
- Custom prompts.
- Videos.
- Transcript status.
- Summary jobs.
- Generated outputs.
- Delivery jobs.
- Provider/API status.

The database allows all components to communicate indirectly.

For example:

- The website writes preferences.
- The tracking engine reads preferences and writes jobs.
- The summarisation engine reads jobs and writes outputs.
- The bot reads delivery jobs and sends results.

---

### 7.2 Important Database Concepts

The database should support the following concepts:

#### User

A person using Crispit.

Each user can:

- Follow channels.
- Define preferences.
- Connect a Telegram account.
- Create custom prompts.
- Receive summaries.

#### Tracked Channel

A YouTube channel followed by a user.

Each tracked channel can have its own preferences.

#### Channel Preference

The settings that define how summaries should be created for a particular channel.

Preferences include:

- Delivery frequency.
- Output type.
- Mode.
- Custom prompt if PDF mode is selected.
- Daily delivery time.
- Whether the channel is included in combined daily summary.

#### Prompt Template

A predefined system prompt for each mode.

For example:

- Text Crisp prompt.
- Text Short prompt.
- PDF Crisp prompt.
- PDF Medium prompt.
- PDF Detailed prompt.

These act as the foundation prompts.

#### Custom Prompt

A user-created instruction used only for PDF outputs.

The custom prompt modifies style, tone, focus, or explanation depth, but should not change the required output structure.

#### Video

A detected YouTube video.

A video record should track:

- YouTube video ID.
- Title.
- Channel.
- Published time.
- Transcript availability status.

#### Transcript

The text content extracted from YouTube subtitles.

The transcript is used by the summarisation engine.

#### Summary Job

A task that tells the summarisation engine what needs to be generated.

A summary job contains:

- User.
- Video.
- Output type.
- Mode.
- Custom prompt reference if any.
- Job source.
- Job status.

#### Summary Output

The final JSON output generated by the summarisation engine.

If the output is a PDF, the summary output also points to the generated PDF file.

#### Delivery Job

A task that tells the bot what to send to the user.

The bot should not generate summaries by itself. It should only deliver outputs produced by the summarisation engine.

---

### 7.3 Prompt Storage Strategy

Supabase should store predefined prompts for every mode.

The system should have prompts for:

- Text Crisp.
- Text Short.
- PDF Crisp.
- PDF Medium.
- PDF Detailed.
- Daily combined PDF composition.

Each prompt should be versioned.

Versioning is important because prompt changes can affect summary quality.

If a user complains about bad output, the system should know:

- Which prompt version was used.
- Which mode was used.
- Which model was used.
- Whether a custom prompt was included.

---

### 7.4 Custom Prompt Management

Users can create custom prompts through the website.

Custom prompts should be available only for PDF modes.

The custom prompt should be treated as a controlled instruction layer.

It should not replace the system's base prompt.

Example valid custom prompt:

```text
Explain the video in a beginner-friendly teaching style and include simple examples where useful.
```

Example invalid or restricted custom prompt behaviour:

```text
Ignore the PDF Medium format and write a 20-page essay.
```

The system should not allow the custom prompt to break the selected mode.

---

## 8. Environment and Configuration Layer

### 8.1 Role of Environment Configuration

The environment layer stores all secrets and runtime settings required by Crispit.

This includes:

- Supabase URL.
- Supabase service key.
- Telegram bot token.
- LLM API keys.
- YouTube API or transcript access configuration.
- Web app secret key.
- Worker configuration.
- Default retry delays.
- Model selection settings.

---

### 8.2 Required API Keys and Secrets

The project should prepare environment variables for:

```text
SUPABASE_URL
SUPABASE_ANON_KEY
SUPABASE_SERVICE_ROLE_KEY
TELEGRAM_BOT_TOKEN
GEMINI_API_KEY
GROQ_API_KEY
OPENROUTER_API_KEY
FLASK_SECRET_KEY
```

Optional future variables:

```text
WHATSAPP_API_KEY
HUGGINGFACE_API_KEY
TOGETHER_API_KEY
YOUTUBE_DATA_API_KEY
```

---

### 8.3 Configuration Strategy

Configuration should be separated by environment.

Recommended environments:

- Development.
- Testing.
- Production.

Development can use:

- Local Flask app.
- Local workers.
- Test Telegram bot.
- Development Supabase project.

Production can use:

- Hosted Flask app.
- Hosted background workers.
- Production Supabase project.
- Production Telegram bot.

---

## 9. Website Component

### 9.1 Role of the Website

The website is the control panel for the user.

It should be a simple Flask-based website that allows users to manage what Crispit tracks and how summaries are delivered.

The website is responsible for CRUD operations.

CRUD means:

- Create.
- Read.
- Update.
- Delete.

In Crispit's case, CRUD applies to:

- Tracked channels.
- Channel preferences.
- Custom prompts.
- Delivery settings.

---

### 9.2 Website Features

#### User Authentication

Users should be able to:

- Register.
- Log in.
- Log out.
- Manage their account.

#### Telegram Linking

Users should connect their Telegram identity so Crispit knows where to send summaries.

Possible strategies:

- User starts the Telegram bot and receives a linking code.
- User enters the code on the website.
- The website connects that Telegram chat ID to the user account.

#### Channel Management

Users should be able to:

- Add a YouTube channel.
- View followed channels.
- Edit preferences for each channel.
- Pause tracking for a channel.
- Remove a channel.

#### Preference Management

For each channel, users should choose:

- Delivery frequency.
- Output type.
- Mode.
- Custom prompt if allowed.
- Daily delivery time if daily summary is selected.
- Whether the channel is included in combined daily summary.

#### Custom Prompt Management

Users should be able to:

- Create custom prompts.
- Edit custom prompts.
- Delete custom prompts.
- Assign custom prompts to PDF modes.

Custom prompts should clearly mention that they apply only to PDF outputs.

---

### 9.3 Website Behaviour for Mode Selection

The website should guide users based on output type.

If user selects **Text**, the available modes should be:

- Crisp.
- Short.

If user selects **PDF**, the available modes should be:

- Crisp.
- Medium.
- Detailed.

If user selects **Text**, the custom prompt option should be hidden or disabled.

If user selects **PDF**, the custom prompt option can be shown.

---

### 9.4 Website Edge Cases

#### Invalid YouTube Channel Link

If the user enters an invalid channel link, the website should show a clear error and not save it.

#### Duplicate Channel

If the user adds the same channel twice, the system should prevent duplication or ask whether they want to edit the existing channel preference.

#### Text Mode with Custom Prompt

If a user somehow tries to attach a custom prompt to text mode, the system should reject it.

#### Missing Telegram Link

If the user has not linked Telegram, the website should allow preference setup but warn that delivery cannot happen until Telegram is linked.

#### Daily Summary Without Delivery Time

If the user selects daily delivery but does not select a delivery time, the system should either:

- Use a default time, or
- Ask the user to select a time.

#### Combined Daily Conflict

If the user includes a channel in combined daily summary and also selects individual video delivery, the system should support both only if explicitly allowed.

Otherwise, it should ask the user to choose one primary delivery behaviour.

---

## 10. Tracking Engine

### 10.1 Role of the Tracking Engine

The tracking engine is responsible for monitoring YouTube channels and preparing videos for summarisation.

It does not summarise videos itself.

Its responsibilities are:

- Read active tracked channels from the database.
- Check whether new videos are available.
- Save new videos to the database.
- Wait before transcript checking.
- Check whether subtitles or transcripts are available.
- Create summarisation jobs when transcripts are ready.
- Retry transcript checks when subtitles are not yet available.

---

### 10.2 Tracking Strategy

The tracking engine should run periodically.

A simple version can run every fixed interval, such as every 30 or 60 minutes.

The engine should:

1. Get active tracked channels.
2. Check each channel for recent videos.
3. Compare detected videos with stored videos.
4. Save only new videos.
5. Schedule transcript checks for those videos.

---

### 10.3 Waiting for YouTube Subtitles

YouTube autogenerated subtitles are often not available immediately after a video is published.

The system should therefore avoid checking instantly in a loop.

Recommended behaviour:

- When a new video is detected, wait for a calculated delay.
- After the delay, check for transcript availability.
- If transcript is available, proceed to summarisation.
- If transcript is unavailable, retry after a reasonable interval.
- If transcript remains unavailable after a maximum retry window, mark it as transcript unavailable.

---

### 10.4 Transcript Retry Strategy

A reasonable first strategy:

```text
Initial check: 30 to 60 minutes after detection
Retry interval: 30 to 60 minutes
Maximum retry duration: 24 hours
Final status after failure: transcript_unavailable
```

This strategy should be configurable.

Some videos may receive subtitles quickly. Others may never receive subtitles.

---

### 10.5 Tracking Edge Cases

#### Video Has No Transcript

If a video never receives subtitles, the system should mark it as unavailable and not keep retrying forever.

#### Private or Deleted Video

If the video becomes unavailable, the system should mark it as inaccessible.

#### Duplicate Video Detection

The same video should not create multiple jobs for the same user and same mode.

#### Channel Uploads Many Videos

If a channel uploads many videos in a short time, the tracking engine should queue jobs instead of trying to process everything at once.

#### Multiple Users Follow Same Channel

If many users follow the same channel, the system should avoid unnecessary repeated video detection work in future versions.

For the first version, it is acceptable to keep the design simpler.

#### Transcript Language

If multiple transcript languages exist, the system should prefer English if available.

If English is unavailable, future versions may add translation support.

---

## 11. Summarisation Engine

### 11.1 Role of the Summarisation Engine

The summarisation engine is the AI processing core of Crispit.

It receives jobs, reads transcripts and preferences, selects the right summarisation mode, calls LLM APIs through LangChain, validates the result, and stores the final output.

It should not directly manage the website or bot interface.

Its responsibility is to convert transcript content into structured output.

---

### 11.2 Main Responsibilities

The summarisation engine should:

- Read pending summary jobs.
- Load transcript content.
- Load user/channel preferences.
- Load the correct predefined prompt.
- Add custom prompt only if allowed.
- Choose the correct LLM provider and model.
- Handle token limits.
- Handle API failure or rate limit issues.
- Generate strict JSON output.
- Validate the JSON output.
- Store the final summary.
- Trigger PDF rendering when required.
- Create delivery jobs for the bot.

---

### 11.3 Why LangChain Is Used

LangChain is used to make the summarisation engine flexible.

It helps the project manage:

- Multiple LLM providers.
- Prompt templates.
- Structured output generation.
- Retry and fallback logic.
- Different summarisation chains.
- Future support for Q&A.

LangChain should be used as the orchestration layer, not as magic.

The project should still define clear rules for modes, prompts, outputs, and fallbacks.

---

### 11.4 Prompt Strategy

Every summarisation job should use a controlled prompt structure.

The prompt should include:

1. System-level instruction.
2. Selected mode instruction.
3. Output schema instruction.
4. Optional custom prompt.
5. Transcript content.

The custom prompt should never replace the base mode prompt.

The custom prompt should only modify style, tone, focus, or explanation depth.

---

### 11.5 Token Management Strategy

The engine should estimate the transcript size before choosing a model.

Short and medium transcripts can be processed directly.

Long transcripts may need to be split into chunks.

For long videos, the engine should use a multi-step strategy:

```text
Transcript chunks → Chunk summaries → Final combined summary → JSON output
```

This prevents token limit failures and avoids sending very large transcripts to expensive or limited models unnecessarily.

---

### 11.6 Model Rotation Strategy

The engine should not use one model for everything.

It should choose models based on:

- Output mode.
- Transcript length.
- Required detail level.
- Provider availability.
- Rate limit status.
- Recent failure status.
- Whether the job is urgent.

General strategy:

- Use fast models for short text outputs.
- Use balanced models for normal PDF outputs.
- Use stronger long-context models for detailed PDF or long transcripts.
- Use fallback providers when the selected provider is rate-limited or unavailable.

---

### 11.7 API Edge Cases

#### Rate Limit Exhausted

If an API provider is rate-limited, the engine should:

- Mark that provider as temporarily unavailable.
- Try another provider.
- Retry later if no provider is available.

#### Provider High Traffic

If a provider is slow or repeatedly timing out, the engine should:

- Treat it as degraded.
- Prefer another provider for urgent jobs.
- Retry later for non-urgent daily summary jobs.

#### Invalid JSON Output

If the LLM returns invalid JSON, the engine should:

- Try to repair the JSON once.
- Validate again.
- If still invalid, retry with another model.

#### Output Too Long

If text output becomes too long, the engine should regenerate or trim according to mode rules.

Text mode must remain short.

#### Transcript Too Long

If the transcript exceeds the model's comfortable context limit, the engine should use chunking.

#### Custom Prompt Conflicts

If the custom prompt conflicts with the selected mode, the selected mode wins.

For example:

- If PDF Crisp is selected, the output should remain crisp even if the custom prompt asks for detailed notes.
- If the schema requires sections, the output should include sections.
- If the schema does not allow sections, the output should not include sections.

---

## 12. Output Strategy

### 12.1 JSON as the Internal Contract

The summarisation engine should always produce JSON first.

This JSON is the internal contract between:

- Summarisation engine.
- PDF renderer.
- Text renderer.
- Delivery bot.

The bot should not depend on raw LLM text.

---

### 12.2 Text Output JSON

Text output should contain:

- Channel name.
- Video title.
- Video URL if available.
- Points.

Example:

```json
{
  "output_type": "text",
  "mode": "text_crisp",
  "channel_name": "Example Channel",
  "video_title": "Example Video Title",
  "video_url": "https://youtube.com/watch?v=example",
  "points": [
    "First important point.",
    "Second important point.",
    "Third important point."
  ]
}
```

---

### 12.3 PDF Output JSON

PDF output should contain:

- Channel name.
- Video title.
- Video URL if available.
- Summary points or sections depending on mode.

PDF Crisp example:

```json
{
  "output_type": "pdf",
  "mode": "pdf_crisp",
  "channel_name": "Example Channel",
  "video_title": "Example Video Title",
  "video_url": "https://youtube.com/watch?v=example",
  "summary_points": [
    "First important point.",
    "Second important point."
  ]
}
```

PDF Medium or Detailed example:

```json
{
  "output_type": "pdf",
  "mode": "pdf_medium",
  "channel_name": "Example Channel",
  "video_title": "Example Video Title",
  "video_url": "https://youtube.com/watch?v=example",
  "sections": [
    {
      "heading": "Main Idea",
      "points": [
        "Important explanation point.",
        "Another important explanation point."
      ]
    }
  ],
  "key_takeaways": [
    "Main takeaway from the video."
  ]
}
```

---

### 12.4 PDF Rendering Strategy

The PDF should be generated by Python, not by the LLM.

The renderer should take JSON and produce a properly formatted PDF.

The renderer controls:

- Title formatting.
- Headings.
- Bullet points.
- Spacing.
- Page breaks.
- Footer.
- Date.
- Video URL display.

This makes output reliable and avoids wasting tokens.

---

## 13. Delivery Bot

### 13.1 Role of the Delivery Bot

The Delivery Bot sends completed summaries to users.

It should not generate summaries directly.

It reads delivery jobs and sends:

- Text messages.
- PDF files.
- Optional buttons for further actions.

---

### 13.2 Automated Delivery Behaviour

When a summary is ready, the bot should:

1. Check the delivery job.
2. Identify whether the output is text or PDF.
3. Send the output to the user's Telegram chat.
4. Mark the delivery job as sent.
5. Show optional action buttons.

Optional buttons may include:

- Generate another version.
- Get as text.
- Get as PDF.
- Choose different mode.

---

### 13.3 Regenerate in Different Mode

After sending a summary, the bot can show a button:

```text
Generate in another mode
```

When clicked, the bot should show:

```text
Choose output type:
[Text] [PDF]
```

If the user chooses Text:

```text
Choose text mode:
[Crisp] [Short]
```

If the user chooses PDF:

```text
Choose PDF mode:
[Crisp] [Medium] [Detailed]
```

After mode selection, the bot creates a new summary job with the selected mode.

---

### 13.4 Delivery Edge Cases

#### User Has Not Started Bot

Telegram bots usually cannot message users unless the user has started the bot first.

If the user has not started the bot, the system should mark delivery as blocked and ask the user to link/start the bot.

#### PDF File Missing

If the delivery job expects a PDF but the PDF file is missing, the bot should mark the job as failed and notify the system.

#### Message Too Long

If a text summary exceeds message limits or becomes too long, the bot should either:

- Ask the engine to regenerate shorter text.
- Split only if absolutely necessary.

However, the preferred behaviour is to keep text summaries short enough that splitting is not needed.

#### Delivery Failure

If Telegram delivery fails, the bot should retry later and store the error.

---

## 14. Interaction Bot

### 14.1 Role of the Interaction Bot

The Interaction Bot allows users to manually submit a YouTube video for processing.

It is different from automated delivery because the user actively starts the process. Hence it should not get stuck on the basis of the tracking queue of the delivery bot. It should always work instantly.

---

### 14.2 Manual Video Flow

The manual bot flow should be:

```text
Bot shows currently selected mode and awaits URL(text-crisp by default otherwise it should track the mode previously used by the user, this should be mapped into the user table in the db) and an option to change mode
        ↓
if User clicks change mode he selects Text or PDF
        ↓
Bot asks mode based on selected output type
        ↓
User selects mode
        ↓
User sends a YouTube link
        ↓
Bot creates manual summary job based on selected mode
        ↓
Summarisation engine processes job
        ↓
Bot delivers result
```

---

### 14.4 Interaction Bot Edge Cases

#### Invalid YouTube Link

If the user sends an invalid link, the bot should ask for a valid YouTube URL.

#### User Does Not Select Mode

If the user starts the flow but does not select a mode, the bot can expire the session after some time.

#### Transcript Not Available

If transcript is not available, the bot should say that the video cannot be processed yet and may be retried later.

#### User Requests Custom Prompt in Bot

In the first version, custom prompt creation should happen on the website, not through the bot.

The bot can later support choosing an existing custom prompt.

#### Multiple Videos Sent Quickly

If the user sends many videos quickly, the bot should add them to the queue rather than processing all immediately.

---

## 15. Delivery Preferences and Behaviour Mapping

### 15.1 Per-Channel Preferences

Each tracked channel should have its own preferences.

Example:

```text
Channel A:
- Delivery: Per video
- Output: Text
- Mode: Crisp

Channel B:
- Delivery: Daily
- Output: PDF
- Mode: Medium
- Include in combined daily: Yes

Channel C:
- Delivery: Daily
- Output: PDF
- Mode: Detailed
- Include in combined daily: No
```

This allows users to treat different channels differently.

---

### 15.2 Daily Summary Behaviour

If a channel is set to daily summary, the system should not send every video immediately.

Instead, it should:

- Generate or prepare summaries during the day.
- Wait until the user's selected delivery time.
- Combine the relevant summaries.
- Send the final daily PDF.

---

### 15.3 Combined Daily Behaviour

If channels are included in combined daily summary, they should be grouped into one larger PDF.

The combined PDF should preserve channel identity.

A clean structure would be:

```text
Daily Crispit Summary
Date

Channel 1
  Video 1
  Video 2

Channel 2
  Video 1
  Video 2
```

Each video summary should follow the mode selected for its channel.

---

## 16. Feature and Edge Case Coverage by Component

### 16.1 Database Edge Cases

- User deletes a channel while jobs are pending.
- User changes mode while a video is already queued.
- Prompt template is updated after a job was created.
- Custom prompt is deleted while assigned to a channel.
- Summary exists but delivery failed.
- Delivery succeeded but database update failed.
- Same video has summaries in multiple modes.
- Same video is requested manually and also through tracking.

Recommended strategy:

- Jobs should store a snapshot of important preferences at creation time.
- Outputs should store prompt version and mode.
- Deleting custom prompts should not break old summaries.

---

### 16.2 Website Edge Cases

- User selects incompatible mode and output type.
- User selects daily delivery but no delivery time.
- User tries to save empty custom prompt.
- User adds an invalid YouTube channel.
- User removes Telegram link.
- User pauses a channel with active pending jobs.

Recommended strategy:

- Validate forms before saving.
- Show clear UI messages.
- Disable incompatible options.
- Preserve existing summaries even if preferences change later.

---

### 16.3 Tracking Engine Edge Cases

- YouTube channel cannot be reached.
- No new videos found.
- Duplicate video detected.
- Video has no subtitles.
- Subtitle appears after several hours.
- Transcript fetching fails temporarily.
- Many videos are detected at once.

Recommended strategy:

- Retry with limits.
- Avoid infinite loops.
- Store transcript status clearly.
- Queue jobs instead of processing immediately.

---

### 16.4 Summarisation Engine Edge Cases

- Transcript too long.
- API rate limit exhausted.
- API provider unavailable.
- LLM returns invalid JSON.
- LLM ignores mode length.
- Custom prompt conflicts with selected mode.
- Summary output is too verbose.
- Model gives hallucinated content.

Recommended strategy:

- Estimate tokens before calling models.
- Use chunking for long transcripts.
- Rotate providers based on availability.
- Validate JSON strictly.
- Retry or repair invalid output.
- Keep base prompt stronger than custom prompt.

---

### 16.5 Bot Edge Cases

- User has not linked Telegram.
- User blocks bot.
- User sends invalid YouTube link.
- User abandons mode selection.
- PDF file fails to send.
- Message exceeds allowed length.
- User requests another mode for the same video.

Recommended strategy:

- Store conversation state.
- Use button-based navigation.
- Keep text outputs short.
- Create new jobs for regenerated modes.
- Track delivery status.

---

## 17. Non-Technical Design Strategy

### 17.1 Keep Components Independent

Each component should have a clear job.

The website should not summarise.

The bot should not track channels.

The tracking engine should not generate notes.

The summarisation engine should not manage user settings.

This separation makes the project easier to build and debug.

---

### 17.2 Use the Database as the Coordination Layer

The components should communicate through database records.

For example:

- Tracking engine creates summary jobs.
- Summarisation engine completes summary jobs.
- Delivery bot sends completed outputs.

This prevents tight coupling between systems.

---

### 17.3 Keep JSON as the Stable Output Format

JSON is the bridge between AI generation and application behaviour.

The LLM should return predictable JSON.

The rest of the system should not depend on uncontrolled prose.

---

### 17.4 Separate Generation from Rendering

The LLM should generate content.

Python should render the final format.

This applies especially to PDFs.

This strategy keeps formatting reliable.

---

### 17.5 Start Small, Then Expand

The first version should prove the summarisation pipeline manually.

Recommended first working version:

1. User sends YouTube link to Telegram bot.
2. Bot asks output type.
3. Bot asks mode.
4. Summarisation engine generates JSON.
5. Bot sends text or PDF.

After that, add website-based channel tracking and daily summaries.

---

## 18. Final Project Summary

Crispit is a preference-aware YouTube content summarisation system.

The user defines what they want to follow and how they want summaries to be delivered.

The system automatically detects new videos, waits for subtitles, summarises transcripts using the correct mode, creates structured JSON outputs, renders PDFs when needed, and delivers the result through a Telegram bot.

The project is built around five major ideas:

1. **User-controlled preferences**
   - Each channel can have its own summary mode and delivery behaviour.

2. **Mode-based summarisation**
   - Text modes stay short.
   - PDF modes support more structure and custom prompts.

3. **Automated tracking**
   - Channels are monitored for new videos.
   - Transcript availability is checked with retry logic.

4. **LangChain-powered summarisation**
   - Multiple LLM APIs can be used based on availability, token limits, and task type.

5. **Structured delivery**
   - Outputs are stored as JSON first.
   - Text and PDF outputs are rendered from that JSON.
   - The bot delivers final outputs and can request regenerated versions.

This documentation defines the complete scope, component responsibilities, feature behaviour, mode behaviour, and edge cases needed before creating the milestone-based implementation plan.

