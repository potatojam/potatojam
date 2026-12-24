#!/usr/bin/env python3
"""Check the static catalog and sitemap with Python's standard library."""

from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import sys
import xml.etree.ElementTree as ET


SITE = "https://potatojam.com"
SITEMAP_NS = "http://www.sitemaps.org/schemas/sitemap/0.9"


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.canonicals = []
        self.descriptions = []
        self.headings = []
        self.titles = []
        self.card_links = []
        self.links = set()
        self.noindex = False
        self.capture = None
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("title", "h1", "h3"):
            self.capture = tag
            self.parts = []
            self.heading_links = []
        elif tag == "a":
            href = attrs.get("href", "")
            self.links.add(href)
            if self.capture == "h3":
                self.heading_links.append(href)
        elif tag == "link" and attrs.get("rel") == "canonical":
            self.canonicals.append(attrs.get("href", ""))
        elif tag == "meta":
            content = attrs.get("content", "").strip()
            if attrs.get("name") == "description":
                self.descriptions.append(content)
            if attrs.get("name") in ("robots", "googlebot"):
                directives = content.lower().replace(",", " ").split()
                if "noindex" in directives or "none" in directives:
                    self.noindex = True

    def handle_data(self, data):
        if self.capture:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == self.capture:
            text = " ".join(" ".join(self.parts).split())
            if tag == "title":
                self.titles.append(text)
            elif tag == "h1":
                self.headings.append(text)
            elif tag == "h3":
                self.card_links.extend((href, text) for href in self.heading_links)
            self.capture = None


def check(root):
    guides = {"/onet-master.html", "/onet-paradise.html"}
    guides.update(f"/games/{p.parent.name}/" for p in (root / "games").glob("*/index.html"))
    paths = guides | {"/", "/policy.html", "/tou.html"}
    pages = {}
    seen = {}
    for path in sorted(paths):
        file = root / path.lstrip("/")
        page = pages[path] = Page(file / "index.html" if path.endswith("/") else file)
        if page.canonicals != [SITE + path] or page.noindex:
            yield f"{path} needs its own canonical URL and must allow indexing"
        for field in ("titles", "headings", "descriptions"):
            values = getattr(page, field)
            if len(values) != 1 or not values[0]:
                yield f"{path} expected one nonempty value for {field}"
                continue
            key = field, values[0]
            if key in seen:
                yield f"{path} duplicates {field} from {seen[key]}"
            seen[key] = path

    expected = Counter((path, pages[path].headings[0]) for path in guides if pages[path].headings)
    cards = Counter(pages["/"].card_links)
    if cards != expected:
        yield f"Homepage game links missing {list(expected - cards)}, unexpected {list(cards - expected)}"
    for path in guides:
        if not (pages[path].links & (guides - {path})):
            yield f"{path} has no links to other guides"

    sitemap = ET.parse(root / "sitemap.xml")
    urls = [loc.text for loc in sitemap.findall("s:url/s:loc", {"s": SITEMAP_NS})]
    required = Counter(SITE + path for path in paths)
    actual = Counter(urls)
    if actual != required:
        yield f"Sitemap missing {list(required - actual)}, extra or repeated {list(actual - required)}"
    if f"Sitemap: {SITE}/sitemap.xml" not in (root / "robots.txt").read_text().splitlines():
        yield "robots.txt should advertise the canonical sitemap"


if __name__ == "__main__":
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
    problems = list(check(root))
    if problems:
        sys.exit("\n".join(problems))
    print("Catalog links, page metadata and sitemap agree.")
