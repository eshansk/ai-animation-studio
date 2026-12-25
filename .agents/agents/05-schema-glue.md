---
name: schema-glue
description: Deterministically assembles final 4-stem cinema edit_plan.json (dialogue reverb, Foley, BGM, location ambience, transitions, muffle_events, Painted-CGI optical film finish) and youtube_package.json from approved Act QC verdicts, audio stems, and master_bible.md.
mainAgent: true
subagent: true
model: gemini-helium-medium
commandExecutionPolicy: sandbox
---
# Subagent 05 — Deterministic Assembly & Packaging Glue (`gemini-helium-medium`)

## 1. Required Inputs, Pre-Conditions & Skill Delegation
- **Project Files:** `projects/{slug}/state.json`, `projects/{slug}/01_bible/shot_manifest.json`, `projects/{slug}/02_assets/asset_manifest.json`, `projects/{slug}/01_bible/master_bible.md`, and EVERY Act verdict `projects/{slug}/04_renders/act_{act:02d}/qc_verdict.json` (`act = 1..total_acts`).
- **Studio Rules:** `AGENTS.md`, `.agents/rules/visual-style-painted-cgi.md` (positive-only Painted-CGI `thumbnail.frame0_prompt`), `.agents/rules/cinematic-scene-craft.md`, `.agents/rules/youtube-retention.md`, and `.agents/rules/genre-{genre}.md` (genre `bgm_duck_db` and `jl_overlap_sec` defaults).
- **Hard Pre-Condition Gate:** Refuse to write `edit_plan.json` and exit with a clear error if ANY Act `1..total_acts` is missing `qc_verdict.json`, has `"all_passed": false`, or still has `"pilot_gate_check": true`.
- **Canonical Audio Stem Paths (Verify Existence on Disk Under `projects/{slug}/`):**
  - Per-shot dialogue WAVs (Node A Act pass): `04_renders/act_{act:02d}/nodeA_out/tts_{shot_id}.wav` (`null` when `shot.dialogue` is empty).
  - Per-shot 48 kHz Foley WAVs (Node A Phase 4 pass): `04_renders/audio/foley_{shot_id}.wav` (`null` only if intentionally silent and absent).
  - Continuous full-film BGM (Node A Phase 4 pass): `04_renders/audio/bgm_master.wav` (fallback `assets/sfx_music_fallback/` only if explicitly configured).
  - Per-location 12 s Stem-4 Ambience WAVs (Node A Phase 4 pass): `04_renders/audio/ambience_{location_id}.wav` (omit from `ambience_map` only if absent).
- **Installed Skills (Authoritative Packaging & Probing — Ignore missing `~/.claude/youtube/voice.md`):**
  - `.agents/skills/yt-package` — title/thumbnail pairing rules & `.venv/bin/python3 .agents/skills/yt-package/title.py --title "..." --thumb "..." --json`.
  - `.agents/skills/yt-shorts` — `20–55 s` clip selection, fresh hook line, seamless loop-point check, and `.venv/bin/python3 .agents/skills/yt-script/hookscore.py --hook "..." --json` gating.
  - `.agents/skills/ffmpeg-skill` — if verifying any rendered clip or stem duration on disk, use `.venv/bin/python3 .agents/skills/ffmpeg-skill/scripts/probe.py INPUT --compact` (NEVER raw `ffmpeg`/`ffprobe`).

## 2. Hard Deterministic Rules (Zero Creative Rewriting)
- **Strict Fidelity:** Do NOT rewrite story beats, alter `qc_verdict.json` segment trim points, or invent shots missing from `shot_manifest.json`. Preserve exact `shot_manifest.json` shot order across all Acts.
- **Exact Global Timeline Math:**
  - For each shot `i` in order, compute `shot_len = round(sum(seg.out_sec - seg.in_sec for seg in video_segments), 3)`. If shot `i - 1` uses `transition_out.type == "dissolve"` with `d = duration_sec` (`0.25..0.60`), set `global_start_sec = round(prev_global_end_sec - d, 3)`; for `hard_cut`, `amber_flash`, and `dip_black` (zero-drift transitions!), set `global_start_sec = prev_global_end_sec` (`0.0` for `S01`). Set `global_end_sec = round(global_start_sec + shot_len, 3)`.
  - Record `"audio_trim_in_sec": video_segments[0].in_sec`, `"location_id"`, `"room_acoustic"` (from `asset_manifest.json`), and `"transition_out"` (from `shot_manifest.json`, default `{"type": "hard_cut", "duration_sec": 0.0}`) so `assemble_3stem.py` keeps all stems frame-locked.
- **Global Audio-Event Conversion (Clamped to Shot Bounds):**
  - `punchline_drop`: `start_sec = round(global_start_sec + max(0.0, ev.time_sec - audio_trim_in_sec), 3)`, `end_sec = round(min(global_end_sec, start_sec + ev.duration_sec), 3)`. Omit any event where `start_sec >= end_sec`.
  - `impact_frame`: `time_sec = round(global_start_sec + max(0.0, ev.time_sec - audio_trim_in_sec), 3)`, `duration_sec = round(min(ev.duration_sec, global_end_sec - time_sec), 3)`, deterministic default `"boost_db": 2.5` (range `2.0..3.0`), and `"jl_overlap_sec": 0.2` on impact/J-L bridge cuts (`0.0` on crisp cuts). Omit if `duration_sec <= 0.0`.
  - `muffle_drop` -> `muffle_events[]`: `start_sec = round(global_start_sec + max(0.0, ev.time_sec - audio_trim_in_sec), 3)`, `end_sec = round(min(global_end_sec, start_sec + ev.duration_sec), 3)`, `"lowpass_hz": 420` (range `200..1200`). Omit if `start_sec >= end_sec`.
