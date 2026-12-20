#!/usr/bin/env python3
"""Code-enforced autonomous Codex (gpt-6.3-astra) Visual Critic -> Constructor refinement loop.

Hard code-level guarantees:
1. MODEL LOCK: Always invokes `codex exec -m gpt-6.3-astra`.
2. VISUAL INSPECTION GATE: Every single pass MUST capture a fresh 8-Act contact sheet JPEG
   and pass it via `-i <sheet.jpg>` to BOTH the Visual Critic and the Master Constructor.
3. ZERO QUOTA LEAKAGE: Asserts no prompt sent to Codex mentions quota/tokens/limits/deadlines.
4. ZERO PREMATURE EXIT: Keeps refining until `now >= deadline` or `weekly_remaining_pct <= weekly_floor`
   (and when weekly quota hits the floor, notifies you to switch accounts in Codex Account Switcher
   and waits to resume on the next account!).
5. AUTO-SLEEP ON 5H WINDOW: If `primary_remaining_pct < primary_floor` while weekly quota remains,
   sleeps cleanly until `primary_resets_at + 60s` and automatically resumes.
6. PLAYWRIGHT + ROLLBACK GATE: Runs pytest after every Constructor pass; retries auto-fix up to 2x;
   reverts broken edits cleanly if still failing; commits, logs quota, and pushes every verified pass.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYTHON_PW = "/Users/kuhn/miniforge3/bin/python"
NODE_BIN = "/Users/kuhn/.nvm/versions/node/v22.22.0/bin"
MODEL = "gpt-6.3-astra"
TZ_CN = timezone(timedelta(hours=8))

FORBIDDEN_PROMPT_WORDS = ("quota", "token", "burn", "usage limit", "weekly remaining", "deadline", "account switch")

CRITIC_PROMPT = """You are the Dreaming Film Director, Cinematographer & Composer reviewing the attached 8-Act contact sheet (`sheet.jpg`) and `Explore Ambrogio.html` for our Four-Seasons *《清明上河图》*-quality Magical Treehouse Village film.

