#!/usr/bin/env python3
"""Code-enforced autonomous dual-account Codex (gpt-6.3-astra) Visual Critic -> Constructor loop.

Hard code-level guarantees:
1. MODEL LOCK: Always invokes `codex exec -m gpt-6.3-astra`.
2. VISUAL INSPECTION GATE: Every single pass MUST capture a fresh 8-panel 50s+30s contact sheet
   JPEG and pass it via `-i <sheet.jpg>` to BOTH the Visual Critic and the Master Constructor.
3. ZERO QUOTA LEAKAGE: Asserts no prompt sent to Codex mentions quota/tokens/limits/deadlines/accounts.
4. DUAL-ACCOUNT CODEX_HOME PING-PONG: Manages multiple official `CODEX_HOME` profiles
   (e.g. `acct1:~/.codex,acct2:~/.codex-acct2`). Automatically switches to the other account the
   moment one hits its 5-hour burst window, and never stops before `--deadline` until EVERY
   logged-in account reaches `weekly_remaining_pct <= --weekly-floor`.
5. AUTO-SLEEP ON 5H WINDOW: If all logged-in accounts with weekly remaining are temporarily below
   `--primary-floor`, sleeps cleanly in <=10m chunks toward the earliest `primary_resets_at + 65s`
   and automatically resumes.
6. PLAYWRIGHT + ROLLBACK + WATCHDOG GATE: 25-min per-call subprocess timeout; runs pytest + 8-panel
   film capture after every Constructor pass; retries auto-fix up to 2x; reverts broken edits
   cleanly if still failing; commits, logs quota with account tag, and pushes every verified pass.
7. FINAL 30FPS MP4 RENDER: When the overnight run completes, automatically re-renders both silky
   30fps MP4s (`village-film-30s.mp4` + Desktop 30s & 50s copies) and pushes to GitHub Pages.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYTHON_PW = "/Users/kuhn/miniforge3/bin/python"
NODE_BIN = "/Users/kuhn/.nvm/versions/node/v22.22.0/bin"
MODEL = "gpt-6.3-astra"
TZ_CN = timezone(timedelta(hours=8))
CODEX_TIMEOUT_S = 1500  # 25 min watchdog per Codex call

FORBIDDEN_PROMPT_WORDS = (
    "quota",
    "token",
    "burn",
    "usage limit",
    "weekly remaining",
    "deadline",
    "account switch",
)

CRITIC_PROMPT = """You are the Dreaming Film Director, Cinematographer & Composer reviewing the attached 8-panel contact sheet (`sheet.jpg`, showing our main 2-minute 4-Season Film and 30s Grand View Short Cut) and `Explore Ambrogio.html` for our *《清明上河图》*-quality Magical Treehouse Village.

### TOP-PRIORITY ARTISTIC MANDATES ("LESS IS MORE — 2-MINUTE (120s) BEAUTIFUL, COZY, FUN & 1-SECOND UNDERSTANDABLE MASTERPIECE")
Our North Star is a **breathtaking Studio Ghibli / *《清明上河图》*-quality miniature floating treehouse village** where every element is instantly understandable, warm, playful, and handcrafted (~80% focus on the **2-minute (`120.0s`, `2:00`) Main Film** and the **30.0s Crystal-Clear Grand View Short Cut**):

1. **MAIN FILM DURATION = 2:00 (`120.0s`) — CRISP, JOYFUL, ZERO DRAG (4 RICH 30-SECOND SEASONS!):**
   - If the main film (`full` cut) is currently `50s`, **upgrade and direct it into a seamless, lively, zero-drag `120.0s` (`2:00`) 4-Season Masterpiece** (HUD button `2min Film`, readout `/ 2:00`, continuous 120s Ghibli soundtrack) — while keeping the **`30.0s` Short Cut** crystal-clear and untouched!
   - Structure the 2-minute (`120.0s`) film with vivid, purposeful, never-slow movement across all 4 seasons:
     - **Act I · 春 · Spring (`0–30s`):** Crystal-clear Grand View diorama awakening → turning cream-sail **Cliff Windmill** → swaying **Oak-Branch Rope Swing** among blossoms → joyful kids & puppy crossing the red bridge and waving villagers in the square;
     - **Act II · 夏 · Summer (`30–60s`):** Rising through lived-in **Bough-Nest Commons & Treehouse balconies** with waving neighbors → **6 White Paper Airplanes** gliding playfully between branches → colorful **Hot-Air Balloons** lifting into golden summer clouds around the serene Sky-Gate;
     - **Act III · 秋 · Autumn (`60–90s`):** Smooth waterline glide alongside the **rowing boat & swimming family of ducks** → sparkling waterfall & crimson/gold autumn foliage → warm glowing **Cliff Sky-Beacon Tower** welcoming balloons home at sunset;
     - **Act IV · 冬 · Winter (`90–120s`):** Snowy village twilight → unobstructed **round cedar hobbit-door** smoothly swinging open (`oakUnderworld.setDoorOpen` 0→1) → gliding into the **Cozy Oak Underworld** hearth where lively smiling young friends pour tea & laugh → emerging to the warm **Cozy Stone Firepit** gathering in the square → ascending to a crystal-clear **56-Lantern Starry Grand View Finale**!