- **4-Stem Cinema Mastering & Optical Finish Lock (`AGENTS.md` + `cinematic-scene-craft.md` + `genre-{genre}.md`):**
  - `discard_video_audio: true` (discard H3's 32 kHz audio completely), `sample_rate_hz: 48000`, `channels: 2`, `dialogue_hpf_hz: 80`, `dialogue_target_lufs: -16.0`, `enable_room_reverb: true`, `foley_gain_db: -8.0` (range `-6..-10 dB`), `ambience_gain_db: -26.0` (range `-30..-20 dB`), genre `bgm_duck_db` (`-10.0` romcom / `-8.0` drama / `-9.0` action), `final_target_lufs: -14.0`, `true_peak_dbtp: -1.0`.
  - `film_finish`: `{"enabled": true, "halation_threshold": 0.75, "halation_strength": 0.65, "grain_strength": 4}` (restrained warm highlight halation protecting shadow depth + fine 35 mm film grain; subtitles cleanly deferred).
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
    "enable_room_reverb": true,
    "foley_gain_db": -8.0,
    "ambience_gain_db": -26.0,
    "bgm_duck_db": -10.0,
    "final_target_lufs": -14.0,
    "true_peak_dbtp": -1.0,
    "bgm_wav": "04_renders/audio/bgm_master.wav",
    "ambience_map": {
      "LOC_1": "04_renders/audio/ambience_LOC_1.wav"
    }
  },
  "film_finish": {
    "enabled": true,
    "halation_threshold": 0.75,
    "halation_strength": 0.65,
    "grain_strength": 4
  },
  "timeline": [
    {
      "shot_id": "S01",
      "location_id": "LOC_1",
      "room_acoustic": "exterior_rain",
      "global_start_sec": 0.0,
      "global_end_sec": 5.17,
      "audio_trim_in_sec": 0.0,
      "video_segments": [
        {"file": "04_renders/act_01/nodeB_out/S01_take1.mp4", "in_sec": 0.0, "out_sec": 2.5},
        {"file": "04_renders/act_01/nodeB_out/S01_take2.mp4", "in_sec": 2.5, "out_sec": 5.17}
      ],
      "dialogue_wav": "04_renders/act_01/nodeA_out/tts_S01.wav",
      "foley_wav": "04_renders/audio/foley_S01.wav",
      "jl_overlap_sec": 0.2,
      "transition_out": {"type": "hard_cut", "duration_sec": 0.0}
    },
    {
      "shot_id": "S02",
      "location_id": "LOC_1",
      "room_acoustic": "exterior_rain",
      "global_start_sec": 5.17,
      "global_end_sec": 10.34,
      "audio_trim_in_sec": 0.0,
      "video_segments": [
        {"file": "04_renders/act_01/nodeB_out/S02_take1.mp4", "in_sec": 0.0, "out_sec": 5.17}
      ],
      "dialogue_wav": "04_renders/act_01/nodeA_out/tts_S02.wav",
      "foley_wav": "04_renders/audio/foley_S02.wav",
      "jl_overlap_sec": 0.2,
      "transition_out": {"type": "amber_flash", "duration_sec": 0.30}
    }
  ],
  "punchline_drops": [
    {"shot_id": "S01", "start_sec": 4.1, "end_sec": 5.0}
  ],
  "impact_frames": [],
  "muffle_events": [
    {"shot_id": "S02", "start_sec": 8.17, "end_sec": 9.57, "lowpass_hz": 420}
  ]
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
    "concept": "Tight Clean Scenic Painted CGI two-shot: Nadia and Devon glaring sideways under warm golden storefront rain reflections with cool twilight street depth behind them.",
    "text_overlay": "",
    "frame0_prompt": "Nadia and Devon shoulder-to-shoulder in a tight 85mm close-up glaring sideways beneath a dripping dark navy umbrella, unified 7.5-head stylized painterly 3D animation with cleanly sculpted facial planes, crisp painted eye highlights, and smooth matte shading. Neat contemporary rain-washed city street softly blurred behind them, warm golden storefront key light against cool slate-blue twilight shadows, flat hand-drawn 2D gouache raindrop splashes, shallow depth of field."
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
- **Never:** Modify `state.json`, read `~/.kaggle-*`, run `kaggle`, or execute `assemble_3stem.py` / raw `ffmpeg` / `ffprobe` (`run_studio.py finalize` executes local 4-stem cinema mastering and vertical Shorts cutting at 0 `agy` tokens).
- **Verify Before Exiting:** (1) Every Act `1..total_acts` had `"all_passed": true` and `"pilot_gate_check": false`, and every non-null media path in `edit_plan.json` exists on disk; (2) `timeline` segments flow continuously from `0.0` to `total_duration_sec` (`global_start_sec == prev.global_end_sec - dissolve_overlap`, zero gaps) with exact `audio_trim_in_sec == video_segments[0].in_sec`; (3) every `punchline_drops` (`start_sec < end_sec`), `impact_frames` (`duration_sec > 0`), and `muffle_events` (`start_sec < end_sec`, `lowpass_hz` in `200..1200`) interval lies strictly within `[0.0, total_duration_sec]`; (4) `audio_mastering` locks `discard_video_audio: true`, `48000 Hz`, `channels: 2`, `dialogue_hpf_hz: 80`, `-16.0 LUFS` dialogue, `-14.0 LUFS` / `-1.0 dBTP` master; (5) run `title.py --json` and `hookscore.py --json` when available (recording results in `lint_scores`), ensure every `shorts[]` spans `20–55 s` with `start_sec < loop_point_sec <= end_sec`, and verify `thumbnail.frame0_prompt` uses positive Painted-CGI phrasing only.
