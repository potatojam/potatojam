#!/usr/bin/env python3
"""Build the static catalog from the shared game data and one file per language."""

import argparse
import json
from pathlib import Path
import sys
from xml.sax.saxutils import escape

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from press import press_kit


SITE = "https://potatojam.com"
SOURCE = Path(__file__).resolve().parent
ROOT = SOURCE.parent
TEMPLATES = SOURCE / "templates"


def read_json(path):
    return json.loads((SOURCE / path).read_text(encoding="utf-8"))


def variants(slug, widths):
    return ", ".join(f"/img/optimized/{slug}-{w}.webp {w}w" for w in widths)


def localized(lang, path):
    return ("" if lang == "en" else "/" + lang.lower()) + path


def guide_data(game, text, ui, canonical, root, image, videos):
    """Describe only the editions and videos offered on the page."""
    crumbs = {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": ui["catalog"], "item": root},
            {"@type": "ListItem", "position": 2, "name": game["name"], "item": canonical},
        ],
    }
    stores = game["stores"]
    platforms = {"google-play": "Android", "app-store": "iOS", "poki-light": "Web browser"}
    mobile = [platforms[k] for k in stores if k != "poki-light"]
    app = {
        "@type": ["VideoGame", "MobileApplication" if mobile else "WebApplication"],
        "@id": canonical + "#game", "url": canonical, "name": game["name"],
        "description": text["summary"], "genre": text["genre"],
        "image": image, "screenshot": SITE + game["screenshot"]["src"],
        "applicationCategory": "GameApplication",
        "gamePlatform": [platforms[k] for k in stores],
        "author": {"@type": "Organization", "@id": SITE + "/#studio", "name": "Potato Jam"},
        "sameAs": list(stores.values()),
        "potentialAction": {"@type": "PlayAction", "target": stores["poki-light"]},
    }
    if mobile:
        app["operatingSystem"] = mobile
        app["installUrl"] = [url for k, url in stores.items() if k != "poki-light"]
    else:
        app["browserRequirements"] = "HTML5"
    if videos:
        app["video"] = [{
            "@type": "VideoObject",
            "name": video["title"], "uploadDate": video["date"], "duration": video["duration"],
            "description": text["videoDescriptions"][video["id"]],
            "url": "https://www.youtube.com/watch?v=" + video["id"],
            "thumbnailUrl": f'https://i.ytimg.com/vi/{video["id"]}/hqdefault.jpg',
            "embedUrl": "https://www.youtube-nocookie.com/embed/" + video["id"],
        } for video in videos]
    return {"@context": "https://schema.org", "@graph": [crumbs, app]}


def render():
    env = Environment(loader=FileSystemLoader(TEMPLATES), undefined=StrictUndefined,
                      autoescape=True, trim_blocks=True, keep_trailing_newline=True)
    catalog = read_json("catalog.json")
    videos = read_json("videos.json")
    locales = {f.stem: read_json(f) for f in sorted((SOURCE / "locales").glob("*.json"))}
    for slug, game in catalog.items():
        yield "/press/" + slug + ".zip", press_kit(
            SITE, slug, game, locales["en"]["games"][slug], videos.get(slug, []))
    env.globals.update(
        variants=variants, catalog=catalog, guide_data=guide_data, site=SITE,
        localized=localized,
        languages={k: v["ui"]["language"] for k, v in locales.items()},
        language_css=(TEMPLATES / "languages.css").read_text(encoding="utf-8").rstrip(),
        home_css=(TEMPLATES / "home.css").read_text(encoding="utf-8").rstrip(),
        video_css=(TEMPLATES / "videos.css").read_text(encoding="utf-8").rstrip(),
        video_js=(TEMPLATES / "videos.js").read_text(encoding="utf-8").rstrip(),
    )
    env.policies["json.dumps_kwargs"] = {"ensure_ascii": False, "separators": (",", ":")}
    paths = []
    for lang, content in locales.items():
        ui, copy = content["ui"], content["games"]
        if copy.keys() != catalog.keys():
            raise ValueError(f"{lang} has mismatched games: {copy.keys() ^ catalog.keys()}")
        for slug in [None, *catalog]:
            home = slug is None
            game = None if home else catalog[slug]
            text = content if home else copy[slug]
            path = "/" if home else game["path"]
            url = localized(lang, path)
            paths.append(url)
            if home:
                image = "/img/logo.png"
                title, description = text["title"], text["description"]
            else:
                if len(text["steps"]) != 3 or not text["example"]:
                    raise ValueError(f"{url} needs three steps and an example")
                image = ("/img/ColorMergeLines.jpg" if slug == "color-merge-lines"
                         else f"/img/optimized/{slug}-1200.webp")
                title = text.get("title", f'{game["name"]} – {text["genre"]} | Potato Jam')
                description = text.get("description", f'{game["name"]} – {text["summary"]}')
            template = env.get_template("home.html" if home else "guide.html")
            yield url, template.render(
                lang=lang, path=path, ui=ui, copy=copy, home=home, root=localized(lang, "/"),
                prefix=localized(lang, ""), asset="" if home and lang == "en" else "/",
                slug=slug, game=game, text=text, videos=videos.get(slug, []),
                title=title, description=description, canonical=SITE + url, image=SITE + image,
            )
    entries = [f"    <url><loc>{SITE}{escape(path)}</loc></url>\n"
               for path in [*paths, "/policy.html", "/tou.html"]]
    yield "/sitemap.xml", ('<?xml version="1.0" encoding="UTF-8"?>\n'
                           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                           + "".join(entries) + "</urlset>\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if generated files differ")
    args = parser.parse_args()
    changed = []
    for url, markup in render():
        file = ROOT / url.lstrip("/")
        if url.endswith("/"):
            file /= "index.html"
        data = markup.encode("utf-8") if isinstance(markup, str) else markup
        if file.is_file() and file.read_bytes() == data:
            continue
        changed.append(url)
        if not args.check:
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(data)
    if args.check and changed:
        sys.exit("Run scripts/render.py to update " + ", ".join(changed))
    print(f"{len(changed)} generated files updated.")


if __name__ == "__main__":
    main()
