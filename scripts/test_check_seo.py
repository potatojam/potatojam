"""Exercise the offline SEO check against altered copies of the site."""

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class CheckSEOTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.site = Path(directory.name)
        for pattern in ("*.html", "games/*/index.html", "robots.txt", "sitemap.xml"):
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


if __name__ == "__main__":
    unittest.main()
