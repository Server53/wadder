---
description: "Task list for Просмотр whitelist сервера"
---

# Tasks: Просмотр whitelist сервера

**Input**: Design documents from `/specs/003-view-whitelist/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/view-whitelist.md, quickstart.md

**Tests**: Включены — план и quickstart.md предусматривают проверку через pytest.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

**Constitution Check**: Задачи удовлетворяют принципам I (Offline-Mode UUID Correctness — чтение возвращает записи как есть, без изменения UUID), II (Non-Negotiable Security Posture — существующий `__authorize_request`, constant-time проверка, вывод через `textContent`, без утечек секретов), III (Fail-Closed and Recoverable Mutations — операция только читает, ошибки без путей/трассировок), IV (Minimal Fixed Technology Stack — без новых зависимостей и сборщиков) и V (Verifiable Simplicity — чтение в `whitelist.py`, HTTP в `api.py`, UI в `static/index.html`, автотесты pytest и ручная проверка T012). Отклонений от принципов нет.

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Проект уже настроен (Python 3.13, FastAPI, pytest); новых зависимостей не требуется.

- [X] T001 Убедиться, что окружение и существующие тесты проходят: `uv run pytest tests/test_api.py tests/test_whitelist.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Новая публичная функция чтения в `whitelist.py` нужна эндпоинту US1; блокирующих инфраструктурных изменений нет.

- [X] T002 Реализовать публичную функцию `read() -> list[dict]` в `whitelist.py`, делегирующую `__read()`, возвращающую только ключи `name` и `uuid` в исходном порядке и регистре согласно полям `Whitelist Entry.name` и `Whitelist Entry.uuid` в data-model.md (неизменность ограничений определена в data-model.md)

**Checkpoint**: `whitelist.read()` возвращает данные или поднимает `WhitelistUnavailable` — можно начинать US1.

---

## Phase 3: User Story 1 - Просмотр списка игроков после ввода пароля (Priority: P1) 🎯 MVP

**Goal**: Оператор по общему паролю получает и видит актуальный whitelist (ник и UUID); пустой список показывает явное сообщение; после успешного добавления список авто-обновляется.

**Independent Test**: Ввести верный пароль, нажать «Показать whitelist» и убедиться, что отображаются все пары «ник — UUID» из `whitelist.json`; при пустом файле — «Список пуст»; при неверном пароле — ошибка без списка.

### Tests for User Story 1

- [X] T003 [P] [US1] Добавить тесты `whitelist.read()` (возврат записей в порядке файла, фильтрация лишних ключей, пустой список, `WhitelistUnavailable` на повреждённом/отсутствующем файле) в `tests/test_whitelist.py`
- [X] T004 [P] [US1] Добавить API-тесты `POST /api/view-whitelist`: 200 с полным списком, 200 с пустым `[]`, 403 при неверном пароле, 422 без `password_hash` (ограничение поля `ViewWhitelistData.password_hash` из data-model.md), отсутствие ключа `whitelist` в ответах ошибок в `tests/test_api.py`

### Implementation for User Story 1

- [X] T005 [US1] Добавить модель `ViewWhitelistData` с полем `password_hash` (правила в data-model.md `ViewWhitelistData.password_hash`) и эндпоинт `POST /api/view-whitelist` в `api.py` через `__authorize_request` и `whitelist.read()`, возвращая `{"whitelist": [...]}`; `WhitelistUnavailable` → 500 `"Whitelist file unavailable"`, 403 `"Invalid password"` без утечек путей (зависит от T002)
- [X] T006 [US1] Добавить в `static/index.html` кнопку «Показать whitelist», контейнер списка (`<ul>`/таблица) и JS-функцию загрузки с MD5 хешем пароля из общего поля через CryptoJS, выводом только `name`/`uuid` через `textContent`, явным сообщением «Список пуст» при `[]` и понятной ошибкой (скрывая/не показывая данные) при 403/500
- [X] T007 [US1] В `static/index.html` после успешного ответа `add-to-whitelist` автоматически вызывать функцию загрузки whitelist (показывая список, даже если он ещё не отображался)

**Checkpoint**: US1 полностью работает и проверяется независимо (MVP).

---

## Phase 4: User Story 2 - Повторное обновление списка и защита от злоупотреблений (Priority: P2)

**Goal**: Повторный запрос возвращает свежие данные; общий rate limit (1 зап/с на IP) отклоняет частые запросы с 429; при недоступном/повреждённом файле — контролируемая ошибка без путей.

**Independent Test**: Изменить `whitelist.json`, повторно запросить список после паузы > 1 с и увидеть обновление; серия быстрых запросов даёт 429 и сообщение о необходимости подождать.

### Tests for User Story 2

- [X] T008 [P] [US2] Добавить API-тесты в `tests/test_api.py`: 429 с `"Too many requests. Please wait 1 second."` при повторном запросе в пределах окна лимита, 500 `"Whitelist file unavailable"` на повреждённом файле без путей в ответе, неизменность содержимого/mtime `whitelist.json` и отсутствие RCON-вызовов при чтении

### Implementation for User Story 2

- [X] T009 [US2] Проверить и при необходимости скорректировать обработку ответов в JS-функции загрузки списка в `static/index.html`: при 429 прежние данные остаются видимыми, но рядом показывается сообщение о необходимости подождать и о том, что список мог измениться; повторное нажатие после паузы показывает свежую версию
- [X] T010 [US2] В `static/index.html` обработать 429 от авто-запроса после успешного добавления: добавление остаётся успешным, пользователю показывается подсказка подождать и нажать «Показать whitelist» вручную (research.md R4, Assumptions spec.md)

**Checkpoint**: US1 и US2 работают независимо, лимиты и ошибки отображаются корректно.

---

## Phase 5: Polish & Cross-Cutting Concerns

- [X] T011 Запустить автоматическую проверку `uv run pytest tests/test_api.py tests/test_whitelist.py` и полный `uv run pytest` (быстрый прогон всех существующих тестов без регрессий)
- [X] T012 [P] Выполнить ручную проверку по сценариям `specs/003-view-whitelist/quickstart.md` (п. 1–6) при доступном локальном запуске сервера

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: без зависимостей
- **Foundational (Phase 2, T002)**: блокирует эндпоинт US1 (T005)
- **User Stories (Phase 3+, 4)**: зависят от T002; US1 включает фронтенд-каркас (T006), на который опирается UI-часть US2 (T009–T010), хотя бэкенд US2 (T008) независим
- **Polish (Phase 5)**: после завершения выбранных историй

### Parallel Opportunities

- T003 и T004 можно выполнять параллельно (разные файлы `tests/test_whitelist.py` и `tests/test_api.py`)
- T008 (тесты в `tests/test_api.py`) можно выполнять параллельно с фронтенд-задачами T009/T010 (`static/index.html`)
- T011 и T012 независимы по файлам (T012 — ручная проверка)

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Выполнить T001–T002 (чтение из файла).
2. Выполнить Phase 3 (T003–T007): API + кнопка + отображение + авто-обновление.
3. Проверить независимо — это MVP фичи.

### Incremental Delivery

1. US1 → проверка → MVP.
2. US2 (T008–T010) → проверка 429/500/read-only и UX авто-обновления.
3. Polish (T011–T012) → полный прогон и quickstart.
