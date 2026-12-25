"""Exercise the offline SEO check against altered copies of the site."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
NUMBERS_ANDROID = (
    "https://play.google.com/store/apps/details?id=com.potatojam.two.numbers"
    "&amp;referrer=utm_source%3Dpotatojam"
)
NUMBERS_WEB = "https://poki.com/en/g/numbers"


class CheckSEOTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.site = Path(directory.name)
        patterns = ["*.html", "games/*/index.html", "img/icons/*.webp", "robots.txt", "sitemap.xml"]
        for locale in (ROOT / "scripts/locales").glob("*.json"):
            if locale.stem != "en":
                patterns.append(locale.stem.lower() + "/**/*.html")
        for pattern in patterns:
            for source in ROOT.glob(pattern):
                copy = self.site / source.relative_to(ROOT)
                copy.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, copy)

    def check_site(self, expected_error=None):
        result = subprocess.run(
            [sys.executable, ROOT / "scripts/check-seo.py", self.site],
            capture_output=True, text=True,
        )
        if expected_error is None:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn(expected_error, result.stderr)

    def replace(self, filename, original, replacement):
        path = self.site / filename
        text = path.read_text(encoding="utf-8")
        self.assertIn(original, text)
        path.write_text(text.replace(original, replacement, 1), encoding="utf-8")

    def test_allow_all_with_comments(self):
        (self.site / "robots.txt").write_text(
            "# Public catalog\nUser-Agent: *\n  allow: /  # All pages\n"
            "Sitemap: https://potatojam.com/sitemap.xml\n", encoding="utf-8",
        )
        self.check_site()

    def test_reject_crawler_restrictions(self):
        for rules in (
            "Disallow: /*",
            "Disallow: /games/*",
            "Allow: /\nDisallow: /games/",
            "Allow: /\n\nUser-agent: Googlebot\nDisallow: /",
        ):
            with self.subTest(rules=rules):
                (self.site / "robots.txt").write_text(
                    f"User-agent: *\n{rules}\nSitemap: https://potatojam.com/sitemap.xml\n",
                    encoding="utf-8",
                )
                self.check_site("robots.txt")

    def test_require_canonical_sitemap(self):
        (self.site / "robots.txt").write_text(
            "User-agent: *\nAllow: /\nSitemap: https://potatojam.com/other.xml\n",
            encoding="utf-8",
        )
        self.check_site("canonical sitemap")

    def test_wrong_alternate_on_translated_guide(self):
        self.replace("uk/games/numbers/index.html",
                     'hreflang="sv" href="https://potatojam.com/sv/games/numbers/"',
                     'hreflang="sv" href="https://potatojam.com/sv/"')
        self.check_site("incorrect hreflang alternates")

    def test_language_link_must_preserve_game(self):
        self.replace("sv/onet-master.html", 'href="/pt-br/onet-master.html" lang="pt-BR"',
                     'href="/pt-br/" lang="pt-BR"')
        self.check_site("language menu must link to every equivalent page")

    def test_share_title_must_use_the_game_name(self):
        for key in ("og:title", "twitter:title"):
            self.replace("games/merge-summer/index.html", f'"{key}" content="Merge Summer"',
                         f'"{key}" content="Merge Summer | Potato Jam"')
        self.check_site("share preview")

    def test_share_description_must_be_compact(self):
        path = self.site / "uk/onet-master.html"
        source = path.read_text(encoding="utf-8")
        description = source.split('name="description" content="')[1].split('"')[0]
        card = source.split('property="og:description" content="')[1].split('"')[0]
        for key in ("og:description", "twitter:description"):
            self.replace("uk/onet-master.html", f'"{key}" content="{card}"',
                         f'"{key}" content="{description}"')
        self.check_site("share preview")

    def test_share_image_must_use_the_matching_square_icon(self):
        for key in ("og:image", "twitter:image"):
            self.replace("be/games/merge-summer/index.html",
                         f'"{key}" content="https://potatojam.com/img/icons/merge-summer.webp"',
                         f'"{key}" content="https://potatojam.com/img/optimized/merge-summer-1200.webp"')
        self.check_site("share preview")

    def edit_graph(self, filename, edit):
        source = (self.site / filename).read_text(encoding="utf-8")
        original = source.split('<script type="application/ld+json">')[1].split("</script>")[0]
        data = json.loads(original)
        edit(data["@graph"])
        self.replace(filename, original, json.dumps(data))

    def test_catalog_item_must_link_to_localized_guide(self):
        def change_onet(graph):
            listing = next(n["mainEntity"] for n in graph if n["@type"] == "CollectionPage")
            item = next(i for i in listing["itemListElement"] if i["name"] == "Onet Master")
            item["url"] = "https://potatojam.com/onet-master.html"

        self.edit_graph("tr/index.html", change_onet)
        self.check_site("ItemList entry")

    def test_incomplete_catalog_markup(self):
        def drop_last_game(graph):
            listing = next(n["mainEntity"] for n in graph if n["@type"] == "CollectionPage")
            listing["itemListElement"].pop()

        self.edit_graph("index.html", drop_last_game)
        self.check_site("ItemList must include every game card")

    def test_missing_website_identifier(self):
        self.edit_graph("sv/index.html", lambda graph: next(
            n for n in graph if n["@type"] == "WebSite").pop("@id"))
        self.check_site("expected the WebSite")

    def test_wrong_guide_language(self):
        self.replace("hi/games/numbers/index.html", '"inLanguage":"hi"', '"inLanguage":"en"')
        self.check_site("WebPage metadata must match")

    def test_wrong_game_reference(self):
        self.replace("hu/onet-paradise.html", '"mainEntity":{"@id":"https://potatojam.com/hu/onet-paradise.html#game"}',
                     '"mainEntity":{"@id":"https://potatojam.com/hu/onet-master.html#game"}')
        self.check_site("WebPage mainEntity")

    def test_wrong_screenshot_caption(self):
        self.replace("games/market-sort/index.html", "<figcaption>", "<figcaption>Different caption. ")
        self.check_site("structured screenshot")

    def test_missing_breadcrumb(self):
        self.edit_graph("games/monster-duo/index.html",
                        lambda graph: graph.remove(next(n for n in graph if n["@type"] == "BreadcrumbList")))
        self.check_site("WebPage must reference its breadcrumb")

    def edit_videos(self, edit):
        # Search Console listed both the trailer and the walkthrough on this guide.
        self.edit_graph("pl/games/bring-me-cakes/index.html",
                        lambda graph: edit(next(node["video"] for node in graph if "video" in node)))

    def test_game_description_cannot_replace_video_description(self):
        self.edit_videos(lambda videos: videos[1].pop("description"))
        self.check_site("missing VideoObject description")

    def test_video_description_cannot_be_blank(self):
        self.edit_videos(lambda videos: videos[0].update(description="   "))
        self.check_site("missing VideoObject description")

    def test_walkthrough_needs_its_own_description(self):
        self.edit_videos(lambda videos: videos[1].update(description=videos[0]["description"]))
        self.check_site("duplicates VideoObject description")

    def test_every_preview_needs_video_markup(self):
        self.edit_videos(lambda videos: videos.pop())
        self.check_site("VideoObject URLs must match")

    def test_malformed_video_markup(self):
        self.replace("games/merge-summer/index.html", '<script type="application/ld+json">',
                     '<script type="application/ld+json">{')
        self.check_site("invalid JSON-LD")

    def test_video_players_must_wait_for_interaction(self):
        self.replace("ja/games/bring-me-cakes/index.html", '<div class="clip"',
                     '<iframe src="https://www.youtube-nocookie.com/embed/KaEW52ApZgs"></iframe>'
                     '<div class="clip"')
        self.check_site("loads external resources before interaction")

    def test_video_previews_must_use_local_artwork_at_every_size(self):
        self.replace("de/games/solitaire-klondike/index.html",
                     "/img/optimized/solitaire-klondike-480.webp 480w",
                     "https://i.ytimg.com/vi/7wReXN7ZBpI/hqdefault.jpg 480w")
        self.check_site("loads external resources before interaction")

    def test_lazy_walkthrough_thumbnail_must_also_be_local(self):
        self.replace("uk/games/bring-me-cakes/index.html", 'src="/img/videos/xci9liX4SRY.webp"',
                     'src="https://i.ytimg.com/vi/xci9liX4SRY/hqdefault.jpg"')
        self.check_site("loads external resources before interaction")

    def test_translations_must_be_self_canonical(self):
        self.replace("be/index.html", 'rel="canonical" href="https://potatojam.com/be/"',
                     'rel="canonical" href="https://potatojam.com/"')
        self.check_site("incorrect language, canonical")

    def test_two_links_for_one_guide(self):
        self.replace("index.html", '<div class="game-info">',
                     '</a><a href="/games/travel-merge/"><div class="game-info">')
        self.check_site("one guide link")

    def test_missing_cover(self):
        self.replace("index.html", 'class="game-cover"', 'class="decoration"')
        self.check_site("one guide link")

    def test_misdirected_guide(self):
        self.replace("index.html", 'href="/games/travel-merge/"', 'href="/games/numbers/"')
        self.check_site("Homepage game links")

    def test_wrong_guide_label(self):
        self.replace("index.html", "Numbers game guide", "Travel Merge game guide")
        self.check_site("accessible label")

    def test_swapped_store_destinations(self):
        for page in ("index.html", "games/numbers/index.html"):
            self.replace(page, f'href="{NUMBERS_ANDROID}"', 'href="TEMP"')
            self.replace(page, f'href="{NUMBERS_WEB}"', f'href="{NUMBERS_ANDROID}"')
            self.replace(page, 'href="TEMP"', f'href="{NUMBERS_WEB}"')
        self.check_site("badge")

    def test_repeated_store_destination(self):
        self.replace("index.html", NUMBERS_WEB, NUMBERS_ANDROID)
        self.check_site("badge")

    def test_wrong_game_on_same_platform(self):
        self.replace("games/numbers/index.html", f'href="{NUMBERS_WEB}"', 'href="https://poki.com/en/g/onet-master"')
        self.check_site("badge")

    def test_poki_paths_and_game_identifiers(self):
        # Check actual published prefixes independently of the renderer's mapping.
        for folder, prefix in [("de", "de"), ("pt-br", "br"), ("ja", "jp"), ("ko", "kr"),
                               ("sv", "se"), ("uk", "ua"), ("be", "en"), ("vi", "en")]:
            with self.subTest(folder=folder):
                url = f"https://poki.com/{prefix}/g/solitaire-klondike-2"
                for page in ("index.html", "games/solitaire-klondike/index.html"):
                    html = (self.site / folder / page).read_text(encoding="utf-8")
                    self.assertIn(f'href="{url}"', html)

    def test_catalog_poki_badge_must_use_the_localized_game(self):
        self.replace("ja/index.html", "https://poki.com/jp/g/numbers", NUMBERS_WEB)
        self.check_site("wrong title, guide link or store badge")

    def test_translated_guide_must_keep_the_game_on_poki(self):
        self.replace("sv/games/numbers/index.html", 'href="https://poki.com/se/g/numbers"',
                     'href="https://poki.com/se/g/onet-master"')
        self.check_site("wrong store links")

    def test_poki_fallback_must_be_an_actual_destination(self):
        self.replace("be/onet-master.html", 'href="https://poki.com/en/g/onet-master"',
                     'href="https://poki.com/be/g/onet-master"')
        self.check_site("wrong store links")

    def test_localized_game_metadata_must_use_visible_poki_destination(self):
        for field in ("sameAs", "potentialAction"):
            def change_link(graph):
                game = next(n for n in graph if "VideoGame" in n["@type"])
                if field == "sameAs":
                    game[field] = [NUMBERS_WEB]
                else:
                    game[field]["target"] = NUMBERS_WEB

            with self.subTest(field=field):
                page = "pt-br/games/numbers/index.html"
                self.edit_graph(page, change_link)
                self.check_site("sameAs and PlayAction must match the Poki badge")
                shutil.copyfile(ROOT / page, self.site / page)

    def test_wrong_badge_label(self):
        self.replace("index.html", "Play on Poki — Numbers", "Get it on Google Play — Numbers")
        self.check_site("badge")

    def test_wrong_game_in_guide_only_badge(self):
        self.replace("onet-paradise.html", "com.potatojam.onet_paradise.match_two_tiles",
                     "com.potatojam.mergesummer")
        self.check_site("badge")

    def test_mismatched_recommendation(self):
        self.replace("games/numbers/index.html", "/games/solitaire-klondike/", "/games/market-sort/")
        self.check_site("recommendation")

    def test_broken_recommendation(self):
        self.replace("games/numbers/index.html", "/games/solitaire-klondike/", "/games/missing/")
        self.check_site("recommendation")

    def test_duplicate_recommendation(self):
        self.replace("games/numbers/index.html", "/games/solitaire-klondike/", "/games/1010-color-match/")
        self.replace("games/numbers/index.html", "Classic Solitaire Klondike", "1010 Color Match")
        self.check_site("recommendation")

    def test_self_recommendation(self):
        self.replace("games/numbers/index.html", "/games/solitaire-klondike/", "/games/numbers/")
        self.replace("games/numbers/index.html", "Classic Solitaire Klondike", "Numbers")
        self.check_site("recommendation")


if __name__ == "__main__":
    unittest.main()
