---

description: "Task list for Оптимизация и проверка работы веб-приложения"
---

# Tasks: Оптимизация и проверка работы веб-приложения

**Input**: Design documents from `/specs/002-optimize-webapp/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (api.md, whitelist-json.md, ui.md), quickstart.md

**Tests**: Автоматические тесты ЗАПРОШЕНЫ (FR-008; Clarifications 2026-12-29 — `pytest` + `httpx` через `fastapi.testclient.TestClient`, единственные согласованные новые зависимости). Тесты пишутся до реализации в рамках своей story и должны падать на текущем коде (исключение — вектор UUID: фиксирует уже корректное поведение, research R1).

**Organization**: Задачи сгруппированы по user story (US1–US4 из `spec.md`). Layout — плоский корень репозитория (plan.md «Structure Decision»); добавляются только каталог `tests/` и dev-группа в `pyproject.toml`. `docker-compose.yml`, `Dockerfile`, env-контракт не меняются (FR-010).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: можно выполнять параллельно (разные файлы, без зависимостей от незавершённых задач)
- **[Story]**: US1–US4 — задачи фаз user stories

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: согласовать тестовые зависимости, не трогая runtime-стек (принцип IV, FR-010)

- [X] T001 Добавить dev-группу `pytest` + `httpx` в `pyproject.toml` и выполнить `uv sync` (обновление `uv.lock` только dev-группой); runtime-зависимости (`fastapi`, `mcrcon`, `uvicorn`) не изменять (research R5; spec Clarifications)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: тестовая среда без живого сервера и регрессионный базис «до изменений»

**⚠️ CRITICAL**: до завершения фазы работу user stories не начинать

- [X] T002 Создать `tests/conftest.py`: установка `WADDER_*` env-переменных ДО импорта модулей приложения (`environment.py` читает их при импорте), фикстура с tmp `whitelist.json`, заглушка `mcrcon` — живой сервер не нужен (research R5)
- [X] T003 [P] Зафиксировать ДО правок базовые результаты основных операций текущего билда (успех, повторное добавление, ошибка пароля, ошибка файла) — статусы и тела ответов сохранить в заметках под этой задачей для сверки в T021 (quickstart §3; SC-004)

**Заметки T003 — базовый снимок ДО правок** (TestClient, mcrcon-заглушка, `uv run python`, 2026-12-31):

| № | Операция | Статус | Тело ответа | Файл после |
|---|----------|--------|-------------|------------|
| 1 | Успех: пустой файл, add `Notch` | 200 | `{"detail":"Added with UUID: \"b50ad385-829d-3141-a216-7e7d7539ba7f\""}` | `[{"name":"Notch","uuid":"b50ad385-829d-3141-a216-7e7d7539ba7f"}]` |
| 2 | Повторное добавление `Notch` (тот же регистр) | 302 | `{"detail":"User already whitelisted"}` | без изменений |
| 2b | Повторное добавление `notch` (другой регистр) | 200 | `{"detail":"Added with UUID: \"42653081-a90e-3475-b3d6-3550cdb43f8e\""}` | **ДУБЛИКАТ**: две записи (`Notch` + `notch`) |
| 3 | Неверный пароль | 403 | `{"detail":"Invalid password"}` | без изменений |
| 4 | Файл отсутствует | 500 | `{"detail":"whitelist file not found"}` | файл не создан |
| 5 | Файл повреждён (не-JSON) | 500 | `Internal Server Error` (без JSON-тела, необработанное исключение) | без изменений |

Дефекты, зафиксированные снимком (подтверждают plan.md): 302 при повторном (→200), дубликат при другом регистре, текст 500 «whitelist file not found» и `str(e)`-утечка при повреждённом файле.

**Checkpoint**: тестовая среда готова, базовый снимок снят — можно начинать user stories

---

## Phase 3: User Story 1 — Оператор проверяет и выполняет основной поток (Priority: P1) 🎯 MVP

**Goal**: «добавить игрока → перезагрузить список → игрок принят сервером»; повторное добавление идемпотентно (FR-001, FR-003; принцип I)

**Independent Test**: основной поток на реальном сервере (quickstart §2 шаги 1–2) плюс авто-тесты идемпотентности

### Tests for User Story 1

- [X] T004 [P] [US1] Создать `tests/test_uuid.py`: вывод офлайн-UUID на опубликованном векторе `Notch` → `b50ad385-829d-3141-a216-7e7d7539ba7f`; алгоритм `whitelist.py::__offline_uuid` не менять (research R1; data-model.md::WhitelistEntry.uuid — выводится сервером, клиентские UUID не принимаются)
- [X] T005 [P] [US1] Расширить `tests/test_whitelist.py` тестами идемпотентности: повторное добавление (тот же ник и другой регистр) → ровно одна запись, запись обновляется на месте, итоговое содержимое файла идентично однократному добавлению (data-model.md::WhitelistEntry — ключ `lower(name)` и инвариант обновления на месте)
- [X] T006 [P] [US1] Расширить `tests/test_api.py` тестом: повторное добавление существующего игрока возвращает 200 с результатом, идентичным однократному (не 302) (contracts/api.md; FR-003)

### Implementation for User Story 1

- [X] T007 [US1] `whitelist.py` `contains`/`add`: сравнение без учёта регистра по `lower(name)`, существующая запись обновляется на месте включая `uuid`, дубликат не создаётся (data-model.md::WhitelistEntry.name, data-model.md::WhitelistEntry.uuid; FR-003) (зависит от T005)
- [X] T008 [US1] `api.py` `POST_add_to_whitelist`: убрать ветку 302 — повторное добавление проходит обычный путь записи и возвращает 200 `{"detail": "Added with UUID: \"<uuid>\""}`, результат идентичен однократному (contracts/api.md; FR-003) (зависит от T006, T007)
- [X] T009 [US1] Ручная проверка на реальном сервере: quickstart §2 шаги 1–2 — игрок с офлайн-аккаунтом принимается сервером; повторное добавление (в т.ч. другим регистром) не создаёт дубликат (FR-001, SC-002; принцип I) (зависит от T007, T008)

**Checkpoint**: US1 — основной поток и идемпотентность подтверждены; MVP-инкремент готов

---## Phase 4: User Story 2 — Оператор получает точный и безопасный отклик об ошибках (Priority: P2)

**Goal**: каждый отказ — понятное статическое сообщение без секретов/путей/треасс; неудача не оставляет список в неоднозначном состоянии (FR-002, FR-004, FR-005; принципы II–III)

**Independent Test**: триггер каждого отказа из Edge Cases и проверка сообщения оператора + нетронутого `whitelist.json`

### Tests for User Story 2

- [X] T010 [P] [US2] Расширить `tests/test_whitelist.py` тестами отказов файла: отсутствующий / нечитаемый / повреждённый (не-JSON) файл → типизированный отказ без записи (раздел «Файл» в data-model.md; research R7)
- [X] T011 [P] [US2] Расширить `tests/test_api.py` контрактами ошибок: 400 `{"detail": "Invalid username"}` (пустой, пробелы, >16 симв., спецсимволы — отклонение до записи, сырая строка), 403 `{"detail": "Invalid password"}` (без раскрытия близости), 500 `{"detail": "Whitelist file unavailable"}` (без записи), 500 `{"detail": "Whitelist file updated, but server reload failed"}` (заглушка mcrcon бросает исключение), 500 `{"detail": "Server reload failed"}`, 429 `{"detail": "Too many requests. Please wait 1 second."}` (contracts/api.md; data-model.md::OperationResult; Edge Cases спеки)

### Implementation for User Story 2

- [X] T012 [P] [US2] `utils.py` `valid_password`: при старте вычислить `SHA256(env-значения)`, на запрос — `SHA256(полученного дайджеста)`, сравнение `hmac.compare_digest(...)`; клиентский контракт и `WADDER_PASSWORD_HASH` не менять (research R3; data-model.md::OperatorCredential.password_hash)
- [X] T013 [US2] `utils.py` `RateLimiter`: удалять записи старее окна (ограниченный размер словаря), заменить `assert request.client` на fail-closed ветку (запрос без `client` → 429); порог 1 запрос/сек не менять (research R6; data-model.md::OperationResult.Rejected) (зависит от T012 — тот же файл)
- [X] T014 [P] [US2] `whitelist.py`: валидация никнейма по data-model.md::Username до первой записи; типизированные исключения модуля вместо `Exception`; before-write проверка доступности/целостности файла; атомарная запись (temp-файл в том же каталоге → `fsync` → `os.replace` → `os.chmod(0o600)`) (research R4, R7; data-model.md::WhitelistEntry.name и раздел «Файл»)
- [X] T015 [US2] `whitelist.py` `reload()`: результат проверяется, не отбрасывается — перехват исключения транспорта/аутентификации, успех/типизированная ошибка; текст исключения наружу не передаётся (research R2; data-model.md::OperationResult.PartialFailure) (зависит от T014 — тот же файл)
- [X] T016 [US2] `api.py`: сопоставить типизированные исключения со статическими безопасными сообщениями — 400 `Invalid username`, 403 `Invalid password`, 500 `Whitelist file unavailable`, 500 `Whitelist file updated, but server reload failed`, 500 `Server reload failed`; убрать `str(e)` из ответов (research R7; contracts/api.md; FR-004, FR-005; data-model.md::OperationResult) (зависит от T012–T015)
- [X] T017 [US2] Ручная проверка на реальном сервере: quickstart §2 шаги 3–4 — RCON-отказ сообщает, какая половина операции не сработала, после восстановления RCON «Reload W» → 200; невалидный ввод → 400 с нетронутым файлом (SC-003) (зависит от T016)

**Checkpoint**: US2 — все ветви отказа дают понятный безопасный ответ; список не остаётся в неоднозначном состоянии

---

## Phase 5: User Story 3 — Приложение остаётся отзывчивым при штатной и повторяющейся нагрузке (Priority: P3)

**Goal**: видимый отклик на каждое действие; интерфейс не «зависает» и не залипает при сбоях (FR-006, FR-007; contracts/ui.md)

**Independent Test**: действия в штатном и быстром повторном темпе — мгновенный видимый отклик и согласованный список после серии

### Implementation for User Story 3

- [X] T018 [US3] `static/index.html`: оба обработчика обернуть в `try/catch/finally` — индикатор никогда не залипает, обе кнопки заблокированы на время запроса, при сетевом сбое/не-JSON ответе показывается текст ошибки и кнопки разблокируются; стиль, поля и кнопки не менять (contracts/ui.md; FR-006)
- [X] T019 [US3] Ручная проверка: quickstart §2 шаг 5 + серия быстрых повторных нажатий — индикатор виден во время запроса, кнопки заблокированы, сообщение 429 показано, состояние списка согласованно (FR-007, SC-001) (зависит от T018)

**Checkpoint**: US3 — UI отзывчив, залипающих состояний нет

---## Phase 6: User Story 4 — Приложение остаётся простым и защищённым от регрессий (Priority: P3)

**Goal**: внешнее поведение не меняется, кроме исправленных дефектов; дублирующая логика устранена; ключевое и аварийное поведение покрыто автотестами без живого сервера (FR-008, FR-009; SC-004, SC-005)

**Independent Test**: полный прогон `uv run pytest` без живого сервера + сверка с базовым снимком T003

### Implementation for User Story 4

- [X] T020 [US4] `api.py`: вынести общие для обоих эндпоинтов шаги (rate limit → авторизация) в приватные хелперы; новых модулей и «ручек» конфигурации нет, поведение не меняется (research R8; FR-009; принцип V)
- [X] T021 [P] [US4] Регрессионная сверка: повторить операции базового снимка (T003) и убедиться, что внешний результат идентичен, кроме дефектов, перечисленных в contracts/api.md (302 → 200; безопасные тексты 500; новый 400) (quickstart §3; SC-004) (зависит от T020)
- [X] T022 [P] [US4] Прогнать `uv run pytest`: весь набор зелёный без живого сервера; в покрытии присутствуют вывод офлайн-UUID (вектор `Notch`) и ветви отказа RCON (FR-008, SC-005; принцип V) (зависит от T020)

**Checkpoint**: все user stories независимо функциональны и защищены от регрессий

---

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T023 PATCH-правка формулировки принципа I в `.specify/memory/constitution.md`: «canonical v4-shaped UUID» → вывод по протоколу офлайн-UUID (v3-форма, `UUID.nameUUIDFromBytes`); версия конституции повышается по Governance; выполнять после подтверждения формы живой проверкой T009 (research R1 Flag; plan.md Assumptions)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: стартует сразу
- **Foundational (Phase 2)**: T002 зависит от T001 (dev-зависимости); T003 [P] независима — снимок текущего билда; фаза блокирует все user stories
- **User Stories (Phases 3–6)**: после завершения Phase 2; US1 → US2 последовательно (общие файлы `whitelist.py`, `api.py`, тест-модули), US3 независима (только `static/index.html`), US4 после US1/US2 (сверка и дедупликация поверх исправленного кода)
- **Polish (Phase 7)**: T023 после подтверждения живой проверкой (T009)

### User Story Dependencies

- **US1 (P1)**: после Foundational; не зависит от других stories
- **US2 (P2)**: после Foundational; использует исправленный `add` из US1 (идемпотентный путь), файлы пересекаются — выполнять после US1
- **US3 (P3)**: после Foundational; файловое пересечение с US1/US2 отсутствует — может идти параллельно
- **US4 (P3)**: после US1, US2, US3 (содержит регрессионную сверку и полный прогон тестов)

### Within Each User Story

- Тесты пишутся FIRST и падают на текущем коде (кроме T004 — фиксирует корректное поведение)
- `whitelist.py` (семантика файла) → `utils.py` (auth/rate-limit) → `api.py` (HTTP-карта)
- Ручная проверка на живом сервере — после авто-тестов своей story

### Parallel Opportunities

- T003 [P] — параллельна T002
- T004, T005, T006 [P] — разные тест-модули US1
- T010, T011 [P] — разные тест-модули US2
- T012 [P] (`utils.py`) ∥ T014 [P] (`whitelist.py`) — разные файлы; T013 после T012, T015 после T014 (тот же файл)
- T021 [P] ∥ T022 [P] — независимые проверки US4
- US3 (T018) ∥ US2 — разные файлы (`static/index.html` vs бэкенд)

---

## Parallel Example: User Story 1

```bash
# Тесты US1 — стартуют вместе (разные файлы):
Task: "tests/test_uuid.py — вектор Notch"
Task: "tests/test_whitelist.py — идемпотентность и регистр"
Task: "tests/test_api.py — повторное добавление → 200"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup (T001)
2. Phase 2: Foundational (T002, T003) — блокирует всё
3. Phase 3: US1 (T004–T009)
4. **STOP and VALIDATE**: основной поток на реальном сервере (T009)
5. Deploy/demo если готов

