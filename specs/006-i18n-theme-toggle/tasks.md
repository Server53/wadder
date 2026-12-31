---

description: "Task list for feature implementation"
---

# Tasks: Язык интерфейса, цветовая тема и верхний отступ

**Input**: Design documents from `/specs/006-i18n-theme-toggle/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ui-contract.md, quickstart.md

**Tests**: Тесты включены, так как Principle V конституции требует автоматических тестов публичного поведения, а план выделяет `tests/test_i18n_theme_ui.py`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Можно выполнять параллельно (разные файлы, нет зависимостей от незавершённых задач)
- **[Story]**: US1 (язык), US2 (тема), US3 (верхний отступ)
- Продуктовые правки почти все находятся в одном файле `static/index.html` — последовательность внутри файла обязательна во избежание конфликтов

## Path Conventions

- Статический фронтенд: `static/index.html`
- Тесты pytest: `tests/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Подготовка к локализованным правкам без изменения инфраструктуры

- [X] T001 Зафиксировать исходное состояние: запустить `uv run pytest tests/ -q` и убедиться, что существующие тесты зелёные до правок `static/index.html`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Общие механизмы хранения предпочтений, ранней инициализации и словарей, нужные обеим P1-историям

**⚠️ CRITICAL**: До завершения Phase 2 реализацию историй не начинать

- [X] T002 Добавить в `static/index.html` синхронный `<script>` в `<head>` (до `<style>`) для раннего определения предпочтений без мигания темы: чтение сохранённых значений через `try/catch` обёртки `safeGet(key)`/`safeSet(key,value)` из `localStorage` по ключам `wadder.lang` и `wadder.theme` строго по допустимым значениям сущностей `Preferences.lang` и `Preferences.theme` из data-model.md (`"ru"`/`"en"`, `"light"`/`"dark"`); при отсутствии валидного сохранённого значения — язык из `navigator.languages[0] || navigator.language` (`ru*` → `ru`, иначе `en`) и тема из `window.matchMedia('(prefers-color-scheme: dark)').matches` (`dark`/`light`); скрипт сразу выставляет `document.documentElement.lang` и `document.documentElement.dataset.theme`
- [X] T003 Добавить в основной скрипт `static/index.html` базовые функции состояния языка `currentLang`, `t(key, params)`, `safeGet`/`safeSet` (или общие с head-скриптом безопасные функции) и заготовку объекта `I18N = { ru: {...}, en: {...} }`, где русские значения сохраняют существующие русские литералы страницы

**Checkpoint**: Базовый каркас хранения и определения языка/темы готов, истории могут выполняться последовательно

---

## Phase 3: User Story 1 - Переключение языка интерфейса (Priority: P1) 🎯 MVP

**Goal**: Интерфейс автоматически открывается на языке системы (ru/en) и мгновенно переводится кнопкой вверху страницы без потери состояния формы и списка игроков; известные серверные ошибки переводятся, ручной выбор сохраняется.

**Independent Test**: Открыть страницу с очищенным `localStorage` при русской и английской локали браузера, проверить язык; ввести значения в поля, загрузить список, переключить язык кнопкой `#lang-toggle` — все статические и динамические тексты сменились, поля и список сохранились; перезагрузить — выбранный язык сохранился.

### Tests for User Story 1

- [X] T004 [P] [US1] Создать тесты языка в `tests/test_i18n_theme_ui.py`: наличие `<button id="lang-toggle"` внутри `<header>`, атрибутов `data-i18n`/`data-i18n-placeholder` на статических подписях и placeholders, словарей `ru` и `en` с одинаковым набором ключей, ключей `wadder.lang`, функций определения локали (`navigator.language`) и перевода серверных `detail` по US1-контракту из contracts/ui-contract.md

### Implementation for User Story 1

