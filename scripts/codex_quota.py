#!/usr/bin/env python3
"""Read-only Codex weekly/5h usage inspector and Constructor usage ledger logger.

Reads only session rollout JSONL files under ~/.codex/sessions/ (never auth.json).
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

TZ_SHANGHAI = timezone(timedelta(hours=8))
REPO_ROOT = Path(__file__).resolve().parent.parent
LOG_PATH = REPO_ROOT / "codex-usage-log.md"

PACE_WINDOW_HOURS = 12.0
MIN_WEEKLY_REMAINING_PCT = 5.0
MIN_PRIMARY_REMAINING_PCT = 10.0

LOG_HEADER = """# Codex Weekly Usage & Quota Pacing Log

## Weekly Quota Pacing Rule
- **When it activates:** During the **final 12 hours** before the Codex weekly window resets (`0 < hours_until_weekly_reset <= 12`).
- **Condition to run a pacing cycle:** Weekly remaining quota `> 5%` **and** 5-hour window remaining quota `>= 10%` (so work is paced gradually without hitting the 5-hour burst limit).
- **Artistic independence:** Neither the Dreaming Artist nor the Master Constructor is ever told about quota, limits, or pacing — they work strictly at their own creative pace.
- **Traceability:** After every Constructor run (`daily`, `pacer`, or `manual`), this ledger records the latest post-run remaining weekly window so you can trace usage and ensure no allowance goes to waste.

## Constructor Run Ledger

