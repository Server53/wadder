# Implementation Plan: Таблица вайтлиста и мобильный интерфейс

**Branch**: `005-whitelist-ui-mobile` | **Date**: 2026-12-31 | **Spec**: [spec.md](./spec.md)

## Summary

Устранить наложение ссылки «Not an admin of Server53?» на список игроков за счёт перевода подвала из `position: absolute` в нормальный поток документа, вывести whitelist таблицей с колонками игрока и действий, заменить постоянный вывод UUID кнопкой «Скопировать UUID» (через `navigator.clipboard.writeText` с временным выделяемым полем при ошибке) и адаптировать страницу под ширину от 320 px. На мобильном таблица сохраняет колонки внутри контейнера с собственной горизонтальной прокруткой (`overflow-x: auto`), без горизонтальной прокрутки страницы. Изменения логики и вёрстки — только в `static/index.html` (CSS и vanilla JS), автоматические проверки — в новом `tests/test_static_ui.py`; серверные эндпоинты, аутентификация и формат ответов не меняются.

## Technical Context

**Language/Version**: Python 3.13 (существующий бэкенд без изменений), HTML5 + CSS3 + vanilla JavaScript (ES6+) в одном файле

**Primary Dependencies**: существующий FastAPI StaticFiles для раздачи `static/`; внешний CryptoJS только для хеширования пароля (не меняется); новых зависимостей и сборщиков нет

**Storage**: N/A для клиентской части (состояние списка — существующий DOM и ответ `POST /api/view-whitelist`; клиентское хранилище не используется)

**Testing**: существующий `pytest` (`tests/`) для регрессии бэкенда и проверки раздачи статики/базовых инвариантов разметки; ручная проверка в браузере по `quickstart.md` (включая эмуляцию ширин 320/375/414 px и сбой Clipboard API)

**Target Platform**: Linux-сервер в Docker за TLS-терминацией; современные мобильные и настольные браузеры (iOS Safari, Android Chrome, desktop Chrome/Firefox/Safari)

**Project Type**: web-service — статический фронтенд (`static/index.html`) поверх существующего FastAPI API

**Performance Goals**: отклик UI на кнопку копирования и подтверждение — < 1 секунды (SC-002), без перерисовки/перезапроса списка при копировании; плавная прокрутка таблицы на 200 строк (SC-001)

**Constraints**: без новых зависимостей, фреймворков и сборки (принцип IV); не использовать deprecated API (в т.ч. не полагаться на `document.execCommand`); не принимать/не передавать UUID на сервер (принцип I); сохранить `confirm()` удаления, обработку 403/404/429/500 и блокировку кнопок при операциях

**Scale/Scope**: 1 файл реализации `static/index.html`, 1 новый тестовый модуль статических/UI-инвариантов при необходимости, список от 0 до ~200+ строк

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **I. Offline-Mode UUID Correctness**: удовлетворяется — вычисление UUID и серверная запись не меняются; кнопка копирования берёт UUID только из уже полученной с сервера записи (`entry.uuid`), клиент никогда не отправляет UUID в мутации.
- **II. Non-Negotiable Security Posture**: удовлетворяется — эндпоинты и аутентификация не меняются; пароль по-прежнему хешируется существующей функцией; значения никнейма вставляются через `textContent` (защита от XSS), UUID не попадает в URL, логи или сообщения ошибок сервера; новых внешних ресурсов/зависимостей нет.
- **III. Fail-Closed and Recoverable Mutations**: удовлетворяется — удаление по-прежнему вызывает `removeFromWhitelist` с `confirm()` и существующими ветками ответов; копирование UUID является чисто локальным действием, не меняющим файл или сервер, а при сбое копирования не вызывает повторных сетевых запросов.
- **IV. Minimal Fixed Technology Stack**: удовлетворяется — статический `static/index.html` + vanilla JS без фреймворков, пакетов и шага сборки; `navigator.clipboard` — встроенный современный API браузера.
- **V. Verifiable Simplicity**: удовлетворяется — вся логика остаётся в существующих функциях рендера списка в `static/index.html`, без новых модулей и абстракций; проверка через существующий `pytest` и документированный ручной сценарий `quickstart.md`.

Повторная проверка после Phase 1: дизайн `research.md`, `data-model.md`, `contracts/ui-whitelist-table.md` и `quickstart.md` использует только существующий DOM и ответ `/api/view-whitelist`, не добавляет зависимостей и не меняет серверные контракты — все гейты пройдены. Complexity Tracking не требуется.

## Project Structure

### Documentation (this feature)

```text
specs/005-whitelist-ui-mobile/
├── plan.md              # Этот файл
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   └── ui-whitelist-table.md
└── tasks.md             # Phase 2 output (/skill:speckit-tasks)
```

### Source Code (repository root)

```text
static/
└── index.html           # CSS раскладки/таблицы/адаптива, разметка <table> и футера, JS копирования UUID и фолбэка

tests/
├── test_api.py          # существующие контрактные тесты API (без изменений ожидаемого поведения)
└── test_static_ui.py    # новые проверки инвариантов HTML/CSS/JS-разметки (запланированы в tasks.md)
```

**Structure Decision**: Однопроектная структура: точечное изменение `static/index.html` плюс модуль статических тестов `tests/test_static_ui.py` согласно принципам IV и V; `api.py`, `whitelist.py` и `main.py` не затрагиваются.

## Complexity Tracking

Нарушений принципов конституции нет.
