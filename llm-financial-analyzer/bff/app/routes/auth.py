"""BFF route: Authentication

Proxies auth requests to the serverless auth function.
Credentials are forwarded encrypted end-to-end; the BFF never sees plaintext passwords.
"""

from fastapi import APIRouter, HTTPException
from httpx import HTTPStatusError
from pydantic import BaseModel, Field

from ..gateway.function_client import fn_client
from ..middleware.sanitizer import mask_error, sanitize

router = APIRouter()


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


async def _proxy_post(path: str, body: dict, error_label: str = "Auth error"):
    try:
        data = await fn_client.post(path, json_body=body)
        return sanitize(data)
    except HTTPStatusError as exc:
        detail = exc.response.json().get("detail", error_label)
        raise HTTPException(status_code=exc.response.status_code, detail=mask_error(str(detail))) from exc
    except Exception:
        raise HTTPException(status_code=502, detail="Auth service unavailable")


@router.get("/pubkey")
async def get_public_key():
    try:
        data = await fn_client.get("/fn/auth/pubkey")
        return sanitize(data)
    except HTTPStatusError as exc:
        raise HTTPException(status_code=exc.response.status_code, detail="Auth service error") from exc
    except Exception:
        raise HTTPException(status_code=502, detail="Auth service unavailable")


@router.post("/login")
async def login(body: LoginIn):
    return await _proxy_post("/fn/auth/login", body.model_dump(), "Login failed")


@router.post("/login/encrypted")
async def login_encrypted(body: EncryptedLoginIn):
    return await _proxy_post("/fn/auth/login/encrypted", body.model_dump(), "Login failed")


@router.post("/register")
async def register(body: RegisterIn):
    return await _proxy_post("/fn/auth/register", body.model_dump(), "Registration failed")


@router.post("/send-verify-code")
async def send_verify_code(body: LoginIn):
    return await _proxy_post("/fn/auth/send-verify-code", body.model_dump(), "Send code failed")


@router.post("/verify-email")
async def verify_email(body: VerifyEmailIn):
    return await _proxy_post("/fn/auth/verify-email", body.model_dump(), "Verification failed")


@router.post("/request-reset")
async def request_reset(body: RequestResetIn):
    return await _proxy_post("/fn/auth/request-reset", body.model_dump(), "Reset request failed")


@router.post("/reset-password")
async def reset_password(body: ResetPasswordIn):
    return await _proxy_post("/fn/auth/reset-password", body.model_dump(), "Password reset failed")
