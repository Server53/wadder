"""Фиксирует протокольный вывод офлайн-UUID (принцип I, research R1).

Алгоритм `whitelist.py::__offline_uuid` не меняется — тест фиксирует уже
корректное поведение; регрессия в нём валит набор (FR-008, SC-005).
"""

import uuid as uuid_module

import pytest

import whitelist

# Опубликованные ванильные офлайн-UUID (research R1):
# https://dat-editor.com/tutorials/minecraft-switch-online-offline-mode-without-changing-players
# "_Wadder_" вычислен по тому же алгоритму (MD5 "OfflinePlayer:<name>", нибблы v3/RFC 4122).
VECTORS = [
    ("Notch", "b50ad385-829d-3141-a216-7e7d7539ba7f"),
    ("notch", "42653081-a90e-3475-b3d6-3550cdb43f8e"),
    ("_Wadder_", "66829f2d-c546-3d56-a2d5-192804bd8d90"),
]


@pytest.mark.parametrize("username,expected", VECTORS)
def test_offline_uuid_published_vector(username, expected):
    assert whitelist.__offline_uuid(username) == expected


@pytest.mark.parametrize("username,_expected", VECTORS)
def test_offline_uuid_has_v3_version_bits(username, _expected):
    # Алгоритм эквивалентен UUID.nameUUIDFromBytes (v3-форма, research R1):
    # в stdlib Python этого метода нет, поэтому проверяем нибблы версии и варианта.
    parsed = uuid_module.UUID(whitelist.__offline_uuid(username))
    assert parsed.version == 3
    assert parsed.variant == uuid_module.RFC_4122


def test_offline_uuid_is_deterministic_and_case_sensitive():
    assert whitelist.__offline_uuid("Notch") == whitelist.__offline_uuid("Notch")
    assert whitelist.__offline_uuid("Notch") != whitelist.__offline_uuid("notch")