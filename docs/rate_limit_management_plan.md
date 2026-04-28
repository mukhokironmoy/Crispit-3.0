Yes, same-provider key rotation can help in narrow cases, but it is **not the main long-term answer**.

Current docs say Gemini API rate limits are applied **per Google Cloud project, not per API key**, so making multiple Gemini keys inside the same project should not give separate limits. Groq says rate limits apply at the **organization level, not individual users**, so multiple Groq keys in the same org also should not bypass limits. Sources: [Gemini rate limits](https://ai.google.dev/gemini-api/docs/rate-limits), [Groq rate limits](https://console.groq.com/docs/rate-limits).

So the practical answer is:

- **Multiple keys in same Gemini project:** probably no benefit.
- **Multiple keys in same Groq org:** probably no benefit.
- **Multiple Gemini projects:** may have separate quota buckets, but this should be used carefully and within provider terms.
- **Multiple Groq orgs/accounts:** not a good product strategy.
- **BYOK:** best “free as possible” strategy because usage belongs to the user’s own quota.

**Long-Term Scaling Plan**
I’d design Crispit around **provider/key orchestration**, not blind key rotation.

The core pieces:

1. **Keep `build_llm()` dumb**
   - Input: `provider`, `api_key`, `model_name`.
   - Output: LangChain client.
   - No rotation logic inside it.

2. **Add a Provider Router above the summariser**
   This layer decides:

   - preferred provider
   - preferred model
   - which user key to use
   - whether a provider/key is cooling down
   - whether to fallback to another provider
   - when to retry the primary

3. **Use cooldowns for rate-limit errors**
   If Gemini returns a 429, mark that provider/key unavailable until:

   - `Retry-After` header, if available
   - otherwise a guessed cooldown like 60-300 seconds
   - longer cooldown for daily quota exhaustion

   Then route to Groq/OpenRouter/another configured provider if available.

4. **Switch back automatically**
   Store something like:

   ```text
   primary_provider = gemini
   active_provider = groq
   gemini.cooldown_until = 2026-04-28T04:15:00Z
   ```

   On the next job, check whether `cooldown_until` has passed. If yes, try Gemini again. If it succeeds, it becomes active again.

5. **Prefer queueing over instant failure**
   For free/low-cost operation, a job queue helps more than key rotation.

   - If rate-limited for 30 seconds, delay the job.
   - If all providers are exhausted, mark job as `retry_waiting`.
   - Resume later instead of hammering APIs.

6. **Minimize token usage**
   This is huge for cost and downtime:

   - cache transcripts by YouTube video ID
   - cache summaries by `(video_id, mode_key, prompt_template_version, custom_prompt_hash)`
   - estimate transcript tokens before calling LLM
   - truncate or chunk long transcripts intelligently
   - use cheaper models for crisp/short modes
   - reserve better models for detailed PDF mode
   - avoid retrying malformed output more than 2-3 times

**Database Changes For BYOK**
Yes, long term you should plan DB changes for key storage.

You probably want a table like:

```sql
user_provider_keys
- id
- user_id
- provider              -- gemini, groq, openrouter
- encrypted_api_key
- key_label
- is_primary
- priority
- status                -- active, cooling_down, invalid, exhausted, disabled
- cooldown_until
- last_error_code
- last_error_message
- last_used_at
- created_at
- updated_at
```

Optionally later:

```sql
provider_usage_events
- id
- user_id
- provider_key_id
- provider
- model_name
- request_tokens
- output_tokens
- error_type
- success
- created_at
```

The important thing: store **encrypted keys**, never plain text. Supabase should hold encrypted blobs, and your backend should decrypt only when invoking the provider.

**Best Automatic Strategy**
The router policy could be:

1. Try user’s primary provider/key.
2. If transient rate limit:
   - set cooldown
   - retry after delay if cheap
   - otherwise fallback to next configured provider
3. If daily quota exhausted:
   - mark exhausted until reset window
   - fallback immediately
4. If invalid key:
   - mark invalid
   - do not retry automatically
5. If malformed LLM output:
   - same provider, same key, retry with validation feedback
6. If provider outage:
   - cooldown provider globally for a few minutes
   - fallback

**What I Would Not Do**
I would not make “many free keys” the foundation. It is brittle, annoying to operate, and may violate provider intent. It also fails the moment limits are project/org/account-based, which Gemini and Groq largely are.

**My Recommendation**
For Crispit’s long-term architecture:

- Phase 2: single key, provider switch manual.
- Phase 3: BYOK with encrypted per-user provider keys.
- Phase 4: automatic provider fallback + cooldowns.
- Phase 5: job queue, usage tracking, cached summaries, token budgeting.
- Later: multiple keys per user/provider only if users explicitly add them, with priority and cooldown logic.

That gives you minimum cost, decent uptime, and a clean path to scale without building around quota loopholes.