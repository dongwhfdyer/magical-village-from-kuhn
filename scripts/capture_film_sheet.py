#!/usr/bin/env python3
"""Capture 8 HUD-free keyframes of the Main Film (auto-adapting to 50s or 120s) & 30s Short Cut."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]

# Proportional timestamps for the Main Film (works seamlessly for both 50s and 120s!) + 1 panel for 30s Short Cut
SHOT_SPECS = [
    ("Act I · Spring Grand View & Windmill", "act1_spring_grand", "full", 0.04),
    ("Act I · Oak Rope Swing & Hobbit-Door", "act1_swing_door", "full", 0.16),
    ("Act II · Summer Treehouses & Airplanes", "act2_summer_treehouses", "full", 0.36),
    ("Act III · Autumn Boat, Ducks & Beacon", "act3_autumn_waterline", "full", 0.58),
    ("Act IV · Snowy Hobbit-Door Opening", "act4_door_opening", "full", 0.736),
    ("Act IV · Cozy Oak Underworld Hearth", "act4_underworld_hearth", "full", 0.82),
    ("Act IV · Firepit & 56-Lantern Finale", "act4_lantern_finale", "full", 0.94),
    ("30s Short · Crystal-Clear Grand View", "short_grand_view", "short", 0.73),
]


def capture(out_dir: Path, sheet_path: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    url = (ROOT / "Explore Ambrogio.html").resolve().as_uri() + "?render3d=1"
    errors: list[str] = []
    labels: list[tuple[str, str]] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True, args=["--enable-unsafe-swiftshader"])
        page = browser.new_page(viewport={"width": 960, "height": 540})
        page.on("pageerror", lambda e: errors.append(f"PAGEERROR: {e}"))
        page.on("console", lambda m: errors.append(f"CONSOLE {m.type}: {m.text}") if m.type == "error" else None)
        page.goto(url)
        page.wait_for_function("!!window.villageMovie && !!window.villageSeasons", timeout=30000)
        page.wait_for_timeout(800)

        page.evaluate("window.villageMovie.start('full'); window.villageMovie.setHud && window.villageMovie.setHud(false);")
        full_dur = float(page.evaluate("window.villageMovie.getState().duration || 120"))
        # Warm up Oak Underworld hearth interior (around 80% of full_dur)
        page.evaluate(
            "async (t) => { await window.villageMovie.seek(t); window.villageMovie.setHud && window.villageMovie.setHud(false); }",
            round(full_dur * 0.80, 2),
        )

        current_cut = "full"
        for title, name, cut, frac in SHOT_SPECS:
            if cut != current_cut:
                page.evaluate(
                    "(c) => { window.villageMovie.start(c); window.villageMovie.setHud && window.villageMovie.setHud(false); }",
                    cut,
                )
                current_cut = cut
            dur = full_dur if cut == "full" else 30.0
            t = round(dur * frac, 2)
            page.evaluate(
                "async (t) => { await window.villageMovie.seek(t); window.villageMovie.setHud && window.villageMovie.setHud(false); }",
                t,
            )
            page.wait_for_timeout(150)
            page.screenshot(path=str(out_dir / f"{name}.jpg"), type="jpeg", quality=86)
            labels.append((f"{title} ({t:.1f}s / {int(dur)}s)", name))

        page.evaluate("window.villageMovie.stop();")
        page.wait_for_timeout(200)
        browser.close()

    if errors:
        for err in errors:
            print(err, file=sys.stderr)
        raise RuntimeError(f"Film capture encountered {len(errors)} runtime/console error(s).")

    sheet = Image.new("RGB", (960 * 2, 540 * 4), (10, 10, 12))
    draw = ImageDraw.Draw(sheet)
    for i, (label, name) in enumerate(labels):
        im = Image.open(out_dir / f"{name}.jpg").resize((960, 540))
        ox, oy = (i % 2) * 960, (i // 2) * 540
        sheet.paste(im, (ox, oy))
        draw.rectangle([ox + 12, oy + 10, ox + 500, oy + 36], fill=(14, 14, 18))
        draw.text((ox + 20, oy + 16), label, fill=(255, 238, 196))

    sheet_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.resize((1280, 1440)).save(sheet_path, quality=86)
    size = sheet_path.stat().st_size
    if size < 30_000:
        raise RuntimeError(f"Captured contact sheet too small ({size} bytes): {sheet_path}")
    print(f"Captured 8-panel contact sheet (full={full_dur:.0f}s + 30s): {sheet_path} ({size:,} bytes, 0 errors)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Capture HUD-free 8-panel contact sheet for visual screening.")
    parser.add_argument("--out-dir", type=Path, required=True, help="Directory for individual frame JPEGs.")
    parser.add_argument("--sheet", type=Path, required=True, help="Output path for the 2x4 contact sheet JPEG.")
    args = parser.parse_args()
    capture(args.out_dir, args.sheet)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
