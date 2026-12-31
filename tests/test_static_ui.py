import re
from pathlib import Path

HTML = (Path(__file__).resolve().parent.parent / "static" / "index.html").read_text(encoding="utf-8")


def footer_css_block():
    match = re.search(r"(?<!html, body, )footer\s*\{([^}]*)\}", HTML)
    assert match, "footer CSS rule not found"
    return match.group(1)


def test_footer_in_flow_after_main():
    main_close = HTML.index("</main>")
    footer_open = HTML.index("<footer>")
    link_pos = HTML.index('id="not-admin"')
    assert main_close < footer_open < link_pos
    assert 'href="https://www.youtube.com/watch?v=dQw4w9WgXcQ"' in HTML
    assert 'notAdmin.addEventListener("click"' in HTML

    css = footer_css_block()
    assert "position: absolute" not in css
    assert "position: fixed" not in css
    assert "position:absolute" not in css
    assert "position:fixed" not in css


def test_whitelist_table_and_copy_logic():
    assert '<tbody id="whitelist-list">' in HTML
    assert "<thead>" in HTML and "<table>" in HTML
    assert 'id="whitelist-list"></ul>' not in HTML
    assert '<ul id="whitelist-list">' not in HTML
    assert "overflow-x" in HTML
    assert "<tr>" in HTML or 'createElement("tr")' in HTML
    assert 'createElement("td")' in HTML
    assert 'createElement("li")' not in HTML
    assert "Скопировать UUID" in HTML
    assert "navigator.clipboard.writeText(entry.uuid)" in HTML
    assert "Скопировано" in HTML
    assert "readonly" in HTML
    assert "execCommand" not in HTML
    assert "removeFromWhitelist(entry.name, tr)" in HTML


def test_mobile_responsive_css():
    assert re.search(r"\*\s*\{[^}]*box-sizing:\s*border-box", HTML)
    wrapper = re.search(r"\.table-wrapper\s*\{([^}]*)\}", HTML).group(1)
    assert "overflow-x: auto" in wrapper
    assert "max-width: 100%" in wrapper

    media_blocks = re.findall(r"@media[^{]*max-width[^{]*\{(.*?)\n    \}", HTML, re.S)
    assert media_blocks, "mobile media query not found"
    mobile_css = "\n".join(media_blocks)
    assert "padding-top: 20vh" not in mobile_css
    assert "min-height: 44px" in mobile_css
    assert "width: 100%" in mobile_css
    assert re.search(r"h1\s*\{[^}]*font-size:", mobile_css)
