# UI Contract: переключатели языка, темы и начальный отступ

Внешний HTTP API (`/api/add-to-whitelist`, `/api/reload-whitelist`, `/api/view-whitelist`, `/api/remove-from-whitelist`) **не изменяется** ни по маршрутам, ни по схемам запросов/ответов.

## DOM-контракт `static/index.html`

- На `<html>` при загрузке установлены `lang="ru"|"en"` и `data-theme="light"|"dark"`.
- Внутри `<header>` присутствует блок переключателей с элементами:
  - `<button id="lang-toggle" type="button">` — переключает язык между `ru` и `en`; имеет понятный вид (например, отображает `RU` / `EN` активного языка либо `EN`/`RU` целевого — поведение фиксируется как «один клик меняет язык на противоположный») и локализованный `aria-label`/`title`.
  - `<button id="theme-toggle" type="button">` — переключает `light` ↔ `dark`; подпись или `aria-label`/`title` отражают действие на текущем языке.
- Статические текстовые узлы и плейсхолдеры размечены `data-i18n` / `data-i18n-placeholder`; при смене языка обновляются без перезагрузки.
- Существующие ID (`input-password`, `input-username`, `button-add-to-w`, `button-reload-w`, `button-view-w`, `whitelist-view`, `whitelist-status`, `whitelist-list`, `response`, `loading`, `not-admin`) и обработчики сохраняются.
- `<footer>` остаётся после `</main>` в потоке документа (не `position: fixed/absolute`), ссылка `https://www.youtube.com/watch?v=dQw4w9WgXcQ` и обработчик `notAdmin.addEventListener("click"` сохраняются.
- В разметке сохраняются вызовы/строки, проверяемые существующими тестами: `removeFromWhitelist(entry.name, tr)`, `navigator.clipboard.writeText(entry.uuid)`, литералы `"Скопировать UUID"` и `"Скопировано"` (в словаре `ru`), `<tbody id="whitelist-list">`, `createElement("tr")` и `createElement("td")`, отсутствие `createElement("li")` и `execCommand`.

## Поведенческий контракт

1. Первый визит без валидного сохранённого ключа: язык = `ru` при `ru*` в языке браузера, иначе `en`; тема = `dark` при `prefers-color-scheme: dark`, иначе `light`.
2. Повторный визит с валидным сохранённым выбором: используется сохранённое значение независимо от системных настроек.
3. Смена языка: меняет все статические подписи, placeholders, заголовки таблицы, подписи кнопок строк таблицы, текущие видимые сообщения статуса/ошибок и известные серверные `detail`; введённые значения в `#input-password` и `#input-username` и текущий список игроков сохраняются; сетевые запросы не выполняются.
4. Смена темы: меняет `data-theme` и цвета всех поверхностей/текстов без перезагрузки и без потери состояния формы.
5. Неизвестный текст `detail` от сервера отображается как есть.
6. Верхний отступ от верхнего края страницы до первого содержательного блока ≤ 48 пикселей (`main` имеет `padding-top: 24px`, `justify-content: flex-start`, без `20vh`).
