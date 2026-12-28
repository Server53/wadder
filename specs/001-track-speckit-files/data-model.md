# Data Model: Версионирование артефактов Spec Kit

Phase 1 output for [plan.md](./plan.md). Фича не вводит данных приложения;
модель описывает классификацию путей репозитория — «данные» этой фичи.

## Сущности

### PathClass — класс пути репозитория

| Поле | Тип | Описание |
|------|-----|----------|
| name | enum | `governance` / `machine-local` / `secret` / `runtime-artifact` |
| disposition | enum | `track` (должен быть в репозитории) / `exclude` (не должен) |
| rule-authority | file | Какой `.gitignore` владеет решением: корневой `.gitignore` или вложенный `.specify/.gitignore` |
| requirement | ref | FR, требующий этого класса |

Экземпляры:

| name | Примеры путей | disposition | rule-authority | FR |
|------|---------------|------------|----------------|-----|
| governance | `.specify/memory/constitution.md`, `.specify/templates/*`, `.specify/scripts/*`, `specs/<NNN>-*/{spec,plan,tasks}.md`, `specs/<NNN>-*/checklists/*`, `.kimi-code/skills/*` | track | ни один (отсутствие правила) | FR-001, FR-007 |
| machine-local | `.specify/feature.json`, `.specify/extensions/*/local-config.yml`, `.specify/integrations/packages/`, `.specify/integrations/packages.json` | exclude | `.specify/.gitignore` (не менять) | FR-002, FR-006 |
| secret | `.env` | exclude | корневой `.gitignore` | FR-003 |
| runtime-artifact | `__pycache__/`, `*.py[oc]`, `.venv`, `build/`, `dist/`, `wheels/`, `*.egg-info`, `whitelist.json` | exclude | корневой `.gitignore` | FR-004 |

### IgnoreRuleCategory — категория правил корневого файла

| Поле | Тип | Описание |
|------|-----|----------|
| title | string | Заголовок-комментарий (`# …`), одна категория |
| patterns | string[] | Паттерны игнорирования без отрицаний |
| source | enum | `preserved` (существовал до фичи, поведение сохранено) / `added` (новое) |

Целевой набор категорий (детали паттернов — [contracts/ignore-rules.md](./contracts/ignore-rules.md)):

1. Python runtime artifacts — `__pycache__/`, `*.py[oc]` (preserved)
2. Virtual environments — `.venv` (preserved)
3. Secrets and credentials — `.env` (preserved; перенесён из секции virtualenv, паттерн не изменён)
4. Build and distribution artifacts — `build/`, `dist/`, `wheels/`, `*.egg-info` (preserved)
5. Application runtime data — `whitelist.json` (added)

## Правила валидации (инварианты файла)

- V-1: ни один паттерн корневого файла не матчит путь класса `governance`
  (проверка: `git check-ignore` для каждого governance-пути → exit 1).
- V-2: в корневом файле нет отрицаний (`!`) — FR-005/FR-006.
- V-3: паттерны не дублируются; каждая категория уникальна (FR-005, SC-004).
- V-4: множество паттернов ⊇ множество исходных паттернов
  (`__pycache__/`, `*.py[oc]`, `build/`, `dist/`, `wheels/`, `*.egg-info`,
  `.venv`, `.env`) — поведение сохранено (edge case спеки).
- V-5: вложенный `.specify/.gitignore` не изменяется (FR-002, FR-006).

## Состояния пути (жизненный цикл в контроле версий)

```text
[untracked, не игнорируется] --git add--> [tracked]
[untracked, игнорируется]    --(правило)--> остаётся вне контроля
```

Переход `tracked → ignored` для governance-путей запрещён инвариантом V-1.