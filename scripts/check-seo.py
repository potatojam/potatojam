#!/usr/bin/env python3
"""Check the static catalog and sitemap with Python's standard library."""

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

from poki import ENGLISH_GAMES, localized_store_url


SITE = "https://potatojam.com"
SITEMAP_NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
BADGES = {
    "img/badges/poki-light.svg": ("Play on Poki", ENGLISH_GAMES),
    "img/badges/app-store.svg": ("Download on the App Store", "https://apps.apple.com/"),
    "img/badges/google-play.svg": ("Get it on Google Play", "https://play.google.com/store/apps/details?id="),
}
# The separately published Android edition has no homepage badge to compare.
GUIDE_ONLY = {
    "/onet-paradise.html": (
        "img/badges/google-play.svg",
        "https://play.google.com/store/apps/details?id=com.potatojam.onet_paradise.match_two_tiles"
        "&referrer=utm_source%3Dpotatojam_share",
        "ProGamesLab",
    ),
}


@dataclass
class Link:
    href: str
    label: str = ""
    image: str = ""
    alt: str = ""


@dataclass
class Card:
    links: list = field(default_factory=list)
    stores: list = field(default_factory=list)
    titles: list = field(default_factory=list)
    covers: int = 0


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.canonicals = []
        self.lang = ""
        self.alternates = []
        self.switches = []
        self.external_loads = []
        self.social = defaultdict(list)
        self.descriptions = []
        self.video_links = []
        self.json_ld = []
        self.in_figure = False
        self.screenshot = {}
        self.headings = []
        self.titles = []
        self.cards = []
        self.card = None
        self.stores = []
        self.in_guide = False
        self.in_related = False
        self.recommendations = []
        self.link = None
        self.noindex = False
        self.capture = None
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = (attrs.get("class") or "").split()
        # A link to the video is fine. No player, poster or script should
        # make contact with another origin before the visitor opens it.
        resources = [attrs.get("src"), attrs.get("poster")]
        # A browser can choose any responsive variant instead of the fallback src.
        for key in ("srcset", "imagesrcset"):
            for candidate in (attrs.get(key) or "").split(","):
                if candidate.strip():
                    resources.append(candidate.split()[0])
        if tag == "link" and set((attrs.get("rel") or "").lower().split()) & {
                "preload", "preconnect", "prefetch", "dns-prefetch", "stylesheet"}:
            resources.append(attrs.get("href"))
        for resource in resources:
            if resource and urlsplit(resource).netloc not in ("", "potatojam.com"):
                self.external_loads.append(resource)
        if tag == "html":
            self.lang = attrs.get("lang", "")
        elif tag in ("title", "h1", "figcaption") or (tag == "script" and attrs.get("type") == "application/ld+json"):
            self.capture = tag
            self.parts = []
        elif tag == "figure":
            self.in_figure = True
        elif tag == "img" and self.in_figure:
            self.screenshot = {
                "contentUrl": SITE + (attrs.get("src") or ""),
                "width": attrs.get("width"), "height": attrs.get("height"),
            }
        elif tag == "article" and "game-card" in classes:
            self.card = Card()
            self.cards.append(self.card)
        elif tag == "section" and "related" in classes:
            self.in_related = True
        elif tag == "a":
            self.link = Link(attrs.get("href") or "", attrs.get("aria-label") or "")
            if "hreflang" in attrs:
                self.switches.append((attrs["hreflang"], self.link.href))
            if "clip-preview" in classes:
                self.video_links.append(self.link.href)
            elif "store-link" in classes:
                stores = self.card.stores if self.card else self.stores
                stores.append(self.link)
            elif self.card:
                self.card.links.append(self.link)
                self.in_guide = "game-guide" in classes
            elif self.in_related:
                self.recommendations.append(self.link)
        elif self.in_guide and "game-cover" in classes:
            self.card.covers += 1
        elif tag == "img" and self.link:
            self.link.image = (attrs.get("src") or "").removeprefix("/")
            self.link.alt = attrs.get("alt") or ""
        elif (tag == "h3" and self.in_guide) or (tag == "strong" and self.in_related and self.link):
            self.capture = tag
            self.parts = []
        elif tag == "link" and "canonical" in (attrs.get("rel") or "").lower().split():
            self.canonicals.append(attrs.get("href", ""))
        elif tag == "link" and "alternate" in (attrs.get("rel") or "").lower().split():
            self.alternates.append((attrs.get("hreflang"), attrs.get("href")))
        elif tag == "meta":
            content = (attrs.get("content") or "").strip()
            name = (attrs.get("name") or "").lower()
            if name == "description":
                self.descriptions.append(content)
            prop = attrs.get("property") or ""
            if prop.startswith("og:"):
                self.social[prop].append(content)
            if name.startswith("twitter:"):
                self.social[name].append(content)
            if name in ("robots", "googlebot"):
                directives = content.lower().replace(",", " ").split()
                if "noindex" in directives or "none" in directives:
                    self.noindex = True

    def handle_data(self, data):
        if self.capture:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == "article":
            self.card = None
        elif tag == "figure":
            self.in_figure = False
        elif tag == "section":
            self.in_related = False
        elif tag == "a":
            self.link = None
            self.in_guide = False
        if tag == self.capture:
            if tag == "script":
                self.json_ld.append("".join(self.parts))
                self.capture = None
                return
            text = " ".join(" ".join(self.parts).split())
            if tag == "title":
                self.titles.append(text)
            elif tag == "h1":
                self.headings.append(text)
            elif tag == "figcaption":
                self.screenshot["caption"] = text
            elif tag == "h3" and self.card:
                self.card.titles.append(text)
            elif tag == "strong" and self.link:
                self.link.label = text
            self.capture = None


