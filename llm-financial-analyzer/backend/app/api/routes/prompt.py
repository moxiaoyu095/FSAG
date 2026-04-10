import uuid
from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.services.prompt_service import get_prompts, create_prompt, update_prompt, delete_prompt

router = APIRouter()


class PromptIn(BaseModel):
    name: str
    content: str


class PromptUpdate(BaseModel):
    name: Optional[str] = None
    content: Optional[str] = None


@router.get("")
def list_prompts():
    return get_prompts()


@router.post("")
def add_prompt(body: PromptIn):
    return create_prompt(body.name, body.content)


@router.put("/{prompt_id}")
def edit_prompt(prompt_id: str, body: PromptUpdate):
    result = update_prompt(prompt_id, body.name, body.content)
    if not result:
        raise HTTPException(status_code=404, detail="Prompt not found")
    return result


@router.delete("/{prompt_id}")
def remove_prompt(prompt_id: str):
    ok = delete_prompt(prompt_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Prompt not found")
    return {"deleted": True}