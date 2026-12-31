"""Тесты whitelist.add / whitelist.contains: идемпотентность (T005, US1) и отказы файла (T010, US2).

Инвариант data-model.md: повторное добавление (тот же ник или другой регистр)
обновляет запись на месте, дубликат не создаётся, итоговое содержимое файла
идентично однократному добавлению. Тесты идемпотентности падали на текущем
коде до T007; тесты отказов файла падают до T014.
"""

import os

import pytest

import whitelist


def test_add_first_player_creates_single_entry(whitelist_file, read_whitelist):
    whitelist_file([])
    uuid_ = whitelist.add("Notch")

    assert uuid_ == "b50ad385-829d-3141-a216-7e7d7539ba7f"
    assert read_whitelist() == [{"name": "Notch", "uuid": uuid_}]


def test_readd_same_name_updates_entry_in_place(whitelist_file, read_whitelist):
    whitelist_file([])
    whitelist.add("Notch")
    uuid_ = whitelist.add("Notch")

    assert uuid_ == "b50ad385-829d-3141-a216-7e7d7539ba7f"
    assert read_whitelist() == [{"name": "Notch", "uuid": uuid_}]


def test_readd_different_case_updates_record_in_place(whitelist_file, read_whitelist):
    whitelist_file([])
    whitelist.add("Notch")
    uuid_ = whitelist.add("notch")

    # Ровно одна запись; name и uuid перезаписаны значениями последнего добавления.
    assert read_whitelist() == [{"name": "notch", "uuid": uuid_}]
    assert uuid_ == whitelist.__offline_uuid("notch")


def test_readd_different_case_result_matches_single_add(whitelist_file, read_whitelist):
    # Инвариант: итоговое содержимое идентично однократному add("notch").
    whitelist_file([])
    whitelist.add("Notch")
    whitelist.add("notch")

    assert read_whitelist() == [{"name": "notch", "uuid": whitelist.__offline_uuid("notch")}]


def test_contains_ignores_name_case(whitelist_file):
    whitelist_file([])
    whitelist.add("Notch")

    assert whitelist.contains("notch") is True
    assert whitelist.contains("NOTCH") is True
    assert whitelist.contains("Notch") is True
    assert whitelist.contains("steve") is False


# --- T010 (US2): отказы файла — типизированный отказ без записи (data-model «Файл», R7) ---


def test_add_missing_file_raises_typed_error_without_creating_file():
    # Файл отсутствует (autouse-фикстура удаляет его перед тестом).
    with pytest.raises(whitelist.WhitelistUnavailable):
        whitelist.add("Notch")

    assert not os.path.exists(whitelist.WHITELIST_PATH)


def test_add_corrupted_file_raises_typed_error_without_rewrite(read_whitelist):
    # Файл есть, но не-JSON: отказ типизированный, содержимое не перезаписано.
    with open(whitelist.WHITELIST_PATH, "w", encoding="utf-8") as file:
        file.write("not a json")

    with pytest.raises(whitelist.WhitelistUnavailable):
        whitelist.add("Notch")

    with open(whitelist.WHITELIST_PATH, encoding="utf-8") as file:
        assert file.read() == "not a json"


def test_add_valid_json_but_not_array_raises_typed_error():
    with open(whitelist.WHITELIST_PATH, "w", encoding="utf-8") as file:
        file.write('{"name": "Notch"}')

    with pytest.raises(whitelist.WhitelistUnavailable):
        whitelist.add("Notch")


def test_add_invalid_username_raises_typed_error_before_any_write(whitelist_file, read_whitelist):
    # Валидация Username до первой записи (data-model::Username, принцип II).
    whitelist_file([])

    with pytest.raises(whitelist.UsernameError):
        whitelist.add("bad name!")

    assert read_whitelist() == []

def test_read_returns_entries_in_order_and_filters_extra_keys(whitelist_file):
    entries = [
        {"name": "Notch", "uuid": "b50ad385-829d-3141-a216-7e7d7539ba7f", "extra": 1},
        {"name": "Steve", "uuid": "8667ba71-b85a-4004-af54-457a9734eed7"},
    ]
    whitelist_file(entries)

    assert whitelist.read() == [
        {"name": "Notch", "uuid": "b50ad385-829d-3141-a216-7e7d7539ba7f"},
        {"name": "Steve", "uuid": "8667ba71-b85a-4004-af54-457a9734eed7"},
    ]