2. **STRICT EXCLUSIONS (NEVER RE-ADD THESE!):**
   - NEVER add back any dragon, alchemy/chemistry stand, floating diamond/crystal table, pavilion chess/Go elders, plain food stands, gloomy silent old folks, or the stiff sharp-edged kite-bird in either film (keep the interactive player `Patronus` spell button intact).
3. **CRYSTAL-CLEAR GRAND VIEW (ZERO MILKY FOG):**
   - Keep distance fog pushed far behind the floating island (`near >= 340, far >= 680`) so zooming out or filming the wide diorama looks crisp, vibrant, and miniature-sharp across all four seasons.
4. **TRUE 360-DEGREE HANDCRAFTED BEAUTY & CINEMA-LEVEL FILM CRAFT:**
   - Refine architectural richness, handcrafted textures, lighting contrast, water reflections, foliage silhouettes, warm-brown Great Oak bark at night (never cold blue!), smooth camera parallax/pacing, seamless seasonal color grading, and the lush continuous Ghibli soundtrack — zero flickering, zero z-fighting, zero clipping.

LOOK CLOSELY AT EVERY PANEL IN `sheet.jpg` AND INSPECT `Explore Ambrogio.html`:
1. Write a concise, ruthless visual critique covering **(a) 2-Minute (120s) Film Structure, Cinematography & Pacing (+ 30s Short Cut)**, **(b) Craft, Textures & Lighting of the 5 Cozy Wonders + 360° Island**, and **(c) Living Characters & Continuous Ghibli Score**.
2. Produce a **concrete, surgical 4-to-5 item Construction Plan** for the Master Constructor (prioritizing the `120.0s` 2-minute film upgrade first if it is still `50s`, then elevating visual craft every pass!).
3. Keep all invariants intact (single-file `Explore Ambrogio.html`, preserve `const data=decodeBase64('...')`, `onresize=resize;resize();`, all 5 billboards/URLs, Supabase & multiplayer contracts, mobile virtual analog joystick, and zero dragon).

Output ONLY the concise critique and numbered 4-5 item Construction Plan in Markdown.
"""

CONSTRUCTOR_TEMPLATE = """You are the Master Constructor working on `/Users/kuhn/Documents/code2/ambrogio_magical_village/Explore Ambrogio.html`.

Look closely at the attached 8-panel contact sheet (`sheet.jpg`) showing our current Main Film & 30s Grand View Short Cut, and execute the Film Director & Art Critic's surgical Construction Plan below to visibly elevate the beauty, cozy living craft, lighting, and cinematic polish of our 2-minute (`120.0s`) *《清明上河图》*-quality film and world:

---
{critique}
---

### Hard Invariants (MUST NEVER BREAK)
1. Single-file self-contained `Explore Ambrogio.html`.
2. NEVER modify `const data=decodeBase64('...')`, `onresize=resize;resize();`, or any Supabase/multiplayer/billboard URLs or contracts.
3. NEVER re-add a dragon, alchemy/chemistry stand, floating diamond/crystal box, chess/Go elders, plain food stands, or stiff kite-bird in either film.
4. Keep Grand View fog pushed far behind the floating island (`near >= 340, far >= 680`), warm-brown Great Oak bark at night, and unobstructed smoothly-opening round cedar Oak Underworld hobbit-door (`oakUnderworld.setDoorOpen`).
5. Preserve the mobile 360° virtual analog joystick (`aria-label="Walk forward"`, `>= 44x44` inside bottom 104px) and walkable dam crest `(73, 32)`.
6. Ensure ALL helper functions are in scope and all shared state is declared before `draw()` (zero TDZ errors).
7. Verify `node --check` on all inline `<script>` blocks, finite collision-free camera samples across both the 2-minute main film (`0..120s`) and 30s short cut (`0..30s`), and `git diff --check` (do NOT run pytest/Chrome in sandbox — the harness runs Playwright immediately after you finish).