### TOP-PRIORITY USER MANDATES (CHECK IF STILL UNRESOLVED IN `Explore Ambrogio.html` AND PUT FIRST!)
1. **UNIVERSAL SNOW COVERAGE WHEN SNOWING / WINTER:** Every outdoor upward-facing surface must receive realistic snow cover when snow/winter is active — specifically including the **Sky-Gate floating island & gate roof, 大雄宝殿 golden roof, Sky-Bell Pavilion teal roof, alpine pine trees, market stall canopies, bridges, cliffs, and cottages** (zero bare bright-green islands or bare roofs in winter snow!).
2. **FIX MOVIE BLACK-SCREEN FREEZE & MISSING MUSIC:** Audit `VillageMovieDirector`, `oakUnderworld.setFilmIndoor`, `ui.style.backgroundColor` dip-to-black, and `filmScore` / `audioCtx` unlock. Eliminate any stall or opaque black-screen lock (e.g. pre-build/pre-warm `oakUnderworld` cleanly before Act VII instead of stalling mid-cut, clamp `dt`, ensure dip-to-black can never stick at opacity 1, and ensure starting the movie from a user gesture cleanly unlocks & plays the lush Ghibli score!).
3. **30-SECOND SHORT CUT — CALM WIDE-DIORAMA LIVING PAINTING STYLE (`Short 30s` / `Full 2:24`):** Redesign the 30-second Short Cut (`?movie=short` / `30s Short` toggle) away from rapid tight close-ups! Instead, use **3–4 calm, unhurried, wide-to-medium-wide Ghibli tableau shots (~7–10s each with slow gentle breathing drift)** anchored around the iconic wide village diorama perspective (framing the serene Sky-Gate on the left, the colossal Great Oak + Bough-Nest Commons + upper treehouses + floating balloons center-right, and the red viaduct bridge + bustling square + waterwheel + waterfall + Sky-Bell Grove below all at once!) smoothly flowing from Spring/Golden-Hour → Autumn → Winter Snow → Lantern Night so viewers feel peaceful wonder watching the whole vivid miniature society move!
4. **SPEED & PERFORMANCE OPTIMIZATION:** Optimize frame rate and eliminate hitches (cap pixelRatio cleanly e.g. `<= 1.5` / `1.25` during Film Mode, pre-warm indoor shaders, eliminate per-frame allocations/redundant sky/shadow work, keep draw calls lean).
5. **FRIENDLY VILLAGERS WAVING AT THE MOVIE CAMERA:** During Film Mode (both 30s Short Cut and 2:24 Full Cut), when the camera glides near villagers (by the waterwheel, in the market square, on Bough-Nest balconies, on the red viaduct bridge, or in the Cozy Oak Underworld), nearby folks should turn warmly toward the camera and raise a hand to wave hello to the viewer!
6. **SCROLL-WHEEL ZOOM IN WALK MODE:** Currently `canvas.onwheel` only zooms when `!walking`. Enable smooth mouse-wheel (and two-finger pinch) **zoom in / zoom out while walking** (`walking && !composition && walkingCamera.value !== 'eye'`), smoothly scaling the third-person camera distance (e.g. `0.45x` intimate close-up to `2.8x` wide vista) while respecting indoor/tent clearance!
7. **MORE SPACIOUS ISLAND (~50% MORE BREATHING ROOM) & LESS CLUTTER:** Expand the village's usable meadow footprint organically (~50% more open breathing space via sculpted, walkable grassy cliffside terraces / extended meadow skirts around the plateau rim, while strictly preserving all `tests/test_world.py` coordinates and walkable dam crest at `(73, 32)`) and space out crowded plaza props, stalls, and billboards so the village never feels cramped or cluttered!
8. **FIX BUILDING INTERIORS (NO GRASS CLIPPING + RICH COZY DETAILS):** Inspect EVERY enterable ground cottage/building floor and `makeLivingMeadow()` grass exclusion masks — eliminate ALL grass blades or terrain clipping through interior floors (seal solid raised walnut/stone floor slabs + expand grass exclusion boxes generously around every building footprint) and transform bland building interiors with warm rugs, wooden tables/chairs, shelves with books/ceramics, wall sconces, and cozy hearth warmth!
9. **ALL PILLARS MUST STICK FIRMLY TO THE BOTTOM (ZERO FLOATING PILLARS):** Audit every pillar, pier, column, and support post across the scene (bridge viaduct piers, billboard posts, Sky-Bell Pavilion columns/plinths, Bough-Nest Commons timber supports, treehouse struts, stall posts, and temple columns) — extend every pillar/pier cleanly down into the ground/cliff/seabed/branch so ZERO pillars ever float above terrain or water!

