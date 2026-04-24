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