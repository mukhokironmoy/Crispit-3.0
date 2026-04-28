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