### Incremental Delivery

1. Setup + Foundational → среда готова
2. US1 → основной поток работает (MVP) → демо
3. US2 → безопасные ошибки → демо
4. US3 → отзывчивый UI → демо
5. US4 → регрессионная защита + дедупликация
6. Polish → конституция

---

## Notes

- [P] = разные файлы, нет зависимостей от незавершённых задач
- Задачи, правящие один файл (`whitelist.py`, `utils.py`, `api.py`), выполняются последовательно
- Каждое исправление дефекта ссылается на research (R1–R8) и контракты; внешнее поведение меняется только в перечисленных в contracts/api.md пунктах (FR-009)
- Секреты не попадают в ответы/логи/дифф (FR-005, принцип II); env-контракт неизменен (FR-010)
- Commit после каждой задачи или логической группы; checkpoint — точка независимой валидации

---

## Заметки ручной проверки на живом сервере (T009, T017, T019) — 2026-12-31

Все три ручные задачи выполнены на живом локальном сервере **Minecraft Java 1.21.1 + NeoForge 21.1.269**
(Temurin OpenJDK 21.0.13.1, каталог `/home/ppljc/mcserver`), приложение запущено через
`uv run uvicorn main:app` на `127.0.0.1:8080` с локальным env-файлом `/home/ppljc/mcserver/wadder.env`.
Параметры сервера: `online-mode=false`, `white-list=true`, `enable-rcon=true` (`127.0.0.1:25575`,
пароль совпадает с `WADDER_MCRCON_PASSWORD`).

