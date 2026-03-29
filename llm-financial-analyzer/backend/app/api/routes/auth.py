from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class LoginIn(BaseModel):
    username: str
    password: str


@router.post("/login")
def login(body: LoginIn):
    # Stub auth  replace with real JWT in production
    if body.username and body.password:
        return {"access_token": "demo-token", "token_type": "bearer"}
    return {"error": "Invalid credentials"}


@router.post("/register")
def register(body: LoginIn):
    return {"message": "Registration stub  implement with real DB"}