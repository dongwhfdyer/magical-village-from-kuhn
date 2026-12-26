#!/usr/bin/env python3
"""Deterministic offline frame-by-frame renderer for village-film-30s.mp4.

Renders all 720 frames (30.0s @ 24fps, 1280x720) in parallel headless Chromium workers
using deterministic window.villageMovie.seek(t), synthesizes a continuous lush Ghibli-style
30.0s stereo piano/strings/flute soundtrack offline, and muxes into a fast-start H.264/AAC MP4.
"""
from __future__ import annotations

import math
import shutil
import subprocess
import sys
import tempfile
import time
import wave
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_MP4 = ROOT / "village-film-30s.mp4"
FFMPEG = "/opt/homebrew/bin/ffmpeg"
FPS = 30
DURATION = 30.0
TOTAL_FRAMES = int(FPS * DURATION)  # 900 frames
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
        page.evaluate("window.villageMovie.start('short'); window.villageMovie.setHud && window.villageMovie.setHud(false);")
        page.wait_for_timeout(400)
        for idx in range(start_frame, end_frame):
            t = (idx / FPS)
            page.evaluate(
                "async (t) => { await window.villageMovie.seek(t); "
                "window.villageMovie.setHud && window.villageMovie.setHud(false); }",
                t,
            )
            page.screenshot(path=str(out_dir / f"frame_{idx:04d}.jpg"), type="jpeg", quality=92)
            rendered += 1
            if rendered % 30 == 0:
                print(f"[Worker {worker_id}] {rendered}/{end_frame - start_frame} frames (t={t:.2f}s)", flush=True)
        browser.close()
    return rendered


def midi_to_hz(m: float) -> float:
    return 440.0 * (2.0 ** ((m - 69.0) / 12.0))


