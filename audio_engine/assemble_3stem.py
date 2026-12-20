#!/usr/bin/env python3
"""
AI Animation Studio — Local 3-Stem Audio Master & Vertical Shorts Exporter (`audio_engine/assemble_3stem.py`)

Zero external Python dependencies (Python 3.10+ stdlib + local `ffmpeg` binary).
Authorized by `AGENTS.md` Section 3 for deterministic local mastering at 0 `agy` tokens.

Reads:
  - `projects/{slug}/05_final_cut/edit_plan.json`        (from Subagent 05)
  - `projects/{slug}/05_final_cut/youtube_package.json`  (optional, for 9:16 vertical Shorts)

Pipeline:
  1. Multi-Take Video Splicing: trims each approved segment from `video_segments[]`,
     STRIPS MiniMax H3's 32 kHz video audio (`-an`, `discard_video_audio: true`),
     normalizes to exact `1920x1088` @ `24 fps` (`yuv420p`), and concatenates cleanly.
  2. 3-Stem 48 kHz Stereo Audio Mastering:
     - Stem 1 (Dialogue): sample-locked at `global_start_sec` honoring `audio_trim_in_sec`,
       80 Hz HPF (`dialogue_hpf_hz`), two-pass loudnorm to `-16.0 LUFS`.
     - Stem 2 (Foley): sample-locked with smooth `jl_overlap_sec` J/L cut overlap,
       gain `-6..-10 dB` (`foley_gain_db`), plus click-free cosine-enveloped `+2..3 dB`
       low-end (`< 160 Hz`) transient accent on `impact_frames`.
     - Stem 3 (BGM): continuous full-film score (`48 kHz` stereo), loudness-leveled to
       `-22.0 LUFS` base bed, sidechain-ducked under dialogue by genre `bgm_duck_db`
       (`-10` romcom / `-9` action / `-8` drama), plus click-free cosine-ramped
       dead-silence `punchline_drops`.
     - Master Bus: exact-length unattenuated 3-stem sum (`amix=normalize=0`) -> two-pass
       broadcast `loudnorm` to `-14.0 LUFS`, `-1.0 dBTP` true peak, 48 kHz stereo AAC 192k.
  3. Final Master Mux: `{slug}_master.mp4` (`1920x1088`, 24 fps, H.264 + AAC 48 kHz stereo, `+faststart`).
  4. Vertical 9:16 Shorts Export: cuts each clip in `youtube_package.json -> shorts[]` to
     `1080x1920` honoring `crop_focus` (`"center" | "left" | "right"`).
"""

from __future__ import annotations

import argparse
import array
import json
import math
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

STUDIO_ROOT = Path(__file__).resolve().parent.parent
FFMPEG_BIN = "ffmpeg"

# 48 kHz stereo IEEE float32 WAV constants
DEFAULT_SR = 48000
DEFAULT_CH = 2
EDGE_FADE_SEC = 0.010        # 10 ms anti-click half-sine fade on actual decoded clip edges
DROP_FADE_DOWN_SEC = 0.020   # 20 ms cosine ramp into punchline dead silence
DROP_FADE_UP_SEC = 0.040     # 40 ms cosine ramp returning from punchline silence
IMPACT_RAMP_SEC = 0.015      # 15 ms cosine attack/release on impact_frames low-end accent
BGM_BASE_LUFS = -22.0        # Consistent open-score bed 6 dB under -16 LUFS speech before ducking


# ==============================================================================
# 1. File, JSON & Subprocess Helpers
# ==============================================================================
def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def safe_token(value: str, fallback: str) -> str:
    clean = re.sub(r"[^A-Za-z0-9_-]+", "_", str(value).strip()).strip("_")
    return clean or fallback


def resolve_media_path(raw_path: str, project_dir: Path, studio_root: Path) -> Path:
    p = Path(raw_path)
    if p.is_absolute():
        if p.exists():
            return p
        raise FileNotFoundError(f"Media file not found: {p}")
    for base in (project_dir, studio_root):
        cand = base / p
        if cand.exists():
            return cand
    raise FileNotFoundError(f"Media file '{raw_path}' not found under {project_dir} or {studio_root}")


def parse_resolution(res_str: str) -> tuple[int, int]:
    m = re.fullmatch(r"(\d+)x(\d+)", str(res_str).strip().lower())
    if not m:
        raise ValueError(f"Invalid resolution string '{res_str}', expected WxH (e.g., 1920x1088)")
    w, h = int(m.group(1)), int(m.group(2))
    if w < 64 or h < 64 or (w % 2) != 0 or (h % 2) != 0:
        raise ValueError(f"Resolution must be even integers >= 64, got {w}x{h}")
    return w, h


