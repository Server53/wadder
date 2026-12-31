# Data Model

Предметные сущности сервера и форматы `whitelist.json` не меняются. Модель состоит только из клиентского состояния страницы.

## Preferences (настройки просмотра в браузере)

| Поле | Значения | Хранилище | Валидация / по умолчанию |
|------|----------|-----------|--------------------------|
| `lang` | `"ru"` \| `"en"` | `localStorage["wadder.lang"]` + память | Только `"ru"`/`"en"` считаются валидным сохранённым значением; иначе автоопределение (`ru*` → `ru`, иначе `en`) |
| `theme` | `"light"` \| `"dark"` | `localStorage["wadder.theme"]` + память | Только `"light"`/`"dark"` валидны; иначе `matchMedia('(prefers-color-scheme: dark)').matches ? "dark" : "light"` |

Переходы состояний: `initial (auto)` → клик по переключателю → `manual (saved)`; повторные клики чередуют значение и перезаписывают сохранённое. При недоступном `localStorage` состояние живёт в переменной JS до закрытия/перезагрузки страницы.

## UI State (транзитное состояние для перерисовки на новом языке)

- `currentLang`: текущий активный язык (`ru` | `en`).
- `lastEntries`: последний загруженный список игроков (не изменяется при смене языка, список не перезапрашивается; кнопки строк получают новые подписи).
- `lastWhitelistStatus`: `{ key, params }` или `null` — последнее сообщение в `#whitelist-status` для повторного рендера.
- `lastResponse`: `{ status, rawDetail, translatedKey?, params? }` или `null` — последнее сообщение в `#response` (или явный ключ клиентского сообщения вроде «Игрок удалён из whitelist») для повторного рендера при переключении языка.

## Server Detail Catalog (известные серверные строки для перевода)

Источник — `api.py`:
- `Too many requests. Please wait 1 second.`
- `Invalid password`
- `Invalid username`
- `Whitelist file unavailable`
- `Whitelist file updated, but server reload failed`
- `Whitelist reloaded`
- `Player not found`
- `Removed from whitelist`
- Паттерн успеха добавления: `Added with UUID: "<uuid>"` (группа UUID сохраняется как параметр).
- Клиентские fallback-строки: `Invalid server response`, `Request failed`, `nothing`.

Неизвестная строка → отображается verbatim (FR-011).