### ONGOING ARTISTIC NORTH STAR (~80% MOVIE FOCUS)
- **Cinematography & How to Shoot the Movie (#1):** True Studio Ghibli / *《清明上河图》* camera language (parallax, rule-of-thirds, smooth speed-ramps, dramatic vertical oak crane reveals, intimate human micro-story close-ups across `A → B → C → D → A`).
- **Lush Joe Hisaishi / Ghibli Film Score:** Warm felt-piano chords with lush stereo reverb, expressive legato flute/oboe melodies with soft vibrato, warm bowed string swells, delicate harp arpeggios — zero harsh or repetitive synth beeps!
- **On-Camera Visual Craft:** Rich warm-brown Great Oak bark (never cold blue at night!), serene Sky-Gate (NO dragon!), clean hero Village Cinema Marquee at `(-2.6, 3.8)`, and vivid living residents across Bough-Nest Commons, treehouses, bridge, and Oak Underworld.

LOOK CLOSELY AT EVERY PANEL IN `sheet.jpg` AND INSPECT `Explore Ambrogio.html`:
1. Write a concise, ruthless critique checking the **4 Top-Priority User Mandates** first, then **(a) Cinematography, (b) Film Music, and (c) On-Camera Craft**.
2. Produce a **concrete, surgical 4-to-5 item Construction Plan** for the Master Constructor (prioritizing any unresolved Top-Priority Mandates above before general polish!).
3. Keep all invariants intact (single-file `Explore Ambrogio.html`, preserve `const data=decodeBase64('...')`, `onresize=resize;resize();`, all 5 billboards/URLs, Supabase & multiplayer contracts, mobile virtual analog joystick, and zero dragon).

Output ONLY the concise critique and numbered 4-5 item Construction Plan in Markdown.
"""

CONSTRUCTOR_TEMPLATE = """You are the Master Constructor working on `/Users/kuhn/Documents/code2/ambrogio_magical_village/Explore Ambrogio.html`.

Look closely at the attached 8-Act contact sheet (`sheet.jpg`) showing the current rendered film frames, and execute the Film Director & Art Critic's surgical Construction Plan below to visibly elevate the beauty, living detail density, and cinematic craft of our Four-Seasons *《清明上河图》*-quality film and world:

---
{critique}
---

### Hard Invariants (MUST NEVER BREAK)
1. Single-file self-contained `Explore Ambrogio.html`.
2. NEVER modify `const data=decodeBase64('...')`, `onresize=resize;resize();`, or any Supabase/multiplayer/billboard URLs or contracts.
3. NEVER add a dragon (the Sky-Gate must remain serene and empty of any dragon).
4. Preserve the mobile 360° virtual analog joystick (`aria-label="Walk forward"`, `>= 44x44` inside bottom 104px).
5. Ensure ALL helper functions are in scope and all shared state is declared before `draw()` (zero TDZ errors).
6. Verify ALL 289 half-second camera samples (`t = 0..144`), Act VII indoor clearance (`113.5–126s`), `node --check` on all inline `<script>` blocks, and `git diff --check` (do NOT run pytest/Chrome in sandbox — the verification harness runs Playwright immediately after you finish).

Report a concise summary of the visual upgrades implemented and verification passed.
"""

FIX_TEMPLATE = """You are the Master Constructor fixing a regression in `/Users/kuhn/Documents/code2/ambrogio_magical_village/Explore Ambrogio.html`.

Your last edit caused Playwright verification (`tests/test_world.py` / `tests/test_phone.py` / film capture) to fail with this exact error:

```
{error}
```

Inspect the cause, fix it cleanly while preserving the visual upgrades you just added, and verify `node --check` on all inline `<script>` blocks and `git diff --check`.
"""


def codex_env() -> dict[str, str]:
    env = os.environ.copy()
    env["PATH"] = f"{NODE_BIN}:{env.get('PATH', '')}"
    return env


def assert_no_quota_leak(text: str) -> None:
    low = text.lower()
    for word in FORBIDDEN_PROMPT_WORDS:
        if word in low:
            raise AssertionError(f"Refusing to send Codex prompt containing forbidden term: {word!r}")


def get_quota() -> dict:
    out = subprocess.check_output(
        [sys.executable, str(ROOT / "scripts/codex_quota.py"), "status"],
        cwd=ROOT,
        text=True,
    )
    return json.loads(out)


def notify_mac(title: str, message: str) -> None:
    safe_t = title.replace('"', "'")
    safe_m = message.replace('"', "'")
    subprocess.run(
        ["osascript", "-e", f'display notification "{safe_m}" with title "{safe_t}" sound name "Glass"'],
        check=False,
    )


def parse_cn_time(ts: str | None) -> datetime | None:
    if not ts:
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(ts.strip(), fmt).replace(tzinfo=TZ_CN)
        except ValueError:
            continue
    return None


def run_codex(prompt: str, sandbox: str, image_path: Path | None = None, out_file: Path | None = None) -> tuple[int, str]:
    assert_no_quota_leak(prompt)
    cmd = [
        "codex", "exec",
        "-m", MODEL,
        "-s", sandbox,
        "-c", 'approval_policy="never"',
        "--skip-git-repo-check",
    ]
    if image_path is not None:
        if not image_path.exists() or image_path.stat().st_size < 30_000:
            raise RuntimeError(f"Visual Gate Violation: missing or invalid image {image_path}")
        cmd.extend(["-i", str(image_path)])
    if out_file is not None:
        cmd.extend(["-o", str(out_file)])
    cmd.append("-")

    proc = subprocess.run(
        cmd,
        input=prompt,
        text=True,
        capture_output=True,
        cwd=ROOT,
        env=codex_env(),
    )
    combined = (proc.stdout or "") + "\n" + (proc.stderr or "")
    return proc.returncode, combined


def run_playwright_gate(run_dir: Path) -> tuple[bool, str]:
    proc = subprocess.run(
        [PYTHON_PW, "-m", "pytest", "tests/test_world.py", "tests/test_phone.py", "-v"],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )
    out = (proc.stdout or "") + "\n" + (proc.stderr or "")
    if proc.returncode != 0:
        return False, out
    # Also verify all 8 Film Acts render with 0 runtime/console errors before committing.
    verify_dir = run_dir / "_verify_film"
    proc2 = subprocess.run(
        [PYTHON_PW, str(ROOT / "scripts/capture_film_sheet.py"), "--out-dir", str(verify_dir), "--sheet", str(verify_dir / "sheet.jpg")],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )
    out2 = (proc2.stdout or "") + "\n" + (proc2.stderr or "")
    return proc2.returncode == 0, out + "\n" + out2


def capture_sheet(run_dir: Path, pass_idx: int) -> Path:
    out_dir = run_dir / f"pass_{pass_idx:02d}"
    sheet = out_dir / "sheet.jpg"
    start_ts = time.time()
    proc = subprocess.run(
        [PYTHON_PW, str(ROOT / "scripts/capture_film_sheet.py"), "--out-dir", str(out_dir), "--sheet", str(sheet)],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"capture_film_sheet.py failed:\n{proc.stdout}\n{proc.stderr}")
    if not sheet.exists() or sheet.stat().st_mtime < start_ts - 1 or sheet.stat().st_size < 30_000:
        raise RuntimeError(f"Visual Gate Violation: contact sheet not freshly generated at {sheet}")
    return sheet


def commit_log_push(pass_idx: int, summary: str) -> None:
    diff_check = subprocess.run(["git", "diff", "--quiet", "Explore Ambrogio.html"], cwd=ROOT)
    if diff_check.returncode == 0:
        print(f"[Pass {pass_idx}] No changes in Explore Ambrogio.html; skipping commit.")
        return
    subprocess.run(["git", "add", "Explore Ambrogio.html"], cwd=ROOT, check=True)
    subprocess.run(
        ["git", "commit", "-m", f"Auto-Refinement Pass {pass_idx}: {summary[:72]}"],
        cwd=ROOT,
        check=True,
    )
    short_ref = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True).strip()
    subprocess.run(
        [
            sys.executable, str(ROOT / "scripts/codex_quota.py"), "log",
            "--source", "manual",
            "--commit", short_ref,
            "--summary", f"Auto-Refinement Pass {pass_idx}: {summary[:140]}",
        ],
        cwd=ROOT,
        check=True,
    )
    subprocess.run(["git", "add", "codex-usage-log.md"], cwd=ROOT, check=True)
    subprocess.run(["git", "commit", "-m", f"Log Auto-Refinement Pass {pass_idx} Codex quota"], cwd=ROOT, check=True)
    push = subprocess.run(["git", "push", "origin", "main"], cwd=ROOT, text=True, capture_output=True)
    if push.returncode != 0:
        print(f"[Pass {pass_idx}] Warning: git push failed (will retry next pass): {push.stderr.strip()}")
    else:
        print(f"[Pass {pass_idx}] Committed ({short_ref}), logged quota, and pushed to origin/main.")


def extract_first_bullet(text: str) -> str:
    for line in text.splitlines():
        s = re.sub(r"^[\s#*\-0-9.]+", "", line).strip()
        if len(s) > 18:
            return s[:120]
    return "Visual film & world craft refinement"


def main() -> int:
    parser = argparse.ArgumentParser(description="Code-enforced Codex Visual Critic -> Constructor refinement loop.")
    parser.add_argument("--hours", type=float, default=12.0, help="Run duration in hours if --deadline not set.")
    parser.add_argument("--deadline", type=str, default=None, help="Hard deadline ISO timestamp, e.g. 2026-12-20T08:00:00-05:00")
    parser.add_argument("--weekly-floor", type=float, default=5.0, help="Keep burning until weekly remaining <= this %%.")
    parser.add_argument("--burn-pct", type=float, default=None, help="Enforce burning at least this %% of weekly quota from startup (sets target floor = max(weekly_floor, start_weekly_rem - burn_pct)).")
    parser.add_argument("--primary-floor", type=float, default=12.0, help="Sleep for 5h reset when 5h remaining < this %%.")
    parser.add_argument("--max-passes", type=int, default=40, help="Safety upper bound on total passes.")
    parser.add_argument("--wait-account-switch", action="store_true", default=True, help="Wait for user to switch account when weekly hits floor.")
    parser.add_argument("--no-wait-account-switch", action="store_false", dest="wait_account_switch")
    parser.add_argument("--dry-run", action="store_true", help="Verify quota gate, prompt hygiene, and exit without running Codex.")
    args = parser.parse_args()

    now_local = datetime.now().astimezone()
    deadline = datetime.fromisoformat(args.deadline) if args.deadline else now_local + timedelta(hours=args.hours)
    if deadline.tzinfo is None:
        deadline = deadline.replace(tzinfo=now_local.tzinfo)

    assert_no_quota_leak(CRITIC_PROMPT)
    assert_no_quota_leak(CONSTRUCTOR_TEMPLATE.format(critique="test"))
    assert_no_quota_leak(FIX_TEMPLATE.format(error="test"))

    start_q = get_quota()
    start_weekly = start_q.get("weekly_remaining_pct")
    effective_weekly_floor = args.weekly_floor
    if args.burn_pct is not None and start_weekly is not None:
        effective_weekly_floor = max(args.weekly_floor, round(start_weekly - args.burn_pct, 2))

    run_dir = Path("/tmp/ambrogio_refinement_loop") / now_local.strftime("%Y%m%d_%H%M%S")
    run_dir.mkdir(parents=True, exist_ok=True)
    print(f"=== Codex Visual Refinement Loop (Model: {MODEL}) ===")
    print(
        f"Deadline: {deadline.isoformat()} | Start weekly: {start_weekly}% | "
        f"Target weekly floor: <= {effective_weekly_floor}% (burn_pct={args.burn_pct}) | "
        f"5h floor: >= {args.primary_floor}%"
    )
    print(f"Artifacts dir: {run_dir}")

    if args.dry_run:
        print("DRY RUN OK. Current quota:", json.dumps(start_q, indent=2))
        return 0

    pass_idx = 0
    while datetime.now().astimezone() < deadline and pass_idx < args.max_passes:
        q = get_quota()
        weekly_rem = q.get("weekly_remaining_pct")
        primary_rem = q.get("primary_remaining_pct")
        print(
            f"\n[{datetime.now().strftime('%H:%M:%S')}] Quota gate: "
            f"weekly_remaining={weekly_rem}% (target <= {effective_weekly_floor}%) | "
            f"5h_remaining={primary_rem}% | 5h_resets={q.get('primary_resets_at')}"
        )

        # Gate 1: Weekly quota floor -> stop or ask user to switch account
        if weekly_rem is not None and weekly_rem <= effective_weekly_floor:
            msg = f"Target reached: weekly remaining {weekly_rem}% <= {effective_weekly_floor}%!"
            print(f"*** {msg} ***")
            notify_mac("Codex Refinement Loop", msg)
            if not args.wait_account_switch:
                print("Target weekly floor reached and --no-wait-account-switch set. Exiting cleanly.")
                break
            time.sleep(45)
            continue

        # Gate 2: 5-hour burst window -> sleep cleanly until primary_resets_at + 60s
        if primary_rem is not None and primary_rem < args.primary_floor:
            reset_dt = parse_cn_time(q.get("primary_resets_at"))
            now_cn = datetime.now(TZ_CN)
            if reset_dt and reset_dt > now_cn:
                wait_s = min((reset_dt - now_cn).total_seconds() + 65, 1800)
                print(f"5h window low ({primary_rem}%). Sleeping {int(wait_s)}s toward reset at {reset_dt.isoformat()}...")
                time.sleep(max(30, wait_s))
                continue
            time.sleep(60)
            continue

        pass_idx += 1
        print(f"\n================ PASS {pass_idx} ================")

        # HARD VISUAL GATE: Capture fresh 8-Act contact sheet BEFORE Critic & Constructor
        try:
            sheet_path = capture_sheet(run_dir, pass_idx)
        except Exception as exc:
            print(f"[Pass {pass_idx}] Capture error: {exc}. Sleeping 60s before retry.")
            time.sleep(60)
            continue

        # STEP A: Visual Critic (Codex looks at sheet.jpg in read-only mode)
        critique_file = run_dir / f"pass_{pass_idx:02d}" / "critique.md"
        print(f"[Pass {pass_idx}] Running Codex Visual Critic (-i {sheet_path.name})...")
        rc, critic_log = run_codex(CRITIC_PROMPT, sandbox="read-only", image_path=sheet_path, out_file=critique_file)
        if rc != 0 or not critique_file.exists() or len(critique_file.read_text().strip()) < 80:
            print(f"[Pass {pass_idx}] Critic pass failed (rc={rc}). Checking quota / retrying next cycle.")
            (run_dir / f"pass_{pass_idx:02d}" / "critic_error.log").write_text(critic_log)
            time.sleep(30)
            continue
        critique_text = critique_file.read_text().strip()
        print(f"[Pass {pass_idx}] Visual Critic complete ({len(critique_text)} chars).")

        # STEP B: Master Constructor (Codex looks at BOTH sheet.jpg and critique.md)
        print(f"[Pass {pass_idx}] Running Codex Master Constructor (-i {sheet_path.name})...")
        constructor_prompt = CONSTRUCTOR_TEMPLATE.format(critique=critique_text)
        rc, build_log = run_codex(constructor_prompt, sandbox="workspace-write", image_path=sheet_path)
        (run_dir / f"pass_{pass_idx:02d}" / "constructor.log").write_text(build_log)
        if rc != 0:
            print(f"[Pass {pass_idx}] Constructor exited rc={rc}. Reverting unstaged changes.")
            subprocess.run(["git", "checkout", "--", "Explore Ambrogio.html"], cwd=ROOT, check=False)
            time.sleep(30)
            continue

        # STEP C: Playwright Verification Gate (with up to 2 targeted auto-fix retries)
        passed = False
        for attempt in range(3):
            ok, test_out = run_playwright_gate(run_dir)
            if ok:
                passed = True
                print(f"[Pass {pass_idx}] Playwright PASSED (attempt {attempt + 1}).")
                break
            print(f"[Pass {pass_idx}] Playwright FAILED (attempt {attempt + 1}).")
            if attempt < 2:
                err_tail = test_out[-2500:]
                fix_rc, fix_log = run_codex(FIX_TEMPLATE.format(error=err_tail), sandbox="workspace-write")
                (run_dir / f"pass_{pass_idx:02d}" / f"fix_{attempt + 1}.log").write_text(fix_log)
                if fix_rc != 0:
                    break

        if not passed:
            print(f"[Pass {pass_idx}] Could not pass Playwright after retries — rolling back Explore Ambrogio.html cleanly.")
            subprocess.run(["git", "checkout", "--", "Explore Ambrogio.html"], cwd=ROOT, check=False)
            continue

        # STEP D: Commit, log quota, and push!
        summary = extract_first_bullet(critique_text)
        commit_log_push(pass_idx, summary)

    print(f"\n=== Loop ended at {datetime.now().astimezone().isoformat()} after {pass_idx} pass(es). ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