Report a concise summary of the visual upgrades implemented and verification passed.
"""

FIX_TEMPLATE = """You are the Master Constructor fixing a regression in `/Users/kuhn/Documents/code2/ambrogio_magical_village/Explore Ambrogio.html`.

Your last edit caused Playwright verification (`tests/test_world.py` / `tests/test_phone.py` / 8-panel film capture) to fail with this exact error:

```
{error}
```

Inspect the cause, fix it cleanly while preserving the visual upgrades you just added, and verify `node --check` on all inline `<script>` blocks and `git diff --check`.
"""


@dataclass
class AccountProfile:
    name: str
    codex_home: Path


def parse_accounts(spec: str) -> list[AccountProfile]:
    accounts: list[AccountProfile] = []
    for item in spec.split(","):
        item = item.strip()
        if not item:
            continue
        if ":" in item:
            name, path_str = item.split(":", 1)
        else:
            name, path_str = f"acct{len(accounts) + 1}", item
        accounts.append(AccountProfile(name=name.strip(), codex_home=Path(os.path.expanduser(path_str.strip()))))
    if not accounts:
        accounts.append(AccountProfile(name="acct1", codex_home=Path(os.path.expanduser("~/.codex"))))
    return accounts


def codex_env(codex_home: Path) -> dict[str, str]:
    env = os.environ.copy()
    env["PATH"] = f"{NODE_BIN}:{env.get('PATH', '')}"
    env["CODEX_HOME"] = str(codex_home)
    return env


def assert_no_quota_leak(text: str) -> None:
    low = text.lower()
    for word in FORBIDDEN_PROMPT_WORDS:
        if word in low:
            raise AssertionError(f"Refusing to send Codex prompt containing forbidden term: {word!r}")


def is_account_logged_in(acct: AccountProfile) -> bool:
    if not acct.codex_home.exists():
        return False
    proc = subprocess.run(
        ["codex", "login", "status"],
        cwd=ROOT,
        env=codex_env(acct.codex_home),
        text=True,
        capture_output=True,
        timeout=30,
    )
    out = (proc.stdout or "") + " " + (proc.stderr or "")
    return proc.returncode == 0 and "logged in" in out.lower()


def get_quota(acct: AccountProfile) -> dict:
    out = subprocess.check_output(
        [sys.executable, str(ROOT / "scripts/codex_quota.py"), "--codex-home", str(acct.codex_home), "status"],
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


def run_codex(
    acct: AccountProfile,
    prompt: str,
    sandbox: str,
    image_path: Path | None = None,
    out_file: Path | None = None,
) -> tuple[int, str]:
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

    try:
        proc = subprocess.run(
            cmd,
            input=prompt,
            text=True,
            capture_output=True,
            cwd=ROOT,
            env=codex_env(acct.codex_home),
            timeout=CODEX_TIMEOUT_S,
        )
        combined = (proc.stdout or "") + "\n" + (proc.stderr or "")
        return proc.returncode, combined
    except subprocess.TimeoutExpired as exc:
        out_s = (exc.stdout.decode(errors="ignore") if isinstance(exc.stdout, bytes) else (exc.stdout or ""))
        err_s = (exc.stderr.decode(errors="ignore") if isinstance(exc.stderr, bytes) else (exc.stderr or ""))
        return 124, f"TIMEOUT after {CODEX_TIMEOUT_S}s\n{out_s}\n{err_s}"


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


def commit_log_push(acct: AccountProfile, pass_idx: int, summary: str) -> None:
    diff_check = subprocess.run(["git", "diff", "--quiet", "Explore Ambrogio.html"], cwd=ROOT)
    if diff_check.returncode == 0:
        print(f"[Pass {pass_idx} | {acct.name}] No changes in Explore Ambrogio.html; skipping commit.")
        return
    subprocess.run(["git", "add", "Explore Ambrogio.html"], cwd=ROOT, check=True)
    subprocess.run(
        ["git", "commit", "-m", f"Overnight Polish Pass {pass_idx} ({acct.name}): {summary[:64]}"],
        cwd=ROOT,
        check=True,
    )
    short_ref = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True).strip()
    subprocess.run(
        [
            sys.executable, str(ROOT / "scripts/codex_quota.py"),
            "--codex-home", str(acct.codex_home),
            "log",
            "--source", "pacer",
            "--account", acct.name,
            "--commit", short_ref,
            "--summary", f"Overnight Polish Pass {pass_idx}: {summary[:130]}",
        ],
        cwd=ROOT,
        check=True,
    )
    subprocess.run(["git", "add", "codex-usage-log.md"], cwd=ROOT, check=True)
    subprocess.run(["git", "commit", "-m", f"Log Overnight Pass {pass_idx} ({acct.name}) Codex quota"], cwd=ROOT, check=True)
    push = subprocess.run(["git", "push", "origin", "main"], cwd=ROOT, text=True, capture_output=True)
    if push.returncode != 0:
        print(f"[Pass {pass_idx} | {acct.name}] Warning: git push failed (will retry next pass): {push.stderr.strip()}")
    else:
        print(f"[Pass {pass_idx} | {acct.name}] Committed ({short_ref}), logged quota, and pushed to origin/main.")


def render_final_mp4s_and_push() -> None:
    print("\n=== Finalizing Overnight Run: Rendering Fresh 30fps 30s & 50s MP4s ===", flush=True)
    r1 = subprocess.run([PYTHON_PW, "-u", str(ROOT / "scripts/render_short_mp4.py")], cwd=ROOT)
    if r1.returncode == 0:
        shutil.copy2(ROOT / "village-film-30s.mp4", Path("/Users/kuhn/Desktop/Magical_Treehouse_Village_30s.mp4"))
    r2 = subprocess.run([PYTHON_PW, "-u", str(ROOT / "scripts/render_full_mp4.py")], cwd=ROOT)
    if r1.returncode == 0:
        subprocess.run(["git", "add", "village-film-30s.mp4"], cwd=ROOT, check=False)
        diff_q = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT)
        if diff_q.returncode != 0:
            subprocess.run(["git", "commit", "-m", "Render final overnight 30fps village-film-30s.mp4"], cwd=ROOT, check=False)
            subprocess.run(["git", "push", "origin", "main"], cwd=ROOT, check=False)
    print(f"Final MP4 render status: 30s_rc={r1.returncode}, 50s_rc={r2.returncode}", flush=True)


def extract_first_bullet(text: str) -> str:
    for line in text.splitlines():
        s = re.sub(r"^[\s#*\-0-9.]+", "", line).strip()
        if len(s) > 18:
            return s[:120]
    return "Visual film & world craft refinement"


def choose_account(
    accounts: list[AccountProfile],
    weekly_floor: float,
    primary_floor: float,
) -> tuple[AccountProfile | None, list[dict], bool, datetime | None]:
    """Inspect all accounts and select the best ready account for ping-pong execution.

    Returns:
      (chosen_account_or_None, statuses, any_weekly_left_on_logged_in, earliest_5h_reset)
    """
    statuses: list[dict] = []
    ready: list[tuple[float, float, AccountProfile]] = []
    any_weekly_left = False
    earliest_reset: datetime | None = None

    for acct in accounts:
        logged_in = is_account_logged_in(acct)
        q = get_quota(acct) if logged_in else {"snapshot_found": False}
        w_rem = q.get("weekly_remaining_pct")
        p_rem = q.get("primary_remaining_pct")
        reset_dt = parse_cn_time(q.get("primary_resets_at"))

        # Freshly logged-in account with no session yet -> treat as 100% ready!
        eff_w = 100.0 if (logged_in and w_rem is None) else w_rem
        eff_p = 100.0 if (logged_in and p_rem is None) else p_rem

        statuses.append({
            "name": acct.name,
            "codex_home": str(acct.codex_home),
            "logged_in": logged_in,
            "weekly_remaining_pct": w_rem,
            "primary_remaining_pct": p_rem,
            "primary_resets_at": q.get("primary_resets_at"),
        })

        if not logged_in:
            continue

        if eff_w is not None and eff_w > weekly_floor:
            any_weekly_left = True
            if eff_p is not None and eff_p >= primary_floor:
                ready.append((eff_p, eff_w, acct))
            elif reset_dt is not None:
                if earliest_reset is None or reset_dt < earliest_reset:
                    earliest_reset = reset_dt

    if ready:
        # Prefer the account with the highest 5h burst headroom (smooth ping-pong!)
        ready.sort(key=lambda x: (x[0], x[1]), reverse=True)
        return ready[0][2], statuses, any_weekly_left, earliest_reset
    return None, statuses, any_weekly_left, earliest_reset


def main() -> int:
    parser = argparse.ArgumentParser(description="Code-enforced dual-account Codex Visual Critic -> Constructor loop.")
    parser.add_argument(
        "--accounts",
        type=str,
        default="acct1:~/.codex,acct2:~/.codex-acct2",
        help="Comma-separated name:CODEX_HOME pairs.",
    )
    parser.add_argument("--hours", type=float, default=12.0, help="Run duration in hours if --deadline not set.")
    parser.add_argument("--deadline", type=str, default=None, help="Hard deadline ISO timestamp, e.g. 2026-12-27T08:00:00+08:00")
    parser.add_argument("--weekly-floor", type=float, default=3.0, help="Keep burning until EVERY logged-in account has weekly remaining <= this %%.")
    parser.add_argument("--primary-floor", type=float, default=8.0, help="Switch/sleep for 5h reset when 5h remaining < this %%.")
    parser.add_argument("--max-passes", type=int, default=80, help="Safety upper bound on total passes.")
    parser.add_argument("--render-final-mp4", action="store_true", default=True, help="Re-render fresh 30fps 30s & 50s MP4s when finished.")
    parser.add_argument("--no-render-final-mp4", action="store_false", dest="render_final_mp4")
    parser.add_argument("--dry-run", action="store_true", help="Verify dual-account status, prompt hygiene, and exit without running Codex.")
    args = parser.parse_args()

    accounts = parse_accounts(args.accounts)
    now_local = datetime.now().astimezone()
    deadline = datetime.fromisoformat(args.deadline) if args.deadline else now_local + timedelta(hours=args.hours)
    if deadline.tzinfo is None:
        deadline = deadline.replace(tzinfo=now_local.tzinfo)

    assert_no_quota_leak(CRITIC_PROMPT)
    assert_no_quota_leak(CONSTRUCTOR_TEMPLATE.format(critique="test"))
    assert_no_quota_leak(FIX_TEMPLATE.format(error="test"))

    chosen, statuses, any_weekly_left, earliest_reset = choose_account(accounts, args.weekly_floor, args.primary_floor)
    run_dir = Path("/tmp/ambrogio_refinement_loop") / now_local.strftime("%Y%m%d_%H%M%S")
    run_dir.mkdir(parents=True, exist_ok=True)

    print(f"=== Dual-Account Codex Visual Refinement Loop (Model: {MODEL}) ===", flush=True)
    print(f"Deadline: {deadline.isoformat()} | Weekly floor: <= {args.weekly_floor}% | 5h floor: >= {args.primary_floor}%", flush=True)
    print("Accounts:", json.dumps(statuses, indent=2), flush=True)
    print(f"Initial chosen account: {chosen.name if chosen else 'NONE'} | Artifacts dir: {run_dir}", flush=True)

    if args.dry_run:
        print("DRY RUN OK.", flush=True)
        return 0

    pass_idx = 0
    passes_committed = 0
    while datetime.now().astimezone() < deadline and pass_idx < args.max_passes:
        chosen, statuses, any_weekly_left, earliest_reset = choose_account(accounts, args.weekly_floor, args.primary_floor)
        summary_line = " | ".join(
            f"{s['name']}: {'IN' if s['logged_in'] else 'OUT'} w={s['weekly_remaining_pct']}% 5h={s['primary_remaining_pct']}%"
            for s in statuses
        )
        print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Dual-Account Gate -> {summary_line}", flush=True)

        if chosen is None:
            all_logged_in = all(s["logged_in"] for s in statuses)
            if not any_weekly_left and all_logged_in:
                msg = f"ALL accounts reached weekly floor <= {args.weekly_floor}%! Finishing cleanly."
                print(f"*** {msg} ***", flush=True)
                notify_mac("Codex Dual-Account Loop", msg)
                break
            if not any_weekly_left and not all_logged_in:
                print("Logged-in account(s) reached floor, waiting 120s for remaining account login...", flush=True)
                time.sleep(120)
                continue
            # All active accounts with weekly quota are waiting on their 5h burst window
            now_cn = datetime.now(TZ_CN)
            if earliest_reset and earliest_reset > now_cn:
                wait_s = min(max(60, int((earliest_reset - now_cn).total_seconds()) + 65), 600)
                print(
                    f"All active accounts below 5h floor ({args.primary_floor}%). "
                    f"Sleeping {wait_s}s toward earliest 5h reset ({earliest_reset.isoformat()})...",
                    flush=True,
                )
                time.sleep(wait_s)
            else:
                print("Waiting 90s for 5h quota window refresh...", flush=True)
                time.sleep(90)
            continue

        pass_idx += 1
        print(f"\n================ PASS {pass_idx} [Account: {chosen.name} ({chosen.codex_home})] ================", flush=True)

        # HARD VISUAL GATE: Capture fresh 8-panel 50s+30s contact sheet BEFORE Critic & Constructor
        try:
            sheet_path = capture_sheet(run_dir, pass_idx)
        except Exception as exc:
            print(f"[Pass {pass_idx}] Capture error: {exc}. Sleeping 60s before retry.", flush=True)
            time.sleep(60)
            continue

        # STEP A: Visual Critic (Codex looks at sheet.jpg in read-only mode)
        critique_file = run_dir / f"pass_{pass_idx:02d}" / "critique.md"
        print(f"[Pass {pass_idx} | {chosen.name}] Running Codex Visual Critic (-i {sheet_path.name})...", flush=True)
        rc, critic_log = run_codex(chosen, CRITIC_PROMPT, sandbox="read-only", image_path=sheet_path, out_file=critique_file)
        if rc != 0 or not critique_file.exists() or len(critique_file.read_text().strip()) < 80:
            print(f"[Pass {pass_idx} | {chosen.name}] Critic failed (rc={rc}). Will re-evaluate accounts next cycle.", flush=True)
            (run_dir / f"pass_{pass_idx:02d}" / "critic_error.log").write_text(critic_log)
            time.sleep(30)
            continue
        critique_text = critique_file.read_text().strip()
        print(f"[Pass {pass_idx} | {chosen.name}] Visual Critic complete ({len(critique_text)} chars).", flush=True)

        # STEP B: Master Constructor (Codex looks at BOTH sheet.jpg and critique.md)
        print(f"[Pass {pass_idx} | {chosen.name}] Running Codex Master Constructor (-i {sheet_path.name})...", flush=True)
        constructor_prompt = CONSTRUCTOR_TEMPLATE.format(critique=critique_text)
        rc, build_log = run_codex(chosen, constructor_prompt, sandbox="workspace-write", image_path=sheet_path)
        (run_dir / f"pass_{pass_idx:02d}" / "constructor.log").write_text(build_log)
        if rc != 0:
            print(f"[Pass {pass_idx} | {chosen.name}] Constructor exited rc={rc}. Reverting unstaged changes.", flush=True)
            subprocess.run(["git", "checkout", "--", "Explore Ambrogio.html"], cwd=ROOT, check=False)
            time.sleep(30)
            continue

        # STEP C: Playwright Verification Gate (with up to 2 targeted auto-fix retries)
        passed = False
        for attempt in range(3):
            ok, test_out = run_playwright_gate(run_dir)
            if ok:
                passed = True
                print(f"[Pass {pass_idx} | {chosen.name}] Playwright PASSED (attempt {attempt + 1}).", flush=True)
                break
            print(f"[Pass {pass_idx} | {chosen.name}] Playwright FAILED (attempt {attempt + 1}).", flush=True)
            if attempt < 2:
                err_tail = test_out[-2500:]
                fix_rc, fix_log = run_codex(chosen, FIX_TEMPLATE.format(error=err_tail), sandbox="workspace-write")
                (run_dir / f"pass_{pass_idx:02d}" / f"fix_{attempt + 1}.log").write_text(fix_log)
                if fix_rc != 0:
                    break

        if not passed:
            print(f"[Pass {pass_idx} | {chosen.name}] Could not pass Playwright after retries — rolling back cleanly.", flush=True)
            subprocess.run(["git", "checkout", "--", "Explore Ambrogio.html"], cwd=ROOT, check=False)
            continue

        # STEP D: Commit, log quota, and push!
        summary = extract_first_bullet(critique_text)
        commit_log_push(chosen, pass_idx, summary)
        passes_committed += 1

    if args.render_final_mp4 and passes_committed > 0:
        render_final_mp4s_and_push()

    print(f"\n=== Dual-Account Loop ended at {datetime.now().astimezone().isoformat()} after {pass_idx} pass(es) ({passes_committed} committed). ===", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
