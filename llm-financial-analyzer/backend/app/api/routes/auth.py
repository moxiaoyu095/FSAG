from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.core.security import (
    create_jwt,
    decrypt_envelope,
    get_server_public_key_pem,
    hash_password,
    verify_password,
)

router = APIRouter()

# In-memory user store (replace with real DB in production)
_USERS: dict[str, str] = {}   # username -> hashed_password


class LoginIn(BaseModel):
    username: str
    password: str


class EncryptedLoginIn(BaseModel):
    client_public_key: str
    ciphertext: str
    nonce: str


@router.get("/pubkey")
def get_public_key():
    """Return server ECC public key so the client can do ECDH key exchange."""
    return {"public_key": get_server_public_key_pem()}


@router.post("/login")
def login(body: LoginIn):
    hashed = _USERS.get(body.username)
    if not hashed or not verify_password(body.password, hashed):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_jwt({"sub": body.username})
    return {"access_token": token, "token_type": "bearer"}


@router.post("/login/encrypted")
def login_encrypted(body: EncryptedLoginIn):
    """Login with ECDH-encrypted credentials (AES-256-GCM envelope)."""
    import json
    try:
        plaintext = decrypt_envelope(body.client_public_key, body.ciphertext, body.nonce)
        creds = json.loads(plaintext)
    except Exception:
        raise HTTPException(status_code=400, detail="Decryption failed")
    username = creds.get("username", "")
    password = creds.get("password", "")
    hashed = _USERS.get(username)
    if not hashed or not verify_password(password, hashed):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_jwt({"sub": username})
    return {"access_token": token, "token_type": "bearer"}


@router.post("/register")
def register(body: LoginIn):
    if body.username in _USERS:
        raise HTTPException(status_code=409, detail="Username already exists")
    _USERS[body.username] = hash_password(body.password)
    token = create_jwt({"sub": body.username})
    return {"access_token": token, "token_type": "bearer", "message": "Registered"}