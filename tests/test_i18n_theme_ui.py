import re
from pathlib import Path

HTML = (Path(__file__).resolve().parent.parent / "static" / "index.html").read_text(encoding="utf-8")


def main_css_block():
    return re.search(r"\n    main\s*\{([^}]*)\}", HTML).group(1)


def test_lang_and_theme_toggles_in_header():
    header = re.search(r"<header>(.*?)</header>", HTML, re.S).group(1)
    assert '<button id="lang-toggle" type="button"' in header
    assert '<button id="theme-toggle" type="button"' in header
    assert 'data-i18n-placeholder="passwordPlaceholder"' in HTML
    assert 'data-i18n-placeholder="usernamePlaceholder"' in HTML
    assert "data-i18n=" in HTML


def test_i18n_dictionaries_and_storage():
    assert "const I18N" in HTML and "ru: {" in HTML and "en: {" in HTML
    assert '"wadder.lang"' in HTML and '"wadder.theme"' in HTML
    assert "navigator.language" in HTML
    assert "localStorage" in HTML
    assert '"Скопировать UUID"' in HTML and '"Скопировано"' in HTML


def test_server_detail_translation():
    assert "function translateServerDetail(" in HTML
    for detail in (
        "Too many requests. Please wait 1 second.",
        "Invalid password",
        "Invalid username",
        "Whitelist file unavailable",
        "Whitelist file updated, but server reload failed",
        "Whitelist reloaded",
        "Player not found",
        "Removed from whitelist",
    ):
        assert detail in HTML
    assert 'Added with UUID: "' in HTML or "Added with UUID:" in HTML


def test_theme_css_variables_and_detection():
    assert 'matchMedia(\'(prefers-color-scheme: dark)\')' in HTML or 'matchMedia("(prefers-color-scheme: dark)")' in HTML
    assert "data-theme" in HTML and "dataset.theme" in HTML
    assert re.search(r":root\[data-theme=\"dark\"\]\s*\{", HTML)
    dark_block = re.search(r":root\[data-theme=\"dark\"\]\s*\{([^}]*)\}", HTML).group(1)
    assert "--bg-color" in dark_block and "--text-color" in dark_block
    root_block = re.search(r"(?<!r):root\s*\{([^}]*)\}", HTML).group(1)
    assert "color-scheme: light" in root_block
    assert "color-scheme: dark" in dark_block


def test_compact_top_offset_and_preferences_layout():
    main_css = main_css_block()
    assert "padding-top: 20vh" not in HTML
    m = re.search(r"padding-top:\s*(\d+)px", main_css)
    assert m and int(m.group(1)) <= 48
    assert "justify-content: flex-start" in main_css
    pref_css = re.search(r"\n    \.preferences\s*\{([^}]*)\}", HTML).group(1)
    assert "display: flex" in pref_css
    assert "flex-wrap: wrap" in pref_css
