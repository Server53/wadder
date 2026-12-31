# Implementation Plan: Язык интерфейса, цветовая тема и верхний отступ

**Branch**: `006-i18n-theme-toggle` | **Date**: 2026-12-31 | **Spec**: [spec.md](./spec.md)

## Summary

Добавить на единственную статическую страницу `static/index.html` переключатели языка (RU/EN) и цветовой темы (светлая/тёмная) в шапку страницы. Начальные значения при первом визите определяются из системных настроек (`navigator.language(s)` и `prefers-color-scheme`), ручной выбор сохраняется в `localStorage` и имеет приоритет. Все статические и динамические тексты интерфейса (включая известные серверные ошибки/статусы) берутся из словарей переводов на чистом JavaScript без зависимостей. Темы оформляются через CSS custom properties и атрибут `data-theme` на `<html>`, с ранней инициализацией в `<head>` против мигания темы. Огромный верхний отступ (`main { padding-top: 20vh }` и центрирование `justify-content: center`) заменяется на компактный верхний отступ `24px` и `justify-content: flex-start`. Серверный API (`api.py`) и логика UUID/whitelist не меняются.

## Technical Context

**Language/Version**: Python 3.13 (только существующий сервер раздачи статики), браузерный HTML5 + CSS3 + vanilla JavaScript (ES2020+)

**Primary Dependencies**: Существующие FastAPI/uvicorn для раздачи `static/index.html`, CryptoJS (уже подключён); новых зависимостей и фреймворков нет

**Storage**: `localStorage` браузера пользователя (ключи `wadder.lang`, `wadder.theme`); серверное хранилище не затрагивается

**Testing**: pytest (существующие тесты `tests/test_static_ui.py`, при необходимости новые статические проверки HTML/JS и JS-синтаксис через `node --check`, если node доступен; ручная проверка в браузере по quickstart.md)

**Target Platform**: Современные desktop и mobile браузеры (Firefox/Chrome/Safari), ширина экрана от 320px

**Project Type**: web-service (одностраничный статический фронтенд, обслуживаемый FastAPI)

**Performance Goals**: Переключение языка/темы мгновенное (< 100 мс, один клик, без сетевых запросов); отсутствие мигания неверной темы при загрузке

**Constraints**: Без новых зависимостей и без сборщика (Principle IV); `localStorage` обёрнут в try/catch (приватный режим); кнопки переключателей не должны ломать мобильную вёрстку и существующие проверки `test_static_ui.py`

**Scale/Scope**: 1 HTML-файл (`static/index.html`), 2 новых тестовых файла/дополнения в `tests/`, ~20 ключей словаря переводов, 10 известных серверных сообщений

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Принцип | Статус | Подтверждение |
|---------|--------|---------------|
| I. Offline-Mode UUID Correctness | PASS | Деривация UUID, отправка `username` и формат запросов не меняются; меняются только отображаемые подписи. |
| II. Non-Negotiable Security Posture | PASS | Пароль по-прежнему хешируется MD5 через CryptoJS и не сохраняется; в `localStorage` хранятся только язык и тема (не секреты). Серверные ответы вставляются через `textContent`, без `innerHTML`. |
| III. Fail-Closed and Recoverable Mutations | PASS | Логика мутаций, частичного успеха (`Whitelist file updated, but server reload failed`) и удаления не меняется; меняется только локализация отображаемого текста при сохранении различения сценариев по `response.status` и точному сырому `detail`. |
| IV. Minimal Fixed Technology Stack | PASS | Только статический HTML + vanilla JS в `static/index.html`; новые зависимости, фреймворки и сборщики не добавляются. |
| V. Verifiable Simplicity | PASS | Изменения локализованы в одном файле `static/index.html`; покрываются автоматическими тестами без живого сервера и документированной ручной проверкой. |

Нарушений конституции нет, Complexity Tracking не требуется.

## Project Structure

### Documentation (this feature)

```text
specs/006-i18n-theme-toggle/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output (UI contract)
└── tasks.md             # Phase 2 (/skill:speckit-tasks)
```

### Source Code (repository root)

```text
static/
└── index.html           # Единственный изменяемый продуктовый файл: CSS-темы, шапка с переключателями, i18n-словари, ранняя инициализация

tests/
├── test_static_ui.py    # Существующие проверки (сохраняют прохождение)
└── test_i18n_theme_ui.py # Новые статические проверки переключателей, словарей, отступа и CSS-переменных
```

**Structure Decision**: Одностраничный статический фронтенд живёт целиком в `static/index.html`, который раздаёт FastAPI. Вынос JS/CSS в отдельные файлы не требуется (YAGNI, Principle V), серверный код `api.py` остаётся неизменным.

## Решения по реализации (сводка для tasks)

1. **CSS-темы и отступы**:
   - На `body`, `input`, `button`, `table` и др. ввести цвета через переменные `:root` (светлая) и `:root[data-theme="dark"]` (тёмная): фон, цвет текста, фон/бордер полей и кнопок, цвет ссылок, фон таблицы/зебры при необходимости. Учесть `color-scheme: light` / `dark` для нативных контролов.
   - В `main` заменить `padding-top: 20vh` на `padding-top: 24px` и `justify-content: center` на `justify-content: flex-start` (на мобильных в media query уже `padding-top: 24px`, сохранить ≤ 24px). Footer остаётся в потоке после `</main>` (проверка `test_footer_in_flow_after_main`).
