"""
Phase 5 summary worker stub.

Phase 2 proves the synchronous summarisation engine. The durable job loop is
implemented later, when real summary_jobs, user keys, and delivery_jobs are
available through Supabase.
"""


def process_one_pending_job():
    """
    Phase 5 implementation outline:
    1. Fetch one pending summary_jobs row.
    2. Mark it processing.
    3. Fetch the related video/user/preference rows.
    4. Decrypt the user's selected provider API key.
    5. Call engine.summariser.summarise_youtube_url().
    6. Save the validated summary_outputs row.
    7. Mark the job completed or failed.
    8. Create a delivery_jobs row for the bot.
    """

    raise NotImplementedError("Summary worker is implemented in Phase 5")
