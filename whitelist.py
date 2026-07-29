import os
import hashlib
import json
import uuid

import mcrcon

from environment import WHITELIST_PATH, MCRCON_HOST, MCRCON_PORT, MCRCON_PASSWORD


def __offline_uuid(username: str) -> str:
    data = ("OfflinePlayer:" + username).encode("utf-8")
    md5 = bytearray(hashlib.md5(data).digest())

    md5[6] = (md5[6] & 0x0F) | 0x30
    md5[8] = (md5[8] & 0x3F) | 0x80

    return str(uuid.UUID(bytes=bytes(md5)))


def __read() -> list[dict]:
    if not os.path.exists(WHITELIST_PATH):
        raise FileNotFoundError(WHITELIST_PATH)
    with open(WHITELIST_PATH, 'r') as file:
        return json.load(file)


def __write(whitelist: list[dict]):
    if not os.path.exists(WHITELIST_PATH):
        raise FileNotFoundError(WHITELIST_PATH)
    with open(WHITELIST_PATH, 'w') as file:
        return json.dump(whitelist, file)


def exists() -> bool:
    return os.path.exists(WHITELIST_PATH)


def contains(username: str) -> bool:
    whitelist = __read()
    uuid_ = __offline_uuid(username)
    for entry in whitelist:
        if (entry['name'] == username
            and entry['uuid'] == uuid_
        ):
            return True
    return False


def reload() -> Exception | None:
    try:
        with mcrcon.MCRcon(
            host=MCRCON_HOST,
            port=MCRCON_PORT,
            password=MCRCON_PASSWORD
        ) as mcr:
            mcr.command("whitelist reload")
        return None
    except Exception as e:  # noqa BLE001
        return e


def add(username: str):
    whitelist = __read()
    uuid_ = __offline_uuid(username)
    for entry in whitelist:
        if entry['name'] == username:
            entry['uuid'] = uuid_
            break
    else:
        whitelist.append({
            'name': username,
            'uuid': uuid_
        })
    __write(whitelist)
    return uuid_
