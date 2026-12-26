#!/usr/bin/env python3
"""Deterministic offline frame-by-frame renderer for the full 2:24 (144s) village film MP4.

Renders all 3,456 frames (144.0s @ 24fps, 1280x720) across 2 gentle headless Chromium workers
using deterministic window.villageMovie.seek(t), synthesizes a continuous lush 144.0s
8-Act Ghibli stereo soundtrack offline, and encodes straight to Desktop as fast-start H.264/AAC MP4.
"""
from __future__ import annotations

import math
import shutil
import subprocess
import tempfile
import time
import wave
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_MP4 = Path("/Users/kuhn/Desktop/Magical_Treehouse_Village_Full.mp4")
FFMPEG = "/opt/homebrew/bin/ffmpeg"
FPS = 30
DURATION = 144.0
TOTAL_FRAMES = int(FPS * DURATION)  # 4,320 frames
WIDTH, HEIGHT = 1280, 720
WORKERS = 2


def render_chunk(worker_id: int, start_frame: int, end_frame: int, frame_dir: str) -> int:
    from playwright.sync_api import sync_playwright

    url = (ROOT / "Explore Ambrogio.html").resolve().as_uri() + "?render3d=1"
    out_dir = Path(frame_dir)
    rendered = 0
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True, args=["--enable-unsafe-swiftshader"])
        page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT})
        page.goto(url)
        page.wait_for_function("!!window.villageMovie && !!window.villageSeasons", timeout=30000)
        page.wait_for_timeout(1200)
        page.evaluate("window.villageMovie.start('full'); window.villageMovie.setHud && window.villageMovie.setHud(false);")
        page.wait_for_timeout(400)
        for idx in range(start_frame, end_frame):
            t = idx / FPS
            page.evaluate(
                f"window.villageMovie.seek({t:.6f}); window.villageMovie.setHud && window.villageMovie.setHud(false);"
            )
            page.screenshot(path=str(out_dir / f"frame_{idx:05d}.jpg"), type="jpeg", quality=90)
            rendered += 1
            if rendered % 120 == 0:
                print(f"[Worker {worker_id}] {rendered}/{end_frame - start_frame} frames (t={t:.2f}s)", flush=True)
        browser.close()
    return rendered


def midi_to_hz(m: float) -> float:
    return 440.0 * (2.0 ** ((m - 69.0) / 12.0))