- [X] T005 [US1] Добавить внутрь `<header>` в `static/index.html` компактный блок `.preferences` с кнопкой `<button id="lang-toggle" type="button">` (вне `.form`, чтобы на неё не действовало мобильное правило ширины `.form button`), локализуемым `aria-label`/`title` и безопасным оформлением в ряд с будущей кнопкой темы
- [X] T006 [US1] Заполнить `I18N` в `static/index.html` полным набором ключей `ru`/`en` для заголовка `h2`, placeholders пароля/ника, кнопок Add/Reload/View, заголовков таблицы (`Игрок`, `UUID`, `Действие`), текста ссылки `#not-admin`, статусов whitelist, ошибок сети/авторизации/429, кнопок строк (`Скопировать UUID`, `Скопировано`, `Удалить` — русские значения обязаны сохранять эти точные строки для `tests/test_static_ui.py`), сообщений копирования/fallback, `confirm` удаления, текста `alert` для `#not-admin` и кнопки языка; разметить статические элементы атрибутами `data-i18n` и `data-i18n-placeholder` (бренд `WAdder` в `h1` не переводится)
- [X] T007 [US1] Реализовать в `static/index.html` функцию `applyLanguage(lang)`: валидация `Preferences.lang` по data-model.md, установка `currentLang`, `document.documentElement.lang` и кнопки `#lang-toggle`, обновление всех `[data-i18n]` и `[data-i18n-placeholder]`, обновление `title` страницы при необходимости, переподписывание кнопок действий в уже отрисованных строках таблицы (не удаляя кнопки и обработчики и не выполняя `fetch`) и повторный рендер сохранённых последних сообщений статуса и `#response` из структур состояния UI State (см. data-model.md)
- [X] T008 [US1] Перевести динамический код `static/index.html` на `t(key, params)`: статусы `loadWhitelist` (включая пустой список и 403/429/сеть), подписи кнопок в `loadWhitelist`, тексты и таймер возврата подписи в `copyUuid` (сохранив выражение `navigator.clipboard.writeText(entry.uuid)`), `confirm` и сообщения в `removeFromWhitelist` (сохранив вызов `removeFromWhitelist(entry.name, tr)` и сравнение сырого `detail === "Whitelist file updated, but server reload failed"`), `alert` в обработчике `notAdmin`; сохранить `lastWhitelistStatus` и последнее состояние ответа для перерисовки; не давать общему циклу `document.querySelectorAll("button")` в `removeFromWhitelist` ломать текст переключателей (переподпись в `finally`/через состояние не требуется, но проверить отсутствие перезаписи)
- [X] T009 [US1] Реализовать в `static/index.html` `translateServerDetail(rawDetail)` для каталога Server Detail Catalog из data-model.md (8 точных строк из `api.py`, паттерн `Added with UUID: "<uuid>"` с сохранением UUID через параметр, клиентские fallback-строки; неизвестные возвращать как есть через `textContent`), подключить её в `responseUpdateData` и обработчики ответов так, чтобы при смене языка уже показанная известная ошибка/статус переводилась, а ветвление логики продолжало использовать сырой ответ сервера
- [X] T010 [US1] Подключить в `static/index.html` обработчик клика `#lang-toggle`: переключение `ru` ↔ `en`, сохранение `wadder.lang` через `safeSet` и вызов `applyLanguage` без перезагрузки и без сброса значений `#input-password`/`#input-username` и списка; при загрузке основного скрипта вызвать `applyLanguage(document.documentElement.lang)` для локализации начального DOM по ранее выбранному языку
- [X] T011 [US1] Запустить `uv run pytest tests/test_i18n_theme_ui.py tests/test_static_ui.py -q` и исправить несоответствия тестов и разметки по US1 (сохранив все ассерты `test_static_ui.py` зелёными)

**Checkpoint**: User Story 1 полностью работает и проверяется независимо — готовый MVP по языку

---

## Phase 4: User Story 2 - Переключение светлой и тёмной темы (Priority: P1)

**Goal**: Тема автоматически соответствует системной при первом визите и переключается кнопкой вверху страницы с мгновенным применением, сохранением между визитами и читаемым контрастом всех элементов.

**Independent Test**: При очищенном `localStorage` проверить `data-theme` на `<html>` при системных `prefers-color-scheme: dark` и `light`; нажать `#theme-toggle` — тема мгновенно сменилась без потери полей формы и списка, после перезагрузки сохраняется выбранная вручную тема.

### Tests for User Story 2

- [X] T012 [P] [US2] Добавить в `tests/test_i18n_theme_ui.py` проверки темы: наличие `<button id="theme-toggle"` внутри `<header>`, ключей `wadder.theme`, вызова `matchMedia('(prefers-color-scheme: dark)')`, атрибута `data-theme` и CSS-правил для `:root[data-theme="dark"]` с переменными цветов фона, текста, полей/кнопок и таблицы, а также `color-scheme` для светлой и тёмной схем

### Implementation for User Story 2

- [X] T013 [US2] Ввести в CSS `static/index.html` переменные цветов в `:root` (светлая тема, `color-scheme: light`) и `:root[data-theme="dark"]` (тёмная, `color-scheme: dark`): фон `body`, основной цвет текста, цвета фона/рамки/текста `input` и `button`, цвет ссылок `footer a` и таблицы/заголовков; применить переменные к соответствующим селекторам (включая тёмные стили плейсхолдеров), сохранив читаемый контраст и не ломая регулярку `footer_css_block` и `media_blocks` из `tests/test_static_ui.py` (сохранить закрытие медиа-блока на строке `\n    }`)
- [X] T014 [US2] Добавить в блок `.preferences` внутри `<header>` в `static/index.html` кнопку `<button id="theme-toggle" type="button">` с локализуемой подписью/иконкой и `title`/`aria-label` из словаря `I18N` (добавить соответствующие ключи в оба языка словаря), подключить в `applyLanguage` или отдельной `updateThemeToggleLabel()` обновление её текста на текущем языке
- [X] T015 [US2] Реализовать в `static/index.html` функцию `applyTheme(theme)` (проверка значения по `Preferences.theme` из data-model.md, установка `document.documentElement.dataset.theme` и обновление подписи кнопки темы) и обработчик клика `#theme-toggle` с сохранением `wadder.theme` через `safeSet`; убедиться, что ручной выбор темы не сбрасывает поля ввода и список и не выполняет сетевых запросов
- [X] T016 [US2] Запустить `uv run pytest tests/test_i18n_theme_ui.py tests/test_static_ui.py -q` и устранить возможные регрессии CSS/селекторов

