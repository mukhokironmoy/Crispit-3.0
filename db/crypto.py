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