2. **Разметка шапки**:
   - Внутри `<header>` (или верхней панели внутри `header`, до `<hr>`) добавить блок `.preferences` с двумя кнопками: `#lang-toggle` (текст вида `EN` / `RU` — показывает целевой язык или текущий с ясной подписью; зафиксировать в контракте: отображает текущий язык переключения, например `RU / EN` или флаг/код активного языка) и `#theme-toggle` (иконка/подпись светлой/тёмной темы, локализуемый `title`/`aria-label`).
   - В мобильном media query `.preferences` выстраивается в ряд по центру (`flex-wrap: wrap`, `gap: 8px`), кнопки с `min-height: 44px` (на мобильных) без растягивания на 100% ширины (`header .preferences button { width: auto; }`), чтобы правило `.form input, .form button` их не задевало (кнопки вне `.form`).
3. **Ранняя инициализация против мигания (FOUC)**:
   - Маленький синхронный `<script>` в `<head>` до CSS/контента читает сохранённые `wadder.lang` и `wadder.theme` из `localStorage` (в `try/catch`) либо вычисляет системные (`navigator.languages`/`navigator.language`: начинается с `ru` (case-insensitive) → `ru`, иначе `en`; `window.matchMedia('(prefers-color-scheme: dark)').matches` → `dark`, иначе `light`) и сразу ставит `document.documentElement.dataset.theme` и `document.documentElement.lang`. Основной скрипт при инициализации вызывает `applyLanguage(initialLang)` (один раз при загрузке, чтобы локализовать статический HTML и `title`).
4. **Словари и локализация**:
   - Объект `I18N = { ru: {...}, en: {...} }` в основном скрипте. Русские строки из словаря сохраняют существующие литералы (`"Скопировать UUID"`, `"Скопировано"` и т.д.), чтобы продолжали проходить ассерты `test_static_ui.py` по поиску подстрок в HTML.
   - Статические элементы помечаются `data-i18n` (текст) и `data-i18n-placeholder` (placeholder), включая заголовок `h2`, плейсхолдеры `password`/`username`, кнопки Add/Reload/View, заголовки таблицы (`Игрок`, `UUID`, `Действие`) и ссылку `#not-admin` (текст «Not an admin of Server53?» / русский аналог). Бренд `WAdder` и `h1` не трогаем. Атрибут `html lang` переключается (`ru`/`en`).
   - Динамические тексты (статусы whitelist, ошибки копирования, подтверждение удаления, кнопки «Удалить»/«Скопировать UUID» в уже отрисованных строках, alert для `#not-admin`) генерируются через функцию `t(key, params)`. При смене языка:
     - обновляются все `[data-i18n]` и placeholders;
     - кнопки в существующих строках таблицы переподписываются (или таблица перерисовывается из закэшированного массива `lastEntries`, сохраняя fallback-поля только если просто; проще обновить текст кнопок по классам и сохранить функцию `copyUuid`);
     - последнее сообщение статуса whitelist и блок `#response` хранятся как структура `{ key/rawDetail, status, params }` и пере-рендериваются на новом языке.
   - Подтверждение удаления (`confirm`) и `alert` используют текущий язык на момент клика.
5. **Перевод серверных сообщений (FR-011)**:
   - Функция `translateServerDetail(rawDetail)` сопоставляет точные строки из `api.py`:
     - `Too many requests. Please wait 1 second.`
     - `Invalid password`
     - `Invalid username`
     - `Whitelist file unavailable`
     - `Whitelist file updated, but server reload failed`
     - `Whitelist reloaded`
     - `Player not found`
     - `Removed from whitelist`
     - `Invalid server response` / `Request failed` (локальные fallback-строки клиента)
     - Префикс `Added with UUID: "..."` (через regex, UUID подставляется без изменений)
   - Если строка не найдена — возвращается исходный `rawDetail` как есть.
   - `responseUpdateData(status, rawDetailOrKey)` сохраняет `{ status, rawDetail }` для возможности повторного перевода при смене языка. Поведение ветвления `if (detail === "Whitelist file updated, but server reload failed")` остаётся основано на **сыром** ответе сервера до перевода.
6. **Переключатели и хранение**:
   - Клик по языку переключает `ru` ↔ `en`, сохраняет `wadder.lang`, вызывает `applyLanguage`.
   - Клик по теме переключает `light` ↔ `dark`, сохраняет `wadder.theme`, ставит `data-theme` и `color-scheme`.
   - Доступ к `localStorage` — через обёртки `safeGet`/`safeSet` в `try/catch`.
7. **Тесты**:
   - Новый `tests/test_i18n_theme_ui.py` проверяет: наличие `#lang-toggle` и `#theme-toggle` вверху страницы; отсутствие `padding-top: 20vh` в CSS; наличие обоих словарей `ru` и `en`, ключей `localStorage`, `matchMedia('(prefers-color-scheme: dark)')`, `navigator.language`, `data-theme`, CSS-переменных и таблицы переводов известных серверных строк; отсутствие изменений в `api.py` (не требуется проверять).
   - Существующие `tests/test_static_ui.py` должны проходить без ослабления ассертов (при необходимости проверить regex `footer` и `media_blocks` после правок CSS — сохранить форматирование отступов медиа-блоков, ожидаемое регуляркой `r"@media[^{]*max-width[^{]*\{(.*?)\n    \}"`).
