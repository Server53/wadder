import json
import os
import sys
import tempfile
import types
from pathlib import Path

# WADDER_* must be set before any application module is imported:
# environment.py reads the environment at import time (research R5).
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

_TMP_DIR = tempfile.mkdtemp(prefix="wadder-tests-")
VALID_PASSWORD_HASH = "d41d8cd98f00b204e9800998ecf8427e"
INVALID_PASSWORD_HASH = "00000000000000000000000000000000"

os.environ["WADDER_PASSWORD_HASH"] = VALID_PASSWORD_HASH
os.environ["WADDER_WHITELIST_PATH"] = os.path.join(_TMP_DIR, "whitelist.json")
os.environ["WADDER_MCRCON_HOST"] = "127.0.0.1"
os.environ["WADDER_MCRCON_PORT"] = "25575"
os.environ["WADDER_MCRCON_PASSWORD"] = "test-rcon-password"

import pytest


class MCRconStub:
    """Drop-in for mcrcon.MCRcon; records commands, failure is injectable."""

    commands: list[str] = []
    fail: bool = False

    def __init__(self, host=None, port=None, password=None):
        pass

    def __enter__(self):
        if self.fail:
            raise ConnectionRefusedError("stubbed rcon failure")
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def command(self, command: str) -> str:
        if self.fail:
            raise ConnectionRefusedError("stubbed rcon failure")
        self.commands.append(command)
        return ""


_mcrcon_stub = types.ModuleType("mcrcon")
_mcrcon_stub.MCRcon = MCRconStub
sys.modules["mcrcon"] = _mcrcon_stub

from fastapi.testclient import TestClient  # noqa: E402

import utils  # noqa: E402
from environment import WHITELIST_PATH  # noqa: E402
from main import app  # noqa: E402


@pytest.fixture(autouse=True)
def isolated_state():
    MCRconStub.commands = []
    MCRconStub.fail = False
    utils.RateLimiter.last_time_requested.clear()
    if os.path.exists(WHITELIST_PATH):
        os.remove(WHITELIST_PATH)
    yield
    MCRconStub.commands = []
    MCRconStub.fail = False
    utils.RateLimiter.last_time_requested.clear()
    if os.path.exists(WHITELIST_PATH):
        os.remove(WHITELIST_PATH)


@pytest.fixture
def whitelist_file():
    def write(entries: list[dict]) -> None:
        with open(WHITELIST_PATH, "w", encoding="utf-8") as file:
            json.dump(entries, file)

    return write


@pytest.fixture
def read_whitelist() -> list[dict]:
    def read() -> list[dict]:
        with open(WHITELIST_PATH, encoding="utf-8") as file:
            return json.load(file)

    return read


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client