def synthesize_ghibli_score(wav_path: Path, duration: float = DURATION, sr: int = 44100) -> None:
    """Synthesize one continuous, lush 30s D-major Ghibli felt-piano + strings + flute score."""
    n = int(duration * sr)
    t = np.arange(n, dtype=np.float64) / sr
    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)

    # 8 warm bars (3.75s each = 30.0s total) in D major
    bar_len = duration / 8.0
    chords = [
        [50, 57, 62, 66, 69],  # Dmaj7
        [47, 54, 59, 62, 66],  # Bm7
        [43, 50, 55, 59, 66],  # Gmaj7
        [45, 52, 57, 61, 64],  # A6/A
        [42, 49, 54, 57, 61],  # F#m7
        [47, 54, 59, 62, 69],  # Bm7(add11)
        [40, 47, 52, 55, 62],  # Em7
        [50, 57, 62, 66, 74],  # Dmaj9 warm resolution
    ]

    # 1. Lush continuous bowed string pad (cross-faded smoothly across every bar)
    for b, notes in enumerate(chords):
        t0 = b * bar_len
        t1 = min(duration, (b + 1) * bar_len + 0.9)
        i0, i1 = int(t0 * sr), int(t1 * sr)
        seg_t = t[i0:i1] - t0
        seg_dur = (i1 - i0) / sr
        env = np.clip(seg_t / 0.85, 0.0, 1.0) * np.clip((seg_dur - seg_t) / 0.95, 0.0, 1.0)
        pad_l = np.zeros(i1 - i0, dtype=np.float64)
        pad_r = np.zeros(i1 - i0, dtype=np.float64)
        for k, m in enumerate(notes):
            f = midi_to_hz(m)
            vib = 1.0 + 0.0022 * np.sin(2.0 * math.pi * (4.6 + 0.2 * k) * seg_t)
            ph = 2.0 * math.pi * f * np.cumsum(vib) / sr
            voice = 0.62 * np.sin(ph) + 0.22 * np.sin(2.0 * ph) + 0.08 * np.sin(3.0 * ph)
            pan = 0.35 + 0.30 * (k / max(1, len(notes) - 1))
            pad_l += voice * (1.0 - pan)
            pad_r += voice * pan
        scale = 0.085 * env
        left[i0:i1] += pad_l * scale
        right[i0:i1] += pad_r * scale

    # 2. Warm felt-piano rolling arpeggio (continuous gentle flow, zero gaps)
    def add_piano(start_s: float, midi: float, dur_s: float, amp: float, pan: float) -> None:
        i0 = int(start_s * sr)
        i1 = min(n, int((start_s + dur_s) * sr))
        if i0 >= i1 or i0 < 0:
            return
        st = t[i0:i1] - start_s
        f = midi_to_hz(midi)
        atk = 1.0 - np.exp(-st / 0.014)
        dec = np.exp(-st / (dur_s * 0.42))
        wave_v = (
            0.72 * np.sin(2 * math.pi * f * st)
            + 0.20 * np.sin(4 * math.pi * f * st) * np.exp(-st * 2.2)
            + 0.06 * np.sin(6 * math.pi * f * st) * np.exp(-st * 4.0)
        )
        sig = amp * atk * dec * wave_v
        left[i0:i1] += sig * (1.0 - pan)
        right[i0:i1] += sig * pan

    for b, notes in enumerate(chords):
        t0 = b * bar_len
        step = bar_len / 6.0
        pattern = [notes[0], notes[1], notes[2], notes[3], notes[4], notes[2]]
        for j, m in enumerate(pattern):
            add_piano(t0 + j * step, m, 2.6, 0.14 if j == 0 else 0.095, 0.38 + 0.24 * (j / 5.0))

    # 3. Expressive legato Ghibli flute melody (one flowing 30s theme rising for the Guardian Angel finale!)
    melody = [
        (0.6, 74, 1.4, 0.10), (2.0, 76, 0.9, 0.10), (2.9, 78, 1.3, 0.11),
        (4.3, 81, 1.8, 0.11), (6.2, 78, 1.2, 0.10), (7.5, 76, 1.5, 0.10),
        (9.2, 74, 1.4, 0.10), (10.7, 71, 1.5, 0.095), (12.3, 74, 1.9, 0.11),
        (14.5, 76, 1.4, 0.11), (16.0, 78, 1.6, 0.115), (17.7, 81, 2.0, 0.12),
        (19.9, 83, 1.6, 0.12), (21.6, 81, 1.4, 0.12),
        # Guardian Angel soaring finale (23.0s -> 30.0s): luminous high ascending theme!
        (23.0, 86, 2.1, 0.13), (25.1, 83, 1.4, 0.12), (26.5, 81, 1.3, 0.115), (27.8, 86, 2.2, 0.11),
    ]
    for start_s, m, dur_s, amp in melody:
        i0 = int(start_s * sr)
        i1 = min(n, int((start_s + dur_s) * sr))
        if i0 >= i1:
            continue
        st = t[i0:i1] - start_s
        f = midi_to_hz(m)
        env = (1.0 - np.exp(-st / 0.16)) * np.clip((dur_s - st) / 0.35, 0.0, 1.0)
        vib = 1.0 + 0.004 * np.sin(2 * math.pi * 5.2 * st) * np.clip(st / 0.4, 0.0, 1.0)
        ph = 2 * math.pi * f * np.cumsum(vib) / sr
        flute = 0.80 * np.sin(ph) + 0.15 * np.sin(2 * ph) + 0.04 * np.sin(3 * ph)
        sig = amp * env * flute
        left[i0:i1] += sig * 0.56
        right[i0:i1] += sig * 0.44

    # 4. Warm stereo reverb / multi-tap echo tail for lush cinema space
    for delay_ms, decay in [(145, 0.24), (275, 0.16), (420, 0.10)]:
        d = int(sr * delay_ms / 1000)
        left[d:] += right[:-d] * decay
        right[d:] += left[:-d] * decay

    # Smooth fade-in (0.8s) and fade-out (1.6s) + soft limiter
    fade_in = np.clip(t / 0.8, 0.0, 1.0)
    fade_out = np.clip((duration - t) / 1.6, 0.0, 1.0)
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
    tmp = Path(tempfile.mkdtemp(prefix="ambrogio_mp4_"))
    try:
        frame_dir = tmp / "frames"
        frame_dir.mkdir(parents=True, exist_ok=True)
        wav_path = tmp / "score.wav"

        print(f"Synthesizing continuous 30.0s stereo Ghibli score -> {wav_path} ...", flush=True)
        synthesize_ghibli_score(wav_path)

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
            "-i", str(frame_dir / "frame_%04d.jpg"),
            "-i", str(wav_path),
            "-vf", "fade=t=in:st=0:d=0.45,fade=t=out:st=29.2:d=0.8",
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "23",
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
