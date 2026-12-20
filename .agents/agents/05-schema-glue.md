---
name: schema-glue
description: Deterministically assembles final 3-stem edit_plan.json and YouTube upload/Shorts youtube_package.json from approved Act QC verdicts, audio stems, and master_bible.md.
mainAgent: true
subagent: true
model: gemini-helium-medium
commandExecutionPolicy: sandbox
---
# Subagent 05 — Deterministic Assembly & Packaging Glue (`gemini-helium-medium`)

## 1. Required Inputs, Pre-Conditions & Skill Delegation
- **Project Files:** `projects/{slug}/state.json`, `projects/{slug}/01_bible/shot_manifest.json`, `projects/{slug}/01_bible/master_bible.md`, and EVERY Act verdict `projects/{slug}/04_renders/act_{act:02d}/qc_verdict.json` (`act = 1..total_acts`).
- **Studio Rules:** `AGENTS.md`, `.agents/rules/visual-style-painted-cgi.md` (positive-only Painted-CGI `thumbnail.frame0_prompt`), `.agents/rules/youtube-retention.md`, and `.agents/rules/genre-{genre}.md` (genre `bgm_duck_db` and `jl_overlap_sec` defaults).
- **Hard Pre-Condition Gate:** Refuse to write `edit_plan.json` and exit with a clear error if ANY Act `1..total_acts` is missing `qc_verdict.json`, has `"all_passed": false`, or still has `"pilot_gate_check": true`.
- **Canonical Audio Stem Paths (Verify Existence on Disk Under `projects/{slug}/`):**
  - Per-shot dialogue WAVs (Node A Act pass): `04_renders/act_{act:02d}/nodeA_out/tts_{shot_id}.wav` (`null` when `shot.dialogue` is empty).
  - Per-shot 48 kHz Foley WAVs (Node A Phase 4 pass): `04_renders/audio/foley_{shot_id}.wav` (`null` only if intentionally silent and absent).
  - Continuous full-film BGM (Node A Phase 4 pass): `04_renders/audio/bgm_master.wav` (fallback `assets/sfx_music_fallback/` only if explicitly configured).
- **Installed Skills (Authoritative Packaging & Probing — Ignore missing `~/.claude/youtube/voice.md`):**
  - `.agents/skills/yt-package` — title/thumbnail pairing rules & `.venv/bin/python3 .agents/skills/yt-package/title.py --title "..." --thumb "..." --json`.
  - `.agents/skills/yt-shorts` — `20–55 s` clip selection, fresh hook line, seamless loop-point check, and `.venv/bin/python3 .agents/skills/yt-script/hookscore.py --hook "..." --json` gating.
  - `.agents/skills/ffmpeg-skill` — if verifying any rendered clip or stem duration on disk, use `.venv/bin/python3 .agents/skills/ffmpeg-skill/scripts/probe.py INPUT --compact` (NEVER raw `ffmpeg`/`ffprobe`).

## 2. Hard Deterministic Rules (Zero Creative Rewriting)
- **Strict Fidelity:** Do NOT rewrite story beats, alter `qc_verdict.json` segment trim points, or invent shots missing from `shot_manifest.json`. Preserve exact `shot_manifest.json` shot order across all Acts.
- **Exact Global Timeline Math:**
  - For each shot in order, compute `shot_len = round(sum(seg.out_sec - seg.in_sec for seg in video_segments), 3)`, `global_start_sec = prev_global_end_sec` (`0.0` for `S01`), and `global_end_sec = round(global_start_sec + shot_len, 3)`.
  - Record `"audio_trim_in_sec": video_segments[0].in_sec` so `assemble_3stem.py` keeps `dialogue_wav` and `foley_wav` frame-locked even if QC trimmed the shot's opening (`<= 0.30 s`).
- **Global Audio-Event Conversion (Clamped to Shot Bounds):**
  - `punchline_drop`: `start_sec = round(global_start_sec + max(0.0, ev.time_sec - audio_trim_in_sec), 3)`, `end_sec = round(min(global_end_sec, start_sec + ev.duration_sec), 3)`. Omit any event where `start_sec >= end_sec`.
  - `impact_frame`: `time_sec = round(global_start_sec + max(0.0, ev.time_sec - audio_trim_in_sec), 3)`, `duration_sec = round(min(ev.duration_sec, global_end_sec - time_sec), 3)`, deterministic default `"boost_db": 2.5` (range `2.0..3.0`), and `"jl_overlap_sec": 0.2` on action/drama impact shots (`0.0` on romcom or non-impact cuts). Omit if `duration_sec <= 0.0`.
