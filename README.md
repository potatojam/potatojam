# Potato Jam Website

Static website for Potato Jam mobile and web game studio, featuring our game portfolio and company information.

## GitHub Pages Deployment

This site is configured to work with GitHub Pages. Follow these steps to deploy:

### 1. Repository Settings
1. Go to your repository on GitHub
2. Click on **Settings** tab
3. Scroll down to **Pages** section in the left sidebar
4. Under **Source**, select **Deploy from a branch**
5. Choose your branch (currently on `site` branch)
6. Select **/ (root)** as the folder
7. Click **Save**

### 2. Custom Domain
The repository's `CNAME` and canonical URLs use `potatojam.com`. Keep the Pages custom domain consistent with them.

### 3. Access Your Site
Open [potatojam.com](https://potatojam.com/) after deployment. The catalog links and guide assets use paths such as `/games/numbers/` and `/css/game.css`. Serve the site at the origin root for previews too. A repository subpath would send those requests outside the preview.

## Site Structure

- `index.html` - Homepage with game portfolio and inline responsive styles
- `games/<slug>/index.html` - Game guides served at `/games/<slug>/`
- `onet-master.html` and `onet-paradise.html` - Game guides at their original share URLs
- `css/game.css` and `img/guides/` - Shared guide styles and optimized gameplay examples
- `robots.txt` and `sitemap.xml` - Crawler instructions and canonical public pages
- `policy.html` - Privacy policy
- `tou.html` - Terms of Use and Software License
- `eula.html` - Compatibility redirect to `tou.html` for existing links
- `policy.php/index.html` and `eula.php/index.html` - Static redirects for old store links
- `accounts.html` - Account deletion request form
- `css/` - Stylesheets
- `img/` - Images and game screenshots
- `img/optimized/` - Responsive WebP images delivered by the homepage
- `scripts/optimize-images.py` - Rebuilds the responsive image variants
- `scripts/check-seo.py` - Checks the catalog links, metadata and sitemap
- `scripts/test_check_seo.py` - Tests the checker against temporary copies of the site
- `_config.yml` - GitHub Pages publishing exclusions for repository documentation and scripts
- `fonts/` - Custom fonts

## Features

- Responsive design for mobile and desktop
- Game portfolio with links to app stores and web versions
- Static contact forms using mailto links
- SEO optimized with meta tags
- Legal pages with section navigation, responsive tables and print styles

## Technical Notes

- Converted from PHP to static HTML for GitHub Pages compatibility
- Account deletion form now uses mailto links instead of server-side email processing
- All assets are self-hosted (fonts, images, CSS)
- Uses semantic HTML and accessible design patterns

## Homepage assets

The homepage uses the original game artwork and a text-free Bring Me Cakes hero from the supplied `RedHood/Promo/BmC_PressKit/promo_wide.png`, exported to `img/home-hero.jpg` as a JPEG source. The page delivers responsive WebP variants from `img/optimized/`; the original files remain available for regeneration and legacy pages.

Travel Merge uses a landscape promotional composition in `img/TravelMerge_Splash.jpg`, created with built-in ImageGen from the supplied gameplay screenshot, the existing `TravelMerge/logo1.psd` logo, and the Merge Summer cover as a layout reference, with a warm-white glow behind the logo. This is composed promotional artwork rather than an unedited gameplay capture.

Color Merge Lines uses the supplied `MergeLines/Icons/icon1_628.png` and `MergeLines/Export/splash.png`, stored as `img/ColorMergeLines.jpg` and `img/ColorMergeLines_Logo.png`. Its desktop cover pairs the original artwork and logo; compact mobile cards use the numbered-dot artwork alone.

The Numbers cover uses the studio’s Google Play feature graphic from `Nextcloud/PotatoJam/Numbers/docs/numbers-feature-1024x500.png`, stored as `img/numbers-feature.png`.

At viewport widths up to 600 px, every game card uses a square icon through a responsive `<picture>` source. The 384 × 384 px originals in `img/icons/` produce 128, 240, and 384 px delivery variants; larger viewports use landscape covers at 320, 480, 800, or 1200 px. Bring Me Cakes also uses the compact mobile layout, and store badges keep their full size.

Icon paths are relative to the supplied `Nextcloud/PotatoJam` artwork folder unless another source is specified.

| Icon | Source |
| --- | --- |
| Travel Merge | `TravelMerge/Icons/AB3_game_icon_v2.png` |
| Merge Summer | `Merge Summer/Icon/icon_7_628.png` (regular ice cream, without a seasonal theme) |
| King of Mahjong | `OnetGems/Icons/iсon10_2.png` |
| Market Sort | `Sort/Icons/iсon3.png` |
| Bring Me Cakes | `RedHood/Work_Icon/icon7.png` |
| Onet Master | `OnetGems/Icons/iсon6_update_628.png` |
| 1010 Color Match | [Original icon from its Poki page](https://img.poki-cdn.com/dd44a203a7d758226e290304fdbcd82d/1010-color-match-logo.png) |
| Domino Merge! | `DominoMerge/Icons/iсon1_628.png` |
| Classic Solitaire Klondike | `Cards/UPDATE/icons/icon1.png` |
| Color Merge Lines | `MergeLines/Icons/icon1_628.png` |
| Numbers | `bundle/android/res/drawable-nodpi/numbers_icon_artwork.png` in the Numbers game repository |
| Onet Paradise | `OnetParadise/Paradise_Icon_6_new.png` |
| Monster Duo | `Onet_Collectable/Icon/icon_5_628.png` |

Store badge source files are stored locally in `img/badges/`. Logos and lettering retain their original colors and proportions:

- `poki-light.svg`: the supplied light Poki badge from the `Badge` asset folder.
- `app-store.svg`: [Apple's official black App Store badge](https://developer.apple.com/assets/elements/badges/download-on-the-app-store.svg).
- `google-play.svg`: the English digital SVG from [Google's Partner Marketing Hub](https://partnermarketinghub.withgoogle.com/brands/google-play/google-play/lockups-icons-badges/#badges), downloaded on October 17, 2026.
- Language folders contain unmodified official artwork from [Google Play](https://play.google.com/intl/en_us/badges/) and [Apple Marketing Tools](https://tools.applemediaservices.com/). The Ukrainian Google file uses the source identifier `ua`. Apple's tool returned English for Belarusian, Hindi and Ukrainian, so these editions use the English Apple artwork with translated accessible labels.

All badges have a 136 × 40 px visible frame with 10 px of clear space on every side. App Store and Google Play use matching black CSS frames, with only their original border edges clipped so the artwork is not stretched. The App Store badge comes first where available. Badges wrap on smaller screens instead of shrinking. Source guidelines: [Apple's badge guidelines](https://developer.apple.com/app-store/marketing/guidelines/) and the Google guidelines linked above; the uniform framing is a site-specific presentation adjustment.

To preview the site locally, run `python3 -m http.server 4173 --bind 127.0.0.1` in the repository root and open `http://127.0.0.1:4173/`.

The homepage styles live in the `<style>` element in `index.html` to avoid an additional render-blocking request. The hero keeps high fetch priority and uses a responsive image source; game covers and footer images remain lazy-loaded. Button colors provide at least 4.5:1 contrast with their white text.

To rebuild the image variants, install ImageMagick 7 and run `python3 scripts/optimize-images.py`. The generated assets are checked in, so this step is optional for a preview. The script preserves transparency, uses lossless compression for the studio and Defold logos, and matches the existing 16:9 crop for desktop covers.

GitHub Pages currently serves static assets with a 10-minute cache lifetime. Browser cache headers must be changed at the hosting or CDN layer; HTML cache directives or a Pages-unsupported `_headers` file would not resolve that PageSpeed warning.

Temporary mockups, generated working images, and preview screenshots belong in the ignored `output/` directory; only the final assets used by the site are committed.

GitHub Pages excludes `README.md`, `scripts/` and `output/` from deployment through `_config.yml`. The local Python preview serves the repository directly and does not apply these publishing exclusions. `accounts.html` remains available at its direct URL, without a link on the homepage.

The catalog and guides work without JavaScript. The account form uses JavaScript to prepare an email draft. With JavaScript disabled, the page still provides direct email instructions. To check history navigation, open `/accounts.html?1` or `/accounts.html?2`, change the selected game, follow the privacy link and go Back. The play link should match the restored selection.

## Maintaining game guides

The homepage and game guides are generated static files. Edit the game names, platforms and routes in `scripts/catalog.json`, the channel metadata in `scripts/videos.json`, the writing in `scripts/locales/` and the page layouts in `scripts/templates/`. The guide stylesheet is `css/game.css`. Keep account and legal pages separate.

Use Python 3.9 or newer with `python3 -m pip install -r scripts/requirements.txt` in a virtual environment. Run `python3 scripts/render.py` and commit the regenerated pages and sitemap with the source changes. The command `python3 scripts/render.py --check` detects stale output. GitHub Pages and the local preview serve the checked-in HTML directly.

1. Use one `game-guide` link around the homepage cover, mobile icon and game information. This gives keyboard users one stop for the guide. Keep the Poki and store badges outside it and link them directly to their respective editions.
2. Match the guide's H1 to the homepage title. Write a distinct page title, description and worked example. Check the moves against the board, including any differences between editions. Update the image dimensions, alt text and caption together.
3. Use the same HTTPS address for the canonical, Open Graph URL and sitemap entry. Keep the two Onet URLs ending in `.html`. Use a trailing slash for guides under `/games/`. Recommend two other games by their exact titles and canonical paths.
4. Run `python3 scripts/check-seo.py`. To test the published file layout with the GitHub Pages gem installed, run `github-pages build --destination output/site` and `python3 scripts/check-seo.py output/site`. The checks run offline. Test the external play links separately.

The checker expects `robots.txt` to allow every crawler at `/` and list the canonical sitemap once. If that policy changes, update the check and its tests together. Run `python3 scripts/test_check_seo.py` to test the checker with temporary copies of the site.

Each badge's artwork, accessible label and destination must agree on the platform. Keep the same play URLs on the homepage and guide. Record separately published editions that appear only on a guide in `GUIDE_ONLY` in the checker, along with their publisher credit.

Keep the English Poki addresses in `scripts/catalog.json`. Check the `hreflang` links on each game's Poki page before adding a language to `scripts/poki.py`. The renderer preserves the game identifier and uses the matching Poki page for badges and game metadata. Belarusian and Vietnamese currently fall back to English. The English press kits and mobile store URLs stay the same.

Each language in `scripts/locales` has a complete catalog. The filename supplies the language tag, with a lowercase path on disk. English stays at the root and supplies the default alternative. The renderer links equivalent pages in the language picker and head, with a self-canonical URL per translation. Account, policy and terms pages remain at their original English URLs. No language detection or redirect is required.

Illustrated guides share their boards and move sequences in `scripts/templates/walkthroughs/`. Translate the game's `walkthrough` object in each locale, including the diagram descriptions. Keep placeholders such as `{dir}` and `{n}` intact. The order of the item names in each recipe chain determines which picture gets each label. The renderer checks the fields, placeholders and stage counts against English before writing pages.

The link in each introduction uses the translated walkthrough, Solitaire tips or rules heading. Keep recipe anchors such as `#sandwiches` stable across languages so players can share individual sequences. The last item in each chain supplies the visible result and its stage number.

The renderer builds the JSON-LD from the same content as the visible pages. Each catalog is a `CollectionPage` whose `ItemList` follows the game cards in display order. Each list item links to the localized guide and its `#game` identifier. Each guide is a `WebPage` that references its game and breadcrumb. The game's `ImageObject` uses the screenshot dimensions and the translated figure caption. The page language describes the guide and makes no claim about which languages the game supports.

Write a `title` and `description` for every guide in each locale. Identify the game and a specific reason to visit, such as a level range, a move shown on the board or the difference between app and browser editions. The renderer uses these fields for the HTML head and the corresponding `WebPage` in JSON-LD.

Game links use the game name, the localized `card` copy and the 384 × 384 WebP icon from `img/icons/` for compact Open Graph and X previews. Set `shareDescription` on a localized game when its catalog copy wraps beyond two lines in a compact preview.

The renderer also creates one English press kit per game at `/press/<slug>.zip`. Check the play links, contact information and images in the ZIP after changing the English copy or artwork. Translated guides label these downloads as English.

Use the [Potato Jam channel](https://www.youtube.com/channel/UC4MdFt44ZbFW0_kDp1rSdJg/videos) for trailer and walkthrough metadata. The first trailer uses the game's responsive cover artwork alongside the introduction. Walkthroughs appear after the worked example. Store each walkthrough's thumbnail in `img/videos/<video-id>.webp` (the channel's 640 × 480 WebP thumbnail with the 16:9 image centered).

For each video in `scripts/videos.json`, add its YouTube ID to the game's `videoDescriptions` in every locale. Use the localized paragraph about the gameplay, without store links or credits. Give each trailer and walkthrough its own description for Google's `VideoObject` markup.

Check a narrow screen and a desktop layout. Scrolling past the previews should make no third-party requests. Clicking Play or pressing Enter or Space should load just the selected privacy-enhanced player and request inline playback. On Bring Me Cakes, switching videos should remove the first player. Closing playback should restore focus to the preview. With JavaScript disabled the same preview links directly to the video on YouTube.

Open and close the Merge Summer trailer on desktop and both videos on the German Bring Me Cakes page at 320 px wide. The title, store badges, video frame and content below the player should stay in place, even when the controls wrap. Tab should skip the hidden controls.

The sitemap includes the homepage, guides, privacy policy and terms. Omit redirects, verification files, duplicate paths and the direct-use account form. The PHP-style directories send visitors to the current legal pages with an immediate HTML refresh and a fallback link. Use `https://potatojam.com/policy.html` and `https://potatojam.com/tou.html` in new listings.

### Guide sources

The examples use the English Google Play listings reviewed on 24 December 2026 and the corresponding web games linked from the catalog. Screenshot numbers count still images from one, skipping trailers. The order can change. Identify the board by its caption when refreshing the local WebP files in `img/guides/`. The homepage optimization script does not generate these files.

| Game | Google Play listing or studio source | Image |
| --- | --- | --- |
| Travel Merge | Studio project `travel-merge/store/google-play/travel-merge.json` | `03-fill-orders.png` |
| Merge Summer | [Match & Serve](https://play.google.com/store/apps/details?id=com.potatojam.mergesummer) | 3 |
| King of Mahjong | [Onet Puzzle](https://play.google.com/store/apps/details?id=com.potatojam.onet.mahjong.king) | 2 |
| Market Sort | [Goods Match](https://play.google.com/store/apps/details?id=com.potatojam.market.sort) | 1 |
| Bring Me Cakes | [Fairy Maze](https://play.google.com/store/apps/details?id=com.bringmecakes) | 1 |
| Onet Master | [Tile Match Puzzle](https://play.google.com/store/apps/details?id=com.potatojam.onetmaster) (verified 25 December 2026) | `02-match-pairs.png` |
| 1010 Color Match | [Block Puzzle](https://play.google.com/store/apps/details?id=com.potatojam.colormatch1010) | 2 |
| Domino Merge! | [Dice Puzzle](https://play.google.com/store/apps/details?id=com.potatojam.dominomerge) | 1 |
| Classic Solitaire Klondike | [Classic Solitaire Klondike](https://play.google.com/store/apps/details?id=com.potatojam.classic.solitaire.klondike) | 1 |
| Color Merge Lines | [Web game](https://poki.com/en/g/color-merge-lines) and studio illustration | `img/ColorMergeLines.jpg` |
| Numbers | [Brain Match Game](https://play.google.com/store/apps/details?id=com.potatojam.two.numbers) | 1 |
| Onet Paradise | [Connect 2 Tiles](https://play.google.com/store/apps/details?id=com.potatojam.onet_paradise.match_two_tiles) | 2 |
| Monster Duo | [Onet Monster Duo](https://play.google.com/store/apps/details?id=com.potatojam.onet.monster.duo) | 2 |

ProGamesLab publishes the last two Android listings. Onet Paradise retains its existing Android link with a publisher credit. Monster Duo links to the web game. Travel Merge uses studio materials and links to Poki until its public mobile listing can be verified.

## Legal pages

`policy.html` and `tou.html` are based on the Privacy Policy and Terms of Use review documents dated 23 October 2026 in the supplied `PotatoJam-docs/Privacy` folder. The web editions are dated 25 October 2026. They preserve all 17 sections of each document, turn contact and provider references into links, and use shared responsive and print styles in `css/legal.css`. `eula.html` contains only an immediate redirect and fallback link to the terms; it no longer contains a separate agreement.

The owner confirmed on 25 October 2026 that 14-month Analytics retention is enabled for every game property. The privacy notice retains that period and the distinction between property retention controls, aggregate reports and the reset-on-new-activity setting. The website section reflects the inspected page code: the old Universal Analytics snippets have been removed, the pages do not set cookies or embed analytics/advertising trackers, and the deletion form opens an email client. GitHub Pages still [logs visitor IP addresses for security](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages#data-collection), as disclosed in the policy.

The supplied prepublication notes still call for the following checks before publication or store-listing updates; this website edit does not verify the mobile applications or constitute legal sign-off:

- Confirm the full registered business name and address against CEIDG, and record each property's reset-on-new-activity setting.
- Verify UMP and Analytics consent integration, reject/accept/withdrawal behavior, privacy-options re-entry, regional behavior, ATT where used, and advertising-provider disclosures.
- Confirm Crashlytics custom data and collection settings, Remote Config audiences/experiments/personalization, guest-installation deletion, provider/support retention, transfers and lawful bases.
- Check each game's store privacy labels, audience settings, in-game legal links, rewarded-ad disclosures, purchase/refund flows and any app-specific differences.
- Obtain the Polish consumer/privacy review identified in the notes, including language and electronic-service requirements. The terms retain the supplied assumption that Apple's standard app-store license applies unless a custom license is submitted.

## Contact

For support inquiries: support@potatojam.com
