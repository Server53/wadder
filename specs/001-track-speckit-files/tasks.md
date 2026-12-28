---

description: "Task list for Версионирование артефактов Spec Kit и чистка правил игнорирования"
---

# Tasks: Версионирование артефактов Spec Kit и чистка правил игнорирования

**Input**: Design documents from `/specs/001-track-speckit-files/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ignore-rules.md, quickstart.md

**Tests**: Автоматические тесты НЕ запрашивались: тест-инфраструктуры в репозитории нет, верификация — ручные git-сценарии из `quickstart.md` (research.md R-005; принцип IV конституции запрещает ввод зависимостей).

**Organization**: Задачи сгруппированы по user story (US1/US2/US3 из `spec.md`). Единственный изменяемый файл фичи — корневой `.gitignore`; все пути ниже — от корня репозитория.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: можно выполнять параллельно (разные файлы/проверки, без зависимостей от незавершённых задач)
- **[Story]**: US1, US2, US3 — задачи фаз user stories

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: зафиксировать исходное состояние для проверки сохранности поведения

- [X] T001 Снять базовый снимок ДО правок: список паттернов `.gitignore`, вывод `git ls-files` и `git ls-files --others -i --exclude-standard`; сохранить для сравнения в T008 (инвариант V-4 `data-model.md`; edge case спеки «существующие правила сохраняют поведение»)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: перестроить единственный артефакт фичи — корневой `.gitignore`; без него ни одна story не проверяема

**⚠️ CRITICAL**: до завершения фазы работу user stories не начинать

- [ ] T002 Переписать `.gitignore` строго по контракту `specs/001-track-speckit-files/contracts/ignore-rules.md` (раздел Required ignored patterns: ровно 9 паттернов), разбив на 5 категорий по целевому набору `IgnoreRuleCategory.patterns`/`IgnoreRuleCategory.title` в `data-model.md` (Python runtime artifacts; Virtual environments; Secrets and credentials — `.env` перенесён из секции virtualenv, паттерн не изменён; Build and distribution artifacts; Application runtime data — `whitelist.json`, `source: added`), комментарии однострочные на английском (R-003); запрещены отрицания `!` (P-1), дубли паттернов и категорий (P-5, V-3)

**Checkpoint**: файл переписан; переходим к user stories

---

## Phase 3: User Story 1 — Артефакты управления доступны в репозитории (Priority: P1) 🎯 MVP

**Goal**: конституция, шаблоны, скрипты, спеки/планы/задачи/чек-листы и проектные skills (FR-001, FR-007; Assumptions спеки) под контролем версий

**Independent Test**: свежий клон содержит весь governance-набор (сценарий V-1 `quickstart.md`, SC-001)

### Implementation for User Story 1

- [X] T003 [US1] Проверить, что ни один паттерн `.gitignore` не матчит governance-пути: `git check-ignore -r .specify specs .kimi-code` → пустой вывод, exit 1 (сценарий V-6 `quickstart.md`; инвариант V-1 `data-model.md` для `PathClass` governance, P-2 контракта); при матче — исправить T002
- [X] T004 [US1] Закоммитить одним коммитом: `.gitignore`, `.specify/`, `specs/` (включая `specs/001-track-speckit-files/` и `checklists/`), `.kimi-code/` (решение plan.md «Structure Decision»); затем подтвердить `git ls-files`: присутствует `.specify/memory/constitution.md`, `.specify/templates/`, `.specify/scripts/`, файлы спека/плана/задач/чек-листы, `.kimi-code/skills/*`, и ОТСУТСТВУЕТ `.specify/feature.json` (сценарий V-1 `quickstart.md`, SC-001; классификация — `PathClass` в `data-model.md`)

**Checkpoint**: US1 — governance-набор в репозитории; MVP-инкремент готов

---

## Phase 4: User Story 2 — Секреты и машинно-локальное состояние не попадают в репозиторий (Priority: P2)

**Goal**: ни один секрет (`.env`) и ни один машинно-локальный файл Spec Kit не коммитируем; вложенные исключения не обойдены (FR-002, FR-003, FR-006)

**Independent Test**: скан отслеживаемых файлов + временный `.env` (сценарий V-2 `quickstart.md`, SC-002)

### Implementation for User Story 2

- [X] T005 [P] [US2] Проверить исключение секретов: `echo 'WADDER_MCRCON_PASSWORD=dummy' > .env`, убедиться что `git status --porcelain` его не показывает и `git check-ignore -v .env` матчит правило категории Secrets and credentials корневого `.gitignore` (сценарий V-2 `quickstart.md`, FR-003; `PathClass` secret в `data-model.md`); удалить `.env` после проверки
- [X] T006 [P] [US2] Проверить машинно-локальное состояние и целостность вложенного файла: `git check-ignore -v .specify/feature.json` матчит правило `.specify/.gitignore` (FR-006); `git diff -- .specify/.gitignore` пуст (P-4 контракта, инвариант V-5 `data-model.md`); `git ls-files | git check-ignore --stdin` → пустой вывод, exit 1 (сценарий V-2 `quickstart.md`, SC-002; `PathClass` machine-local в `data-model.md`)

**Checkpoint**: US2 — ноль секретов и машинно-локального состояния среди отслеживаемых файлов

---

## Phase 5: User Story 3 — Рабочее дерево остаётся чистым при обычной работе (Priority: P3)

**Goal**: рантайм-артефакты (включая `whitelist.json`) не создают шума в `git status`; поведение прежних правил сохранено (FR-004; edge cases спеки)

**Independent Test**: типичная рантайм-сессия — `git status` показывает только намеренные изменения (сценарий V-3 `quickstart.md`, SC-003)

### Implementation for User Story 3

- [X] T007 [P] [US3] Проверить рантайм-данные: `echo '{"whitelist":[]}' > whitelist.json`, убедиться что `git status --porcelain` его не показывает и `git check-ignore -v whitelist.json` матчит правило категории Application runtime data (сценарий V-3 `quickstart.md`, FR-004; `PathClass` runtime-artifact в `data-model.md`); удалить `whitelist.json` после проверки
- [X] T008 [P] [US3] Сличить множество паттернов `.gitignore` с базовым снимком T001: все исходные паттерны присутствуют (инвариант V-4 `data-model.md`, P-3 контракта), новое — только `whitelist.json`; при потере паттерна — восстановить через правку `.gitignore`

**Checkpoint**: US3 — рабочее дерево чистое; все три story функциональны

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: сквозная верификация всех критериев успеха

- [X] T009 Прогнать полный набор проверок `specs/001-track-speckit-files/quickstart.md` (V-1…V-6) на репозитории после T004: fresh clone (`git clone . /tmp/wadder-validate`, затем V-1), секреты (V-2), чистое дерево (V-3), ручное ревью организации файла по чек-листу V-4 (SC-004: уникальные категории, `grep -c '^\s*!' .gitignore` → 0, дубликатов нет), штатный коммит новой фичи (V-5, затем `git reset` и удаление `specs/002-example/`), governance-пути (V-6); убрать все временные артефакты проверок (`.env`, `whitelist.json`, `/tmp/wadder-validate`)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (T001)**: без зависимостей — стартовать немедленно
- **Foundational (T002)**: зависит от T001 — БЛОКИРУЕТ все user stories
- **User Stories**: T003 → T004 (US1); T005/T006 (US2) и T007/T008 (US3) — после T004, чтобы сканы `git ls-files` проверяли закоммиченное состояние
- **Polish (T009)**: после всех user stories

### User Story Dependencies

- **US1 (P1)**: после Foundational; зависимостей от других stories нет
- **US2 (P2)**: после коммита T004 (проверка отслеживаемых файлов); T005 ∥ T006
- **US3 (P3)**: после коммита T004; T007 ∥ T008; не зависит от US2

### Within Each User Story

- Проверки выполняются на переписанном `.gitignore` (T002)
- Временные файлы проверок удалять сразу после проверки
- Commit (T004) — единственный коммит фичи; найденные позднее дефекты чинить отдельным коммитом

### Parallel Opportunities

- T005 ∥ T006 (независимые проверки US2)
- T007 ∥ T008 (независимые проверки US3)
- При нескольких исполнителях US2 и US3 можно вести параллельно после T004

---

## Parallel Example: User Story 2

```bash
# Обе проверки US2 независимы и выполняются параллельно:
Task: "T005 — исключение .env (создать временный .env, проверить, удалить)"
Task: "T006 — вложенный .specify/.gitignore и скан git ls-files"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. T001 — базовый снимок
2. T002 — переписать `.gitignore`
3. T003, T004 — проверить и закоммитить governance-набор
4. **STOP and VALIDATE**: US1 работает независимо (V-1, V-6)
5. Demo/деплой готовы

### Incremental Delivery

1. Setup + Foundational → основа готова
2. US1 → governance-набор в репозитории (MVP)
3. US2 → секреты/машинно-локальное состояние гарантированно исключены
4. US3 → чистое рабочее дерево
5. Polish → сквозная верификация SC-001…SC-004

---

## Notes

- [P] = разные файлы/проверки, без зависимостей
- Единственный изменяемый файл — `.gitignore`; `.specify/.gitignore` не трогать (P-4)
- Новых зависимостей нет (принцип IV); автотесты не вводятся (R-005)
- Ветка не создаётся (Assumptions спеки); коммит — в текущей ветке