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