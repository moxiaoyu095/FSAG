"""Serverless function: Prompt Template Management"""

from typing import Optional

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from app.services.prompt_service import (
    create_prompt,
    delete_prompt,
    get_prompts,
    update_prompt,
)

router = APIRouter()


class PromptIn(BaseModel):
    name: str
    content: str


class PromptUpdate(BaseModel):
    name: Optional[str] = None
    content: Optional[str] = None


def _get_username(request: Request) -> str:
    username = getattr(request.state, "username", None)
    if not username:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return username


@router.get("")
def handle_list_prompts(request: Request):
    return get_prompts(_get_username(request))


@router.post("")
def handle_create_prompt(request: Request, body: PromptIn):
    return create_prompt(_get_username(request), body.name, body.content)


@router.put("/{prompt_id}")
def handle_update_prompt(request: Request, prompt_id: str, body: PromptUpdate):
    result = update_prompt(_get_username(request), prompt_id, body.name, body.content)
    if not result:
        raise HTTPException(status_code=404, detail="Prompt not found")
    return result


@router.delete("/{prompt_id}")
def handle_delete_prompt(request: Request, prompt_id: str):
    ok = delete_prompt(_get_username(request), prompt_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Prompt not found")
    return {"deleted": True}