def synthesize_full_score(wav_path: Path, duration: float = DURATION, sr: int = 44100) -> None:
    """Synthesize a continuous, lush 144s 8-Act Ghibli piano + strings + flute + bell soundtrack."""
    n = int(duration * sr)
    t = np.arange(n, dtype=np.float64) / sr
    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)

    # 32 warm bars (4.5s each = 144.0s, 4 bars = 18s per Act!) in D major
    bar_len = 4.5
    progression = [
        # Act I: Spring Dawn (0-18s)
        [50, 57, 62, 66, 69], [47, 54, 59, 62, 66], [43, 50, 55, 59, 66], [45, 52, 57, 61, 64],
        # Act II: Market & Pulley (18-36s)
        [50, 57, 62, 66, 74], [42, 49, 54, 57, 64], [43, 50, 55, 59, 69], [45, 52, 57, 61, 67],
        # Act III: Bough-Nest Commons (36-54s)
        [50, 57, 62, 66, 69], [47, 54, 59, 64, 69], [43, 50, 55, 62, 66], [45, 52, 57, 62, 64],
        # Act IV: Sky-Ferries & Gate (54-72s)
        [43, 50, 55, 59, 66], [45, 52, 57, 61, 69], [42, 49, 54, 59, 66], [47, 54, 59, 62, 69],
        # Act V: Autumn Bridge & Skiff (72-90s)
        [47, 54, 59, 62, 66], [43, 50, 55, 59, 64], [40, 47, 52, 55, 62], [45, 52, 57, 61, 64],
        # Act VI: Sky-Bell & Go (90-108s)
        [42, 49, 54, 57, 64], [47, 54, 59, 62, 66], [43, 50, 55, 59, 66], [45, 52, 57, 62, 66],
        # Act VII: Cozy Oak Underworld (108-126s) - intimate lower warm register
        [50, 57, 62, 66, 69], [47, 54, 59, 62, 66], [40, 47, 52, 55, 62], [45, 52, 57, 61, 64],
        # Act VIII: Winter Lantern Night & Guardian Angel Finale (126-144s) - soaring high!
        [43, 50, 55, 59, 66], [45, 52, 57, 61, 69], [47, 54, 59, 66, 74], [50, 57, 62, 66, 74],
    ]

    # 1. Continuous bowed string pad
    for b, notes in enumerate(progression):
        t0 = b * bar_len
        t1 = min(duration, (b + 1) * bar_len + 1.0)
        i0, i1 = int(t0 * sr), int(t1 * sr)
        seg_t = t[i0:i1] - t0
        seg_dur = (i1 - i0) / sr
        env = np.clip(seg_t / 0.95, 0.0, 1.0) * np.clip((seg_dur - seg_t) / 1.05, 0.0, 1.0)
        pad_l = np.zeros(i1 - i0, dtype=np.float64)
        pad_r = np.zeros(i1 - i0, dtype=np.float64)
        act_idx = b // 4
        gain = 0.065 if act_idx == 6 else (0.105 if act_idx == 7 else 0.082)
        for k, m in enumerate(notes):
            f = midi_to_hz(m)
            vib = 1.0 + 0.0020 * np.sin(2.0 * math.pi * (4.5 + 0.18 * k) * seg_t)
            ph = 2.0 * math.pi * f * np.cumsum(vib) / sr
            voice = 0.64 * np.sin(ph) + 0.20 * np.sin(2.0 * ph) + 0.07 * np.sin(3.0 * ph)
            pan = 0.34 + 0.32 * (k / max(1, len(notes) - 1))
            pad_l += voice * (1.0 - pan)
            pad_r += voice * pan
        left[i0:i1] += pad_l * (gain * env)
        right[i0:i1] += pad_r * (gain * env)

    # 2. Warm felt-piano rolling accompaniment
    def add_piano(start_s: float, midi: float, dur_s: float, amp: float, pan: float) -> None:
        i0 = int(start_s * sr)
        i1 = min(n, int((start_s + dur_s) * sr))
        if i0 >= i1 or i0 < 0:
            return
        st = t[i0:i1] - start_s
        f = midi_to_hz(midi)
        atk = 1.0 - np.exp(-st / 0.015)
        dec = np.exp(-st / (dur_s * 0.44))
        w = (
            0.73 * np.sin(2 * math.pi * f * st)
            + 0.19 * np.sin(4 * math.pi * f * st) * np.exp(-st * 2.1)
            + 0.06 * np.sin(6 * math.pi * f * st) * np.exp(-st * 3.8)
        )
        sig = amp * atk * dec * w
        left[i0:i1] += sig * (1.0 - pan)
        right[i0:i1] += sig * pan

    for b, notes in enumerate(progression):
        t0 = b * bar_len
        step = bar_len / 6.0
        pattern = [notes[0], notes[1], notes[2], notes[3], notes[4], notes[2]]
        act_idx = b // 4
        base_amp = 0.11 if act_idx == 6 else (0.145 if act_idx == 7 else 0.125)
        for j, m in enumerate(pattern):
            add_piano(t0 + j * step, m, 2.9, base_amp if j == 0 else base_amp * 0.72, 0.36 + 0.28 * (j / 5.0))

    # 3. Expressive legato flute / oboe motif across all 8 Acts
    motifs = [
        [74, 76, 78, 81, 78, 76],  # Act I
        [78, 81, 83, 81, 78, 74],  # Act II
        [74, 78, 81, 86, 81, 78],  # Act III
        [76, 78, 81, 83, 86, 81],  # Act IV
        [74, 71, 69, 71, 74, 76],  # Act V
        [73, 74, 78, 76, 74, 71],  # Act VI
        [69, 71, 74, 76, 74, 69],  # Act VII (cozy intimate)
        [81, 83, 86, 88, 86, 90],  # Act VIII (soaring Guardian Angel finale!)
    ]
    for act_idx, notes in enumerate(motifs):
        act_start = act_idx * 18.0 + 1.2
        for k, m in enumerate(notes):
            start_s = act_start + k * 2.55
            dur_s = 2.35
            i0 = int(start_s * sr)
            i1 = min(n, int((start_s + dur_s) * sr))
            if i0 >= i1:
                continue
            st = t[i0:i1] - start_s
            f = midi_to_hz(m)
            env = (1.0 - np.exp(-st / 0.18)) * np.clip((dur_s - st) / 0.42, 0.0, 1.0)
            vib = 1.0 + 0.0038 * np.sin(2 * math.pi * 5.0 * st) * np.clip(st / 0.45, 0.0, 1.0)
            ph = 2 * math.pi * f * np.cumsum(vib) / sr
            flute = 0.80 * np.sin(ph) + 0.15 * np.sin(2 * ph) + 0.04 * np.sin(3 * ph)
            amp = 0.095 if act_idx == 6 else (0.125 if act_idx == 7 else 0.105)
            sig = amp * env * flute
            left[i0:i1] += sig * 0.55
            right[i0:i1] += sig * 0.45

    # 4. Warm stereo reverb tail
    for delay_ms, decay in [(155, 0.24), (290, 0.16), (440, 0.10)]:
        d = int(sr * delay_ms / 1000)
        left[d:] += right[:-d] * decay
        right[d:] += left[:-d] * decay

    fade_in = np.clip(t / 1.2, 0.0, 1.0)
    fade_out = np.clip((duration - t) / 2.2, 0.0, 1.0)
    env_master = fade_in * fade_out
    left = np.tanh(left * env_master * 1.15) * 0.86
    right = np.tanh(right * env_master * 1.15) * 0.86

    pcm = np.empty(n * 2, dtype=np.int16)
    pcm[0::2] = np.clip(left * 32767.0, -32767, 32767).astype(np.int16)
    pcm[1::2] = np.clip(right * 32767.0, -32767, 32767).astype(np.int16)

    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def main() -> int:
    t0 = time.time()
    tmp = Path(tempfile.mkdtemp(prefix="ambrogio_full_mp4_"))
    try:
        frame_dir = tmp / "frames"
        frame_dir.mkdir(parents=True, exist_ok=True)
        wav_path = tmp / "score.wav"

        print(f"Synthesizing continuous 144.0s stereo Ghibli score -> {wav_path} ...", flush=True)
        synthesize_full_score(wav_path)

        print(f"Rendering {TOTAL_FRAMES} frames ({WIDTH}x{HEIGHT} @ {FPS}fps) across {WORKERS} headless workers...", flush=True)
        chunk = math.ceil(TOTAL_FRAMES / WORKERS)
        with ProcessPoolExecutor(max_workers=WORKERS) as ex:
            futs = []
            for w in range(WORKERS):
                s = w * chunk
                e = min(TOTAL_FRAMES, s + chunk)
                if s < e:
                    futs.append(ex.submit(render_chunk, w, s, e, str(frame_dir)))
            total = sum(f.result() for f in as_completed(futs))
        print(f"Rendered {total}/{TOTAL_FRAMES} frames in {time.time() - t0:.1f}s.", flush=True)

        print(f"Encoding fast-start H.264/AAC MP4 -> {OUTPUT_MP4} ...", flush=True)
        cmd = [
            FFMPEG, "-y",
            "-framerate", str(FPS),
            "-i", str(frame_dir / "frame_%05d.jpg"),
            "-i", str(wav_path),
            "-vf", "fade=t=in:st=0:d=0.6,fade=t=out:st=142.8:d=1.2",
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "20",
            "-pix_fmt", "yuv420p",
            "-movflags", "+faststart",
            "-c:a", "aac",
            "-b:a", "192k",
            "-shortest",
            str(OUTPUT_MP4),
        ]
        subprocess.run(cmd, check=True)
        size_mb = OUTPUT_MP4.stat().st_size / (1024 * 1024)
        print(f"SUCCESS: {OUTPUT_MP4} ({size_mb:.2f} MB) in {time.time() - t0:.1f}s!", flush=True)
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
