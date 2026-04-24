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