#!/usr/bin/env python3
"""Hreflang Checker - validate codes, self-references and return links.

Designed by Asad Sharif
"""
import argparse
import csv
import sys
import time
from collections import defaultdict
from urllib.parse import urldefrag, urljoin, urlsplit

import requests
from bs4 import BeautifulSoup

from codes import LANGUAGES, REGIONS, SCRIPTS

COMMON_MISTAKES = {"UK": "GB", "EN": "GB or US", "EU": "a country code", "LA": "a country code"}


def normalize(url):
    url = urldefrag(url.strip())[0]
    parts = urlsplit(url)
    return parts._replace(scheme=parts.scheme.lower(), netloc=parts.netloc.lower(),
                          path=parts.path or "/").geturl()


def check_code(code):
    """Return a problem description, or None when the hreflang value is valid."""
    if code.lower() == "x-default":
        return None
    if "_" in code:
        return f"'{code}': use a hyphen, not an underscore"
    parts = code.split("-")
    if parts[0].lower() not in LANGUAGES:
        return f"'{code}': unknown language '{parts[0]}'"
    rest = parts[1:]
    if rest and rest[0].title() in SCRIPTS:
        rest = rest[1:]
    if not rest:
        return None
    region = rest[0].upper()
    if len(rest) > 1 or region not in REGIONS:
        hint = f" (did you mean {COMMON_MISTAKES[region]}?)" if region in COMMON_MISTAKES else ""
        return f"'{code}': unknown region '{'-'.join(rest)}'{hint}"
    return None


def parse_page(html, url):
    """Return ([(code, absolute URL)], [relative hrefs], canonical, noindex)."""
    soup = BeautifulSoup(html, "html.parser")
    tags, relative, canonical = [], [], ""
    for link in soup.find_all("link", href=True):
        rel = [r.lower() for r in link.get("rel") or []]
        href = link["href"].strip()
        if "alternate" in rel and link.get("hreflang"):
            if not href.startswith(("http://", "https://")):
                relative.append(href)
            tags.append((link["hreflang"].strip(), normalize(urljoin(url, href))))
        elif "canonical" in rel and not canonical:
            canonical = normalize(urljoin(url, href))
    robots = " ".join(m.get("content", "") for m in soup.find_all("meta")
                      if (m.get("name") or "").lower() in ("robots", "googlebot"))
    return tags, relative, canonical, "noindex" in robots.lower()


def check_page(url, page):
    """Checks that need only this page."""
    tags, issues = page["tags"], []
    if not tags:
        return ["No hreflang tags"]
    issues += [p for code, _ in tags if (p := check_code(code))]
    issues += [f"Relative URL: {href}" for href in page["relative"]]
    by_code = defaultdict(set)
    for code, target in tags:
        by_code[code.lower()].add(target)
    issues += [f"'{c}' points to {len(t)} different URLs" for c, t in by_code.items() if len(t) > 1]
    if url not in {t for _, t in tags}:
        issues.append("Missing self-reference")
    if "x-default" not in by_code:
        issues.append("Note: no x-default (optional)")
    if page["canonical"] and page["canonical"] != url:
        issues.append(f"Canonical points elsewhere: {page['canonical']}")
    if page["noindex"]:
        issues.append("Page is noindex")
    return issues


def audit(start_urls, fetch):
    """Fetch the start pages and every alternate they list, then compare them."""
    start = list(dict.fromkeys(normalize(u) for u in start_urls))
    pages = {}
    for url in start:
        pages[url] = fetch(url)
    for url in start:
        for _, target in pages[url].get("tags", []):
            if target not in pages:
                pages[target] = fetch(target)
    results = {}
    for url in start:
        page = pages[url]
        if page.get("error"):
            results[url] = [page["error"]]
            continue
        issues = check_page(url, page)
        for target in dict.fromkeys(t for _, t in page["tags"] if t != url):
            other = pages[target]
            if other.get("error"):
                issues.append(f"Alternate {target}: {other['error']}")
            elif url not in {t for _, t in other["tags"]}:
                issues.append(f"No return link from {target}")
        results[url] = issues
    return results


def make_fetcher(delay):
    session = requests.Session()
    session.headers["User-Agent"] = "HreflangChecker/1.0"

    def fetch(url):
        time.sleep(delay)
        try:
            r = session.get(url, timeout=20, allow_redirects=False)
        except requests.RequestException as exc:
            return {"error": f"Request failed: {type(exc).__name__}"}
        if r.status_code != 200:
            return {"error": f"HTTP {r.status_code} (expected 200)"}
        tags, relative, canonical, noindex = parse_page(r.content, url)
        return {"tags": tags, "relative": relative, "canonical": canonical, "noindex": noindex}

    return fetch


def main():
    p = argparse.ArgumentParser(description="Check hreflang tags in page HTML.")
    p.add_argument("urls", nargs="*", help="page URLs")
    p.add_argument("-f", "--file", help="text file with one URL per line")
    p.add_argument("-d", "--delay", type=float, default=0.5)
    p.add_argument("-o", "--output", help="also save the issues to this CSV file")
    args = p.parse_args()
    urls = list(args.urls)
    if args.file:
        try:
            with open(args.file, encoding="utf-8-sig") as f:
                urls += [line.strip() for line in f if line.strip()]
        except OSError as exc:
            p.error(str(exc))
    if not urls or any(not u.startswith(("http://", "https://")) for u in urls):
        p.error("provide full http(s) URLs")
    results = audit(urls, make_fetcher(max(0, args.delay)))
    for url, issues in results.items():
        print(f"\n{url}")
        for issue in issues or ["OK"]:
            print(f"  {issue}")
    if args.output:
        with open(args.output, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["url", "issue"])
            w.writerows((u, i) for u, issues in results.items() for i in issues)
    sys.exit(any(not i.startswith("Note:") for issues in results.values() for i in issues))


if __name__ == "__main__":
    main()
