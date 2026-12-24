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
        self.card_covers = {}
        self.card_stores = {}
        self.stores = set()
        self.current_stores = None
        self.in_heading = False
        self.links = set()
        self.noindex = False
        self.capture = None
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = (attrs.get("class") or "").split()
        if tag in ("title", "h1"):
            self.capture = tag
            self.parts = []
        elif tag == "article" and "game-card" in classes:
            self.current_stores = set()
            self.current_covers = []
        elif tag == "h3":
            self.in_heading = True
        elif tag == "a":
            href = attrs.get("href") or ""
            self.links.add(href)
            if "game-cover" in classes and self.current_stores is not None:
                self.current_covers.append(href)
            if "store-link" in classes:
                self.stores.add(href)
                if self.current_stores is not None:
                    self.current_stores.add(href)
            if self.in_heading and self.current_stores is not None:
                self.capture = tag
                self.parts = []
                self.card_url = href
                # The cover and badges can appear on either side of the heading.
                self.card_covers[href] = self.current_covers
                self.card_stores[href] = self.current_stores
        elif tag == "link" and "canonical" in (attrs.get("rel") or "").lower().split():
            self.canonicals.append(attrs.get("href", ""))
        elif tag == "meta":
            content = (attrs.get("content") or "").strip()
            name = (attrs.get("name") or "").lower()
            if name == "description":
                self.descriptions.append(content)
            if name in ("robots", "googlebot"):
                directives = content.lower().replace(",", " ").split()
                if "noindex" in directives or "none" in directives:
                    self.noindex = True

    def handle_data(self, data):
        if self.capture:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == "article":
            self.current_stores = None
        elif tag == "h3":
            self.in_heading = False
        if tag == self.capture:
            text = " ".join(" ".join(self.parts).split())
            if tag == "title":
                self.titles.append(text)
            elif tag == "h1":
                self.headings.append(text)
            elif tag == "a":
                self.card_links.append((self.card_url, text))
            self.capture = None


def check_robots(path):
    # Check the site's explicit allow-all policy. Wildcards and rule precedence
    # in urllib.robotparser differ from Google's interpretation of robots.txt.
    rules = []
    sitemaps = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.partition("#")[0].strip()
        if not line:
            continue
        field, _, value = line.partition(":")
        field = field.strip().lower()
        if field == "sitemap":
            sitemaps.append(value.strip())
        else:
            rules.append((field, value.strip()))
    if rules != [("user-agent", "*"), ("allow", "/")]:
        yield "robots.txt must use only User-agent: * and Allow: / for crawler rules"
    if sitemaps != [f"{SITE}/sitemap.xml"]:
        yield "robots.txt should advertise the canonical sitemap exactly once"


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
    for path in sorted(guides):
        if pages["/"].card_covers.get(path) != [path]:
            yield f"The homepage cover for {path} should open the same guide as the title"
        # A guide can also link to a separately published edition.
        advertised = pages["/"].card_stores.get(path, set())
        if not advertised or "" in advertised or not advertised <= pages[path].stores:
            yield f"{path} should offer all the play links shown on its homepage card"
        if not (pages[path].links & (guides - {path})):
            yield f"{path} has no links to other guides"

    ns = {"s": SITEMAP_NS}
    sitemap = ET.parse(root / "sitemap.xml").getroot()
    if sitemap.tag != f"{{{SITEMAP_NS}}}urlset":
        yield "Expected a sitemap urlset with the sitemap namespace"
    urls = []
    for entry in sitemap.findall("s:url", ns):
        locations = entry.findall("s:loc", ns)
        if len(locations) != 1 or not (locations[0].text or "").strip():
            yield "Each sitemap entry needs one nonempty loc"
            continue
        urls.append(locations[0].text.strip())
    required = Counter(SITE + path for path in paths)
    actual = Counter(urls)
    if actual != required:
        yield f"Sitemap missing {list(required - actual)}, extra or repeated {list(actual - required)}"
    yield from check_robots(root / "robots.txt")


if __name__ == "__main__":
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
    try:
        problems = list(check(root))
    except (OSError, ET.ParseError) as error:
        sys.exit(f"Could not check the site. {error}")
    if problems:
        sys.exit("\n".join(problems))
    print("Catalog links, page metadata and sitemap agree.")
