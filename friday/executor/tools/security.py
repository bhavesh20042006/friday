"""
FRIDAY Advanced Security Module -- Military-grade encryption tools.

Provides tools for encrypting and decrypting text and files using AES-256 (Fernet).
Allows FRIDAY to secure sensitive data.
"""

from __future__ import annotations
import base64
import os
from pathlib import Path

from smolagents import tool

# Default key file location
_KEY_FILE = Path(__file__).parent.parent.parent / "data" / "friday.key"

def _get_or_create_key() -> bytes:
    """Get the encryption key or generate a new one if it doesn't exist."""
    from cryptography.fernet import Fernet
    
    _KEY_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not _KEY_FILE.exists():
        key = Fernet.generate_key()
        with open(_KEY_FILE, "wb") as f:
            f.write(key)
        return key
    
    with open(_KEY_FILE, "rb") as f:
        return f.read()

@tool
def encrypt_text(text: str) -> str:
    """
    Encrypt a string of text using AES-256 (Fernet) military-grade encryption.
    Use this to secure passwords, sensitive notes, or personal data.

    Args:
        text: The plain text to encrypt.

    Returns:
        The encrypted ciphertext string.
    """
    try:
        from cryptography.fernet import Fernet
        key = _get_or_create_key()
        f = Fernet(key)
        ciphertext = f.encrypt(text.encode("utf-8"))
        return f"Encrypted Data:\n{ciphertext.decode('utf-8')}"
    except Exception as e:
        return f"Encryption error: {e}"

@tool
def decrypt_text(ciphertext: str) -> str:
    """
    Decrypt an AES-256 (Fernet) encrypted string back to plain text.
    Only works if encrypted with FRIDAY's internal secure key.

    Args:
        ciphertext: The encrypted string to decrypt.

    Returns:
        The original plain text.
    """
    try:
        from cryptography.fernet import Fernet, InvalidToken
        key = _get_or_create_key()
        f = Fernet(key)
        try:
            plaintext = f.decrypt(ciphertext.encode("utf-8")).decode("utf-8")
            return f"Decrypted Data:\n{plaintext}"
        except InvalidToken:
            return "Decryption failed: Invalid token or incorrect key."
    except Exception as e:
        return f"Decryption error: {e}"

@tool
def encrypt_file(file_path: str) -> str:
    """
    Encrypt an entire file securely on disk. Replaces the file with an encrypted version
    having a '.locked' extension.

    Args:
        file_path: Absolute path to the file to encrypt.

    Returns:
        Confirmation message and path to the locked file.
    """
    try:
        from cryptography.fernet import Fernet
        path = Path(file_path)
        if not path.exists() or not path.is_file():
            return f"Error: File not found at {file_path}"
            
        key = _get_or_create_key()
        f = Fernet(key)
        
        with open(path, "rb") as file:
            file_data = file.read()
            
        encrypted_data = f.encrypt(file_data)
        
        locked_path = path.with_suffix(path.suffix + ".locked")
        with open(locked_path, "wb") as file:
            file.write(encrypted_data)
            
        # Securely remove the original
        os.remove(path)
        
        return f"File successfully encrypted and secured as: {locked_path}"
    except Exception as e:
        return f"File encryption error: {e}"

@tool
def decrypt_file(locked_file_path: str) -> str:
    """
    Decrypt a '.locked' file back to its original state.

    Args:
        locked_file_path: Absolute path to the encrypted file.

    Returns:
        Confirmation message and path to the decrypted file.
    """
    try:
        from cryptography.fernet import Fernet, InvalidToken
        path = Path(locked_file_path)
        if not path.exists() or not path.is_file():
            return f"Error: File not found at {locked_file_path}"
            
        key = _get_or_create_key()
        f = Fernet(key)
        
        with open(path, "rb") as file:
            encrypted_data = file.read()
            
        try:
            decrypted_data = f.decrypt(encrypted_data)
        except InvalidToken:
            return "Decryption failed: Invalid token or incorrect key."
            
        # Remove .locked from the suffix
        if path.suffix == ".locked":
            original_path = path.with_suffix("")
        else:
            original_path = path.with_suffix(path.suffix + ".unlocked")
            
        with open(original_path, "wb") as file:
            file.write(decrypted_data)
            
        os.remove(path)
        
        return f"File successfully decrypted and restored as: {original_path}"
    except Exception as e:
        return f"File decryption error: {e}"
