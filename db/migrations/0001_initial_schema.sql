create extension if not exists "uuid-ossp";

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

create table public.user_api_keys (
  id            uuid primary key default uuid_generate_v4(),
  user_id       uuid not null references public.users(id) on delete cascade,
  provider      text not null
                  check (provider in ('gemini', 'groq', 'openrouter', 'whatsapp')),
  encrypted_key text not null,
  key_hint      text,
  is_active     boolean default true,
  created_at    timestamptz default now(),
  updated_at    timestamptz default now(),

  unique(user_id, provider)
);

alter table public.user_api_keys enable row level security;

create policy "Users can manage own API keys"
  on public.user_api_keys for all
  using (auth.uid() = user_id);

create table public.note_modes (
  id                   serial primary key,
  mode_key             text not null unique,
  display_name         text not null,
  output_type          text not null check (output_type in ('text', 'pdf')),
  allows_custom_prompt boolean default false,
  description          text,
  created_at           timestamptz default now()
);

create table public.prompt_templates (
  id          serial primary key,
  mode_key    text not null references public.note_modes(mode_key) on delete cascade,
  version     integer not null default 1,
  prompt_text text not null,
  is_active   boolean default true,
  created_at  timestamptz default now(),

  unique(mode_key, version)
);

create table public.youtube_channels (
  id              uuid primary key default uuid_generate_v4(),
  channel_id      text not null unique,
  channel_name    text not null,
  channel_url     text not null,
  last_checked_at timestamptz,
  created_at      timestamptz default now()
);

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
  custom_prompt_id          uuid,
  is_paused                 boolean default false,
  created_at                timestamptz default now(),
  updated_at                timestamptz default now(),

  unique(user_id, channel_id)
);

alter table public.tracked_channels enable row level security;

create policy "Users can manage own tracked channels"
  on public.tracked_channels for all
  using (auth.uid() = user_id);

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

alter table public.tracked_channels
  add constraint tracked_channels_custom_prompt_id_fkey
  foreign key (custom_prompt_id)
  references public.custom_prompts(id)
  on delete set null;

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

create table public.transcripts (
  id                uuid primary key default uuid_generate_v4(),
  video_id          uuid not null unique references public.videos(id) on delete cascade,
  transcript_text   text,
  word_count        integer,
  language          text default 'en',
  source            text default 'youtube' check (source in ('youtube', 'whisper')),
  summary_generated boolean default false,
  can_be_deleted    boolean default false,
  created_at        timestamptz default now()
);

create table public.summary_jobs (
  id                      uuid primary key default uuid_generate_v4(),
  user_id                 uuid not null references public.users(id) on delete cascade,
  video_id                uuid not null references public.videos(id) on delete cascade,
  output_type             text not null check (output_type in ('text', 'pdf')),
  mode_key                text not null,
  custom_prompt_id        uuid references public.custom_prompts(id) on delete set null,
  custom_prompt_text      text,
  prompt_template_version integer,
  input_fingerprint       text not null,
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

create index idx_summary_jobs_status on public.summary_jobs(status);
create index idx_summary_jobs_user_id on public.summary_jobs(user_id);
create index idx_summary_jobs_fingerprint on public.summary_jobs(input_fingerprint);

create table public.summary_outputs (
  id                      uuid primary key default uuid_generate_v4(),
  job_id                  uuid not null unique references public.summary_jobs(id) on delete cascade,
  user_id                 uuid not null references public.users(id) on delete cascade,
  video_id                uuid not null references public.videos(id) on delete cascade,
  mode_key                text not null,
  custom_prompt_id        uuid references public.custom_prompts(id) on delete set null,
  custom_prompt_text      text,
  prompt_template_version integer,
  input_fingerprint       text not null,
  output_json             jsonb not null,
  pdf_path                text,
  model_used              text,
  provider_used           text,
  created_at              timestamptz default now()
);

create unique index uq_summary_outputs_cache_key
  on public.summary_outputs(user_id, video_id, input_fingerprint);

alter table public.summary_outputs enable row level security;

create policy "Users can view own outputs"
  on public.summary_outputs for select
  using (auth.uid() = user_id);

create table public.delivery_jobs (
  id                  uuid primary key default uuid_generate_v4(),
  user_id             uuid not null references public.users(id) on delete cascade,
  output_id           uuid references public.summary_outputs(id) on delete set null,
  channel             text not null default 'telegram'
                        check (channel in ('telegram', 'whatsapp')),
  is_daily_combined   boolean default false,
  combined_output_ids uuid[],
  status              text not null default 'pending'
                        check (status in ('pending', 'sending', 'delivered', 'failed')),
  retry_count         integer default 0,
  error_message       text,
  scheduled_for       timestamptz,
  created_at          timestamptz default now(),
  delivered_at        timestamptz
);

create index idx_delivery_jobs_status on public.delivery_jobs(status);
create index idx_delivery_jobs_scheduled on public.delivery_jobs(scheduled_for);
