"""Security helpers: ECC key management and JWT tokens."""

from __future__ import annotations

import hashlib
import json
import time
from base64 import urlsafe_b64decode, urlsafe_b64encode
from typing import Any

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, utils
from cryptography.hazmat.primitives.asymmetric.ec import (
    ECDH,
    SECP256R1,
    EllipticCurvePrivateKey,
    EllipticCurvePublicKey,
)
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
import bcrypt

# ---------------------------------------------------------------------------
# ECC key pair — persisted to a temp file so uvicorn --reload keeps the same key
# ---------------------------------------------------------------------------
import tempfile as _tempfile
from pathlib import Path as _Path

_KEY_FILE = _Path(_tempfile.gettempdir()) / "fsag_dev_ecc_key.pem"


def _load_or_create_key() -> EllipticCurvePrivateKey:
    if _KEY_FILE.exists():
        try:
            return serialization.load_pem_private_key(_KEY_FILE.read_bytes(), password=None)  # type: ignore[return-value]
        except Exception:
            pass
    key = ec.generate_private_key(SECP256R1())
    _KEY_FILE.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    return key


_server_private_key: EllipticCurvePrivateKey = _load_or_create_key()
_server_public_key: EllipticCurvePublicKey = _server_private_key.public_key()


def get_server_public_key_pem() -> str:
    """Return the server's ECDSA/ECDH public key in PEM format."""
    return _server_public_key.public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode()


# ---------------------------------------------------------------------------# Utility: Base64 URL safe de/pad
# ---------------------------------------------------------------------------
def _b64(data: bytes) -> str:
    return urlsafe_b64encode(data).rstrip(b"=").decode()


def _depad(s: str) -> bytes:
    s += "=" * (-len(s) % 4)
    return urlsafe_b64decode(s)


# ---------------------------------------------------------------------------# ECDH envelope decryption
# ---------------------------------------------------------------------------

def decrypt_envelope(client_pub_pem: str, ciphertext_b64: str, nonce_b64: str) -> bytes:
    """Decrypt data sent by the client using ECDH shared secret + AES-256-GCM."""
    client_pub = serialization.load_pem_public_key(client_pub_pem.encode())
    shared_key = _server_private_key.exchange(ECDH(), client_pub)  # type: ignore[arg-type]
    derived = HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=None,
        info=b"fsag-auth-v1",
    ).derive(shared_key)
    nonce = _depad(nonce_b64)
    ct = _depad(ciphertext_b64)
    return AESGCM(derived).decrypt(nonce, ct, None)


# ---------------------------------------------------------------------------
# ECDSA JWT (compact, no external JWT library needed)
# ---------------------------------------------------------------------------

def create_jwt(payload: dict[str, Any], expire_seconds: int = 86400) -> str:
    """Create a compact JWT signed with ECDSA (ES256)."""
    header = {"alg": "ES256", "typ": "JWT"}
    payload = {**payload, "iat": int(time.time()), "exp": int(time.time()) + expire_seconds}
    segments = _b64(json.dumps(header).encode()) + "." + _b64(json.dumps(payload).encode())
    sig_der = _server_private_key.sign(segments.encode(), ec.ECDSA(hashes.SHA256()))
    r, s = utils.decode_dss_signature(sig_der)
    sig_raw = r.to_bytes(32, "big") + s.to_bytes(32, "big")
    return segments + "." + _b64(sig_raw)


def verify_jwt(token: str) -> dict[str, Any] | None:
    """Verify and decode an ES256 JWT. Returns None on failure."""
    try:
        header_b64, payload_b64, sig_b64 = token.split(".")
        sig_raw = _depad(sig_b64)
        r = int.from_bytes(sig_raw[:32], "big")
        s = int.from_bytes(sig_raw[32:], "big")
        sig_der = utils.encode_dss_signature(r, s)
        _server_public_key.verify(sig_der, f"{header_b64}.{payload_b64}".encode(), ec.ECDSA(hashes.SHA256()))
        payload = json.loads(_depad(payload_b64))
        if payload.get("exp", 0) < time.time():
            return None
        return payload
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Password helpers (unchanged)
# ---------------------------------------------------------------------------

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed_password.encode())