**Важная деталь конфигурации сервера**: ванильный ключ включения белого списка — `white-list` (через
дефис). На первом старте в `server.properties` был записан неизвестный ключ `whitelist=true`, который
сервер игнорирует (`white-list` оставался `false`, и не-добавленный игрок проходил вход). Исправлено на
`white-list=true` + команда консоли `whitelist on`; только после этого проверялось вхождение/не-вхождение.
При проверке RCON у NeoForge он встроен (`enable-rcon`, `rcon.port`, `rcon.password`, порт по умолчанию
25575), но по умолчанию выключен — после `enable-rcon=true` в логе `RCON running on 0.0.0.0:25575`.

### T009 — основной поток и идемпотентность (quickstart §2 шаги 1–2)

Вход игрока проверялся по протоколу Minecraft Java 1.21.1 (handshake → login start → ответ сервера) на
`127.0.0.1:25565` — не по одному лишь файлу.

| Шаг | Фактический результат |
|-----|----------------------|
| Не-добавленный ник `NotWhiteGuy` | Kick с `multiplayer.disconnect.not_whitelisted` (whitelist реально отклоняет) |
| Add `OfflineHero` | 200 `{"detail":"Added with UUID: \"f92d6fb0-0403-3fad-8edb-121ca4ba15ac\""}` |
| Вход `OfflineHero` сразу после add | `Login Success`, никнейм совпадает, UUID совпадает с выведенным офлайн-UUID |
| Повторный add `OfflineHero` (тот же ник) | 200, тело ответа побайтово идентично первому; записей в файле по-прежнему 1; повторный вход — `Login Success` |
| Повторный add `offlinehero` (другой регистр) | 200 `uuid: "50266913-68e3-30df-8e38-52ce000a66ed"`, ровно **1** запись на `lower(name)` — `{"name":"offlinehero","uuid":"50266913-..."}` (идентично одиночному add `offlinehero`); вход под `offlinehero` — `Login Success` с этим UUID |

