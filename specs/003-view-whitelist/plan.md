# Implementation Plan: Просмотр whitelist сервера

**Branch**: `003-view-whitelist` | **Date**: 2026-12-31 | **Spec**: [spec.md](./spec.md)

## Summary

Добавить оператору возможность просматривать текущий whitelist (никнейм и UUID) через веб-интерфейс по общему паролю, с автоматическим обновлением списка после успешного добавления игрока. На бэкенде добавляется защищённый эндпоинт `POST /api/view-whitelist` с существующей проверкой пароля и rate limiting, читающий актуальный `whitelist.json` без записи и RCON-вызовов. На фронтенде — кнопка «Показать whitelist» рядом с существующими и блок отображения списка на vanilla JS.

## Technical Context

**Language/Version**: Python 3.13; HTML + vanilla JavaScript без сборщика

**Primary Dependencies**: FastAPI, pydantic, uvicorn, CryptoJS (уже подключён в `static/index.html`); новых зависимостей нет

**Storage**: Файл сервера `whitelist.json` (`environment.WHITELIST_PATH`), только чтение

**Testing**: pytest (`tests/`, FastAPI TestClient / httpx, без живого Minecraft-сервера)

**Target Platform**: Linux server / Docker-контейнер, браузер оператора

**Project Type**: web-service (FastAPI API + статический фронтенд)

**Performance Goals**: ответ и отображение списка < 2 с (SC-002); типичный whitelist — десятки записей

**Constraints**: строго read-only (0 записей файла, 0 RCON-команд — FR-004/SC-004); общий rate limit 1 запрос/с на IP и проверка MD5-дайджеста пароля через `utils.valid_password`; без утечек путей/трассировок в ошибках

**Scale/Scope**: 1 новый эндпоинт, 1 публичная функция чтения в `whitelist.py`, 1 кнопка и список в `static/index.html`, тесты в `tests/`

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **I. Offline-Mode UUID Correctness** — PASS: вывод UUID и сравнение никнеймов не меняются; чтение возвращает записи как есть из файла.
- **II. Non-Negotiable Security Posture** — PASS: используется существующий `__authorize_request` (rate limit по IP, затем constant-time проверка хеша пароля); пароль/секреты не логируются и не возвращаются; данные рендерятся через `textContent` (без XSS).
- **III. Fail-Closed and Recoverable Mutations** — PASS: операция не выполняет мутаций; при недоступном/повреждённом файле возвращается контролируемая 500 без путей и деталей; при 403/429 список не возвращается.
- **IV. Minimal Fixed Technology Stack** — PASS: только существующий стек (FastAPI, pydantic, vanilla JS), новых зависимостей и конфигурационных файлов нет.
- **V. Verifiable Simplicity** — PASS: чтение файла остаётся в `whitelist.py` (переиспользование приватного `__read`), HTTP — в `api.py`, UI — в `static/index.html`; поведение покрывается pytest без живого сервера.

Нарушений принципов нет; после Phase 1 повторная проверка — PASS (архитектура и контракты соответствуют перечисленным ограничениям).

## Project Structure

### Documentation (this feature)

```text
specs/003-view-whitelist/
├── plan.md              # Этот файл
├── research.md          # Phase 0
├── data-model.md        # Phase 1
├── quickstart.md        # Phase 1
├── contracts/           # Phase 1
│   └── view-whitelist.md
└── tasks.md             # Phase 2 (/skill:speckit-tasks)
```

### Source Code (repository root)

```text
api.py                   # POST /api/view-whitelist, модель запроса, обработка ошибок
whitelist.py             # публичная функция чтения списка поверх __read()
static/index.html        # кнопка «Показать whitelist», блок списка, авто-обновление после add
tests/
├── test_api.py          # тесты эндпоинта: 200/403/429/500, read-only, пустой список
└── test_whitelist.py    # тесты публичного чтения и WhitelistUnavailable
```

**Structure Decision**: существующая плоская структура одного Python-пакета и одного статического HTML-файла сохраняется; новые модули не создаются.

## Complexity Tracking

Нет нарушений Constitution Check — таблица не требуется.
