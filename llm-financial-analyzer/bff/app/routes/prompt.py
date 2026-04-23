"""BFF route: Prompt Template Management"""

from typing import Optional

from fastapi import APIRouter, HTTPException, Request
from httpx import HTTPStatusError
from pydantic import BaseModel

from ..gateway.function_client import fn_client
from ..middleware.sanitizer import mask_error, sanitize

router = APIRouter()

def _get_token(request: Request) -> str | None:
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        return auth_header.split(" ")[1]
    return None

class PromptIn(BaseModel):
    name: str
    content: str


class PromptUpdate(BaseModel):
    name: Optional[str] = None
    content: Optional[str] = None


@router.get("")
async def list_prompts(request: Request):
    try:
        data = await fn_client.get("/fn/prompt", token=_get_token(request))
        return sanitize(data)
    except HTTPStatusError as exc:
        raise HTTPException(status_code=exc.response.status_code, detail=mask_error(str(exc))) from exc
    except Exception:
        raise HTTPException(status_code=502, detail="Prompt service unavailable")


@router.post("")
async def create_prompt(request: Request, body: PromptIn):
    try:
        data = await fn_client.post("/fn/prompt", json_body=body.model_dump(), token=_get_token(request))
        return sanitize(data)
    except HTTPStatusError as exc:
        raise HTTPException(status_code=exc.response.status_code, detail=mask_error(str(exc))) from exc
    except Exception:
        raise HTTPException(status_code=502, detail="Prompt service unavailable")


@router.put("/{prompt_id}")
async def update_prompt(request: Request, prompt_id: str, body: PromptUpdate):
    try:
        data = await fn_client.put(f"/fn/prompt/{prompt_id}", json_body=body.model_dump(), token=_get_token(request))
        return sanitize(data)
    except HTTPStatusError as exc:
        detail = exc.response.json().get("detail", "Not found")
        raise HTTPException(status_code=exc.response.status_code, detail=mask_error(str(detail))) from exc
    except Exception:
        raise HTTPException(status_code=502, detail="Prompt service unavailable")


@router.delete("/{prompt_id}")
async def delete_prompt(request: Request, prompt_id: str):
    try:
        data = await fn_client.delete(f"/fn/prompt/{prompt_id}", token=_get_token(request))
        return sanitize(data)
    except HTTPStatusError as exc:
        detail = exc.response.json().get("detail", "Not found")
        raise HTTPException(status_code=exc.response.status_code, detail=mask_error(str(detail))) from exc
    except Exception:
        raise HTTPException(status_code=502, detail="Prompt service unavailable")
