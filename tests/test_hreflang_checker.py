import pytest

from hreflang_checker import audit, check_code, parse_page

EN, DE = "https://example.com/en/", "https://example.com/de/"


def page(*tags, canonical="", noindex=False):
    return {"tags": list(tags), "relative": [], "canonical": canonical, "noindex": noindex}


FULL = [("en", EN), ("de", DE), ("x-default", EN)]


@pytest.mark.parametrize("code", ["en", "en-GB", "pt-br", "zh-Hant", "zh-Hans-CN", "x-default"])
def test_valid_codes(code):
    assert check_code(code) is None


@pytest.mark.parametrize("code", ["en-UK", "en_US", "xx", "gb", "es-419", "en-GB-extra"])
def test_invalid_codes(code):
    assert check_code(code)


def test_correct_pair():
    site = {EN: page(*FULL), DE: page(*FULL)}
    assert audit([EN, DE], site.get) == {EN: [], DE: []}


def test_missing_return_link_and_broken_alternate():
    site = {EN: page(*FULL, ("fr", "https://example.com/fr/")), DE: page(("de", DE)),
            "https://example.com/fr/": {"error": "HTTP 404 (expected 200)"}}
    issues = audit([EN], site.get)[EN]
    assert f"No return link from {DE}" in issues
    assert "Alternate https://example.com/fr/: HTTP 404 (expected 200)" in issues


def test_page_level_issues():
    site = {EN: page(("de", DE), canonical=DE, noindex=True), DE: page(*FULL)}
    issues = audit([EN], site.get)[EN]
    assert "Missing self-reference" in issues
    assert "Page is noindex" in issues
    assert f"Canonical points elsewhere: {DE}" in issues


def test_parse_relative():
    html = '<link rel="alternate" hreflang="de" href="/de/"><link rel="canonical" href="/en/">'
    assert parse_page(html, EN) == ([("de", DE)], ["/de/"], EN, False)
