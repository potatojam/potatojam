#!/usr/bin/env python3
"""Build the static catalog from the shared game data and one file per language."""

import argparse
import json
from pathlib import Path
import sys
from xml.sax.saxutils import escape

from jinja2 import Environment, FileSystemLoader, StrictUndefined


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


def render():
    env = Environment(loader=FileSystemLoader(TEMPLATES), undefined=StrictUndefined,
                      autoescape=True, trim_blocks=True, keep_trailing_newline=True)
    catalog = read_json("catalog.json")
    videos = read_json("videos.json")
    locales = {f.stem: read_json(f) for f in sorted((SOURCE / "locales").glob("*.json"))}
    env.globals.update(
        variants=variants, catalog=catalog,
        home_css=(TEMPLATES / "home.css").read_text(encoding="utf-8").rstrip(),
        video_css=(TEMPLATES / "videos.css").read_text(encoding="utf-8").rstrip(),
    )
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
                lang=lang, ui=ui, copy=copy, home=home, root=localized(lang, "/"),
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
        if file.is_file() and file.read_text(encoding="utf-8") == markup:
            continue
        changed.append(url)
        if not args.check:
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(markup, encoding="utf-8")
    if args.check and changed:
        sys.exit("Run scripts/render.py to update " + ", ".join(changed))
    print(f"{len(changed)} generated files updated.")


if __name__ == "__main__":
    main()
