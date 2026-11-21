"""
FRIDAY Security & Privacy Hardening Suite.
"""

from .vault import get_secret, set_secret, get_vault
from .audit_signer import get_audit_signer, sign_audit_event, verify_audit_event