**Checkpoint**: User Stories 1 и 2 работают независимо и вместе

---

## Phase 5: User Story 3 - Компактное начало страницы без пустоты сверху (Priority: P2)

**Goal**: На десктопе и мобильном контент начинается у верхнего края страницы (≤ 48px отступа) без прежней пустоты 20% высоты окна, переключатели и форма не создают горизонтального скролла на 320–360px.

**Independent Test**: Открыть страницу на высоком десктопном окне и на ширине 320px: расстояние до верхнего блока небольшое, горизонтального скролла и наложений нет, `footer` остаётся после `</main>`.

### Tests for User Story 3

- [X] T017 [P] [US3] Добавить в `tests/test_i18n_theme_ui.py` проверки отступов и мобильной шапки: в основном правиле `main` нет `padding-top: 20vh`, задан `padding-top` со значением ≤ 48px (например, `24px`) и `justify-content: flex-start`, а блок `.preferences` имеет стили ряда с `flex-wrap: wrap` (или аналогичной защитой от переполнения) и кнопки `.preferences` не растягиваются на 100% ширины на мобильном

### Implementation for User Story 3

- [X] T018 [US3] Изменить правило `main` в `static/index.html`: заменить `padding-top: 20vh` на `padding-top: 24px`, а `justify-content: center` на `justify-content: flex-start` (в мобильном `@media (max-width: 499px)` оставить `padding-top: 24px` или меньше); добавить стили `.preferences` (`display: flex`, `justify-content: center`, `flex-wrap: wrap`, `gap: 8px`, разумный нижний отступ) и компактную ширину кнопок переключателей с удобной зоной нажатия на мобильных
- [X] T019 [US3] Запустить `uv run pytest tests/test_i18n_theme_ui.py tests/test_static_ui.py -q` и убедиться, что проверки футера, медиа-запросов и таблицы проходят

**Checkpoint**: Все три истории функционально готовы

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Финальная проверка соответствия конституции и quickstart-сценариев

- [X] T020 Проверить `static/index.html` на отсутствие `innerHTML` для серверных данных, сохранённых секретов в `localStorage` (только `wadder.lang` и `wadder.theme`), изменений в `api.py` и логике UUID/RCON; при наличии `node` проверить синтаксис JS блоков извлечённого скрипта или визуально вычитать код
- [X] T021 Запустить полный прогон `uv run pytest tests/ -q` из корня репозитория и убедиться, что весь набор тестов проходит
- [X] T022 Выполнить ручную проверку по сценариям из `specs/006-i18n-theme-toggle/quickstart.md` (автоопределение языка/темы, переключение без сброса полей, перевод серверных ошибок, сохранение выбора, отсутствие мигания темы, мобильный экран 320–360px); при невозможности открыть браузер в окружении явно зафиксировать это в отчёте вместо утверждения о ручной проверке

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: без зависимостей
- **Foundational (Phase 2)**: после Phase 1 — блокирует все истории (общие `safeGet`/`safeSet`, ранняя установка `lang`/`data-theme`, каркас `I18N`)
- **US1 (Phase 3)**: после Phase 2; самостоятельно даёт MVP языка
- **US2 (Phase 4)**: после Phase 3 (использует блок `.preferences` и словарь `I18N` из US1, но независимо тестируется)
- **US3 (Phase 5)**: после Phase 4 (добавляет стили блоку `.preferences` с обеими кнопками); независимая проверка CSS-отступов
- **Polish (Phase 6)**: после всех историй

### Parallel Opportunities

- Тестовые задачи T004, T012 и T017 помечены `[P]` (разные по содержанию функции в одном новом тестовом файле — фактически последовательное дополнение одного файла, но не конфликтуют с задачами в `static/index.html`; параллельно можно запускать только тесты против отдельных файлов, поэтому основной путь выполнения последовательный из-за общего `static/index.html`)
- На практике рекомендуемый порядок строго последовательный: T001 → … → T022, так как `static/index.html` редактируется во всех историях

### Parallel Example: User Story 1

```bash
# Пока выполняется правка static/index.html, можно отдельно готовить/прогонять тесты:
Task: "T004 Создать тесты языка в tests/test_i18n_theme_ui.py"
# Затем последовательно в static/index.html: T005 → T006 → T007 → T008 → T009 → T010 → T011
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Выполнить Phase 1 и Phase 2 (T001–T003).
2. Выполнить Phase 3 (T004–T011) — язык и автоопределение работают и покрыты тестами.
3. Остановиться и проверить язык независимо по критерию US1 (при этом до US2/US3 страница уже на новом языковом коде).

### Incremental Delivery

1. Setup + Foundational → базовые механизмы готовы.
2. US1 (язык) → проверить и прогнать тесты (MVP).
3. US2 (тема) → проверить и прогнать тесты.
4. US3 (верхний отступ) → проверить и прогнать тесты.
5. Polish → полный `uv run pytest tests/ -q` и quickstart-проверка.
