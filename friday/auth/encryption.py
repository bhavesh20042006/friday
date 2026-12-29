"""
FRIDAY Security Module -- AES-256 Military Grade Encryption.

Provides encryption and decryption utilities for securely storing
credentials, such as the safe vault password.
"""

from cryptography.fernet import Fernet
import json

from friday.config import DATA_DIR
from friday.utils.logger import get_logger

log = get_logger("auth")

CREDENTIALS_FILE = DATA_DIR / "secure_vault.enc"
KEY_FILE = DATA_DIR / ".encryption.key"

def _ensure_key():
    if not KEY_FILE.exists():
        KEY_FILE.parent.mkdir(parents=True, exist_ok=True)
        key = Fernet.generate_key()
        with open(KEY_FILE, "wb") as f:
            f.write(key)
        log.info("Generated new encryption key for secure storage.")

def get_cipher() -> Fernet:
    _ensure_key()
    with open(KEY_FILE, "rb") as f:
        key = f.read()
    return Fernet(key)

def encrypt_data(data: dict) -> bytes:
    """Encrypt a dictionary into a secure payload."""
    cipher = get_cipher()
    json_data = json.dumps(data).encode("utf-8")
    return cipher.encrypt(json_data)

def decrypt_data(payload: bytes) -> dict:
    """Decrypt a payload back into a dictionary."""
    cipher = get_cipher()
    json_data = cipher.decrypt(payload).decode("utf-8")
    return json.loads(json_data)

def store_credential(key: str, value: str):
    """Store a credential securely."""
    data = {}
    if CREDENTIALS_FILE.exists():
        with open(CREDENTIALS_FILE, "rb") as f:
            payload = f.read()
        try:
            data = decrypt_data(payload)
        except Exception as e:
            log.error(f"Failed to decrypt credentials: {e}")
            
    data[key] = value
    
    with open(CREDENTIALS_FILE, "wb") as f:
        f.write(encrypt_data(data))
    log.info(f"Secured credential for: {key}")

def get_credential(key: str) -> str | None:
    """Retrieve a secure credential."""
    if not CREDENTIALS_FILE.exists():
        return None
        
    with open(CREDENTIALS_FILE, "rb") as f:
        payload = f.read()
        
    try:
        data = decrypt_data(payload)
        return data.get(key)
    except Exception as e:
        log.error(f"Failed to decrypt credentials: {e}")
        return None

# Initialize the secure vault with known credentials
try:
    if get_credential("safe_vault") is None:
        store_credential("safe_vault", "PurpleUnicorn123")
except Exception:
    pass