### T017 — отказ и восстановление RCON, невалидный ввод (quickstart §2 шаги 3–4)

RCON-отказ моделировался без перезапуска игрового сервера: временный второй экземпляр приложения на
порту 8081 с неверным `WADDER_MCRCON_PASSWORD` (порт 8080 и живой сервер не тронуты; после прогона 8081 остановлен).

| Шаг | Фактический результат |
|-----|----------------------|
| Add `RecoveryHero` при нерабочем RCON | 500 `{"detail":"Whitelist file updated, but server reload failed"}` (названа отказавшая половина, без секретов/путей/трейсов) |
| Состояние файла и сервера после этого 500 | `RecoveryHero` есть в `whitelist.json` (JSON валиден, права `0600`, временных `.whitelist-*` файлов не осталось), но в память сервера ещё не применён — вход `RecoveryHero` даёт kick `not_whitelisted` (расхождение не скрыто) |
| `/api/reload-whitelist` при нерабочем RCON | 500 `{"detail":"Server reload failed"}` |
| После восстановления RCON: «Reload W» (8080) | 200 `{"detail":"Whitelist reloaded"}`; в логе сервера `[Rcon: Reloaded the whitelist]`; вход `RecoveryHero` → `Login Success` (игрок принят) |
| Невалидный ввод: `""`, `"   "`, 17 символов (`ABCDEFGHIJKLMNOPQ`), `"bad name"`, `"nick!"`, `"§aNick"` | Каждый → 400 `{"detail":"Invalid username"}`; SHA-256 `whitelist.json` до и после всех отказов идентичен (`22b69d40…c43a1aa`), файл не тронут |
| Неверный пароль (`password_hash` из нулей) | 403 `{"detail":"Invalid password"}`, файл не изменён |

