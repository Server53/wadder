# Contract: корневой `.gitignore`

Phase 1 output for [plan.md](../plan.md). Файл — единственный изменяемый
артефакт фичи; настоящий документ фиксирует его обязательный контракт.
Потребитель артефакта — git (любые клоны и CI/локальные машины).

## Required ignored patterns (корневой `.gitignore`)

Файл MUST содержать ровно эти паттерны (допускаются любые additional
комментарии; порядок и grouping — свободные):

```text
__pycache__/
*.py[oc]
.venv
.env
build/
dist/
wheels/
*.egg-info
whitelist.json
```

## Required tracked set (после коммита фичи)

- `.gitignore`, `.python-version`, `Dockerfile`, `README.md`, `api.py`,
  `docker-compose.yml`, `environment.py`, `main.py`, `pyproject.toml`,
  `static/index.html`, `utils.py`, `uv.lock`, `whitelist.py` — как и сейчас.
- `.specify/` — всё, кроме путей, исключённых вложенным
  `.specify/.gitignore` (`feature.json`, `extensions/*/local-config.yml`,
  `integrations/packages/`, `integrations/packages.json`).
- `specs/` — все фичи целиком, включая `checklists/`.
- `.kimi-code/` — проектные skills.

## Prohibitions

- P-1: никаких отрицаний (`!…`) в корневом файле (FR-005, FR-006; R-001).
- P-2: ни один паттерн не должен матчить governance-путь (инвариант V-1
  из [../data-model.md](../data-model.md)).
- P-3: удаление любого исходного паттерна запрещено (V-4).
- P-4: `.specify/.gitignore` не изменяется (V-5).
- P-5: дубликатов паттернов и повторяющихся категорий нет (V-3, FR-005).

## Verification

| Проверка | Команда | Ожидаемый результат |
|----------|---------|---------------------|
| Игнорируемые неотслеживаемые файлы | `git ls-files --others -i --exclude-standard` | только пути класса `machine-local` / `runtime-artifact` (при их наличии), ни одного `governance` |
| Секрет исключён | `git check-ignore -v .env` | матч из корневого `.gitignore`, категория Secrets |
| Вложенное исключение не обойдено | `git check-ignore -v .specify/feature.json` | матч из `.specify/.gitignore` |
| Governance не игнорируется | `git check-ignore -r .specify specs .kimi-code` (без `-i`) | exit 1, пустой вывод |
| Fresh clone полон | сценарий V-1 в [quickstart.md](../quickstart.md) | весь governance-набор в `git ls-files` |