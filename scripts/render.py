#!/usr/bin/env python3
"""Build the static catalog from the shared game data and one file per language."""

import argparse
import json
from pathlib import Path
import re
import sys
from xml.sax.saxutils import escape

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from poki import localized_store_url
from press import press_kit


SITE = "https://potatojam.com"
SOURCE = Path(__file__).resolve().parent
ROOT = SOURCE.parent
TEMPLATES = SOURCE / "templates"


def read_json(path):
    return json.loads((SOURCE / path).read_text(encoding="utf-8"))


def check_walkthrough(reference, translated, path):
    """Keep translated instructions and ordered image labels in sync with the diagrams."""
    if isinstance(reference, dict):
        if not isinstance(translated, dict) or translated.keys() != reference.keys():
            raise ValueError(f"{path} has missing or unexpected walkthrough fields")
        for key, value in reference.items():
            check_walkthrough(value, translated[key], f"{path}.{key}")
    elif isinstance(reference, list):
        if not isinstance(translated, list) or len(translated) != len(reference):
            raise ValueError(f"{path} needs {len(reference)} stage descriptions")
        for index, value in enumerate(reference):
            check_walkthrough(value, translated[index], f"{path}[{index}]")
    elif not isinstance(translated, str) or not translated.strip():
        raise ValueError(f"{path} needs text")
    elif sorted(re.findall(r"{[^{}]*}", reference)) != sorted(re.findall(r"{[^{}]*}", translated)):
        raise ValueError(f"{path} has mismatched placeholders")


def variants(slug, widths):
    return ", ".join(f"/img/optimized/{slug}-{w}.webp {w}w" for w in widths)


def localized(lang, path):
    return ("" if lang == "en" else "/" + lang.lower()) + path


def localized_game(lang, game):
    stores = {key: localized_store_url(lang, url) for key, url in game["stores"].items()}
    return {**game, "stores": stores}


def page_data(kind, canonical, lang, title, description):
    return {
        "@type": kind, "@id": canonical + "#webpage", "url": canonical,
        "name": title, "description": description, "inLanguage": lang,
        "isPartOf": {"@id": SITE + "/#website"},
    }


def catalog_data(page, catalog, ui):
    studio = {
        "@type": "Organization", "@id": SITE + "/#studio",
        "name": "Potato Jam", "alternateName": "PotatoJam", "url": SITE + "/",
        "logo": SITE + "/img/logo.png", "email": "support@potatojam.com",
        "sameAs": [
            "https://play.google.com/store/apps/dev?id=7403148584192540790",
            "https://www.youtube.com/channel/UC4MdFt44ZbFW0_kDp1rSdJg",
        ],
    }
    website = {
        "@type": "WebSite", "@id": SITE + "/#website",
        "name": "Potato Jam", "alternateName": "PotatoJam", "url": SITE + "/",
        "publisher": {"@id": studio["@id"]},
    }
    entries = []
    for position, game in enumerate(catalog.values(), 1):
        url = SITE + localized(page["inLanguage"], game["path"])
        entries.append({
            "@type": "ListItem", "position": position, "name": game["name"],
            "url": url, "item": {"@id": url + "#game"},
        })
    page["mainEntity"] = {
        "@type": "ItemList", "@id": page["url"] + "#games", "name": ui["all"],
        "numberOfItems": len(entries), "itemListElement": entries,
    }
    return [website, studio, page]


def guide_data(page, game, text, ui, root, image, videos):
    """Describe only the editions and videos offered on the page."""
    canonical = page["url"]
    crumbs = {
        "@type": "BreadcrumbList", "@id": canonical + "#breadcrumb",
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
        "image": image,
        "screenshot": {
            "@type": "ImageObject", "contentUrl": SITE + game["screenshot"]["src"],
            "width": game["screenshot"]["width"], "height": game["screenshot"]["height"],
            "caption": text["caption"],
        },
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
    page["mainEntity"] = {"@id": app["@id"]}
    page["breadcrumb"] = {"@id": crumbs["@id"]}
    return [crumbs, app, page]


def render():
    env = Environment(loader=FileSystemLoader(TEMPLATES), undefined=StrictUndefined,
                      autoescape=True, trim_blocks=True, keep_trailing_newline=True)
    catalog = read_json("catalog.json")
    videos = read_json("videos.json")
    locales = {f.stem: read_json(f) for f in sorted((SOURCE / "locales").glob("*.json"))}
    walkthroughs = {
        lang: {slug: game["walkthrough"] for slug, game in content["games"].items()
               if "walkthrough" in game}
        for lang, content in locales.items()
    }
    for lang, guides in walkthroughs.items():
        check_walkthrough(walkthroughs["en"], guides, f"{lang}.walkthroughs")
    for slug, game in catalog.items():
        yield "/press/" + slug + ".zip", press_kit(
            SITE, slug, game, locales["en"]["games"][slug], videos.get(slug, []))
    env.globals.update(
        variants=variants, site=SITE,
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
        games = {slug: localized_game(lang, game) for slug, game in catalog.items()}
        for slug in [None, *catalog]:
            home = slug is None
            game = None if home else games[slug]
            text = content if home else copy[slug]
            path = "/" if home else game["path"]
            url = localized(lang, path)
            paths.append(url)
            title, description = text["title"], text["description"]
            if not title.strip() or not description.strip():
                raise ValueError(f"{url} needs a search title and description")
            if home:
                image = "/img/logo.png"
            else:
                if len(text["steps"]) != 3 or not text["example"]:
                    raise ValueError(f"{url} needs three steps and an example")
                image = ("/img/ColorMergeLines.jpg" if slug == "color-merge-lines"
                         else f"/img/optimized/{slug}-1200.webp")
            page = page_data("CollectionPage" if home else "WebPage", SITE + url, lang, title, description)
            root = localized(lang, "/")
            clips = videos.get(slug, [])
            if home:
                graph = catalog_data(page, games, ui)
            else:
                graph = guide_data(page, game, text, ui, SITE + root, SITE + image, clips)
            template = env.get_template("home.html" if home else "guide.html")
            yield url, template.render(
                lang=lang, path=path, ui=ui, copy=copy, home=home, root=root,
                prefix=localized(lang, ""), asset="" if home and lang == "en" else "/",
                catalog=games, slug=slug, game=game, text=text, videos=clips,
                title=title, description=description, canonical=SITE + url, image=SITE + image,
                structured_data={"@context": "https://schema.org", "@graph": graph},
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