| Timestamp (+08:00) | Trigger | Commit | Weekly Remaining | Weekly Used | Weekly Resets (+08:00) | 5h Remaining | Work Summary |
| :--- | :--- | :--- | :---: | :---: | :--- | :---: | :--- |
"""


def resolve_codex_home(codex_home: str | None = None) -> Path:
    raw = codex_home or os.environ.get("CODEX_HOME") or "~/.codex"
    return Path(os.path.expanduser(raw))


def find_latest_rate_limits(codex_home: str | None = None) -> dict | None:
    home = resolve_codex_home(codex_home)
    pattern = str(home / "sessions" / "**" / "*.jsonl")
    files = sorted(glob.glob(pattern, recursive=True), key=os.path.getmtime, reverse=True)
    best: dict | None = None
    best_ts = -1.0
    for filepath in files[:60]:
        try:
            with open(filepath, "r", encoding="utf-8", errors="ignore") as fh:
                lines = fh.readlines()
        except OSError:
            continue
        for line in reversed(lines):
            if "rate_limits" not in line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            payload = obj.get("payload") if isinstance(obj.get("payload"), dict) else obj
            rl = payload.get("rate_limits") or obj.get("rate_limits")
            if isinstance(rl, dict) and (rl.get("primary") or rl.get("secondary")):
                raw_ts = obj.get("timestamp")
                ts_val = 0.0
                if isinstance(raw_ts, str):
                    try:
                        ts_val = datetime.fromisoformat(raw_ts.replace("Z", "+00:00")).timestamp()
                    except ValueError:
                        ts_val = 0.0
                if ts_val > best_ts:
                    best_ts = ts_val
                    best = {
                        "session_file": filepath,
                        "event_timestamp": raw_ts,
                        "rate_limits": rl,
                    }
                break
    return best


def fmt_ts(epoch: int | float | None) -> str | None:
    if epoch is None:
        return None
    return datetime.fromtimestamp(epoch, tz=TZ_SHANGHAI).strftime("%Y-%m-%d %H:%M:%S")


def compute_status(codex_home: str | None = None) -> dict:
    now = datetime.now(tz=TZ_SHANGHAI)
    home = resolve_codex_home(codex_home)
    snap = find_latest_rate_limits(str(home))
    if not snap:
        return {
            "checked_at": now.strftime("%Y-%m-%d %H:%M:%S +08:00"),
            "codex_home": str(home),
            "snapshot_found": False,
            "should_pace_run": False,
            "reason": f"No Codex rate_limits snapshot found in {home / 'sessions'}.",
        }

    rl = snap["rate_limits"]
    primary = rl.get("primary") or {}
    secondary = rl.get("secondary") or {}

    p_used = primary.get("used_percent")
    w_used = secondary.get("used_percent")
    p_rem = round(max(0.0, 100.0 - float(p_used)), 1) if p_used is not None else None
    w_rem = round(max(0.0, 100.0 - float(w_used)), 1) if w_used is not None else None

    p_reset_epoch = primary.get("resets_at")
    w_reset_epoch = secondary.get("resets_at")

    hours_until_weekly_reset = None
    if w_reset_epoch is not None:
        hours_until_weekly_reset = round((w_reset_epoch - now.timestamp()) / 3600.0, 2)

    # Parse snapshot event timestamp to local +08:00
    snap_at_local = snap.get("event_timestamp")
    if isinstance(snap_at_local, str):
        try:
            dt = datetime.fromisoformat(snap_at_local.replace("Z", "+00:00"))
            snap_at_local = dt.astimezone(TZ_SHANGHAI).strftime("%Y-%m-%d %H:%M:%S +08:00")
        except ValueError:
            pass

    # If the 5h window reset time has already passed since the last snapshot,
    # treat 5h remaining as 100% (fresh window).
    effective_p_rem = p_rem
    if p_reset_epoch is not None and now.timestamp() >= p_reset_epoch:
        effective_p_rem = 100.0

    # Decide whether to run a pacing cycle
    should_pace = False
    if hours_until_weekly_reset is None or w_rem is None:
        reason = "Weekly window metadata unavailable in latest snapshot."
    elif hours_until_weekly_reset <= 0:
        reason = "Weekly reset timestamp in cached snapshot has already passed; waiting for next regular run to refresh snapshot."
    elif hours_until_weekly_reset > PACE_WINDOW_HOURS:
        reason = (
            f"Outside final {PACE_WINDOW_HOURS:.0f}h window "
            f"({hours_until_weekly_reset:.2f}h remaining until weekly reset)."
        )
    elif w_rem <= MIN_WEEKLY_REMAINING_PCT:
        reason = (
            f"Inside final {PACE_WINDOW_HOURS:.0f}h window, but weekly remaining "
            f"({w_rem:.1f}%) is already <= {MIN_WEEKLY_REMAINING_PCT:.0f}%."
        )
    elif effective_p_rem is not None and effective_p_rem < MIN_PRIMARY_REMAINING_PCT:
        reason = (
            f"Inside final {PACE_WINDOW_HOURS:.0f}h window with {w_rem:.1f}% weekly remaining, "
            f"but 5-hour remaining ({effective_p_rem:.1f}%) is < {MIN_PRIMARY_REMAINING_PCT:.0f}% (pausing until 5h window recovers)."
        )
    else:
        should_pace = True
        reason = (
            f"Inside final {PACE_WINDOW_HOURS:.0f}h window ({hours_until_weekly_reset:.2f}h left) "
            f"with {w_rem:.1f}% weekly remaining and {effective_p_rem:.1f}% 5h remaining -> run 1 Artist+Constructor cycle."
        )

    return {
        "checked_at": now.strftime("%Y-%m-%d %H:%M:%S +08:00"),
        "codex_home": str(home),
        "snapshot_found": True,
        "snapshot_at": snap_at_local,
        "plan_type": rl.get("plan_type"),
        "primary_used_pct": p_used,
        "primary_remaining_pct": effective_p_rem,
        "primary_resets_at": fmt_ts(p_reset_epoch),
        "weekly_used_pct": w_used,
        "weekly_remaining_pct": w_rem,
        "weekly_resets_at": fmt_ts(w_reset_epoch),
        "hours_until_weekly_reset": hours_until_weekly_reset,
        "should_pace_run": should_pace,
        "reason": reason,
    }


def append_log(source: str, commit: str, summary: str, codex_home: str | None = None, account: str | None = None) -> dict:
    status = compute_status(codex_home)
    if not LOG_PATH.exists():
        LOG_PATH.write_text(LOG_HEADER, encoding="utf-8")

    ts = datetime.now(tz=TZ_SHANGHAI).strftime("%Y-%m-%d %H:%M")
    w_rem = f"{status['weekly_remaining_pct']:.1f}%" if status.get("weekly_remaining_pct") is not None else "n/a"
    w_used = f"{status['weekly_used_pct']:.1f}%" if status.get("weekly_used_pct") is not None else "n/a"
    w_reset = status.get("weekly_resets_at") or "n/a"
    p_rem = f"{status['primary_remaining_pct']:.1f}%" if status.get("primary_remaining_pct") is not None else "n/a"
    prefix = f"[{account}] " if account else ""
    clean_summary = (prefix + summary).replace("|", "/").replace("\n", " ").strip()
    clean_commit = commit.strip() or "uncommitted"

    row = f"| {ts} | `{source}` | `{clean_commit}` | **{w_rem}** | {w_used} | `{w_reset}` | {p_rem} | {clean_summary} |\n"
    with open(LOG_PATH, "a", encoding="utf-8") as fh:
        fh.write(row)
    return {"logged": True, "log_path": str(LOG_PATH), "row": row.strip(), "status": status}


def main() -> int:
    parser = argparse.ArgumentParser(description="Check Codex quota status or log post-run remaining weekly quota.")
    parser.add_argument("--codex-home", default=None, help="Optional CODEX_HOME directory override (defaults to $CODEX_HOME or ~/.codex).")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="Print JSON quota status and whether a pacing cycle should run.")

    log_p = sub.add_parser("log", help="Append a post-Constructor-run row to codex-usage-log.md.")
    log_p.add_argument("--source", choices=["daily", "pacer", "manual"], required=True)
    log_p.add_argument("--commit", default="pending")
    log_p.add_argument("--summary", required=True)
    log_p.add_argument("--account", default=None, help="Optional account label (e.g. acct1, acct2).")

    args = parser.parse_args()
    if args.cmd == "status":
        print(json.dumps(compute_status(args.codex_home), indent=2))
        return 0
    if args.cmd == "log":
        res = append_log(args.source, args.commit, args.summary, codex_home=args.codex_home, account=args.account)
        print(json.dumps(res, indent=2))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
