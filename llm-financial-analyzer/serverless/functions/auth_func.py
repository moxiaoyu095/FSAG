"""Serverless function: Authentication

Handles user registration, login (plain + encrypted), ECC public-key exchange,
email verification, and password reset via time-limited codes.
JWT signing keys and password hashes live exclusively in this function environment.
"""

import json
import re
import secrets
import time

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.core.security import (
    create_jwt,
    decrypt_envelope,
    get_server_public_key_pem,
    hash_password,
    verify_password,
)

router = APIRouter()

# ---------------------------------------------------------------------------
# Persistent dev store — survives uvicorn --reload by writing to a temp file
# ---------------------------------------------------------------------------
import tempfile as _tempfile
from pathlib import Path as _Path

_STORE_FILE = _Path(_tempfile.gettempdir()) / "fsag_dev_auth_store.json"


def _load_store() -> tuple[dict, dict, dict]:
    if _STORE_FILE.exists():
        try:
            d = json.loads(_STORE_FILE.read_text(encoding="utf-8"))
            return d.get("users", {}), d.get("verify_codes", {}), d.get("reset_codes", {})
        except Exception:
            pass
    return {}, {}, {}


def _save_store() -> None:
    _STORE_FILE.write_text(json.dumps({
        "users": _USERS,
        "verify_codes": _VERIFY_CODES,
        "reset_codes": _RESET_CODES,
    }, ensure_ascii=False), encoding="utf-8")


_USERS, _VERIFY_CODES, _RESET_CODES = _load_store()

_CODE_TTL = 600  # 10 minutes
_EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$")


def _gen_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


# ── Models ────────────────────────────────────────────────────────

class LoginIn(BaseModel):
    username: str
    password: str


class RegisterIn(BaseModel):
    username: str = Field(..., min_length=2, max_length=40)
    password: str = Field(..., min_length=6, max_length=128)
    email: str = Field("", max_length=120)


class EncryptedLoginIn(BaseModel):
    client_public_key: str
    ciphertext: str
    nonce: str


class VerifyEmailIn(BaseModel):
    username: str
    code: str


class RequestResetIn(BaseModel):
    email: str


class ResetPasswordIn(BaseModel):
    email: str
    code: str
    new_password: str = Field(..., min_length=6, max_length=128)


# ── Public key ────────────────────────────────────────────────────

@router.get("/pubkey")
def get_public_key():
    return {"public_key": get_server_public_key_pem()}


# ── Login ─────────────────────────────────────────────────────────

@router.post("/login")
def login(body: LoginIn):
    user = _USERS.get(body.username)
    if not user or not verify_password(body.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_jwt({"sub": body.username})
    return {"access_token": token, "token_type": "bearer"}


@router.post("/login/encrypted")
def login_encrypted(body: EncryptedLoginIn):
    try:
        plaintext = decrypt_envelope(body.client_public_key, body.ciphertext, body.nonce)
        creds = json.loads(plaintext)
    except Exception:
        raise HTTPException(status_code=400, detail="Decryption failed")
    username = creds.get("username", "")
    password = creds.get("password", "")
    user = _USERS.get(username)
    if not user or not verify_password(password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_jwt({"sub": username})
    return {"access_token": token, "token_type": "bearer"}


# ── Register ──────────────────────────────────────────────────────

@router.post("/register")
def register(body: RegisterIn):
    if body.username in _USERS:
        raise HTTPException(status_code=409, detail="Username already exists")
    email = body.email.strip()
    if email and not _EMAIL_RE.match(email):
        raise HTTPException(status_code=422, detail="Invalid email format")
    # Check email uniqueness
    if email:
        for u in _USERS.values():
            if u.get("email") == email:
                raise HTTPException(status_code=409, detail="Email already registered")

    _USERS[body.username] = {
        "password_hash": hash_password(body.password),
        "email": email,
        "email_verified": False,
    }
    token = create_jwt({"sub": body.username})

    result = {"access_token": token, "token_type": "bearer", "message": "Registered"}

    # Auto-generate verification code if email provided
    if email:
        code = _gen_code()
        _VERIFY_CODES[body.username] = {"code": code, "expires": time.time() + _CODE_TTL, "email": email}
        # In production: send via SMTP. For dev: return in response.
        result["verify_code_dev"] = code
        result["message"] = f"Registered. Verification code: {code}"

    _save_store()
    return result


# ── Email verification ────────────────────────────────────────────

@router.post("/send-verify-code")
def send_verify_code(body: LoginIn):
    """Re-send email verification code (requires login credentials)."""
    user = _USERS.get(body.username)
    if not user or not verify_password(body.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    email = user.get("email")
    if not email:
        raise HTTPException(status_code=400, detail="No email on file")
    if user.get("email_verified"):
        return {"message": "Email already verified"}

    code = _gen_code()
    _VERIFY_CODES[body.username] = {"code": code, "expires": time.time() + _CODE_TTL, "email": email}
    _save_store()
    return {"message": f"Verification code: {code}", "verify_code_dev": code}


@router.post("/verify-email")
def verify_email(body: VerifyEmailIn):
    record = _VERIFY_CODES.get(body.username)
    if not record:
        raise HTTPException(status_code=400, detail="No pending verification")
    if time.time() > record["expires"]:
        _VERIFY_CODES.pop(body.username, None)
        raise HTTPException(status_code=400, detail="Verification code expired")
    if record["code"] != body.code.strip():
        raise HTTPException(status_code=400, detail="Invalid verification code")

    user = _USERS.get(body.username)
    if user:
        user["email_verified"] = True
    _VERIFY_CODES.pop(body.username, None)
    _save_store()
    return {"message": "Email verified successfully"}


# ── Password reset ────────────────────────────────────────────────

@router.post("/request-reset")
def request_reset(body: RequestResetIn):
    email = body.email.strip().lower()
    # Find user by email
    target_user = None
    for uname, udata in _USERS.items():
        if udata.get("email", "").lower() == email:
            target_user = uname
            break
    if not target_user:
        # Don't reveal whether email exists — always return success
        return {"message": "If this email is registered, a reset code has been generated"}

    code = _gen_code()
    _RESET_CODES[email] = {"code": code, "expires": time.time() + _CODE_TTL, "username": target_user}
    _save_store()
    return {
        "message": f"If this email is registered, a reset code has been generated: {code}",
        "reset_code_dev": code,  # In production: send via SMTP only
    }


@router.post("/reset-password")
def reset_password(body: ResetPasswordIn):
    email = body.email.strip().lower()
    record = _RESET_CODES.get(email)
    if not record:
        raise HTTPException(status_code=400, detail="No pending reset request")
    if time.time() > record["expires"]:
        _RESET_CODES.pop(email, None)
        raise HTTPException(status_code=400, detail="Reset code expired")
    if record["code"] != body.code.strip():
        raise HTTPException(status_code=400, detail="Invalid reset code")

    username = record["username"]
    user = _USERS.get(username)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user["password_hash"] = hash_password(body.new_password)
    _RESET_CODES.pop(email, None)
    _save_store()
    return {"message": "Password reset successfully"}