def check_badges(path, name, advertised, offered):
    expected = {link.image: link.href for link in advertised}
    extra_image, extra_url, publisher = GUIDE_ONLY.get(path, (None, None, None))
    if extra_image:
        if extra_image in expected:
            yield f"{path} the {publisher} badge belongs only on the guide"
        expected[extra_image] = extra_url
    if not advertised or expected != {link.image: link.href for link in offered}:
        yield f"{path} guide badges must match the homepage and any separately published edition"

    for location, links in (("homepage", advertised), ("guide", offered)):
        if len({link.image for link in links}) != len(links):
            yield f"{path} repeats a {location} badge"
        for link in links:
            if link.image not in BADGES:
                yield f"{path} unknown {location} badge image for {link.href}"
                continue
            alt, prefix = BADGES[link.image]
            label = f"{alt} — {name}"
            if location == "guide" and link.image == extra_image:
                label += f" by {publisher}"
            if not link.href.startswith(prefix) or link.href == prefix:
                yield f"{path} {location} badge for {alt} points to {link.href!r}"
            if link.alt != alt or link.label != label:
                yield f"{path} {location} badge should be labeled {label!r}"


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


def language_folders(root):
    return sorted(p.parent.name for p in root.glob("*/index.html")
                  if re.fullmatch(r"[a-z]{2}(-[a-z]{2})?", p.parent.name))


def check_share_preview(root, base, path, page):
    # Game routes include both /games/<slug>/ and the original /<slug>.html.
    icon = f"img/icons/{Path(base).stem}.webp"
    if not (root / icon).is_file():
        yield f"{path} missing share preview icon {icon}"
    meta = page.social
    expected = {
        "og:title": page.headings, "og:image": [f"{SITE}/{icon}"],
        "og:image:width": ["384"], "og:image:height": ["384"],
        "og:image:type": ["image/webp"], "twitter:card": ["summary"],
    }
    for key, values in expected.items():
        if meta[key] != values:
            yield f"{path} incorrect {key} for game share preview"
    for key in ("title", "description", "image", "image:alt"):
        values = meta["og:" + key]
        if len(values) != 1 or not values[0] or values != meta["twitter:" + key]:
            yield f"{path} missing or mismatched share preview {key}"
    if meta["og:description"] == page.descriptions:
        yield f"{path} share preview repeats the full page description"


def video_objects(value):
    if isinstance(value, dict):
        if value.get("@type") == "VideoObject":
            yield value
        for child in value.values():
            yield from video_objects(child)
    elif isinstance(value, list):
        for child in value:
            yield from video_objects(child)


