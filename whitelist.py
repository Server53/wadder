import hashlib
import json
import os
import re
import tempfile
import uuid

import mcrcon

from environment import WHITELIST_PATH, MCRCON_HOST, MCRCON_PORT, MCRCON_PASSWORD

USERNAME_PATTERN = re.compile(r"[A-Za-z0-9_]{1,16}")


class UsernameError(Exception):
    """Никнейм не соответствует ^[A-Za-z0-9_]{1,16}$ (data-model.md::Username)."""


class WhitelistUnavailable(Exception):
    """Файл отсутствует / нечитаем / повреждён; запись не выполняется (research R7)."""


class ReloadError(Exception):
    """Отказ RCON; текст исходного исключения наружу не передаётся (research R2)."""


class PlayerNotFound(Exception):
    """Игрок с указанным ником отсутствует в whitelist; файл и RCON не трогаются."""


def __offline_uuid(username: str) -> str:
    data = ("OfflinePlayer:" + username).encode("utf-8")
    md5 = bytearray(hashlib.md5(data).digest())

    md5[6] = (md5[6] & 0x0F) | 0x30
    md5[8] = (md5[8] & 0x3F) | 0x80

    return str(uuid.UUID(bytes=bytes(md5)))


def __validate_username(username: str) -> None:
    if not USERNAME_PATTERN.fullmatch(username):
        raise UsernameError()


def __read() -> list[dict]:
    if not os.path.exists(WHITELIST_PATH):
        raise WhitelistUnavailable()
    try:
        with open(WHITELIST_PATH, 'r') as file:
            data = json.load(file)
    except (OSError, ValueError) as e:
        raise WhitelistUnavailable() from e
    if not isinstance(data, list) or not all(
        isinstance(entry, dict)
        and isinstance(entry.get('name'), str)
        and isinstance(entry.get('uuid'), str)
        for entry in data
    ):
        raise WhitelistUnavailable()
    return data


def __write(whitelist: list[dict]):
    # Атомарная запись: temp-файл в том же каталоге → fsync → os.replace → chmod 0600 (R4).
    directory = os.path.dirname(WHITELIST_PATH) or "."
    fd, temp_path = tempfile.mkstemp(dir=directory, prefix=".whitelist-", suffix=".tmp")
    try:
        with os.fdopen(fd, 'w') as file:
            json.dump(whitelist, file)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temp_path, WHITELIST_PATH)
        os.chmod(WHITELIST_PATH, 0o600)
    except OSError:
        try:
            os.remove(temp_path)
        except OSError:
            pass
        raise WhitelistUnavailable()


def read() -> list[dict]:
    return [{'name': entry['name'], 'uuid': entry['uuid']} for entry in __read()]


def exists() -> bool:
    return os.path.exists(WHITELIST_PATH)


def contains(username: str) -> bool:
    whitelist = __read()
    lowered = username.lower()
    for entry in whitelist:
        if entry['name'].lower() == lowered:
            return True
    return False


def reload():
    try:
        with mcrcon.MCRcon(
            host=MCRCON_HOST,
            port=MCRCON_PORT,
            password=MCRCON_PASSWORD
        ) as mcr:
            mcr.command("whitelist reload")
    except Exception as e:  # noqa BLE001
        raise ReloadError() from e


def add(username: str):
    __validate_username(username)
    whitelist = __read()
    uuid_ = __offline_uuid(username)
    lowered = username.lower()
    for entry in whitelist:
        if entry['name'].lower() == lowered:
            entry['name'] = username
            entry['uuid'] = uuid_
            break
    else:
        whitelist.append({
            'name': username,
            'uuid': uuid_
        })
    __write(whitelist)
    return uuid_

def remove(username: str):
    __validate_username(username)
    entries = __read()
    lowered = username.lower()
    remaining = [entry for entry in entries if entry['name'].lower() != lowered]
    if len(remaining) == len(entries):
        raise PlayerNotFound()
    __write(remaining)
    reload()
