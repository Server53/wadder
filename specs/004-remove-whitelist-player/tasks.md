---
description: "Task list for 004-remove-whitelist-player"
---

# Tasks: Удаление игрока из whitelist

**Input**: Design documents from `/specs/004-remove-whitelist-player/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/remove-whitelist-player.md, quickstart.md

**Tests**: Тесты включены: constitution принцип V и quickstart.md требуют покрытие pytest.

**Constitution principles**: I (case-insensitive ник, без дублей), II (общий `__authorize_request`, `USERNAME_PATTERN`, атомарный `__write` 0600), III (валидация до записи, отдельно наблюдаемые файл и reload, 404 без записи/RCON), IV (без новых зависимостей), V (`api.py` / `whitelist.py` / `static/index.html` раздельно, pytest без живого сервера).

## Phase 1: Setup (Shared Infrastructure)

- [X] T001 Проверить текущий зелёный baseline `uv run pytest -q` перед изменениями в `whitelist.py`, `api.py`, `static/index.html`

---

## Phase 2: Foundational (Blocking Prerequisites)

Нет блокирующих задач: используются существующие `__authorize_request`, `__validate_username`, `__read`, `__write`, `reload`, `USERNAME_PATTERN` и фикстуры `tests/conftest.py`.

---

## Phase 3: User Story 1 - Удаление игрока из списка whitelist (Priority: P1) 🎯 MVP

**Goal**: Оператор с верным паролем удаляет игрока кнопкой у записи с подтверждением; запись удаляется из файла, серверный whitelist перезагружается, строка исчезает с экрана.

**Independent Test**: Добавить игрока, удалить через `POST /api/remove-from-whitelist` и через UI-кнопку с подтверждением — игрока нет в файле и на странице, отправлена RCON-команда `whitelist reload`.

### Tests for User Story 1

- [X] T002 [P] [US1] Добавить unit-тесты `whitelist.remove` в `tests/test_whitelist.py`: удаление существующего игрока сохраняет порядок и остальные записи (с учётом `data-model.md` `Whitelist Entry.name` — сравнение без учёта регистра и `Whitelist Entry.uuid` — сохранение остальных UUID), RCON `whitelist reload` вызван
- [X] T003 [P] [US1] Добавить API-тест happy path `POST /api/remove-from-whitelist` в `tests/test_api.py`: 200 `{"detail": "Removed from whitelist"}`, запись удалена из файла, RCON-команда отправлена

### Implementation for User Story 1

- [X] T004 [US1] Реализовать исключение `PlayerNotFound` и функцию `remove(username)` в `whitelist.py` (по `data-model.md` `Whitelist Entry.name` — сравнение без учёта регистра, и `Whitelist Entry.uuid` — UUID остальных записей сохраняются без изменений): `__validate_username` → `__read` → фильтр по `.lower()` → `PlayerNotFound` без `__write` при отсутствии совпадений, иначе `__write(remaining)` и `reload()`
- [X] T005 [US1] Добавить модель `RemoveFromWhitelistData` (`username` по правилам `data-model.md` `RemoveFromWhitelistData.username`, `password_hash` — MD5-хеш пароля по `data-model.md` `RemoveFromWhitelistData.password_hash`, отсутствие поля → 422) и эндпоинт `POST /api/remove-from-whitelist` в `api.py` с `__authorize_request`, ответом 200 `"Removed from whitelist"` и маппингом ошибок по `contracts/remove-whitelist-player.md`
- [X] T006 [US1] В `loadWhitelist` в `static/index.html` рендерить кнопку «Удалить» у каждого `<li>` через `document.createElement`/`textContent`; обработчик с `confirm` (ник в тексте), `hashPasswordMD5` из `#input-password`, блокировкой кнопок на время запроса, локальным удалением строки при 200 и статусом «Список пуст» при пустом списке

**Checkpoint**: Happy path удаления работает end-to-end и покрыт тестами.

---

## Phase 4: User Story 2 - Безопасность и предсказуемость операции удаления (Priority: P2)

**Goal**: Повторное удаление, неверный пароль, rate limit, невалидный ник, недоступный файл и сбой reload дают точные ответы без повреждения файла, а UI показывает однозначные сообщения и согласует список.

**Independent Test**: Прогнать ветки 400/403/404/429/500-unavailable/500-reload и убедиться, что при 400/403/404/429/500-unavailable `st_mtime_ns` и `MCRconStub.commands` неизменны, а при 500-reload файл обновлён и ответ явно сообщает об этом.

### Tests for User Story 2

- [X] T007 [P] [US2] Добавить unit-тесты в `tests/test_whitelist.py`: case-insensitive удаление всех дублей, `PlayerNotFound` без записи/RCON, `UsernameError` до чтения, `WhitelistUnavailable` при битом/отсутствующем файле и при `OSError` записи, `ReloadError` после успешной записи
- [X] T008 [P] [US2] Добавить API-тесты в `tests/test_api.py`: 404 `Player not found` (0 записей, 0 RCON), 400 `Invalid username` (`""`, `"bad name"`, `"a"*17`), 403 `Invalid password`, 429 после сброса/без сброса `utils.RateLimiter.last_time_requested`, 500 `Whitelist file unavailable` без путей в `response.text`, 500 `Whitelist file updated, but server reload failed` при `MCRconStub.fail = True` с проверкой удаления из файла, 422 при отсутствии полей

### Implementation for User Story 2

- [X] T009 [US2] Проверить в `api.py`, что все ветки маппинга `UsernameError`→400, `PlayerNotFound`→404, `WhitelistUnavailable`→500, `ReloadError`→500 возвращают точные тексты `contracts/remove-whitelist-player.md` (без деталей ОС/путей), и при необходимости дополнить маппинг
- [X] T010 [US2] В обработчике удаления в `static/index.html` реализовать реакции UI по контракту: 404 → «Игрок не найден или уже удалён» и удаление строки локально; 500 сбой reload → удаление строки и явное предупреждение, что файл обновлён, а перезагрузка не удалась; 400/403/429/500-unavailable/сеть → список не меняется, понятное сообщение без путей; отмена `confirm` → нет запроса

**Checkpoint**: Обе истории работают независимо, ошибочные ветки покрыты тестами.

---

## Phase 5: Polish & Cross-Cutting Concerns

- [X] T011 Выполнить полный прогон `uv run pytest tests/test_whitelist.py tests/test_api.py -q` и `uv run pytest -q` — все тесты зелёные
- [ ] T012 Провести ручную проверку по `specs/004-remove-whitelist-player/quickstart.md` (отмена confirm, успешное удаление, проверка на живом сервере принцип I, неверный пароль)

---

## Dependencies & Execution Order

- **Setup (Phase 1)**: сразу.
- **Foundational (Phase 2)**: пустая, блокировок нет.
- **US1 (Phase 3)**: после Setup; T002/T003 параллельно, затем T004 → T005 → T006 (T006 зависит от контракта T005, но файл другой).
- **US2 (Phase 4)**: после US1 (тестирует и дополняет ветки тех же функций `remove` и эндпоинта); T007/T008 параллельно, затем T009 → T010.
- **Polish (Phase 5)**: после US1+US2.

### Parallel Example

```bash
Task: "Unit-тесты whitelist.remove в tests/test_whitelist.py"
Task: "API-тест happy path в tests/test_api.py"
```

## Implementation Strategy

MVP — Phase 1 + Phase 3 (US1): `remove` + эндпоинт + кнопка в UI с локальным обновлением DOM. Затем US2 доводит до полного контракта все ошибочные и граничные ветки.
