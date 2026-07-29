from fastapi import APIRouter, Request
from fastapi.exceptions import HTTPException
from pydantic import BaseModel

import utils
import whitelist
from utils import RateLimiter

# 429 - too many requests

router = APIRouter(prefix="/api")


class AddToWhitelistData(BaseModel):
    username: str
    password_hash: str


class ReloadWhitelistData(BaseModel):
    password_hash: str


@router.get("/")
async def get_api():
    return "hello"


@router.post("/add-to-whitelist")
async def POST_add_to_whitelist(request: Request, payload: AddToWhitelistData):
    if RateLimiter.too_many_requests(request):
        raise HTTPException(429, "Too many requests. Please wait 1 second.")

    if not utils.valid_password(payload.password_hash):
        raise HTTPException(403, "Invalid password")

    if not whitelist.exists():
        raise HTTPException(500, "whitelist file not found")

    if whitelist.contains(payload.username):
        raise HTTPException(302, "User already whitelisted")

    try:
        uuid_ = whitelist.add(payload.username)
    except Exception as e:   # noqa BLE001
        raise HTTPException(500, str(e))

    err = whitelist.reload()
    if err is not None:
        raise HTTPException(500, str(err))

    return {"detail": f"Added with UUID: \"{uuid_}\""}


@router.post("/reload-whitelist")
async def POST_reload_whitelist(request: Request, payload: ReloadWhitelistData):
    if RateLimiter.too_many_requests(request):
        raise HTTPException(429, "Too many requests. Please wait 1 second.")

    if not utils.valid_password(payload.password_hash):
        raise HTTPException(403, "Invalid password")

    err = whitelist.reload()
    if err is not None:
        raise HTTPException(500, str(err))

    return {"detail": "Whitelist reloaded"}
