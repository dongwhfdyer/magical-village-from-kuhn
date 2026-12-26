#!/usr/bin/env python3
"""Capture 8 HUD-free keyframes of the 50s 4-Act Film & 30s Short Cut into a labeled 2x4 contact sheet."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]

SHOTS = [
    ("50s Act I · Spring Grand View & Windmill (0:02)", "act1_spring_grand", "full", 2.0),
    ("50s Act I · Oak Rope Swing & Hobbit-Door (0:08)", "act1_swing_door", "full", 8.0),
    ("50s Act II · Summer Treehouses & Airplanes (0:18)", "act2_summer_treehouses", "full", 18.0),
    ("50s Act III · Autumn Boat, Ducks & Beacon (0:29)", "act3_autumn_waterline", "full", 29.0),
    ("50s Act IV · Snowy Hobbit-Door Opening (0:36.8)", "act4_door_opening", "full", 36.8),
    ("50s Act IV · Cozy Oak Underworld Hearth (0:41)", "act4_underworld_hearth", "full", 41.0),
    ("50s Act IV · Firepit & 56-Lantern Finale (0:47)", "act4_lantern_finale", "full", 47.0),
    ("30s Short · Crystal-Clear Autumn/Winter View (0:22)", "short_grand_view", "short", 22.0),
]


def capture(out_dir: Path, sheet_path: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    url = (ROOT / "Explore Ambrogio.html").resolve().as_uri() + "?render3d=1"
    errors: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True, args=["--enable-unsafe-swiftshader"])
        page = browser.new_page(viewport={"width": 960, "height": 540})
        page.on("pageerror", lambda e: errors.append(f"PAGEERROR: {e}"))
        page.on("console", lambda m: errors.append(f"CONSOLE {m.type}: {m.text}") if m.type == "error" else None)
        page.goto(url)
        page.wait_for_function("!!window.villageMovie && !!window.villageSeasons", timeout=30000)
        page.wait_for_timeout(800)

        # Warm up Oak Underworld hearth interior before capturing any frames
        page.evaluate(
            "async () => { window.villageMovie.start('full'); await window.villageMovie.seek(38.5); "
            "window.villageMovie.setHud && window.villageMovie.setHud(false); }"
        )
        current_cut = "full"
        for _label, name, cut, t in SHOTS:
            if cut != current_cut:
                page.evaluate(
                    "(c) => { window.villageMovie.start(c); window.villageMovie.setHud && window.villageMovie.setHud(false); }",
                    cut,
                )
                current_cut = cut
            page.evaluate(
                "async (t) => { await window.villageMovie.seek(t); window.villageMovie.setHud && window.villageMovie.setHud(false); }",
                t,
            )
            page.wait_for_timeout(150)
            page.screenshot(path=str(out_dir / f"{name}.jpg"), type="jpeg", quality=86)

        page.evaluate("window.villageMovie.stop();")
        page.wait_for_timeout(200)
        browser.close()

    if errors:
        for err in errors:
            print(err, file=sys.stderr)
        raise RuntimeError(f"Film capture encountered {len(errors)} runtime/console error(s).")

    sheet = Image.new("RGB", (960 * 2, 540 * 4), (10, 10, 12))
    draw = ImageDraw.Draw(sheet)
    for i, (label, name, _cut, _t) in enumerate(SHOTS):
        im = Image.open(out_dir / f"{name}.jpg").resize((960, 540))
        ox, oy = (i % 2) * 960, (i // 2) * 540
        sheet.paste(im, (ox, oy))
        draw.rectangle([ox + 12, oy + 10, ox + 460, oy + 36], fill=(14, 14, 18))
        draw.text((ox + 20, oy + 16), label, fill=(255, 238, 196))

    sheet_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.resize((1280, 1440)).save(sheet_path, quality=86)
    size = sheet_path.stat().st_size
    if size < 30_000:
        raise RuntimeError(f"Captured contact sheet too small ({size} bytes): {sheet_path}")
    print(f"Captured 8-panel 50s+30s contact sheet: {sheet_path} ({size:,} bytes, 0 errors)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Capture HUD-free 8-panel 50s+30s contact sheet for visual screening.")
    parser.add_argument("--out-dir", type=Path, required=True, help="Directory for individual frame JPEGs.")
    parser.add_argument("--sheet", type=Path, required=True, help="Output path for the 2x4 contact sheet JPEG.")
    args = parser.parse_args()
    capture(args.out_dir, args.sheet)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
