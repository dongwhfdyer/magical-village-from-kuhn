#!/usr/bin/env python3
"""Capture all 8 Acts of the Four-Seasons Film (HUD-free) into a labeled 2x4 contact sheet."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]

SHOTS = [
    ("Act I · Spring Dawn (0:09)", "act1_spring_dawn", 9.0),
    ("Act II · Market & Pulley (0:27)", "act2_market_pulley", 27.0),
    ("Act III · Bough-Nest Commons (0:45)", "act3_bough_nest", 45.0),
    ("Act IV · Sky-Ferry & Gate (1:03)", "act4_ferry_skygate", 63.0),
    ("Act V · Autumn Bridge & Skiff (1:21)", "act5_autumn_bridge", 81.0),
    ("Act VI · Sky-Bell & Go (1:39)", "act6_skybell_go", 99.0),
    ("Act VII · Oak Underworld (2:00)", "act7_underworld", 120.0),
    ("Act VIII · Winter Lantern Night (2:16)", "act8_lantern_night", 136.0),
]


def capture(out_dir: Path, sheet_path: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    url = (ROOT / "Explore Ambrogio.html").resolve().as_uri()
    errors: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", args=["--enable-unsafe-swiftshader"])
        page = browser.new_page(viewport={"width": 960, "height": 540})
        page.on("pageerror", lambda e: errors.append(f"PAGEERROR: {e}"))
        page.on("console", lambda m: errors.append(f"CONSOLE {m.type}: {m.text}") if m.type == "error" else None)
        page.goto(url)
        page.wait_for_function("!!window.villageMovie && !!window.villageSeasons", timeout=30000)
        page.wait_for_timeout(1200)
        for _label, name, t in SHOTS:
            page.evaluate(
                f"window.villageMovie.seek({t}); window.villageMovie.setHud && window.villageMovie.setHud(false);"
            )
            page.wait_for_timeout(850)
            page.screenshot(path=str(out_dir / f"{name}.jpg"), type="jpeg", quality=84)
        page.evaluate("window.villageMovie.stop();")
        page.wait_for_timeout(300)
        browser.close()

    if errors:
        for err in errors:
            print(err, file=sys.stderr)
        raise RuntimeError(f"Film capture encountered {len(errors)} runtime/console error(s).")

    sheet = Image.new("RGB", (960 * 2, 540 * 4), (10, 10, 12))
    draw = ImageDraw.Draw(sheet)
    for i, (label, name, _t) in enumerate(SHOTS):
        im = Image.open(out_dir / f"{name}.jpg").resize((960, 540))
        ox, oy = (i % 2) * 960, (i // 2) * 540
        sheet.paste(im, (ox, oy))
        draw.rectangle([ox + 12, oy + 10, ox + 360, oy + 36], fill=(14, 14, 18))
        draw.text((ox + 20, oy + 16), label, fill=(255, 238, 196))

    sheet_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.resize((1280, 1440)).save(sheet_path, quality=86)
    size = sheet_path.stat().st_size
    if size < 30_000:
        raise RuntimeError(f"Captured contact sheet too small ({size} bytes): {sheet_path}")
    print(f"Captured 8-Act contact sheet: {sheet_path} ({size:,} bytes, 0 errors)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Capture HUD-free 8-Act contact sheet for visual screening.")
    parser.add_argument("--out-dir", type=Path, required=True, help="Directory for individual act JPEGs.")
    parser.add_argument("--sheet", type=Path, required=True, help="Output path for the 2x4 contact sheet JPEG.")
    args = parser.parse_args()
    capture(args.out_dir, args.sheet)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
