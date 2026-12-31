# Contract: `POST /api/view-whitelist`

## Request

- Headers: `Content-Type: application/json`
- Body:

```json
{"password_hash": "5f4dcc3b5aa765d61d8327deb882cf99"}
```

## Responses

- **200 OK** — верный пароль, лимит не превышен, файл валиден (в том числе `[]`):

```json
{"whitelist": [{"name": "Steve", "uuid": "b...-...-...-...-..."}]}
```

- **403 Forbidden** — неверный пароль: `{"detail": "Invalid password"}` (тело не содержит `whitelist`).
- **429 Too Many Requests** — превышена частота (1 запрос/с на IP, общий `RateLimiter`): `{"detail": "Too many requests. Please wait 1 second."}`.
- **500 Internal Server Error** — файл отсутствует, нечитаем или повреждён: `{"detail": "Whitelist file unavailable"}`.
- **422 Unprocessable Entity** — отсутствует поле `password_hash` (стандартная валидация pydantic).

## Гарантии

- Никаких записей в `whitelist.json`, перезагрузки whitelist или RCON-команд (FR-004, SC-004).
- Никаких изменений порядка записей, регистра `name`/`uuid` или вывода лишних полей записи.