def check_structured_data(path, page, home, descriptions):
    graph = []
    for source in page.json_ld:
        try:
            data = json.loads(source)
        except json.JSONDecodeError as error:
            yield f"{path} invalid JSON-LD: {error}"
            continue
        if (not isinstance(data, dict) or data.get("@context") != "https://schema.org"
                or not isinstance(data.get("@graph"), list)):
            yield f"{path} expected a Schema.org JSON-LD graph"
            continue
        graph.extend(node for node in data["@graph"] if isinstance(node, dict))

    canonical = SITE + path
    kind = "CollectionPage" if home else "WebPage"
    nodes = [node for node in graph if node.get("@type") == kind]
    if len(nodes) != 1:
        yield f"{path} expected one {kind} in JSON-LD"
        return
    node = nodes[0]
    if (node.get("@id") != canonical + "#webpage" or node.get("url") != canonical
            or node.get("isPartOf") != {"@id": SITE + "/#website"}
            or node.get("inLanguage") != page.lang or [node.get("name")] != page.titles
            or [node.get("description")] != page.descriptions):
        yield f"{path} {kind} metadata must match the localized page"
    if home:
        sites = [g.get("@id") for g in graph if g.get("@type") == "WebSite"]
        if sites != [SITE + "/#website"]:
            yield f"{path} expected the WebSite referenced by the localized pages"
        yield from check_item_list(path, page, node.get("mainEntity"))
        return

    yield from check_guide_data(path, page, graph, node)
    yield from check_videos(path, page, graph, descriptions)


def check_guide_data(path, page, graph, node):
    canonical = SITE + path
    game_id = canonical + "#game"
    games = [g for g in graph if g.get("@id") == game_id]
    if (node.get("mainEntity") != {"@id": game_id} or len(games) != 1
            or not isinstance(games[0].get("@type"), list) or "VideoGame" not in games[0]["@type"]
            or games[0].get("url") != canonical or [games[0].get("name")] != page.headings):
        yield f"{path} WebPage mainEntity must reference the game on this guide"
    else:
        game = games[0]
        image = game.get("screenshot")
        if (not isinstance(image, dict) or image.get("@type") != "ImageObject"
                or len(page.screenshot) != 4
                or any(str(image.get(key)) != value for key, value in page.screenshot.items())):
            yield f"{path} structured screenshot must match the visible figure"
        poki = [link.href for link in page.stores if link.image == "img/badges/poki-light.svg"]
        same_as = game.get("sameAs")
        if (len(poki) != 1 or not isinstance(same_as, list)
                or [url for url in same_as if str(url).startswith("https://poki.com/")] != poki
                or game.get("potentialAction") != {"@type": "PlayAction", "target": poki[0]}):
            yield f"{path} game sameAs and PlayAction must match the Poki badge"
    breadcrumb_id = canonical + "#breadcrumb"
    crumbs = [g.get("@id") for g in graph if g.get("@type") == "BreadcrumbList"]
    if crumbs != [breadcrumb_id] or node.get("breadcrumb") != {"@id": breadcrumb_id}:
        yield f"{path} WebPage must reference its breadcrumb"


def check_videos(path, page, graph, descriptions):
    links = []
    for video in video_objects(graph):
        url = video.get("url")
        links.append(url if isinstance(url, str) else "")
        description = video.get("description")
        if not isinstance(description, str) or not description.strip():
            yield f"{path} missing VideoObject description for {url}"
            continue
        text = " ".join(description.split())
        if text in descriptions:
            yield f"{path} duplicates VideoObject description from {descriptions[text]}"
        descriptions[text] = path
    if Counter(links) != Counter(page.video_links):
        yield f"{path} VideoObject URLs must match the video previews"


def check_item_list(path, page, listing):
    count = len(page.cards)
    if (not isinstance(listing, dict) or listing.get("@type") != "ItemList"
            or listing.get("numberOfItems") != count
            or not isinstance(listing.get("itemListElement"), list)
            or len(listing["itemListElement"]) != count):
        yield f"{path} ItemList must include every game card"
        return
    for position, (card, entry) in enumerate(zip(page.cards, listing["itemListElement"]), 1):
        url = SITE + card.links[0].href if len(card.links) == 1 else None
        if (not url or not isinstance(entry, dict) or entry.get("@type") != "ListItem"
                or entry.get("position") != position or [entry.get("name")] != card.titles
                or entry.get("url") != url or entry.get("item") != {"@id": url + "#game"}):
            yield f"{path} ItemList entry {position} must match the visible game and localized guide"


