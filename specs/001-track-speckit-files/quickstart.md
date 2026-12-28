# Quickstart: валидация фичи 001-track-speckit-files

Phase 1 output for [plan.md](./plan.md). Guide проверки, что перестроенный
`.gitignore` выполняет контракт [contracts/ignore-rules.md](./contracts/ignore-rules.md)
и критерии SC-001…SC-004 спеки. Реализация и порядок работ — в `tasks.md`
(этап `/skill:speckit-tasks`), здесь только проверки.

## Prerequisites

- Git 2.x+, репозиторий WAdder с выполненными задачами (изменённый
  `.gitignore`, закоммиченные `.specify/`, `specs/`, `.kimi-code/`).
- Доступ к сети не требуется; все проверки локальные.
- Классы путей и инварианты V-1…V-5 — в [data-model.md](./data-model.md).

## V-1. Fresh clone содержит полный governance-набор (SC-001, US-1)

```shell
git clone <repo-url> /tmp/wadder-validate && cd /tmp/wadder-validate
git ls-files | grep -E '^(\.specify/|specs/|\.kimi-code/)'
```

**Ожидаемо**: конституция (`.specify/memory/constitution.md`), шаблоны
(`.specify/templates/`), скрипты (`.specify/scripts/`), спеки/планы/задачи/
чек-листы всех фич (`specs/<NNN>-*/…`) и скиллы (`.kimi-code/skills/*/SKILL.md`)
присутствуют; доля отсутствующих governance-артефактов = 0% (SC-001).
`.specify/feature.json` в списке ОТСУТСТВУЕТ — это нормально (US-2).

## V-2. Секреты и машинно-локальное состояние исключены (SC-002, US-2)

```shell
echo 'WADDER_MCRCON_PASSWORD=dummy' > .env
git status --porcelain | grep -E '\.env|feature\.json|local-config|packages'
git check-ignore -v .env .specify/feature.json
git ls-files | git check-ignore --stdin; echo "tracked-matches exit=$?"
```

**Ожидаемо**: `.env` и `feature.json` не появляются в `git status`;
`check-ignore -v` показывает для `.env` правило корневого файла, для
`.specify/feature.json` — правило `.specify/.gitignore` (FR-006);
последняя команда печатает только пути-секреты, если бы они были
закоммичены — вывод пуст, `exit=1` (SC-002). Удалить `.env` после проверки.

## V-3. Рабочее дерево чистое после рантайм-сессии (SC-003, US-3)

```shell
echo '{"whitelist":[]}' > whitelist.json
git status --porcelain
```

**Ожидаемо**: `whitelist.json` не отображается (`check-ignore` матчит его
правилом категории Application runtime data); в `git status` — только
намеренные изменения сессии (SC-003). Удалить `whitelist.json` после
проверки.

## V-4. Organization файла — ревью (SC-004)

Ручной чек-лист по [contracts/ignore-rules.md](./contracts/ignore-rules.md):

- [ ] категории с комментариями, каждая уникальна (нет дублей заголовков);
- [ ] `grep -c '^\s*!' .gitignore` → 0 (нет отрицаний, P-1);
- [ ] все исходные паттерны присутствуют (инвариант V-4): `__pycache__/`,
      `*.py[oc]`, `build/`, `dist/`, `wheels/`, `*.egg-info`, `.venv`, `.env`;
- [ ] паттерны не дублируются (P-5);
- [ ] `.specify/.gitignore` не изменён (`git diff` по нему пуст, P-4).

## V-5. Новая фича коммитится штатно (US-1, сценарий 2)

```shell
mkdir -p specs/002-example && echo '# spec' > specs/002-example/spec.md
git add specs/002-example/spec.md && git status --short
```

**Ожидаемо**: новый spec-файл staged (`A  specs/002-example/spec.md`), не
игнорируется. Отменить: `git reset` и удалить каталог.

## V-6. Governance-пути не перехватываются правилами (edge case 1)

```shell
git check-ignore -r .specify specs .kimi-code; echo "exit=$?"
```

**Ожидаемо**: пустой вывод, `exit=1` — ни один governance-путь не матчит
правила игнорирования (инвариант V-1, P-2).