import os
import json
from typing import Any, Dict, Optional
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.backends import default_backend
from pathlib import Path

class SecureVault:
    """
    Military-grade secure vault using AES-256-GCM.
    Derives key using PBKDF2HMAC from the provided master password.
    """
    def __init__(self, master_password: str, vault_file: str = "friday_vault.enc"):
        self.master_password = master_password.encode('utf-8')
        self.vault_file = Path(vault_file)
        self._salt = b'friday_secure_salt_v1' # In a real prod environment, salt should be dynamic and stored with the ciphertext
        self._key = self._derive_key()

    def _derive_key(self) -> bytes:
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32, # AES-256 requires 32-byte key
            salt=self._salt,
            iterations=480000,
            backend=default_backend()
        )
        return kdf.derive(self.master_password)

    def encrypt_data(self, data: str) -> bytes:
        aesgcm = AESGCM(self._key)
        nonce = os.urandom(12) # GCM standard nonce size
        ciphertext = aesgcm.encrypt(nonce, data.encode('utf-8'), None)
        return nonce + ciphertext

    def decrypt_data(self, encrypted_data: bytes) -> str:
        aesgcm = AESGCM(self._key)
        nonce = encrypted_data[:12]
        ciphertext = encrypted_data[12:]
        decrypted = aesgcm.decrypt(nonce, ciphertext, None)
        return decrypted.decode('utf-8')

    def save(self, data_dict: Dict[str, Any]):
        json_data = json.dumps(data_dict)
        encrypted_bytes = self.encrypt_data(json_data)
        with open(self.vault_file, 'wb') as f:
            f.write(encrypted_bytes)

    def load(self) -> Dict[str, Any]:
        if not self.vault_file.exists():
            return {}
        with open(self.vault_file, 'rb') as f:
            encrypted_bytes = f.read()
            if not encrypted_bytes:
                return {}
        try:
            json_data = self.decrypt_data(encrypted_bytes)
            return json.loads(json_data)
        except Exception as e:
            print(f"Failed to decrypt vault: {e}")
            return {}

    def set_secret(self, key: str, value: str):
        data = self.load()
        data[key] = value
        self.save(data)

    def get_secret(self, key: str) -> Optional[str]:
        data = self.load()
        return data.get(key)
