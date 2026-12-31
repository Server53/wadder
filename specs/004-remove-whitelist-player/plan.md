# Implementation Plan: Удаление игрока из whitelist

**Branch**: `004-remove-whitelist-player` | **Date**: 2026-12-31 | **Spec**: [spec.md](./spec.md)

## Summary

Добавить удаление игрока из `whitelist.json` по никнейму (без учёта регистра) через новый эндпоинт `POST /api/remove-from-whitelist` и кнопку удаления у каждой записи в списке на `static/index.html` с подтверждением через `confirm()`. Переиспользуются существующие `__authorize_request` (rate limit 1 req/s → проверка пароля), валидация `USERNAME_PATTERN`, атомарная запись `__write` и RCON-перезагрузка `whitelist.reload()`. При отсутствии игрока возвращается HTTP 404 без записи файла и без RCON-команды; при сбое перезагрузки после записи файла возвращается отдельное сообщение (HTTP 500, как в добавлении), явно указывающее, что файл уже обновлён.

## Technical Context

**Language/Version**: Python 3.13 (бэкенд), vanilla JavaScript + HTML (фронтенд без сборки)

**Primary Dependencies**: FastAPI, uvicorn, pydantic, mcrcon; фронтенд — существующий CryptoJS для MD5 пароля (новых зависимостей нет)

**Storage**: файл `whitelist.json` сервера (переменная `WADDER_WHITELIST_PATH` из `environment.py`), атомарная запись через temp-файл + `os.replace` + `chmod 0600`

**Testing**: pytest (`tests/test_api.py`, `tests/test_whitelist.py`, `MCRconStub` в `tests/conftest.py`)

**Target Platform**: Linux-сервер (Docker-контейнер за TLS-терминацией), браузер оператора

**Project Type**: web-service (FastAPI + статический HTML/JS)

**Performance Goals**: операция удаления end-to-end < 5 секунд (SC-002); 1 запрос/с на клиента по существующему `RateLimiter`

**Constraints**: без новых зависимостей и фреймворков (принцип IV); секреты только из env, сравнение пароля через `utils.valid_password`; запись файла атомарная с правами 0600; никаких путей/трейсбеков в ответах (принципы II, III)

**Scale/Scope**: 1 новый HTTP-эндпоинт, 1 функция в `whitelist.py` (`remove`), UI-элементы в `static/index.html`, модульные и API-тесты

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **I. Offline-Mode UUID Correctness**: удовлетворяется — сравнение никнейма без учёта регистра (`entry['name'].lower() == username.lower()`), удаляются все записи с таким ником (дублей не остаётся), UUID не принимается от клиента, логика вычисления UUID не меняется.
- **II. Non-Negotiable Security Posture**: удовлетворяется — эндпоинт вызывает общий `__authorize_request` (rate limit 429 до проверки пароля, константное сравнение хеша в `utils.valid_password` → 403), никнейм проверяется по строгому allowlist `^[A-Za-z0-9_]{1,16}$` до чтения/записи, RCON-команда фиксированная (`whitelist reload`) без конкатенации ввода, запись через существующий `__write` (temp + rename + 0600).
- **III. Fail-Closed and Recoverable Mutations**: удовлетворяется — деструктивная операция явно специфицирована и согласована в spec.md (прямое требование принципа); валидация до первой записи; при 404/400/403/429/500-unavailable файл и RCON не трогаются; запись файла и `whitelist reload` раздельно наблюдаемы (ответ 500 «файл обновлён, но перезагрузка не удалась»); результат reload проверяется в `whitelist.reload()`. Отступление от «идемпотентности повторного добавления» к 404 при повторном удалении прямо предписано уточнением в spec.md (FR-008, Clarifications) и не противоречит принципу III.
- **IV. Minimal Fixed Technology Stack**: удовлетворяется — только существующий стек, новых зависимостей нет.
- **V. Verifiable Simplicity**: удовлетворяется — HTTP в `api.py`, логика файла в `whitelist.py`, фронтенд в `static/index.html`; поведение покрывается pytest без живого сервера и ручной проверкой по `quickstart.md`.

Повторная проверка после Phase 1: дизайн `contracts/remove-whitelist-player.md`, `data-model.md` и `quickstart.md` не вводит новых компонентов, зависимостей или отступлений — все гейты по-прежнему пройдены. Обоснование в Complexity Tracking не требуется.

## Project Structure

### Documentation (this feature)

```text
specs/004-remove-whitelist-player/
├── plan.md              # Этот файл
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   └── remove-whitelist-player.md
└── tasks.md             # Phase 2 output (/skill:speckit-tasks)
```

### Source Code (repository root)

```text
api.py                   # модель RemoveFromWhitelistData + POST /api/remove-from-whitelist
whitelist.py             # функция remove(username) -> None (при отсутствии игрока выбрасывает PlayerNotFound)
static/index.html        # кнопка удаления у каждого <li>, confirm(), обработка ответов, обновление списка
tests/
├── test_api.py          # контрактные тесты эндпоинта (200, 400, 403, 404, 429, 500 файл, 500 reload)
└── test_whitelist.py    # тесты whitelist.remove (case-insensitive, все дубли, 404-эквивалент без записи, ошибки файла)
```

**Structure Decision**: Однопроектная структура репозитория: изменения точечно в существующих модулях согласно разделению ответственности принципа V.

## Complexity Tracking

Нарушений принципов конституции нет.