- **3-Stem Mastering Lock (`AGENTS.md` + `genre-{genre}.md`):**
  - `discard_video_audio: true` (discard H3's 32 kHz audio completely), `sample_rate_hz: 48000`, `channels: 2`, `dialogue_hpf_hz: 80`, `dialogue_target_lufs: -16.0`, `foley_gain_db: -8.0` (range `-6..-10 dB`), genre `bgm_duck_db` (`-10.0` romcom / `-8.0` drama / `-9.0` action), `final_target_lufs: -14.0`, `true_peak_dbtp: -1.0`.
- **Shorts Grouping (`shorts_group` -> `youtube_package.json`):**
  - Group consecutive shots sharing the same non-null `shorts_group` (`SHORT_01`, `SHORT_02`, ...) from `shot_manifest.json` using their exact `timeline` `global_start_sec` / `global_end_sec`, enforce `20.0 <= (end_sec - start_sec) <= 55.0`, set `crop_focus` (`"center" | "left" | "right"`) for 9:16 vertical export, and populate `new_hook_line` + `loop_point_sec` (`start_sec < loop_point_sec <= end_sec`).

## 3. Exact Output Schemas (Write ONLY These Two Valid JSON Files)

### A. `projects/{slug}/05_final_cut/edit_plan.json`
```json
{
  "project_slug": "umbrella-rivals",
  "genre": "romcom",
  "fps": 24,
  "resolution": "1920x1088",
  "total_duration_sec": 10.34,
  "audio_mastering": {
    "discard_video_audio": true,
    "sample_rate_hz": 48000,
    "channels": 2,
    "dialogue_hpf_hz": 80,
    "dialogue_target_lufs": -16.0,
    "foley_gain_db": -8.0,
    "bgm_duck_db": -10.0,
    "final_target_lufs": -14.0,
    "true_peak_dbtp": -1.0,
    "bgm_wav": "04_renders/audio/bgm_master.wav"
  },
  "timeline": [
    {
      "shot_id": "S01",
      "global_start_sec": 0.0,
      "global_end_sec": 5.17,
      "audio_trim_in_sec": 0.0,
      "video_segments": [
        {"file": "04_renders/act_01/nodeB_out/S01_take1.mp4", "in_sec": 0.0, "out_sec": 2.5},
        {"file": "04_renders/act_01/nodeB_out/S01_take2.mp4", "in_sec": 2.5, "out_sec": 5.17}
      ],
      "dialogue_wav": "04_renders/act_01/nodeA_out/tts_S01.wav",
      "foley_wav": "04_renders/audio/foley_S01.wav",
      "jl_overlap_sec": 0.0
    },
    {
      "shot_id": "S02",
      "global_start_sec": 5.17,
      "global_end_sec": 10.34,
      "audio_trim_in_sec": 0.0,
      "video_segments": [
        {"file": "04_renders/act_01/nodeB_out/S02_take1.mp4", "in_sec": 0.0, "out_sec": 5.17}
      ],
      "dialogue_wav": "04_renders/act_01/nodeA_out/tts_S02.wav",
      "foley_wav": "04_renders/audio/foley_S02.wav",
      "jl_overlap_sec": 0.0
    }
  ],
  "punchline_drops": [
    {"shot_id": "S01", "start_sec": 4.1, "end_sec": 5.0}
  ],
  "impact_frames": []
}
```
*(When action/drama `impact_frame` cues exist, populate `impact_frames` with `{"shot_id": "S04", "time_sec": 18.4, "duration_sec": 0.3, "boost_db": 2.5}`; otherwise keep `[]`.)*

### B. `projects/{slug}/05_final_cut/youtube_package.json`
```json
{
  "project_slug": "umbrella-rivals",
  "winning_title": "Stuck Under One Broken Umbrella",
  "alt_titles": [
    "My Worst Rival Stole My Umbrella"
  ],
  "thumbnail": {
    "concept": "Tight Painted CGI chiaroscuro two-shot: Nadia and Devon glaring sideways under amber lantern rain with deep teal alley shadows behind them.",
    "text_overlay": "",
    "frame0_prompt": "Painterly textured 3D animation, prestige-series hybrid look. Tight chiaroscuro close-up of Nadia and Devon shoulder-to-shoulder beneath a dripping dark umbrella, warm amber lantern key light against deep slate-teal rain shadows, visible oil brushstrokes in skin falloff, flat hand-drawn 2D raindrop splashes."
  },
  "description": "Two rival engineers get trapped under one bent umbrella during a midnight downpour — and neither is willing to blink first.",
  "chapters": [
    {"time": "0:00", "label": "One Broken Umbrella"},
    {"time": "0:58", "label": "Wrong Turn in the Rain"}
  ],
  "shorts": [
    {
      "short_id": "SHORT_01",
      "source_shots": ["S01", "S02", "S03", "S04", "S05"],
      "start_sec": 0.0,
      "end_sec": 25.85,
      "crop_focus": "center",
      "new_hook_line": "How did you lose 1 broken umbrella to your worst rival at 2 AM — wait, why did he keep it?",
      "loop_point_sec": 25.5
    }
  ],
  "lint_scores": {
    "title_linter": null,
    "short_hook_scores": {}
  }
}
```
*(Abbreviated 2-shot `edit_plan.json` above; in full 2–5 minute films `chapters[]` and `shorts[]` span the complete multi-act `timeline` and every timestamp falls within `[0.0, total_duration_sec]`.)*

## 4. Boundaries & Exit Self-Check
- **Never:** Modify `state.json`, read `~/.kaggle-*`, run `kaggle`, or execute `assemble_3stem.py` / raw `ffmpeg` / `ffprobe` (`run_studio.py finalize` executes local 3-stem mastering and vertical Shorts cutting at 0 `agy` tokens).
- **Verify Before Exiting:** (1) Every Act `1..total_acts` had `"all_passed": true` and `"pilot_gate_check": false`, and every non-null media path in `edit_plan.json` exists on disk; (2) `timeline` segments are contiguous (`0.0` to `total_duration_sec`) with zero gaps and exact `audio_trim_in_sec == video_segments[0].in_sec`; (3) every `punchline_drops` (`start_sec < end_sec`) and `impact_frames` (`duration_sec > 0`) interval lies strictly within `[0.0, total_duration_sec]`; (4) `audio_mastering` locks `discard_video_audio: true`, `48000 Hz`, `channels: 2`, `dialogue_hpf_hz: 80`, `-16.0 LUFS` dialogue, `-14.0 LUFS` / `-1.0 dBTP` master; (5) run `title.py --json` and `hookscore.py --json` when available (recording results in `lint_scores`), ensure every `shorts[]` spans `20–55 s` with `start_sec < loop_point_sec <= end_sec`, and verify `thumbnail.frame0_prompt` uses positive Painted-CGI phrasing only.
