#!/usr/bin/env python3
"""Dependency-free source smoke tests. Not a substitute for browser/Lighthouse tests."""
import json
import re
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")
CATALOG = (ROOT / "data/catalog.js").read_text(encoding="utf-8")
GAMES = json.loads(CATALOG.split("window.VAULT_CATALOG =", 1)[1].strip().removesuffix(";"))

class Tags(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.hrefs = []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"): self.ids.add(attrs["id"])
        if tag == "a" and attrs.get("href"): self.hrefs.append(attrs["href"])

class VaultSmokeTests(unittest.TestCase):
    def test_catalogue_ids_and_urls_unique(self):
        self.assertEqual(len(GAMES), len({g["id"] for g in GAMES}))
        self.assertEqual(len(GAMES), len({g["url"] for g in GAMES}))
        self.assertTrue(all(g["type"] in ("GAME", "RESOURCE") for g in GAMES))

    def test_first_paint_count_matches_catalogue(self):
        self.assertIn(f'<b id="total">{len(GAMES)}</b>', HTML)
        self.assertIn(f'<b id="visible">{sum(g["status"] == "verified" for g in GAMES)}</b>', HTML)
        self.assertIn("<small>Shown by filters</small>", HTML)
        self.assertIn("<!-- BUILD:START FIRST CARDS -->", HTML)
        self.assertIn("<!-- BUILD:END FIRST CARDS -->", HTML)
        first_paint = HTML.split("<!-- BUILD:START FIRST CARDS -->", 1)[1].split("<!-- BUILD:END FIRST CARDS -->", 1)[0]
        expected = sorted((g for g in GAMES if g["status"] == "verified"), key=lambda g: g["title"].casefold())[:6]
        self.assertEqual(first_paint.count('<article class="card"'), len(expected))
        for game in expected:
            self.assertIn("<h3>" + __import__("html").escape(game["title"], quote=True) + "</h3>", first_paint)


    def test_social_counts_track_catalogue(self):
        # Avoid advertising stale totals when the catalogue grows.
        expected = str(len(GAMES))
        for prefix in ('<meta name="description" content="',
                       '<meta property="og:description" content="'):
            match = re.search(re.escape(prefix) + r'([^"]+)"', HTML)
            self.assertIsNotNone(match, prefix)
            self.assertIn(expected, match.group(1), f"Stale social count: {prefix}")

    def test_existing_features_and_storage_keys(self):
        parsed = Tags()
        parsed.feed(HTML)
        for element_id in ("grid", "total", "visible", "favorites", "recent", "add", "export", "modal", "vault-testlab", "mw-form", "daily-play"):
            self.assertIn(element_id, parsed.ids, element_id)
        for key in ("jdj-favs-v1", "jdj-recent-v1", "jdj-custom-v1", "jdj-testlab-v1", "jdj-most-wanted-v1", "jdj-intro-seen"):
            self.assertIn(key, HTML)

    def test_privacy_and_navigation(self):
        self.assertNotIn("googletagmanager.com", HTML)
        self.assertIn('src="./js/analytics-consent.js"', HTML)
        self.assertIn('id="analytics-consent"', HTML)
        self.assertIn('id="analytics-settings"', HTML)
        ga = (ROOT / "js/analytics-consent.js").read_text(encoding="utf-8")
        self.assertIn("G-Y1NKE906L3", ga)
        self.assertIn("choice!==\'granted\'", ga)
        self.assertIn("allow_google_signals:false", ga)
        self.assertIn("allow_ad_personalization_signals:false", ga)
        self.assertIn("johnnydajoker.com", ga)
        self.assertIn("Optional Google Analytics", (ROOT / "privacy.html").read_text(encoding="utf-8"))
        self.assertIn("static.cloudflareinsights.com", HTML)
        parsed = Tags()
        parsed.feed(HTML)
        for page in ("about.html", "privacy.html", "contact.html", "takedown.html"):
            self.assertIn("./" + page, parsed.hrefs)
            self.assertTrue((ROOT / page).exists(), page)

    def test_local_media_assets_and_social_metadata(self):
        # Catch missing root-level artwork before shipping a preview (including
        # the Underground 2 and Carbon banners that previously returned 404).
        assets = set(re.findall(r"[A-Za-z0-9_.-]+[.](?:png|jpe?g|webp|svg|ico|mp4)", HTML, re.I))
        self.assertTrue(assets, "Expected local artwork references")
        for filename in sorted(assets):
            self.assertTrue((ROOT / filename).is_file(), f"Missing local asset: {filename}")
        self.assertIn('rel="icon"', HTML)
        self.assertIn('property="og:image"', HTML)
        self.assertIn('name="twitter:image"', HTML)

    def test_user_supplied_straw_hat_favicon_on_all_public_pages(self):
        icon = (ROOT / "straw-hat-favicon.ico").read_bytes()
        self.assertEqual(icon[:4], bytes((0, 0, 1, 0)), "Not a valid ICO header")
        self.assertLess(len(icon), 10000, "Favicon must remain small")
        self.assertEqual(icon, (ROOT / "favicon.ico").read_bytes(),
                         "Default browser fallback must use the straw hat too")
        pages = ("index.html", "games/neon-dodge/index.html",
                 "games/nightshift-racer/index.html")
        pages += tuple(f"genres/{name}/index.html" for name in
                       ("arcade", "party", "puzzle", "racing", "rpg",
                        "sandbox", "shooter", "strategy"))
        for page in pages:
            text = (ROOT / page).read_text(encoding="utf-8")
            self.assertIn('rel="icon" type="image/x-icon"', text, page)
            self.assertIn("straw-hat-favicon.ico", text, page)
        self.assertIn("straw-hat-favicon.ico",
                      (ROOT / "scripts/build_seo.py").read_text(encoding="utf-8"))

    def test_responsive_art_keeps_source_branding_and_reduces_image_weight(self):
        # Original full-resolution art is retained for social previews and
        # downloads; CSS uses small WebP variants on desktop and mobile.
        source = "JohnnyDaJoker_YouTube_Banner_2560x1440.png"
        self.assertIn(f'<meta property="og:image" content="https://johnnydajoker.com/{source}">', HTML)
        self.assertNotIn("url('" + source + "')", HTML)
        names = ("JohnnyDaJoker_Hero", "NFS_Underground2", "NFS_Carbon")
        for name in names:
            for size in (1600, 960):
                path = ROOT / f"{name}_{size}.webp"
                self.assertTrue(path.exists(), f"Missing responsive image {path.name}")
                self.assertLess(path.stat().st_size, 500000, f"Unusually large image: {path.name}")
                self.assertIn(path.name, HTML)
        self.assertIn('media="(max-width: 600px)"', HTML)
        self.assertIn('type="image/webp"', HTML)
        for old in ("file_000000007d00821198a25c70975fa763.png",
                    "file_0000000034dc8211871698b8baa78445.png"):
            self.assertNotIn("url('" + old + "')", HTML)

    def test_cinematic_intro_stays_available_without_reloading_art_on_return(self):
        # The full original intro still plays on first visits and on replay,
        # while returning visitors skip it before browsers fetch intro artwork.
        self.assertIn("skip-joker-intro", HTML)
        self.assertIn("sessionStorage.getItem('jdj-intro-seen')", HTML)
        self.assertIn("localStorage.getItem('jdj-intro-skip-v1')", HTML)
        self.assertIn("html.skip-joker-intro #joker-intro{display:none!important}", HTML)
        self.assertIn("authenticPortrait 7.2s", HTML)
        self.assertIn('id="replay-intro"', HTML)
        for size in (600, 960):
            name = f"JohnnyDaJoker_Portrait_{size}.webp"
            image = ROOT / name
            self.assertTrue(image.exists(), name)
            self.assertLess(image.stat().st_size, 250000, name)
            self.assertIn(name, HTML)
        self.assertNotIn("url('JohnnyDaJoker.png')", HTML)
        self.assertIn("intro-art{background-image:url('JohnnyDaJoker_Hero_960.webp')", HTML)

    def test_small_real_favicon_on_all_public_pages(self):
        # The old 650KB logo is too large for a browser tab icon.
        ico = ROOT / "favicon.ico"
        preview = ROOT / "JohnnyDaJoker_Favicon_128.png"
        self.assertTrue(ico.exists())
        self.assertTrue(preview.exists())
        self.assertLess(ico.stat().st_size, 80000)
        self.assertLess(preview.stat().st_size, 80000)
        self.assertIn('href="./straw-hat-favicon.ico"', HTML)
        for path in ("about.html","privacy.html","contact.html","takedown.html"):
            self.assertIn('href="./straw-hat-favicon.ico"', (ROOT/path).read_text(encoding="utf-8"))
        for path in ("games/neon-dodge/index.html","games/nightshift-racer/index.html"):
            self.assertIn('href="../../straw-hat-favicon.ico"', (ROOT/path).read_text(encoding="utf-8"))
        # Preserves original source branding and matching social preview artwork.
        self.assertTrue((ROOT/"JohnnyDaJoker.png").exists())
        self.assertTrue((ROOT/"JohnnyDaJoker_YouTube_Banner_2560x1440.png").exists())

    def test_automatic_discovery_feed_in_test_lab(self):
        # Feed is read from the same origin, stays UNVERIFIED, and never
        # overwrites the user's existing Test Lab localStorage results.
        self.assertIn("fetch('./data/discovery/candidates.json'", HTML)
        self.assertIn("jdj-testlab-v1", HTML)
        self.assertIn("id=\"lab-search\"", HTML)
        self.assertIn("SHOW 80 MORE", HTML)
        self.assertIn('TRY INSIDE MADHOUSE (BETA)', HTML)
        self.assertIn('id="lab-player-frame"', HTML)
        self.assertIn('sandbox="allow-scripts allow-same-origin allow-pointer-lock allow-forms"', HTML)
        self.assertIn("unverified game leads loaded for testing", HTML)
        self.assertIn("g.entryType==='RESOURCE'", HTML)
        self.assertIn("g.status!=='unverified'||g.readyForPublicCatalogue===true", HTML)
        self.assertIn("previously reviewed items excluded", HTML)
        self.assertIn('id="lab-sort"', HTML)
        self.assertIn("Most promising first", HTML)
        self.assertIn("g.automationEvidence?.browser", HTML)
        self.assertIn("VIEW PROJECT SOURCE", HTML)
        self.assertIn("Page rendered (not a playable-game test)", HTML)
        self.assertIn("['mobile','Mobile issue']", HTML)
        self.assertIn("['notgame','Not a game']", HTML)
        self.assertIn("['embed','Embed blocked']", HTML)
        feed = json.loads((ROOT / "data" / "discovery" / "candidates.json").read_text(encoding="utf-8"))
        self.assertIsInstance(feed.get("entries"), list)
        self.assertGreater(sum(g.get("status") == "verified" for g in feed["entries"]), 0)

    def test_admin_and_intro(self):
        admin = (ROOT / "admin.html").read_text(encoding="utf-8")
        self.assertIn("noindex,nofollow", admin)
        self.assertIn("vault-admin=1", admin)
        self.assertIn("jdj-intro-skip-v1", HTML)
        self.assertIn(".vault-importer,#add,#export,#modal{display:none!important}", HTML)

if __name__ == "__main__":
    unittest.main()