### T019 — отзывчивость UI и серия повторных запросов (quickstart §2 шаг 5)

Метод: на ноуте не установлен браузер, поэтому реальный блок `<script defer>` из `static/index.html`
выполнен в Node.js (`vm`) с моком DOM-элементов и управляемым `fetch` — проверялись реальные обработчики
страницы (все 15 утверждений прошли). В браузере визуально страница не открывалась; проверена логика JS.

Проверено на JS страницы (15/15):
- во время in-flight запроса `loading` не имеет класса `hidden` (индикатор виден), обе кнопки `disabled=true`;
- повторные клики во время запроса не порождают новых `fetch` (браузер не шлёт click по disabled-кнопке);
- после ответа `loading` скрыт, блок `response` виден, кнопки разблокированы, текст ровно `<status>: <detail>`;
- `password_hash` в теле запроса — `MD5(password)` (`wadder` → соответствующий md5-hex);
- ответ 429 показывается как `429: Too many requests. Please wait 1 second.`, кнопки разблокированы;
- обработчик кнопки «Reload W» показывает `200: Whitelist reloaded`;
- сетевой сбой (`fetch` отклонён) → `Network error: Request failed`, индикатор скрыт, кнопки разблокированы (индикатор не «залипает»);
- не-JSON ответ → `502: Invalid server response`, индикатор скрыт, кнопки разблокированы.

Живая серия одновременных запросов (FR-007): 6 параллельных `POST /api/add-to-whitelist` с одним ником
`BurstNick` по барьеру синхронизации → статусы ровно `1 × 200 + 5 × 429` (200 с обычным телом, 429 с
`Too many requests. Please wait 1 second.`); в `whitelist.json` валидный JSON и **ровно 1** запись на
`BurstNick`, игрок после серии принимается сервером.

### Регрессионный прогон и финальное состояние

`uv run pytest` — **28 passed** (без живого сервера, mcrcon заглушён).

По итогам проверок добавленные для тестов записи (`offlinehero`, `RecoveryHero`, `BurstNick`) убраны:
`whitelist.json` восстановлен к трём записям (`TestPlayer1`, `TestPlayer2`, `TestPlayer3`) и перечитан
через `POST /api/reload-whitelist` (200); `whitelist list` в консоли сервера подтверждает те же 3 игрока.
Minecraft-сервер и приложение на `http://127.0.0.1:8080` оставлены запущенными.
