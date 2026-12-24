"""Create small, reproducible press kits from the assets already on the site."""

from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]


def press_kit(site, slug, game, copy, videos):
    lines = [
        game["name"], "Potato Jam", site + game["path"], "",
        copy["card"], copy["summary"], "", "Where to play",
    ]
    lines.extend(game["stores"].values())
    if "edition" in game:
        edition = game["edition"]
        lines.append(f'{edition["publisher"]} edition — {edition["url"]}')
    if videos:
        lines.extend(["", "Official videos"])
        for video in videos:
            lines.extend([video["title"], "https://www.youtube.com/watch?v=" + video["id"]])
    lines.extend(["", "Contact", "support@potatojam.com", site + "/", ""])

    assets = {"studio.png": "img/logo.png", "icon.webp": f"img/optimized/icon-{slug}-384.webp"}
    if slug == "color-merge-lines":
        assets["logo.webp"] = "img/optimized/color-merge-lines-logo-490.webp"
    else:
        assets["cover.webp"] = f"img/optimized/{slug}-1200.webp"
    # The mobile listing screenshots of these two games belong to separate editions.
    if slug not in ("onet-paradise", "monster-duo"):
        screenshot = Path(game["screenshot"]["src"].lstrip("/"))
        assets["gameplay" + screenshot.suffix] = screenshot

    buf = BytesIO()
    with ZipFile(buf, "w") as archive:
        archive.writestr(ZipInfo("game.txt"), "\n".join(lines))
        for filename, src in assets.items():
            archive.writestr(ZipInfo(filename), (ROOT / src).read_bytes())
    return buf.getvalue()
