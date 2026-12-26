#!/usr/bin/env python3
"""Deterministic offline frame-by-frame renderer for the crisp 50s 4-Act village film MP4.

Renders all 1,500 frames (50.0s @ 30fps, 1280x720) across 2 gentle headless Chromium workers
using deterministic window.villageMovie.seek(t), synthesizes a continuous lush 50.0s
4-Act Ghibli stereo soundtrack offline, and encodes straight to Desktop as fast-start H.264/AAC MP4.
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
OUTPUT_MP4 = Path("/Users/kuhn/Desktop/Magical_Treehouse_Village_2min.mp4")
FFMPEG = "/opt/homebrew/bin/ffmpeg"
FPS = 30
DURATION = 120.0
TOTAL_FRAMES = int(FPS * DURATION)  # 3,600 frames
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
        page.evaluate(
            "async () => { window.villageMovie.start('full'); const d = window.villageMovie.getState().duration || 120; "
            "await window.villageMovie.seek(d * 0.80); window.villageMovie.setHud && window.villageMovie.setHud(false); }"
        )
        page.wait_for_timeout(200)
        for idx in range(start_frame, end_frame):
            t = idx / FPS
            page.evaluate(
                "async (t) => { await window.villageMovie.seek(t); "
                "window.villageMovie.setHud && window.villageMovie.setHud(false); }",
                t,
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
    """Synthesize a continuous, joyful 50s 4-Act Ghibli piano + strings + flute soundtrack."""
    n = int(duration * sr)
    t = np.arange(n, dtype=np.float64) / sr
    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)

    # 16 warm bars (3.125s each = 50.0s total) in D major aligned with the 4 Acts:
    # Bars 0-3 (0-12.5s): Spring Grand View, Windmill & Swing
    # Bars 4-7 (12.5-25.0s): Summer Treehouse Ascent, Paper Airplanes & Balloons
    # Bars 8-10 (25.0-34.4s): Autumn Waterline Boat, Ducks & Glowing Beacon
    # Bars 11-13 (34.4-43.75s): Winter Opening Hobbit-Door & Cozy Oak Underworld Hearth
    # Bars 14-15 (43.75-50.0s): Firepit & 56-Lantern Grand View Finale
    bar_len = duration / 16.0
    progression = [
        # Act I: Spring
        [50, 57, 62, 66, 69], [47, 54, 59, 62, 66], [43, 50, 55, 59, 66], [45, 52, 57, 61, 64],
        # Act II: Summer
        [50, 57, 62, 66, 74], [42, 49, 54, 57, 64], [43, 50, 55, 59, 69], [45, 52, 57, 61, 67],
        # Act III: Autumn
        [47, 54, 59, 62, 66], [43, 50, 55, 59, 64], [45, 52, 57, 61, 66],
        # Act IVa: Winter Doorway & Cozy Oak Underworld Hearth (intimate lower warm register)
        [50, 57, 62, 66, 69], [47, 54, 59, 62, 66], [40, 47, 52, 55, 62],
        # Act IVb: Firepit & 56-Lantern Grand View Finale (luminous uplifting resolution)
        [43, 50, 55, 59, 69], [50, 57, 62, 66, 74],
    ]

    # 1. Continuous bowed string pad
    for b, notes in enumerate(progression):
        t0 = b * bar_len
        t1 = min(duration, (b + 1) * bar_len + 0.85)
        i0, i1 = int(t0 * sr), int(t1 * sr)
        seg_t = t[i0:i1] - t0
        seg_dur = (i1 - i0) / sr
        env = np.clip(seg_t / 0.75, 0.0, 1.0) * np.clip((seg_dur - seg_t) / 0.85, 0.0, 1.0)
        pad_l = np.zeros(i1 - i0, dtype=np.float64)
        pad_r = np.zeros(i1 - i0, dtype=np.float64)
        is_hearth = 11 <= b <= 13
        is_finale = b >= 14
        gain = 0.068 if is_hearth else (0.105 if is_finale else 0.084)
        for k, m in enumerate(notes):
            f = midi_to_hz(m)
            vib = 1.0 + 0.0020 * np.sin(2.0 * math.pi * (4.6 + 0.18 * k) * seg_t)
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
        atk = 1.0 - np.exp(-st / 0.014)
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
        is_hearth = 11 <= b <= 13
        is_finale = b >= 14
        base_amp = 0.11 if is_hearth else (0.145 if is_finale else 0.125)
        for j, m in enumerate(pattern):
            add_piano(t0 + j * step, m, 2.5, base_amp if j == 0 else base_amp * 0.72, 0.36 + 0.28 * (j / 5.0))

    # 3. Expressive legato Ghibli flute melody scaled smoothly across the full duration (4 Acts)
    scale = duration / 50.0
    melody = [
        # Spring
        (0.7 * scale, 74, 1.5 * scale, 0.105), (2.3 * scale, 76, 1.1 * scale, 0.105), (3.5 * scale, 78, 1.6 * scale, 0.110),
        (5.2 * scale, 81, 2.0 * scale, 0.112), (7.4 * scale, 78, 1.4 * scale, 0.105), (8.9 * scale, 76, 1.7 * scale, 0.102),
        (10.8 * scale, 74, 1.3 * scale, 0.105),
        # Summer
        (12.3 * scale, 78, 1.4 * scale, 0.112), (13.8 * scale, 81, 1.5 * scale, 0.115), (15.4 * scale, 83, 1.8 * scale, 0.118),
        (17.4 * scale, 86, 2.0 * scale, 0.120), (19.6 * scale, 83, 1.4 * scale, 0.115), (21.2 * scale, 81, 1.8 * scale, 0.112),
        # Autumn
        (23.8 * scale, 78, 1.7 * scale, 0.108), (25.7 * scale, 74, 1.6 * scale, 0.105), (27.5 * scale, 71, 1.7 * scale, 0.102),
        (29.4 * scale, 74, 1.8 * scale, 0.108), (31.4 * scale, 76, 1.6 * scale, 0.108), (33.1 * scale, 78, 1.7 * scale, 0.105),
        # Winter Hearth (intimate warm register)
        (35.4 * scale, 74, 1.8 * scale, 0.095), (37.4 * scale, 71, 1.6 * scale, 0.092), (39.2 * scale, 69, 1.8 * scale, 0.092),
        (41.2 * scale, 74, 2.0 * scale, 0.098),
        # 56-Lantern Grand View Finale (glowing hopeful resolution)
        (43.6 * scale, 81, 1.6 * scale, 0.120), (45.3 * scale, 83, 1.5 * scale, 0.122), (46.9 * scale, 86, 2.6 * scale, 0.125),
    ]
    for start_s, m, dur_s, amp in melody:
        i0 = int(start_s * sr)
        i1 = min(n, int((start_s + dur_s) * sr))
        if i0 >= i1:
            continue
        st = t[i0:i1] - start_s
        f = midi_to_hz(m)
        env = (1.0 - np.exp(-st / 0.16)) * np.clip((dur_s - st) / 0.38, 0.0, 1.0)
        vib = 1.0 + 0.0038 * np.sin(2 * math.pi * 5.0 * st) * np.clip(st / 0.42, 0.0, 1.0)
        ph = 2 * math.pi * f * np.cumsum(vib) / sr
        flute = 0.80 * np.sin(ph) + 0.15 * np.sin(2 * ph) + 0.04 * np.sin(3 * ph)
        sig = amp * env * flute
        left[i0:i1] += sig * 0.55
        right[i0:i1] += sig * 0.45

    # 4. Warm stereo reverb tail
    for delay_ms, decay in [(150, 0.24), (285, 0.16), (430, 0.10)]:
        d = int(sr * delay_ms / 1000)
        left[d:] += right[:-d] * decay
        right[d:] += left[:-d] * decay

    fade_in = np.clip(t / 1.0, 0.0, 1.0)
    fade_out = np.clip((duration - t) / 1.8, 0.0, 1.0)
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
    tmp = Path(tempfile.mkdtemp(prefix="ambrogio_50s_mp4_"))
    try:
        frame_dir = tmp / "frames"
        frame_dir.mkdir(parents=True, exist_ok=True)
        wav_path = tmp / "score.wav"

        print(f"Synthesizing continuous {DURATION:.1f}s stereo Ghibli score -> {wav_path} ...", flush=True)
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
        fade_out_st = max(0.0, DURATION - 1.2)
        cmd = [
            FFMPEG, "-y",
            "-framerate", str(FPS),
            "-i", str(frame_dir / "frame_%05d.jpg"),
            "-i", str(wav_path),
            "-vf", f"fade=t=in:st=0:d=0.5,fade=t=out:st={fade_out_st:.1f}:d=1.2",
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
