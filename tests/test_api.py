"""Контрактные тесты HTTP API: идемпотентное добавление (T006, US1) и контракты ошибок (T011, US2).

Тесты идемпотентности на уровне файла — в test_whitelist.py.
"""

import os

from conftest import MCRconStub

import utils
import whitelist
from environment import WHITELIST_PATH

ADD_URL = "/api/add-to-whitelist"
RELOAD_URL = "/api/reload-whitelist"
VALID_PASSWORD_HASH = "d41d8cd98f00b204e9800998ecf8427e"  # WADDER_PASSWORD_HASH из conftest
INVALID_PASSWORD_HASH = "00000000000000000000000000000000"
NOTCH_UUID = "b50ad385-829d-3141-a216-7e7d7539ba7f"


def post_add(client, username, password_hash=VALID_PASSWORD_HASH):
    # Лимитер чистится между запросами, чтобы тесты нелокализованно не ловили 429;
    # сам сценарий 429 тестируется отдельно (T011) без этой очистки.
    utils.RateLimiter.last_time_requested.clear()
    return client.post(ADD_URL, json={"username": username, "password_hash": password_hash})


def test_first_add_returns_200_with_uuid(client, whitelist_file, read_whitelist):
    whitelist_file([])
    response = post_add(client, "Notch")

    assert response.status_code == 200
    assert response.json() == {"detail": f'Added with UUID: "{NOTCH_UUID}"'}
    assert read_whitelist() == [{"name": "Notch", "uuid": NOTCH_UUID}]


def test_readd_existing_player_returns_200_not_302(client, whitelist_file, read_whitelist):
    whitelist_file([])
    first = post_add(client, "Notch")
    second = post_add(client, "Notch")

    assert second.status_code == 200
    assert second.json() == first.json()
    assert read_whitelist() == [{"name": "Notch", "uuid": NOTCH_UUID}]


def test_readd_different_case_returns_same_result_as_single_add(client, whitelist_file, read_whitelist):
    whitelist_file([])
    post_add(client, "Notch")
    response = post_add(client, "notch")

    notch_lowercase_uuid = whitelist.__offline_uuid("notch")
    assert response.status_code == 200
    assert response.json() == {"detail": f'Added with UUID: "{notch_lowercase_uuid}"'}
    assert read_whitelist() == [{"name": "notch", "uuid": notch_lowercase_uuid}]


# --- T011 (US2): контракты ошибок (contracts/api.md) ---


def test_invalid_username_returns_400_before_any_write(client, whitelist_file, read_whitelist):
    whitelist_file([])
    for bad_username in ["", "   ", "a" * 17, "bad-name", "bad.name", "bad!name", "имя"]:
        response = post_add(client, bad_username)
        assert response.status_code == 400, bad_username
        assert response.json() == {"detail": "Invalid username"}, bad_username

    assert read_whitelist() == []


def test_invalid_username_with_missing_file_returns_400_not_500(client):
    # Порядок проверок: валидация никнейма — до состояния файла (contracts/api.md).
    response = post_add(client, "bad name")

    assert response.status_code == 400
    assert response.json() == {"detail": "Invalid username"}


def test_invalid_password_returns_403_without_touching_file(client, whitelist_file, read_whitelist):
    whitelist_file([])
    response = post_add(client, "Notch", password_hash=INVALID_PASSWORD_HASH)

    assert response.status_code == 403
    assert response.json() == {"detail": "Invalid password"}
    assert read_whitelist() == []


def test_add_missing_file_returns_500_unavailable_without_write(client):
    response = post_add(client, "Notch")

    assert response.status_code == 500
    assert response.json() == {"detail": "Whitelist file unavailable"}
    assert not os.path.exists(WHITELIST_PATH)


def test_add_corrupted_file_returns_500_unavailable_without_rewrite(client):
    with open(WHITELIST_PATH, "w", encoding="utf-8") as file:
        file.write("not a json")

    response = post_add(client, "Notch")

    assert response.status_code == 500
    assert response.json() == {"detail": "Whitelist file unavailable"}
    with open(WHITELIST_PATH, encoding="utf-8") as file:
        assert file.read() == "not a json"


def test_add_partial_failure_reports_updated_file_and_failed_reload(client, whitelist_file, read_whitelist):
    whitelist_file([])
    MCRconStub.fail = True
    response = post_add(client, "Notch")

    # FR-004: сообщение называет отказавшую половину; файл атомарно записан.
    assert response.status_code == 500
    assert response.json() == {"detail": "Whitelist file updated, but server reload failed"}
    assert read_whitelist() == [{"name": "Notch", "uuid": NOTCH_UUID}]


def test_reload_endpoint_rcon_failure_returns_500_safe_message(client):
    MCRconStub.fail = True
    utils.RateLimiter.last_time_requested.clear()
    response = client.post(RELOAD_URL, json={"password_hash": VALID_PASSWORD_HASH})

    assert response.status_code == 500
    assert response.json() == {"detail": "Server reload failed"}


def test_reload_endpoint_success_sends_rcon_command(client):
    utils.RateLimiter.last_time_requested.clear()
    response = client.post(RELOAD_URL, json={"password_hash": VALID_PASSWORD_HASH})

    assert response.status_code == 200
    assert response.json() == {"detail": "Whitelist reloaded"}
    assert MCRconStub.commands == ["whitelist reload"]


def test_second_request_within_window_returns_429(client, whitelist_file):
    # Лимитер не чистится: два запроса подряд с одного IP (порог 1 req/s не менять).
    whitelist_file([])
    first = client.post(ADD_URL, json={"username": "Notch", "password_hash": VALID_PASSWORD_HASH})
    second = client.post(ADD_URL, json={"username": "Steve", "password_hash": VALID_PASSWORD_HASH})

    assert first.status_code == 200
    assert second.status_code == 429
    assert second.json() == {"detail": "Too many requests. Please wait 1 second."}