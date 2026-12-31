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

VIEW_URL = "/api/view-whitelist"


def post_view(client, password_hash=VALID_PASSWORD_HASH):
    utils.RateLimiter.last_time_requested.clear()
    return client.post(VIEW_URL, json={"password_hash": password_hash})


def test_view_whitelist_returns_full_list(client, whitelist_file):
    entries = [
        {"name": "Notch", "uuid": NOTCH_UUID, "extra": "ignored"},
        {"name": "Steve", "uuid": "8667ba71-b85a-4004-af54-457a9734eed7"},
    ]
    whitelist_file(entries)
    response = post_view(client)

    assert response.status_code == 200
    assert response.json() == {"whitelist": [
        {"name": "Notch", "uuid": NOTCH_UUID},
        {"name": "Steve", "uuid": "8667ba71-b85a-4004-af54-457a9734eed7"},
    ]}


def test_view_whitelist_empty_returns_empty_array(client, whitelist_file):
    whitelist_file([])
    response = post_view(client)

    assert response.status_code == 200
    assert response.json() == {"whitelist": []}


def test_view_whitelist_invalid_password_returns_403_without_list(client, whitelist_file):
    whitelist_file([{"name": "Notch", "uuid": NOTCH_UUID}])
    response = post_view(client, password_hash=INVALID_PASSWORD_HASH)

    assert response.status_code == 403
    assert "whitelist" not in response.json()


def test_view_whitelist_missing_password_hash_returns_422(client):
    utils.RateLimiter.last_time_requested.clear()
    response = client.post(VIEW_URL, json={})
    assert response.status_code == 422
    assert "whitelist" not in response.json()


def test_view_whitelist_rate_limit_and_read_only_no_rcon(client, whitelist_file, read_whitelist):
    whitelist_file([{"name": "Notch", "uuid": NOTCH_UUID}])
    before = read_whitelist()
    mtime = os.stat(WHITELIST_PATH).st_mtime_ns

    utils.RateLimiter.last_time_requested.clear()
    first = client.post(VIEW_URL, json={"password_hash": VALID_PASSWORD_HASH})
    second = client.post(VIEW_URL, json={"password_hash": VALID_PASSWORD_HASH})

    assert first.status_code == 200
    assert second.status_code == 429
    assert second.json() == {"detail": "Too many requests. Please wait 1 second."}
    assert read_whitelist() == before
    assert os.stat(WHITELIST_PATH).st_mtime_ns == mtime
    assert MCRconStub.commands == []


def test_view_whitelist_corrupted_file_returns_500_without_paths(client):
    with open(WHITELIST_PATH, "w", encoding="utf-8") as file:
        file.write("not a json")
    response = post_view(client)

    assert response.status_code == 500
    assert response.json() == {"detail": "Whitelist file unavailable"}
    assert WHITELIST_PATH not in response.text


# --- T003 / T008: POST /api/remove-from-whitelist ---

REMOVE_URL = "/api/remove-from-whitelist"


def post_remove(client, username, password_hash=VALID_PASSWORD_HASH):
    utils.RateLimiter.last_time_requested.clear()
    return client.post(REMOVE_URL, json={"username": username, "password_hash": password_hash})


def test_remove_happy_path_returns_200_and_reloads(client, whitelist_file, read_whitelist):
    whitelist_file([
        {"name": "Notch", "uuid": NOTCH_UUID},
        {"name": "Steve", "uuid": "8667ba71-b85a-4004-af54-457a9734eed7"},
    ])
    response = post_remove(client, "notch")

    assert response.status_code == 200
    assert response.json() == {"detail": "Removed from whitelist"}
    assert read_whitelist() == [{"name": "Steve", "uuid": "8667ba71-b85a-4004-af54-457a9734eed7"}]
    assert MCRconStub.commands == ["whitelist reload"]


def test_remove_missing_player_returns_404_without_write_or_rcon(client, whitelist_file, read_whitelist):
    whitelist_file([{"name": "Steve", "uuid": "u2"}])
    mtime = os.stat(WHITELIST_PATH).st_mtime_ns
    response = post_remove(client, "Notch")

    assert response.status_code == 404
    assert response.json() == {"detail": "Player not found"}
    assert read_whitelist() == [{"name": "Steve", "uuid": "u2"}]
    assert os.stat(WHITELIST_PATH).st_mtime_ns == mtime
    assert MCRconStub.commands == []


def test_remove_invalid_username_returns_400(client, whitelist_file, read_whitelist):
    whitelist_file([{"name": "Notch", "uuid": NOTCH_UUID}])
    for bad in ["", "bad name", "a" * 17]:
        response = post_remove(client, bad)
        assert response.status_code == 400
        assert response.json() == {"detail": "Invalid username"}
    assert os.stat(WHITELIST_PATH).st_mtime_ns
    assert MCRconStub.commands == []


def test_remove_invalid_password_returns_403(client, whitelist_file, read_whitelist):
    whitelist_file([{"name": "Notch", "uuid": NOTCH_UUID}])
    response = post_remove(client, "Notch", password_hash=INVALID_PASSWORD_HASH)

    assert response.status_code == 403
    assert response.json() == {"detail": "Invalid password"}
    assert read_whitelist() == [{"name": "Notch", "uuid": NOTCH_UUID}]
    assert MCRconStub.commands == []


def test_remove_rate_limit_returns_429(client, whitelist_file, read_whitelist):
    whitelist_file([{"name": "Notch", "uuid": NOTCH_UUID}])
    utils.RateLimiter.last_time_requested.clear()
    first = client.post(REMOVE_URL, json={"username": "Notch", "password_hash": VALID_PASSWORD_HASH})
    second = client.post(REMOVE_URL, json={"username": "Notch", "password_hash": VALID_PASSWORD_HASH})

    assert first.status_code == 200
    assert second.status_code == 429
    assert second.json() == {"detail": "Too many requests. Please wait 1 second."}


def test_remove_missing_file_returns_500_unavailable_without_paths(client):
    response = post_remove(client, "Notch")

    assert response.status_code == 500
    assert response.json() == {"detail": "Whitelist file unavailable"}
    assert WHITELIST_PATH not in response.text
    assert MCRconStub.commands == []


def test_remove_reload_failure_returns_500_and_file_updated(client, whitelist_file, read_whitelist):
    whitelist_file([{"name": "Notch", "uuid": NOTCH_UUID}])
    MCRconStub.fail = True
    response = post_remove(client, "Notch")

    assert response.status_code == 500
    assert response.json() == {"detail": "Whitelist file updated, but server reload failed"}
    assert read_whitelist() == []


def test_remove_missing_fields_returns_422(client):
    utils.RateLimiter.last_time_requested.clear()
    assert client.post(REMOVE_URL, json={"password_hash": VALID_PASSWORD_HASH}).status_code == 422
    utils.RateLimiter.last_time_requested.clear()
    assert client.post(REMOVE_URL, json={"username": "Notch"}).status_code == 422
