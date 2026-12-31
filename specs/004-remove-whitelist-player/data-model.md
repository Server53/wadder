# Data Model: Удаление игрока из whitelist

## Сущность: Запись whitelist (Whitelist Entry)

Элемент JSON-массива файла `whitelist.json` (см. `whitelist.__read`):

| Поле | Тип | Ограничения |
|------|-----|-------------|
| `name` | string | при записи — никнейм из файла; для идентификации удаления сравнивается без учёта регистра (`casefold`/`.lower()`) |
| `uuid` | string | сохраняется у остальных записей без изменений; от клиента при удалении не принимается |

### Входная модель API `RemoveFromWhitelistData` (`api.py`)

- `username: str` — никнейм удаляемого игрока; проверяется `whitelist.USERNAME_PATTERN` (`^[A-Za-z0-9_]{1,16}$`, полное совпадение). Пустые строки, пробелы, дефисы, точки, кириллица и длина >16 → `UsernameError` → HTTP 400. Отдельного `.strip()` нет (как в `add`).
- `password_hash: str` — MD5-хеш общего пароля (формируется на клиенте `hashPasswordMD5`); отсутствие поля → 422 от pydantic.

## Правила и инварианты удаления (`whitelist.remove(username)`)

1. Сначала `__validate_username(username)` → при нарушении `UsernameError`, диск и RCON не трогаются.
2. Чтение списка `__read()` → при отсутствии/повреждении файла `WhitelistUnavailable`, диск и RCON не трогаются.
3. Вычисляются остающиеся записи: `[e for e in entries if e['name'].lower() != username.lower()]`.
4. Если `len(remaining) == len(entries)` — совпадений нет: выбрасывается `PlayerNotFound`. Файл **не** перезаписывается (mtime неизменен), `__write` и `reload` не вызываются.
5. Иначе однократно вызывается `__write(remaining)` (атомарная запись temp + `fsync` + `os.replace` + `chmod 0600`; при ошибке `OSError` temp удаляется и выбрасывается `WhitelistUnavailable`, исходный файл цел).
6. После успешной записи вызывается `reload()` (`whitelist reload` через RCON); при сбое `ReloadError` — файл уже обновлён, откат не выполняется.

## Состояния операции

`requested` → (auth/rate-limit fail: 403/429, без изменений) → (invalid nick: 400, без изменений) → (file unreadable: 500, без изменений) → (no match: 404, файл и сервер прежние) → (written + reload ok: 200, файл и сервер обновлены) → (written + reload fail: 500 с явным текстом, файл обновлён, сервер со старым списком).
