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


class ViewWhitelistData(BaseModel):
    password_hash: str


class RemoveFromWhitelistData(BaseModel):
    username: str
    password_hash: str


@router.get("/")
async def get_api():
    return "hello"


def __authorize_request(request: Request, password_hash: str) -> None:
    # Общие для обоих эндпоинтов шаги: rate limit → авторизация (research R8).
    if RateLimiter.too_many_requests(request):
        raise HTTPException(429, "Too many requests. Please wait 1 second.")

    if not utils.valid_password(password_hash):
        raise HTTPException(403, "Invalid password")


@router.post("/add-to-whitelist")
async def POST_add_to_whitelist(request: Request, payload: AddToWhitelistData):
    __authorize_request(request, payload.password_hash)

    # Порядок: валидация никнейма → состояние файла → запись (whitelist.add).
    try:
        uuid_ = whitelist.add(payload.username)
    except whitelist.UsernameError:
        raise HTTPException(400, "Invalid username")
    except whitelist.WhitelistUnavailable:
        raise HTTPException(500, "Whitelist file unavailable")

    try:
        whitelist.reload()
    except whitelist.ReloadError:
        raise HTTPException(500, "Whitelist file updated, but server reload failed")

    return {"detail": f"Added with UUID: \"{uuid_}\""}


@router.post("/reload-whitelist")
async def POST_reload_whitelist(request: Request, payload: ReloadWhitelistData):
    __authorize_request(request, payload.password_hash)

    try:
        whitelist.reload()
    except whitelist.ReloadError:
        raise HTTPException(500, "Server reload failed")

    return {"detail": "Whitelist reloaded"}


@router.post("/view-whitelist")
async def POST_view_whitelist(request: Request, payload: ViewWhitelistData):
    __authorize_request(request, payload.password_hash)

    try:
        entries = whitelist.read()
    except whitelist.WhitelistUnavailable:
        raise HTTPException(500, "Whitelist file unavailable")

    return {"whitelist": entries}


@router.post("/remove-from-whitelist")
async def POST_remove_from_whitelist(request: Request, payload: RemoveFromWhitelistData):
    __authorize_request(request, payload.password_hash)

    try:
        whitelist.remove(payload.username)
    except whitelist.UsernameError:
        raise HTTPException(400, "Invalid username")
    except whitelist.PlayerNotFound:
        raise HTTPException(404, "Player not found")
    except whitelist.WhitelistUnavailable:
        raise HTTPException(500, "Whitelist file unavailable")
    except whitelist.ReloadError:
        raise HTTPException(500, "Whitelist file updated, but server reload failed")

    return {"detail": "Removed from whitelist"}