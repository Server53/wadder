# Research: Просмотр whitelist сервера

Все пункты Technical Context известны из кода и конституции; `NEEDS CLARIFICATION` отсутствуют.

## R1. Форма эндпоинта чтения whitelist

- **Decision**: `POST /api/view-whitelist` с JSON-телом `{"password_hash": "<md5 hex>"}` и ответом `200 {"whitelist": [{"name": "...", "uuid": "..."}, ...]}`.
- **Rationale**: оба существующих защищённых эндпоинта используют POST с `password_hash` в теле и общий хелпер `__authorize_request` (`api.py:28-34`). Переиспользование сохраняет единообразие и не передаёт хеш в URL/логах прокси.
- **Alternatives considered**: `GET /api/whitelist` с заголовком — потребовало бы отдельный путь передачи хеша и отход от текущего контракта фронтенда.

## R2. Чтение данных из файла

- **Decision**: открыть публичную функцию `whitelist.read()`, делегирующую приватной `__read()` и возвращающую список словарей только с ключами `name` и `uuid` в исходном порядке.
- **Rationale**: `__read()` уже проверяет существование, JSON, тип списка и наличие строковых `name`/`uuid`, поднимая `WhitelistUnavailable` (`whitelist.py:42-57`). Фильтрация ключей исключает случайную утечку дополнительных полей из файла. Порядок и регистр сохраняются (FR-003, Edge Cases).
- **Alternatives considered**: дублировать парсинг JSON в `api.py` — нарушает V (whitelist file semantics живут в `whitelist.py`).

## R3. Ошибки и безопасность ответа

- **Decision**: 429 → `"Too many requests. Please wait 1 second."`; 403 → `"Invalid password"`; 500 (`WhitelistUnavailable`) → `"Whitelist file unavailable"` (совпадает с текстом из `POST_add_to_whitelist`).
- **Rationale**: те же коды и тексты уже используются в `api.py`, не раскрывают пути/трассировки/секреты (FR-005, II, III).
- **Alternatives considered**: 404 для отсутствующего файла — различало бы внутренние причины и ломало единый контракт недоступности данных.

## R4. Фронтенд и взаимодействие с rate limiter

- **Decision**: кнопка `Показать whitelist` с общим `input-password`, контейнер `<ul>`/таблица + сообщения «Список пуст» / ошибка (через `textContent`). После успешного ответа `add-to-whitelist` автоматически вызывается та же функция загрузки списка; при 429 от авто-запроса само добавление считается успешным, а пользователю показывается подсказка нажать «Показать whitelist» вручную (Assumptions spec).
- **Rationale**: `RateLimiter.WINDOW_SECONDS = 1.0` общий на IP — немедленный авто-запрос сразу после `add` попадает в окно лимита; поведение при этом прямо описано в допущениях спецификации.
- **Alternatives considered**: исключить авто-запрос из rate limit — нарушило бы FR-002; автоматический retry с задержкой — лишняя сложность при уже согласованном сценарии с ручным повтором.
