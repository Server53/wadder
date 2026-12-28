# Implementation Plan: Версионирование артефактов Spec Kit и чистка правил игнорирования

**Branch**: `main` (ветка фичи не создаётся — git-расширение Spec Kit не настроено; см. Assumptions спеки) | **Date**: 2026-12-28 | **Spec**: [spec.md](./spec.md)

## Summary

Перестроить корневой `.gitignore` в один читаемый файл, сгруппированный по
категориям, так чтобы: (1) полный governance-набор — конституция, шаблоны,
скрипты, спеки/планы/задачи/чек-листы, проектные skills (`.kimi-code/`) —
попадал в репозиторий; (2) секреты (`.env`) и машинно-локальное состояние
Spec Kit (`feature.json`, локальные оверрайды, пакеты адаптеров)
исключались — последние через управляемый вложенный `.specify/.gitignore`,
без дублирования и без отрицаний на верхнем уровне; (3) рантайм-артефакты
(кэши, окружение, артефакты сборки, `whitelist.json`) не создавали шума в
рабочем дереве. Изменений в коде приложения, зависимостях и Constitution нет.

Технический подход (детали и обоснования — [research.md](./research.md)):
сохранить все существующие паттерны без изменения, сгруппировать их по
категориям с комментариями, добавить `whitelist.json`, не вводить ни одного
отрицающего (`!`) правила — приоритет вложенных `.gitignore` подтверждён
экспериментами (R-001).

## Technical Context

**Language/Version**: Python 3.13 (`.python-version`, `requires-python >=3.13`) —
только как контекст репозитория; фича не меняет код.

**Primary Dependencies**: fastapi, uvicorn, mcrcon (пинятся в `uv.lock`) —
не трогаются; новых зависимостей нет (принцип IV).

**Storage**: N/A для фичи (изменение только в `.gitignore`); персистентность
приложения — внешний `whitelist.json`, не репозиторный.

**Testing**: автоматического тест-сьюта в репозитории нет; верификация —
git-сценарии из [quickstart.md](./quickstart.md) (fresh clone, `git
check-ignore -v`, `git ls-files`, `git status`), привязанные к SC-001…SC-004.

**Target Platform**: Linux-сервер, Docker-деплой (`Dockerfile`,
`docker-compose.yml`) — без изменений.

**Project Type**: web-service (FastAPI) — инфраструктурное изменение.

**Performance Goals**: N/A (нет изменений рантайма).

**Constraints**: принцип IV — без новых зависимостей без согласования;
существующие паттерны игнорирования сохраняют поведение (edge case спеки);
вложенный `.specify/.gitignore` не меняется и не обходится (FR-006).

**Scale/Scope**: один файл (`.gitignore`), переписываемый в месте; три
новых отслеживаемых каталога (`.specify/`, `specs/`, `.kimi-code/`); ноль
изменений в исходном коде.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Принцип | Статус | Обоснование |
|---------|--------|-------------|
| I. Offline-Mode UUID Correctness | N/A | Изменений в разрешении идентичности нет. |
| II. Non-Negotiable Security Posture | Satisfied | FR-003: `.env` остаётся исключённым; ни один секрет не становится коммитируемым; governance-файлы проверены на отсутствие секретных значений (R-002). |
| III. Fail-Closed and Recoverable Mutations | N/A | Изменений в мутациях состояния приложения нет. |
| IV. Minimal Fixed Technology Stack | Satisfied | Zero новых зависимостей, фреймворков, инструментов; стек не трогается. |
| V. Verifiable Simplicity | Satisfied | Один читаемый файл, категории по FR-005, без спекулятивных паттернов (R-004); верификация сценариями quickstart (R-005). |

**Отклонения**: нет. Gate: **PASS** — нарушений, требующих justification, нет.

**Post-design re-check (после Phase 1)**: дизайн (договор
`contracts/ignore-rules.md`, сценарии `quickstart.md`) не вводит новых
компонентов, зависимостей или отклонений — статусы выше неизменны, gate
остаётся PASS.

## Project Structure

### Documentation (this feature)

```text
specs/001-track-speckit-files/
├── plan.md              # This file (/skill:speckit-plan command output)
├── research.md          # Phase 0 output (/skill:speckit-plan command)
├── data-model.md        # Phase 1 output (/skill:speckit-plan command)
├── quickstart.md        # Phase 1 output (/skill:speckit-plan command)
├── contracts/           # Phase 1 output (/skill:speckit-plan command)
│   └── ignore-rules.md  # Договор на корневой .gitignore
└── tasks.md             # Phase 2 output (/skill:speckit-tasks command - NOT created by /skill:speckit-plan)
```

### Source Code (repository root)

```text
.gitignore               # ЕДИНСТВЕННЫЙ изменяемый файл: перестройка по категориям
.specify/                # становится отслеживаемым (кроме исключений вложенного .gitignore)
specs/                   # становится отслеживаемым (спеки/планы/задачи/чек-листы)
.kimi-code/              # становится отслеживаемым (проектные skills, FR-007)
```

**Structure Decision**: single-project репозиторий без изменений в
исходном коде; результат фичи — `.gitignore` и перевод трёх каталогов
(`.specify/`, `specs/`, `.kimi-code/`) под контроль версий одним коммитом
вместе с `specs/001-track-speckit-files/`.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

Нарушений нет — таблица не заполняется.