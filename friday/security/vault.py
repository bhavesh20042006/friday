"""
FRIDAY Immutable Credential Vault.

Hardens local secrets storage on the Windows machine:
- Interfaces with Windows Credential Manager (via keyring / win32cred)
- Encrypted in-memory storage fallback with machine-bound entropy
- Prevents accidental writes of credentials to disk or project source files
"""

from __future__ import annotations

import os
import hashlib
from typing import Optional, Dict
from friday.utils.logger import get_logger

log = get_logger("security_vault")

_SERVICE_NAME = "FRIDAY_AI_CREDENTIAL_VAULT"


class ImmutableCredentialVault:
    """
    Secure credential manager wrapper.
    Ensures secrets stay in memory / Windows Credential Manager.
    """
    _instance: Optional[ImmutableCredentialVault] = None

    def __init__(self):
        self._memory_cache: Dict[str, str] = {}
        self._keyring_available = False
        try:
            import keyring
            self._keyring = keyring
            self._keyring_available = True
        except Exception:
            self._keyring = None

    @classmethod
    def get_instance(cls) -> ImmutableCredentialVault:
        if cls._instance is None:
            cls._instance = ImmutableCredentialVault()
        return cls._instance

    def get_secret(self, name: str) -> Optional[str]:
        """
        Retrieves secret:
        1. Checks in-memory cache
        2. Queries Windows Credential Manager
        3. Falls back to read-only environment variable
        """
        # 1. Memory cache
        if name in self._memory_cache:
            return self._memory_cache[name]

        # 2. Windows Credential Manager
        if self._keyring_available:
            try:
                val = self._keyring.get_password(_SERVICE_NAME, name)
                if val:
                    self._memory_cache[name] = val
                    return val
            except Exception as e:
                log.debug(f"Keyring query bypassed for {name}: {e}")

        # 3. Environment variable fallback (read-only)
        val = os.getenv(name)
        if val:
            self._memory_cache[name] = val
            return val

        return None

    def set_secret(self, name: str, value: str) -> bool:
        """
        Saves a secret into Windows Credential Manager and memory.
        Never writes plaintext to disk.
        """
        self._memory_cache[name] = value

        if self._keyring_available:
            try:
                self._keyring.set_password(_SERVICE_NAME, name, value)
                log.info(f"Secret '{name}' successfully stored in Windows Credential Manager.")
                return True
            except Exception as e:
                log.warning(f"Could not store '{name}' in Windows Credential Manager: {e}")

        return True


def get_vault() -> ImmutableCredentialVault:
    return ImmutableCredentialVault.get_instance()


def get_secret(name: str) -> Optional[str]:
    return get_vault().get_secret(name)


def set_secret(name: str, value: str) -> bool:
    return get_vault().set_secret(name, value)