def run_ffmpeg(
    args: list[str],
    *,
    dry_run: bool = False,
) -> subprocess.CompletedProcess[str]:
    cmd = [FFMPEG_BIN, "-y", "-hide_banner", *args]
    if dry_run:
        print("[DRY-RUN]", " ".join(cmd))
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
    res = subprocess.run(
        cmd,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if res.returncode != 0:
        tail = "\n".join(res.stderr.strip().splitlines()[-15:])
        raise RuntimeError(f"ffmpeg failed (exit {res.returncode}):\n  CMD: {' '.join(cmd)}\n  ERR:\n{tail}")
    return res


def ensure_ffmpeg_available(dry_run: bool) -> None:
    if dry_run:
        return
    if not shutil.which(FFMPEG_BIN):
        raise FileNotFoundError("`ffmpeg` binary not found on PATH. Install ffmpeg before running assemble_3stem.py.")


# ==============================================================================
# 2. IEEE Float32 Stereo WAV & Click-Free PCM DSP Helpers
# ==============================================================================
def write_wav_f32(path: Path, samples: array.array, sample_rate: int = DEFAULT_SR, channels: int = DEFAULT_CH) -> None:
    """Write a standard IEEE 754 float32 WAV (format tag 3 + fact chunk) using stdlib only."""
    path.parent.mkdir(parents=True, exist_ok=True)
    for idx, val in enumerate(samples):
        if not math.isfinite(val):
            samples[idx] = 0.0
    if sys.byteorder != "little":
        out_arr = array.array("f", samples)
        out_arr.byteswap()
        pcm_bytes = out_arr.tobytes()
    else:
        pcm_bytes = samples.tobytes()

    bits_per_sample = 32
    block_align = channels * (bits_per_sample // 8)
    byte_rate = sample_rate * block_align
    data_size = len(pcm_bytes)
    riff_size = 4 + (8 + 16) + (8 + 4) + (8 + data_size)
    n_frames = data_size // block_align

    header = struct.pack(
        "<4sI4s4sIHHIIHH4sII4sI",
        b"RIFF", riff_size, b"WAVE",
        b"fmt ", 16, 3, channels, sample_rate, byte_rate, block_align, bits_per_sample,
        b"fact", 4, n_frames,
        b"data", data_size,
    )
    with path.open("wb") as fh:
        fh.write(header)
        fh.write(pcm_bytes)


def apply_edge_fades_pcm(
    samples: array.array,
    *,
    sample_rate: int,
    channels: int,
    fade_in_sec: float,
    fade_out_sec: float,
) -> None:
    """Apply half-sine fade-in/fade-out on ACTUAL decoded sample length (prevents clicks on short stems)."""
    n_frames = len(samples) // channels
    if n_frames <= 1:
        return
    in_frames = min(n_frames // 2, max(0, int(round(fade_in_sec * sample_rate))))
    out_frames = min(n_frames - in_frames, max(0, int(round(fade_out_sec * sample_rate))))

    for i in range(in_frames):
        u = i / float(max(1, in_frames))
        g = 0.5 * (1.0 - math.cos(math.pi * u))
        base = i * channels
        for c in range(channels):
            samples[base + c] *= g

    start_out = n_frames - out_frames
    for i in range(out_frames):
        u = (i + 1) / float(max(1, out_frames))
        g = 0.5 * (1.0 + math.cos(math.pi * u))
        base = (start_out + i) * channels
        for c in range(channels):
            samples[base + c] *= g


def decode_audio_to_f32(
    src_path: Path,
    *,
    sample_rate: int,
    channels: int,
    start_sec: float = 0.0,
    duration_sec: float | None = None,
    fade_in_sec: float = EDGE_FADE_SEC,
    fade_out_sec: float = EDGE_FADE_SEC,
    extra_filters: list[str] | None = None,
) -> array.array:
    """Decode any audio file via ffmpeg into float32 interleaved stereo samples at `sample_rate`."""
    filters: list[str] = []
    if start_sec > 0.0 or duration_sec is not None:
        parts = [f"start={max(0.0, start_sec):.6f}"]
        if duration_sec is not None:
            parts.append(f"duration={max(0.001, duration_sec):.6f}")
        filters.append("atrim=" + ":".join(parts))
        filters.append("asetpts=PTS-STARTPTS")
    if extra_filters:
        filters.extend(extra_filters)
    filters.append(f"aresample={sample_rate}")

    cmd = [
        FFMPEG_BIN, "-hide_banner", "-loglevel", "error",
        "-i", str(src_path),
        "-vn",
        "-af", ",".join(filters),
        "-ac", str(channels),
        "-ar", str(sample_rate),
        "-f", "f32le",
        "pipe:1",
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if res.returncode != 0:
        raise RuntimeError(f"Failed decoding audio '{src_path}': {res.stderr.decode('utf-8', 'replace').strip()}")
    arr = array.array("f")
    arr.frombytes(res.stdout)
    if sys.byteorder != "little":
        arr.byteswap()
    if fade_in_sec > 0.0 or fade_out_sec > 0.0:
        apply_edge_fades_pcm(
            arr,
            sample_rate=sample_rate,
            channels=channels,
            fade_in_sec=fade_in_sec,
            fade_out_sec=fade_out_sec,
        )
    return arr


def mix_into_bed(
    bed: array.array,
    clip: array.array,
    start_frame: int,
    channels: int = DEFAULT_CH,
) -> None:
    """Additively mix interleaved `clip` into `bed` starting at `start_frame` (sample-accurate)."""
    total_frames = len(bed) // channels
    clip_frames = len(clip) // channels
    if clip_frames == 0:
        return
    src_offset = 0
    dst_offset = start_frame
    if dst_offset < 0:
        src_offset = -dst_offset
        dst_offset = 0
    copy_frames = min(clip_frames - src_offset, total_frames - dst_offset)
    if copy_frames <= 0:
        return
    src_i = src_offset * channels
    dst_i = dst_offset * channels
    n_samples = copy_frames * channels
    for k in range(n_samples):
        bed[dst_i + k] += clip[src_i + k]


def apply_punchline_drops_pcm(
    samples: array.array,
    drops: list[dict[str, Any]],
    sample_rate: int = DEFAULT_SR,
    channels: int = DEFAULT_CH,
) -> None:
    """Apply click-free cosine-ramped dead-silence drops to BGM PCM samples in place."""
    total_frames = len(samples) // channels
    if total_frames == 0 or not drops:
        return
    for drop in drops:
        s_sec = float(drop["start_sec"])
        e_sec = float(drop["end_sec"])
        if e_sec <= s_sec:
            continue
        span = e_sec - s_sec
        fd = min(DROP_FADE_DOWN_SEC, span * 0.25)
        fu = DROP_FADE_UP_SEC

        f_start = max(0, int(round(s_sec * sample_rate)))
        f_down_end = min(total_frames, max(f_start, int(round((s_sec + fd) * sample_rate))))
        f_silent_end = min(total_frames, max(f_down_end, int(round(e_sec * sample_rate))))
        f_up_end = min(total_frames, max(f_silent_end, int(round((e_sec + fu) * sample_rate))))

        down_len = f_down_end - f_start
        for i in range(down_len):
            u = (i + 1) / float(down_len)
            g = 0.5 * (1.0 + math.cos(math.pi * u))
            base = (f_start + i) * channels
            for c in range(channels):
                samples[base + c] *= g

        for f in range(f_down_end, f_silent_end):
            base = f * channels
            for c in range(channels):
                samples[base + c] = 0.0

        up_len = f_up_end - f_silent_end
        for i in range(up_len):
            u = (i + 1) / float(up_len)
            g = 0.5 * (1.0 - math.cos(math.pi * u))
            base = (f_silent_end + i) * channels
            for c in range(channels):
                samples[base + c] *= g


def apply_impact_accents_pcm(
    foley_full: array.array,
    foley_low: array.array,
    impacts: list[dict[str, Any]],
    sample_rate: int = DEFAULT_SR,
    channels: int = DEFAULT_CH,
) -> None:
    """Click-free cosine-enveloped low-end (+2..3 dB) + subtle transient boost on impact_frames."""
    total_frames = min(len(foley_full), len(foley_low)) // channels
    if total_frames == 0 or not impacts:
        return
    for imp in impacts:
        t0 = max(0.0, float(imp["time_sec"]))
        dur = float(imp.get("duration_sec", 0.0))
        if dur <= 0.0:
            continue
        t1 = t0 + dur
        boost_db = max(0.0, float(imp.get("boost_db", 2.5)))
        low_add = (10.0 ** (boost_db / 20.0)) - 1.0
        body_add = (10.0 ** ((boost_db * 0.25) / 20.0)) - 1.0

        f_start = max(0, int(round(t0 * sample_rate)))
        f_end = min(total_frames, int(round(t1 * sample_rate)))
        span_f = f_end - f_start
        if span_f <= 0:
            continue
        ramp_f = min(span_f // 3, max(1, int(round(IMPACT_RAMP_SEC * sample_rate))))

        for idx_f in range(span_f):
            if idx_f < ramp_f:
                env = 0.5 * (1.0 - math.cos(math.pi * (idx_f / float(ramp_f))))
            elif idx_f >= span_f - ramp_f:
                env = 0.5 * (1.0 - math.cos(math.pi * ((span_f - idx_f) / float(ramp_f))))
            else:
                env = 1.0
            base = (f_start + idx_f) * channels
            for c in range(channels):
                foley_full[base + c] = (
                    foley_full[base + c] * (1.0 + body_add * env)
                    + foley_low[base + c] * (low_add * env)
                )


def stem_peak_abs(samples: array.array) -> float:
    return max((abs(x) for x in samples), default=0.0)


# ==============================================================================
# 3. FFmpeg Loudness (True Two-Pass `loudnorm`) & Studio DSP
# ==============================================================================
def parse_loudnorm_json(stderr_text: str) -> dict[str, Any] | None:
    """Extract the final JSON summary printed by FFmpeg's `loudnorm=print_format=json`."""
    matches = list(re.finditer(r"\{[^{}]*\"input_i\"[^{}]*\}", stderr_text, re.S))
    if not matches:
        return None
    try:
        return json.loads(matches[-1].group(0))
    except json.JSONDecodeError:
        return None


def is_finite_loudness(val: Any) -> bool:
    try:
        return math.isfinite(float(val))
    except (TypeError, ValueError):
        return False


def run_two_pass_loudnorm(
    in_wav: Path,
    out_wav: Path,
    *,
    target_i: float,
    target_tp: float,
    target_lra: float = 11.0,
    sample_rate: int = DEFAULT_SR,
    channels: int = DEFAULT_CH,
    exact_dur_sec: float | None = None,
    pre_filters: list[str] | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Run true two-pass linear EBU R128 loudness normalization via FFmpeg (locking exact duration)."""
    pre = ",".join(pre_filters) + "," if pre_filters else ""
    post = (
        f",aresample={sample_rate},apad=whole_dur={exact_dur_sec:.4f},atrim=0:{exact_dur_sec:.4f},asetpts=PTS-STARTPTS"
        if exact_dur_sec is not None else f",aresample={sample_rate}"
    )
    pass1_filter = f"{pre}loudnorm=I={target_i:.2f}:TP={target_tp:.2f}:LRA={target_lra:.1f}:print_format=json"

    if dry_run:
        run_ffmpeg(["-i", str(in_wav), "-af", pass1_filter, "-f", "null", "-"], dry_run=True)
        run_ffmpeg(
            ["-i", str(in_wav), "-af", f"{pre}loudnorm=I={target_i:.2f}:TP={target_tp:.2f}:LRA={target_lra:.1f}{post}",
             "-ar", str(sample_rate), "-ac", str(channels), "-c:a", "pcm_f32le", str(out_wav)],
            dry_run=True,
        )
        return {"dry_run": True}

    res1 = run_ffmpeg(
        ["-loglevel", "info", "-i", str(in_wav), "-af", pass1_filter, "-f", "null", "-"],
        dry_run=False,
    )
    stats = parse_loudnorm_json(res1.stderr)
    if not stats or not is_finite_loudness(stats.get("input_i")):
        # Input is completely silent (-inf LUFS): apply pre_filters + exact-length lock safely
        chain = [*(pre_filters or []), post.lstrip(",")]
        run_ffmpeg(
            ["-loglevel", "error", "-i", str(in_wav), "-af", ",".join(chain),
             "-ar", str(sample_rate), "-ac", str(channels), "-c:a", "pcm_f32le", str(out_wav)]
        )
        return {"silent_bypass": True}

    required_ln_keys = ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")
    if not all(is_finite_loudness(stats.get(k)) for k in required_ln_keys):
        dyn_filter = f"{pre}loudnorm=I={target_i:.2f}:TP={target_tp:.2f}:LRA={target_lra:.1f}{post}"
        run_ffmpeg(
            ["-loglevel", "error", "-i", str(in_wav), "-af", dyn_filter,
             "-ar", str(sample_rate), "-ac", str(channels), "-c:a", "pcm_f32le", str(out_wav)]
        )
        return {"dynamic_fallback": True, **stats}

    pass2_filter = (
        f"{pre}loudnorm=I={target_i:.2f}:TP={target_tp:.2f}:LRA={target_lra:.1f}"
        f":measured_I={stats['input_i']}"
        f":measured_TP={stats['input_tp']}"
        f":measured_LRA={stats['input_lra']}"
        f":measured_thresh={stats['input_thresh']}"
        f":offset={stats['target_offset']}"
        f":linear=true:print_format=summary{post}"
    )
    run_ffmpeg([
        "-loglevel", "error",
        "-i", str(in_wav),
        "-af", pass2_filter,
        "-ar", str(sample_rate),
        "-ac", str(channels),
        "-c:a", "pcm_f32le",
        str(out_wav),
    ])
    return stats


def sidechain_ratio_for_duck_db(bgm_duck_db: float) -> float:
    """Calibrate sidechaincompress ratio for -16 LUFS speech over -34 dBFS threshold."""
    duck = abs(float(bgm_duck_db))
    denom = max(2.25, 18.0 - duck)
    return round(min(8.0, max(1.5, 18.0 / denom)), 2)


# ==============================================================================
# 4. Core Assembly Stages (Video Splice -> 3-Stem Audio -> Master Mux -> Shorts)
# ==============================================================================
def assemble_silent_video(
    plan: dict[str, Any],
    project_dir: Path,
    studio_root: Path,
    tmp_dir: Path,
    *,
    dry_run: bool = False,
) -> Path:
    timeline = plan.get("timeline", [])
    if not timeline:
        raise ValueError("edit_plan.timeline is empty; cannot assemble video.")

    width, height = parse_resolution(plan.get("resolution", "1920x1088"))
    fps = int(plan.get("fps", 24))
    seg_dir = tmp_dir / "video_segs"
    seg_dir.mkdir(parents=True, exist_ok=True)
    concat_entries: list[str] = []

    vf_norm = (
        f"fps={fps},"
        f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black,"
        f"setsar=1,format=yuv420p,setpts=PTS-STARTPTS"
    )

    seg_counter = 0
    for item in timeline:
        sid = safe_token(item["shot_id"], f"S{seg_counter:02d}")
        for seg_idx, seg in enumerate(item["video_segments"]):
            src = resolve_media_path(seg["file"], project_dir, studio_root)
            in_sec = float(seg["in_sec"])
            out_sec = float(seg["out_sec"])
            dur = round(out_sec - in_sec, 4)
            if dur <= 0.0:
                raise ValueError(f"{sid} segment {seg_idx}: invalid trim [{in_sec}, {out_sec}]")

            seg_out = seg_dir / f"seg_{seg_counter:04d}_{sid}_{seg_idx}.mp4"
            seg_counter += 1
            # Accurate frame trim + strict `-an` (discard MiniMax H3 32 kHz audio)
            run_ffmpeg(
                [
                    "-loglevel", "error",
                    "-i", str(src),
                    "-ss", f"{in_sec:.4f}",
                    "-t", f"{dur:.4f}",
                    "-an",
                    "-vf", vf_norm,
                    "-c:v", "libx264",
                    "-crf", "16",
                    "-preset", "veryfast",
                    "-pix_fmt", "yuv420p",
                    "-video_track_timescale", str(fps * 1000),
                    str(seg_out),
                ],
                dry_run=dry_run,
            )
            escaped = str(seg_out.resolve()).replace("'", "'\\''")
            concat_entries.append(f"file '{escaped}'")

    concat_list = tmp_dir / "concat_video.txt"
    concat_list.write_text("\n".join(concat_entries) + "\n", encoding="utf-8")
    silent_video = tmp_dir / "video_master_silent.mp4"
    run_ffmpeg(
        [
            "-loglevel", "error",
            "-f", "concat", "-safe", "0",
            "-i", str(concat_list),
            "-c:v", "copy",
            "-an",
            str(silent_video),
        ],
        dry_run=dry_run,
    )
    return silent_video


def build_3stem_audio_master(
    plan: dict[str, Any],
    project_dir: Path,
    studio_root: Path,
    tmp_dir: Path,
    *,
    dry_run: bool = False,
) -> tuple[Path, dict[str, Any]]:
    am = plan["audio_mastering"]
    if am.get("discard_video_audio") is not True:
        raise ValueError("AGENTS.md invariant violation: audio_mastering.discard_video_audio must be true")

    sr = int(am.get("sample_rate_hz", DEFAULT_SR))
    ch = int(am.get("channels", DEFAULT_CH))
    hpf_hz = int(am.get("dialogue_hpf_hz", 80))
    dlg_lufs = float(am.get("dialogue_target_lufs", -16.0))
    foley_db = float(am.get("foley_gain_db", -8.0))
    bgm_duck_db = float(am.get("bgm_duck_db", -10.0))
    final_lufs = float(am.get("final_target_lufs", -14.0))
    true_peak = float(am.get("true_peak_dbtp", -1.0))
    tot_dur = float(plan["total_duration_sec"])
    total_frames = max(1, int(round(tot_dur * sr)))

    dlg_raw_wav = tmp_dir / "stem1_dialogue_raw.wav"
    dlg_clean_wav = tmp_dir / "stem1_dialogue_clean.wav"
    foley_raw_wav = tmp_dir / "stem2_foley_raw.wav"
    foley_proc_wav = tmp_dir / "stem2_foley_proc.wav"
    bgm_trim_wav = tmp_dir / "stem3_bgm_trim.wav"
    bgm_leveled_wav = tmp_dir / "stem3_bgm_leveled.wav"
    bgm_ducked_wav = tmp_dir / "stem3_bgm_ducked.wav"
    bgm_final_wav = tmp_dir / "stem3_bgm_final.wav"
    mix_pre_wav = tmp_dir / "mix_3stem_pre_master.wav"
    master_wav = tmp_dir / "master_audio_48k.wav"

    # --- 2A. Assemble sample-locked Dialogue & Foley beds (with actual-length anti-click fades) ---
    if not dry_run:
        dlg_bed = array.array("f", [0.0]) * (total_frames * ch)
        foley_bed = array.array("f", [0.0]) * (total_frames * ch)

        for item in plan["timeline"]:
            g_start = float(item["global_start_sec"])
            g_end = float(item["global_end_sec"])
            shot_len = max(0.01, g_end - g_start)
            trim_in = float(item.get("audio_trim_in_sec", 0.0))
            jl = max(0.0, float(item.get("jl_overlap_sec", 0.0)))

            if item.get("dialogue_wav"):
                d_path = resolve_media_path(item["dialogue_wav"], project_dir, studio_root)
                d_pcm = decode_audio_to_f32(
                    d_path,
                    sample_rate=sr,
                    channels=ch,
                    start_sec=trim_in,
                    duration_sec=shot_len,
                    fade_in_sec=EDGE_FADE_SEC,
                    fade_out_sec=EDGE_FADE_SEC,
                )
                mix_into_bed(dlg_bed, d_pcm, int(round(g_start * sr)), ch)

            if item.get("foley_wav"):
                f_path = resolve_media_path(item["foley_wav"], project_dir, studio_root)
                if trim_in == 0.0 and jl > 0.0:
                    j_shift = min(jl * 0.5, g_start)
                    pre_pad = 0.0
                    f_start_src = 0.0
                    f_place_sec = g_start - j_shift
                else:
                    pre_pad = min(jl, trim_in, g_start)
                    f_start_src = trim_in - pre_pad
                    f_place_sec = g_start - pre_pad
                post_pad = min(jl, max(0.0, tot_dur - g_end))
                f_dur = shot_len + pre_pad + post_pad
                f_pcm = decode_audio_to_f32(
                    f_path,
                    sample_rate=sr,
                    channels=ch,
                    start_sec=f_start_src,
                    duration_sec=f_dur,
                    fade_in_sec=max(EDGE_FADE_SEC, pre_pad),
                    fade_out_sec=max(EDGE_FADE_SEC, post_pad),
                )
                mix_into_bed(foley_bed, f_pcm, int(round(f_place_sec * sr)), ch)

        has_dialogue_signal = stem_peak_abs(dlg_bed) > 1e-5
        write_wav_f32(dlg_raw_wav, dlg_bed, sr, ch)
        write_wav_f32(foley_raw_wav, foley_bed, sr, ch)
    else:
        has_dialogue_signal = True

    # --- 2B. Process Stem 1: Dialogue (80 Hz HPF + two-pass -16 LUFS, exact duration) ---
    dlg_stats = run_two_pass_loudnorm(
        dlg_raw_wav,
        dlg_clean_wav,
        target_i=dlg_lufs,
        target_tp=-1.5,
        sample_rate=sr,
        channels=ch,
        exact_dur_sec=tot_dur,
        pre_filters=[f"highpass=f={hpf_hz}"],
        dry_run=dry_run,
    )

    # --- 2C. Process Stem 2: Foley (-6..-10 dB base + click-free cosine low-end impact_frames) ---
    impacts = plan.get("impact_frames", [])
    if impacts and not dry_run:
        foley_base_pcm = decode_audio_to_f32(
            foley_raw_wav, sample_rate=sr, channels=ch,
            start_sec=0.0, duration_sec=tot_dur, fade_in_sec=0.0, fade_out_sec=0.0,
            extra_filters=[f"volume={foley_db:.2f}dB"],
        )
        foley_low_pcm = decode_audio_to_f32(
            foley_raw_wav, sample_rate=sr, channels=ch,
            start_sec=0.0, duration_sec=tot_dur, fade_in_sec=0.0, fade_out_sec=0.0,
            extra_filters=[f"volume={foley_db:.2f}dB", "lowpass=f=160:poles=2"],
        )
        apply_impact_accents_pcm(foley_base_pcm, foley_low_pcm, impacts, sr, ch)
        write_wav_f32(foley_proc_wav, foley_base_pcm, sr, ch)
    else:
        run_ffmpeg(
            [
                "-loglevel", "error",
                "-i", str(foley_raw_wav),
                "-af", f"volume={foley_db:.2f}dB,apad=whole_dur={tot_dur:.4f},atrim=0:{tot_dur:.4f},asetpts=PTS-STARTPTS",
                "-ar", str(sr), "-ac", str(ch),
                "-c:a", "pcm_f32le",
                str(foley_proc_wav),
            ],
            dry_run=dry_run,
        )

    # --- 2D. Process Stem 3: Continuous BGM -> -22 LUFS Base -> Sidechain Duck -> Cosine Punchline Drops ---
    bgm_stats: dict[str, Any] = {}
    if am.get("bgm_wav"):
        bgm_src = resolve_media_path(am["bgm_wav"], project_dir, studio_root)
        fade_out_d = min(0.80, tot_dur * 0.15)
        fade_out_st = max(0.0, tot_dur - fade_out_d)
        bgm_prep_af = (
            f"aresample={sr},"
            f"apad=whole_dur={tot_dur:.4f},"
            f"atrim=0:{tot_dur:.4f},"
            f"asetpts=PTS-STARTPTS,"
            f"afade=t=in:st=0:d=0.15:curve=hsin,"
            f"afade=t=out:st={fade_out_st:.4f}:d={fade_out_d:.4f}:curve=hsin"
        )
        run_ffmpeg(
            [
                "-loglevel", "error",
                "-stream_loop", "-1",
                "-i", str(bgm_src),
                "-t", f"{tot_dur + 0.5:.4f}",
                "-vn",
                "-af", bgm_prep_af,
                "-ar", str(sr), "-ac", str(ch),
                "-c:a", "pcm_f32le",
                str(bgm_trim_wav),
            ],
            dry_run=dry_run,
        )

        # Normalize continuous BGM to a consistent -22 LUFS bed before sidechain ducking
        bgm_stats = run_two_pass_loudnorm(
            bgm_trim_wav,
            bgm_leveled_wav,
            target_i=BGM_BASE_LUFS,
            target_tp=-2.0,
            sample_rate=sr,
            channels=ch,
            exact_dur_sec=tot_dur,
            dry_run=dry_run,
        )

        if has_dialogue_signal:
            ratio = sidechain_ratio_for_duck_db(bgm_duck_db)
            sc_filter = (
                f"[0:a][1:a]sidechaincompress="
                f"threshold=0.02:ratio={ratio:.2f}:attack=15:release=250:knee=4:makeup=1,"
                f"apad=whole_dur={tot_dur:.4f},atrim=0:{tot_dur:.4f},asetpts=PTS-STARTPTS[bgm_sc]"
            )
            run_ffmpeg(
                [
                    "-loglevel", "error",
                    "-i", str(bgm_leveled_wav),
                    "-i", str(dlg_clean_wav),
                    "-filter_complex", sc_filter,
                    "-map", "[bgm_sc]",
                    "-ar", str(sr), "-ac", str(ch),
                    "-c:a", "pcm_f32le",
                    str(bgm_ducked_wav),
                ],
                dry_run=dry_run,
            )
        elif not dry_run:
            shutil.copyfile(bgm_leveled_wav, bgm_ducked_wav)

        drops = plan.get("punchline_drops", [])
        if drops and not dry_run:
            bgm_pcm = decode_audio_to_f32(
                bgm_ducked_wav, sample_rate=sr, channels=ch,
                start_sec=0.0, duration_sec=tot_dur, fade_in_sec=0.0, fade_out_sec=0.0,
            )
            apply_punchline_drops_pcm(bgm_pcm, drops, sr, ch)
            write_wav_f32(bgm_final_wav, bgm_pcm, sr, ch)
        elif not dry_run:
            shutil.copyfile(bgm_ducked_wav, bgm_final_wav)
    else:
        if not dry_run:
            write_wav_f32(bgm_final_wav, array.array("f", [0.0]) * (total_frames * ch), sr, ch)

    # --- 2E. Unattenuated 3-Stem Sum + Broadcast Two-Pass Loudness Master (-14 LUFS / -1 dBTP) ---
    run_ffmpeg(
        [
            "-loglevel", "error",
            "-i", str(dlg_clean_wav),
            "-i", str(foley_proc_wav),
            "-i", str(bgm_final_wav),
            "-filter_complex",
            f"[0:a][1:a][2:a]amix=inputs=3:duration=first:normalize=0,apad=whole_dur={tot_dur:.4f},atrim=0:{tot_dur:.4f},asetpts=PTS-STARTPTS[mix]",
            "-map", "[mix]",
            "-ar", str(sr), "-ac", str(ch),
            "-c:a", "pcm_f32le",
            str(mix_pre_wav),
        ],
        dry_run=dry_run,
    )

    master_stats = run_two_pass_loudnorm(
        mix_pre_wav,
        master_wav,
        target_i=final_lufs,
        target_tp=true_peak,
        sample_rate=sr,
        channels=ch,
        exact_dur_sec=tot_dur,
        dry_run=dry_run,
    )
    return master_wav, {
        "dialogue_loudnorm": dlg_stats,
        "bgm_loudnorm": bgm_stats,
        "master_loudnorm": master_stats,
    }


def mux_final_master(
    silent_video: Path,
    master_audio_wav: Path,
    out_mp4: Path,
    *,
    sample_rate: int = DEFAULT_SR,
    channels: int = DEFAULT_CH,
    dry_run: bool = False,
) -> None:
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    run_ffmpeg(
        [
            "-loglevel", "error",
            "-i", str(silent_video),
            "-i", str(master_audio_wav),
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "192k",
            "-ar", str(sample_rate),
            "-ac", str(channels),
            "-shortest",
            "-movflags", "+faststart",
            str(out_mp4),
        ],
        dry_run=dry_run,
    )


def compute_vertical_crop_rect(src_w: int, src_h: int, crop_focus: str) -> tuple[int, int, int, int]:
    """Compute exact even 9:16 crop rectangle `(crop_w, crop_h, crop_x, crop_y)` for `crop_focus`."""
    crop_h = src_h & ~1
    crop_w = min(src_w, int(round(crop_h * 9.0 / 16.0))) & ~1
    crop_w = max(2, crop_w)
    if crop_focus == "left":
        crop_x = 0
    elif crop_focus == "right":
        crop_x = max(0, src_w - crop_w)
    else:
        crop_x = max(0, (src_w - crop_w) // 2)
    return crop_w, crop_h, crop_x, 0


def export_vertical_shorts(
    master_mp4: Path,
    plan: dict[str, Any],
    yt_pkg: dict[str, Any],
    *,
    dry_run: bool = False,
) -> list[dict[str, Any]]:
    shorts = yt_pkg.get("shorts", [])
    if not shorts:
        return []

    src_w, src_h = parse_resolution(plan.get("resolution", "1920x1088"))
    fps = int(plan.get("fps", 24))
    sr = int(plan["audio_mastering"].get("sample_rate_hz", DEFAULT_SR))
    ch = int(plan["audio_mastering"].get("channels", DEFAULT_CH))
    tot_dur = float(plan["total_duration_sec"])
    slug = safe_token(str(plan.get("project_slug", "film")), "film")

    shorts_dir = master_mp4.parent / "shorts"
    shorts_dir.mkdir(parents=True, exist_ok=True)
    exported: list[dict[str, Any]] = []

    for idx, sh in enumerate(shorts, 1):
        sid = safe_token(str(sh.get("short_id", f"SHORT_{idx:02d}")), f"SHORT_{idx:02d}")
        s_sec = max(0.0, float(sh["start_sec"]))
        e_sec = float(sh["end_sec"])
        if s_sec >= tot_dur:
            print(f"[WARN] Skipping {sid}: start_sec ({s_sec}s) >= total_duration_sec ({tot_dur}s).")
            continue
        if e_sec > tot_dur:
            print(f"[WARN] Clamping {sid} end_sec from {e_sec}s to master duration {tot_dur}s.")
            e_sec = tot_dur
        dur = round(e_sec - s_sec, 3)
        if dur <= 0.1:
            print(f"[WARN] Skipping {sid}: non-positive duration ({dur}s).")
            continue

        focus = str(sh.get("crop_focus", "center"))
        if focus not in ("center", "left", "right"):
            focus = "center"
        cw, ch_px, cx, cy = compute_vertical_crop_rect(src_w, src_h, focus)
        vf = f"crop={cw}:{ch_px}:{cx}:{cy},scale=1080:1920:flags=lanczos,fps={fps},setsar=1,format=yuv420p,setpts=PTS-STARTPTS"

        out_short = shorts_dir / f"{slug}_{sid}.mp4"
        run_ffmpeg(
            [
                "-loglevel", "error",
                "-i", str(master_mp4),
                "-ss", f"{s_sec:.3f}",
                "-t", f"{dur:.3f}",
                "-vf", vf,
                "-af", "asetpts=PTS-STARTPTS",
                "-c:v", "libx264",
                "-crf", "17",
                "-preset", "veryfast",
                "-pix_fmt", "yuv420p",
                "-c:a", "aac",
                "-b:a", "192k",
                "-ar", str(sr),
                "-ac", str(ch),
                "-avoid_negative_ts", "make_zero",
                "-movflags", "+faststart",
                str(out_short),
            ],
            dry_run=dry_run,
        )
        exported.append({
            "short_id": sid,
            "file": str(out_short.name),
            "start_sec": s_sec,
            "end_sec": e_sec,
            "duration_sec": dur,
            "crop_focus": focus,
            "resolution": "1080x1920",
            "new_hook_line": sh.get("new_hook_line", ""),
            "loop_point_sec": sh.get("loop_point_sec"),
        })

    if exported:
        write_json(shorts_dir / "shorts_manifest.json", {"project_slug": slug, "shorts": exported})
    return exported


# ==============================================================================
# 5. CLI Entrypoint
# ==============================================================================
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="assemble_3stem.py",
        description="Deterministic 3-stem 48 kHz studio audio master & vertical Shorts assembler",
    )
    p.add_argument("--plan", required=True, help="Path to 05_final_cut/edit_plan.json")
    p.add_argument("--shorts", default=None, help="Optional path to 05_final_cut/youtube_package.json")
    p.add_argument("--out", required=True, help="Output master MP4 path (e.g., 05_final_cut/{slug}_master.mp4)")
    p.add_argument("--project-dir", default=None, help="Override project root (defaults to parent of 05_final_cut/)")
    p.add_argument("--studio-root", default=None, help="Override studio root for fallback assets")
    p.add_argument("--skip-shorts", action="store_true", help="Skip 9:16 vertical Shorts cutting")
    p.add_argument("--keep-temp", action="store_true", help="Retain intermediate stems and concat list")
    p.add_argument("--dry-run", action="store_true", help="Print planned ffmpeg commands without executing")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    ensure_ffmpeg_available(args.dry_run)

    plan_path = Path(args.plan).resolve()
    out_mp4 = Path(args.out).resolve()
    project_dir = Path(args.project_dir).resolve() if args.project_dir else plan_path.parent.parent
    studio_root = Path(args.studio_root).resolve() if args.studio_root else STUDIO_ROOT

    plan = read_json(plan_path)
    yt_pkg = read_json(Path(args.shorts).resolve()) if (args.shorts and not args.skip_shorts) else None

    tmp_dir = Path(tempfile.mkdtemp(prefix="assemble_3stem_"))
    try:
        print(f"[STEP 1/4] Splicing multi-take silent video ({len(plan.get('timeline', []))} shots, -an)...")
        silent_video = assemble_silent_video(plan, project_dir, studio_root, tmp_dir, dry_run=args.dry_run)

        print("[STEP 2/4] Mastering 3-stem 48 kHz stereo audio (Dialogue -16 LUFS / Foley / Ducked BGM -> -14 LUFS)...")
        master_wav, audio_report = build_3stem_audio_master(plan, project_dir, studio_root, tmp_dir, dry_run=args.dry_run)

        print(f"[STEP 3/4] Muxing final master -> {out_mp4.name}...")
        am = plan["audio_mastering"]
        mux_final_master(
            silent_video,
            master_wav,
            out_mp4,
            sample_rate=int(am.get("sample_rate_hz", DEFAULT_SR)),
            channels=int(am.get("channels", DEFAULT_CH)),
            dry_run=args.dry_run,
        )

        shorts_out: list[dict[str, Any]] = []
        if yt_pkg and yt_pkg.get("shorts"):
            print(f"[STEP 4/4] Exporting {len(yt_pkg['shorts'])} vertical 9:16 YouTube Short(s)...")
            shorts_out = export_vertical_shorts(out_mp4, plan, yt_pkg, dry_run=args.dry_run)
        else:
            print("[STEP 4/4] No Shorts requested; skipping vertical export.")

        report_path = out_mp4.parent / "mastering_report.json"
        write_json(
            report_path,
            {
                "project_slug": plan.get("project_slug"),
                "genre": plan.get("genre"),
                "master_mp4": out_mp4.name,
                "resolution": plan.get("resolution"),
                "fps": plan.get("fps"),
                "total_duration_sec": plan.get("total_duration_sec"),
                "audio_report": audio_report,
                "shorts_exported": shorts_out,
            },
        )
        print(f"[OK] Master complete: {out_mp4} (report: {report_path.name})")
        if args.keep_temp:
            print(f"[INFO] Intermediate workspace preserved at: {tmp_dir}")
        return 0
    finally:
        if not args.keep_temp:
            shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