def test_read_empty_list(whitelist_file):
    whitelist_file([])
    assert whitelist.read() == []


def test_read_missing_or_corrupted_file_raises_unavailable():
    with pytest.raises(whitelist.WhitelistUnavailable):
        whitelist.read()

    with open(whitelist.WHITELIST_PATH, "w", encoding="utf-8") as file:
        file.write("not a json")

    with pytest.raises(whitelist.WhitelistUnavailable):
        whitelist.read()


# --- T002 / T007: whitelist.remove ---

from conftest import MCRconStub


def test_remove_existing_preserves_others_order_and_uuids_and_reloads(whitelist_file, read_whitelist):
    uuid_steve = "8667ba71-b85a-4004-af54-457a9734eed7"
    uuid_alex = "11111111-2222-3333-4444-555555555555"
    whitelist_file([
        {"name": "Steve", "uuid": uuid_steve},
        {"name": "Notch", "uuid": "b50ad385-829d-3141-a216-7e7d7539ba7f"},
        {"name": "Alex", "uuid": uuid_alex},
    ])

    whitelist.remove("Notch")

    assert read_whitelist() == [
        {"name": "Steve", "uuid": uuid_steve},
        {"name": "Alex", "uuid": uuid_alex},
    ]
    assert MCRconStub.commands == ["whitelist reload"]


def test_remove_case_insensitive_removes_all_duplicates(whitelist_file, read_whitelist):
    whitelist_file([
        {"name": "Notch", "uuid": "u1"},
        {"name": "Steve", "uuid": "u2"},
        {"name": "NOTCH", "uuid": "u3"},
        {"name": "notch", "uuid": "u4"},
    ])

    whitelist.remove("nOtCh")

    assert read_whitelist() == [{"name": "Steve", "uuid": "u2"}]
    assert MCRconStub.commands == ["whitelist reload"]


def test_remove_missing_player_raises_not_found_without_write_or_rcon(whitelist_file, read_whitelist):
    whitelist_file([{"name": "Steve", "uuid": "u2"}])
    mtime = os.stat(whitelist.WHITELIST_PATH).st_mtime_ns

    with pytest.raises(whitelist.PlayerNotFound):
        whitelist.remove("Notch")

    assert read_whitelist() == [{"name": "Steve", "uuid": "u2"}]
    assert os.stat(whitelist.WHITELIST_PATH).st_mtime_ns == mtime
    assert MCRconStub.commands == []


@pytest.mark.parametrize("bad_name", ["", "bad name", "a" * 17])
def test_remove_invalid_username_before_read(bad_name):
    with pytest.raises(whitelist.UsernameError):
        whitelist.remove(bad_name)

    assert not os.path.exists(whitelist.WHITELIST_PATH)
    assert MCRconStub.commands == []


def test_remove_missing_or_corrupted_file_raises_unavailable():
    with pytest.raises(whitelist.WhitelistUnavailable):
        whitelist.remove("Notch")

    with open(whitelist.WHITELIST_PATH, "w", encoding="utf-8") as file:
        file.write("not a json")

    with pytest.raises(whitelist.WhitelistUnavailable):
        whitelist.remove("Notch")

    assert MCRconStub.commands == []


def test_remove_write_oserror_raises_unavailable(whitelist_file, monkeypatch):
    whitelist_file([{"name": "Notch", "uuid": "u1"}])

    def fail_replace(*args, **kwargs):
        raise OSError("disk full")

    monkeypatch.setattr(os, "replace", fail_replace)
    with pytest.raises(whitelist.WhitelistUnavailable):
        whitelist.remove("Notch")

    assert MCRconStub.commands == []


def test_remove_reload_error_after_write(whitelist_file, read_whitelist):
    whitelist_file([{"name": "Notch", "uuid": "u1"}])
    MCRconStub.fail = True

    with pytest.raises(whitelist.ReloadError):
        whitelist.remove("Notch")

    assert read_whitelist() == []