def check_languages(root, pages, guides, paths):
    prefixes = {"en": ""}
    video_descriptions = {}
    for folder in language_folders(root):
        language, _, country = folder.partition("-")
        code = language + ("-" + country.upper() if country else "")
        prefixes[code] = "/" + folder
    for base in sorted(guides | {"/"}):
        destinations = [(lang, prefix + base) for lang, prefix in prefixes.items()]
        alternates = [(lang, SITE + path) for lang, path in destinations]
        alternates.append(("x-default", SITE + base))
        for lang, path in destinations:
            paths.add(path)
            file = root / path.lstrip("/")
            page = pages[base] if lang == "en" else Page(file / "index.html" if path.endswith("/") else file)
            if page.external_loads:
                yield f"{path} loads external resources before interaction: {page.external_loads}"
            if page.lang != lang or page.canonicals != [SITE + path] or page.social["og:url"] != [SITE + path] or page.noindex:
                yield f"{path} incorrect language, canonical, sharing URL or indexing policy"
            if base != "/":
                yield from check_share_preview(root, base, path, page)
            yield from check_structured_data(path, page, base == "/", video_descriptions)
            if len(prefixes) > 1:
                if Counter(page.alternates) != Counter(alternates):
                    yield f"{path} incorrect hreflang alternates"
                if Counter(page.switches) != Counter(destinations):
                    yield f"{path} language menu must link to every equivalent page"
            if lang == "en":
                continue
            for field in ("titles", "headings", "descriptions"):
                values = getattr(page, field)
                if len(values) != 1 or not values[0]:
                    yield f"{path} needs one nonempty value for {field}"
            if page.descriptions == pages[base].descriptions:
                yield f"{path} needs a localized description"
            prefix = prefixes[lang]
            if base == "/":
                if len(page.cards) != len(pages["/"].cards):
                    yield f"{path} game count differs from the original catalog"
                for card, original in zip(page.cards, pages["/"].cards):
                    if (len(card.links) != 1 or card.covers != 1 or card.titles != original.titles
                            or [a.href for a in card.links] != [prefix + a.href for a in original.links]
                            or [a.href for a in card.stores] != [
                                localized_store_url(lang, a.href) for a in original.stores]):
                        yield f"{path} wrong title, guide link or store badge for {original.titles}"
            else:
                if page.headings != pages[base].headings:
                    yield f"{path} game title differs from its catalog entry"
                if [a.href for a in page.stores] != [
                        localized_store_url(lang, a.href) for a in pages[base].stores]:
                    yield f"{path} wrong store links for this game and language"
                if [(a.href, a.label) for a in page.recommendations] != [
                        (prefix + a.href, a.label) for a in pages[base].recommendations]:
                    yield f"{path} incorrect localized recommendations"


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
    cards = Counter()
    for number, card in enumerate(pages["/"].cards, 1):
        if len(card.links) != 1 or card.covers != 1 or len(card.titles) != 1 or not card.links[0].image:
            yield f"Homepage card {number} needs one guide link containing its cover and title"
            continue
        link = card.links[0]
        name = card.titles[0]
        cards[link.href, name] += 1
        if link.label != f"{name} game guide":
            yield f"Homepage guide link for {name} has an incorrect accessible label"
        if link.href in guides:
            yield from check_badges(link.href, name, card.stores, pages[link.href].stores)
    if cards != expected:
        yield f"Homepage game links missing {list(expected - cards)}, unexpected {list(cards - expected)}"
    for path in sorted(guides):
        related = pages[path].recommendations
        if len(related) != 2 or len({link.href for link in related}) != 2:
            yield f"{path} needs two distinct recommendations"
        for link in related:
            if link.href == path or link.href not in guides or pages[link.href].headings != [link.label]:
                yield f"{path} invalid recommendation {link.label!r} linking to {link.href!r}"

    yield from check_languages(root, pages, guides, paths)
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
