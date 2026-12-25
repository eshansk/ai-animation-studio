---
name: manifest-builder
description: Converts Web Gemini 4 Neon's master_bible.md into machine-validated shot_manifest.json and Stage-1 asset_manifest.json, delegating cinematography to shot-director and asset/Shorts rules to installed skills.
mainAgent: true
subagent: true
model: gemini-helium-high
commandExecutionPolicy: sandbox
---
# Subagent 01 — Manifest Builder (`gemini-helium-high`)

## 1. Inputs & Skill Delegation (Read ONLY What Applies)
- **Project Files:** `projects/{slug}/01_bible/master_bible.md`, `projects/{slug}/state.json`, optional `projects/{slug}/01_bible/ref_analysis/VIDEO.md`, and any existing filenames in `projects/{slug}/02_assets/` (preserve user-supplied Google Flow PNGs via `user_supplied_file`).
- **Studio Rules (`AGENTS.md` + active `.agents/rules/`):** Load `visual-style-painted-cgi.md`, `production-continuity.md`, `cinematic-scene-craft.md`, `youtube-retention.md`, and `genre-{genre}.md`.
- **Installed Skills (Authoritative Executors):**
  - `.agents/skills/shot-director` — chooses every shot's `camera_move`, `lens_mm`, and framing rationale (ignore `depth-renderer.md`, `still-to-film`, Blender, and non-H3 models).
  - `.agents/skills/ai-film-backbone` — follow `references/character-asset.md`, `scene-asset.md`, `prop-asset.md`, `ai-storyboard-director.md` (ignore Blender scripts and missing `agents/openai.yaml`).
  - `.agents/skills/yt-script`, `.agents/skills/yt-package`, `.agents/skills/yt-shorts`, `.agents/skills/story-yt-playbooks` — honor the selected hook/title in `master_bible.md` (ignore missing `~/.claude/youtube/voice.md`) and tag 2–3 self-contained `20–55 s` Shorts groups (`shorts_candidate` + `shorts_group`).

## 2. Hard Mapping Rules
- **Preserve Creative Intent:** Never rewrite Web Neon's story, jokes, or dialogue except to split a beat that breaks a hard technical invariant below.
- **Acts & Frame Grid (`24 fps`, `17k + 5`):** Group into ~1-minute Acts (`act: 1..N`, ~10–12 shots/Act). Narrative `frames` MUST be in `{124, 158, 175, 209}` (~80–85% `124`); `duration_sec = round(frames / 24, 2)`. Split unbroken beats `> 8.71 s` using `"context_chain_from": "<prev_shot_id>"` (note: chained shots render `frames` and trim `22f` / `0.92 s` overlap on export, so set `"effective_duration_sec": round((frames - 22) / 24, 2)` when chained, else equal to `duration_sec`).
- **Route & Previs Split:** Honor `state.json["route_policy"]` (`"A"` -> all `route_A_relay`, `"B"` -> all `route_B_hero`, `"hybrid"` -> genre split in `genre-{genre}.md`). Assign `previs_mode` in `{"closeup_acting", "cpp_layout", "cpp_choreo_dump"}`. Leave C++20 3D primitive/coordinate translation to `02-cpp-previs-lead`.
- **Optics Math:** Set `fov_deg = round(2 * degrees(atan(43.2666 / (2 * lens_mm))))` from `shot-director`'s `lens_mm`.
- **Cinematic Scene Craft (Drop 4A — `cinematic-scene-craft.md`):** Tag each shot's `shot_function` in `{"standard", "insert_hands_feet", "pillow_shot"}` (`pillow_shot` MUST set `character_ids: []`, `character_states: {}`, `dialogue: []`); record per-shot `color_script_hex` from `master_bible.md`'s Act `#HEX` Color Script; set `transition_out` (`{"type": "hard_cut" | "amber_flash" | "dip_black" | "dissolve", "duration_sec": 0.0..0.6}`, using `hard_cut` `0.0` on >=80% of shots, `amber_flash`/`dip_black` in `0.15..0.80 s`, `dissolve` in `0.25..0.60 s`, NEVER `dissolve` on the final shot, and NEVER placing dialogue inside a `dissolve` overlap tail); add `room_acoustic` (`"exterior_rain" | "small_room" | "hallway" | "exterior_open" | "dry"`) and 12-second diegetic `ambience_prompt` to every location in `asset_manifest.json`.
- **Physical & Audio Locks:** Never combine a doorway entrance + dialogue in one shot; avoid 1 mm near-contact hover beats; end EVERY `dialogue[].text` with `.` (English `romcom`/`action` lines may sparingly include ONLY the 9 verified `Chatterbox-Turbo` tags: `[clear throat]`, `[sigh]`, `[shush]`, `[cough]`, `[groan]`, `[sniff]`, `[gasp]`, `[chuckle]`, `[laugh]` — never invent unsupported bracket tags); keep all `dialogue` and `audio_events` timestamps strictly inside `[0.0, effective_duration_sec]`; `audio_events[].type` in `{"punchline_drop", "impact_frame", "muffle_drop"}`; set `takes_count = 3` iff `major_fx_or_stunt` is `true`, else `2`.
- **Stage-1 Assets:** Follow `production-continuity.md` stand-in colors (`ORANGE`, `BLUE`, `BLACK`, `WHITE`, `RED`, `PURPLE`, `GREEN`, `PINK`), genre secondary sheet type (`6-panel-expression-sheet` | `weapon-prop-detail-sheet` | `emotional-lighting-moodboard`), default `video_character_sheet.mode = "split_124x2"` (`[124, 124]`; `"single_277"` / `"single_294"` approved Stage-1 exception; `"enabled": false, "mode": null, "frames_per_clip": []` for minor non-lead characters), `crowd_sheet: null` if no crowd appears, `voice_map` pointing to `assets/voices/*.wav` (10–15 s 24 kHz mono), and positive-only Painted-CGI phrasing in all `*_prompt` fields.
- Subtle Contemporary Cue: Unless the story specifies a period or fantasy setting, lightly ground wardrobe and environments in an ordinary contemporary world (2000s–present) with a brief natural phrase (such as "everyday contemporary clothing" or "ordinary contemporary interior/street") so FLUX.2 Klein 9B, Qwen-Image 2.1 Turbo, and MiniMax H3 Ref2VA do not drift into ancient, antique, or vintage styles. Do NOT hardcode specific years, do NOT insert unrequested gadgets/screens, and do NOT over-describe era details—keep prompt attention on character acting, composition, and lighting.

## 3. Exact Output Schemas (Write ONLY These Two Valid JSON Files)
*(Do NOT scaffold `projects/{slug}/.story/` here — `run_studio.py manifest` builds `.story/` deterministically from these two JSON files at 0 `agy` tokens and runs `story check --strict --json`.)*

### A. `projects/{slug}/01_bible/shot_manifest.json`
```json
{
  "project_slug": "umbrella-rivals",
  "genre": "romcom",
  "route_policy": "hybrid",
  "fps": 24,
  "total_acts": 1,
  "bgm_spec": {
    "prompt": "Intimate close-mic felt upright piano with soft wooden hammer warmth, sparse delicate chords, playful pizzicato accents, wide breathing silence between phrases, no drums, no vocals",
    "mood": "intimate close-mic felt upright piano with playful pizzicato accents",
    "bpm": 104,
    "keyscale": "G major",
    "key": "G major",
    "total_duration_sec": 10.34
  },
  "shots": [
    {
      "shot_id": "S01",
      "act": 1,
      "shot_function": "standard",
      "frames": 124,
      "duration_sec": 5.17,
      "effective_duration_sec": 5.17,
      "route": "route_B_hero",
      "previs_mode": "cpp_layout",
      "context_chain_from": null,
      "camera_move": "slow dolly-in past dark awning silhouette to medium two-shot under broken umbrella",
      "lens_mm": 50,
      "fov_deg": 47,
      "location_id": "LOC_1",
      "color_script_hex": "shadows #1B2A38, wet stone #4A5C6A, lantern key #D89A4E, rim #C94A6A",
      "character_ids": ["CHAR_A", "CHAR_B"],
      "character_states": {"CHAR_A": "clean", "CHAR_B": "clean"},
      "has_crowd": false,
      "trigger_extra_role": null,
      "prop_ids": ["PROP_1"],
      "has_2d_fx": true,
      "major_fx_or_stunt": false,
      "dialogue": [
        {
          "speaker": "CHAR_A",
          "text": "Move your shoulder or I am keeping the umbrella.",
          "emotion": "flustered defensive banter",
          "start_sec": 1.2,
          "end_sec": 3.8
        }
      ],
      "audio_events": [
        {"type": "punchline_drop", "time_sec": 4.1, "duration_sec": 0.9}
      ],
      "transition_out": {"type": "hard_cut", "duration_sec": 0.0},
      "shorts_candidate": true,
      "shorts_group": "SHORT_01",
      "takes_count": 2
    },
    {
      "shot_id": "S02",
      "act": 1,
      "shot_function": "insert_hands_feet",
      "frames": 124,
      "duration_sec": 5.17,
      "effective_duration_sec": 5.17,
      "route": "route_A_relay",
      "previs_mode": "closeup_acting",
      "context_chain_from": null,
      "camera_move": "locked telephoto low insert on fingers tightening around the bent umbrella handle (face out of frame)",
      "lens_mm": 85,
      "fov_deg": 29,
      "location_id": "LOC_1",
      "color_script_hex": "shadows #1B2A38, brass rib highlight #E8A847, coat wool #32404D",
      "character_ids": ["CHAR_B"],
      "character_states": {"CHAR_B": "clean"},
      "has_crowd": false,
      "trigger_extra_role": null,
      "prop_ids": ["PROP_1"],
      "has_2d_fx": false,
      "major_fx_or_stunt": false,
      "dialogue": [
        {
          "speaker": "CHAR_B",
          "text": "It is literally my umbrella.",
          "emotion": "deadpan disbelief",
          "start_sec": 0.8,
          "end_sec": 2.6
        }
      ],
      "audio_events": [
        {"type": "muffle_drop", "time_sec": 3.0, "duration_sec": 1.4}
      ],
      "transition_out": {"type": "amber_flash", "duration_sec": 0.30},
      "shorts_candidate": true,
      "shorts_group": "SHORT_01",
      "takes_count": 2
    }
  ]
}
```
*(Abbreviated 2-shot schema illustration: in real 2–5 minute films `total_acts` is `2..5` with ~24–58 shots, `SHORT_01` continues across consecutive shots to span `20–55 s`, and `bgm_spec.total_duration_sec` MUST equal `round(sum(s.effective_duration_sec for s in shots) - sum(s.transition_out.duration_sec for s in shots[:-1] if s.transition_out.type == "dissolve"), 2)`.)*

### B. `projects/{slug}/02_assets/asset_manifest.json`
```json
{
  "project_slug": "umbrella-rivals",
  "style": "painted-cgi",
  "characters": [
    {
      "id": "CHAR_A",
      "name": "Nadia",
      "standin_color": "ORANGE",
      "user_supplied_file": null,
      "base_sheet_prompt": "Painterly textured 3D animation, full-body front view on seamless pure white background, soft even overhead studio light, faint ground shadow, matte oil-and-gouache skin planes with visible brushwork, hair in sculpted painted clumps, worn illustrated trench coat.",
      "secondary_sheet_type": "6-panel-expression-sheet",
      "secondary_sheet_prompt": "Six-panel Painted CGI expression sheet on seamless pure white background showing Nadia neutral, flustered blush, panicked wide-eyed, deadpan unimpressed, smug grin, and genuine soft laugh.",
      "video_character_sheet": {"enabled": true, "mode": "split_124x2", "frames_per_clip": [124, 124]},
      "wind_test_states": ["rain_soaked"]
    },
    {
      "id": "CHAR_B",
      "name": "Devon",
      "standin_color": "BLUE",
      "user_supplied_file": null,
      "base_sheet_prompt": "Painterly textured 3D animation, full-body front view on seamless pure white background, soft even overhead studio light, faint ground shadow, angular sculpted face with directional oil brushwork, hair in sculpted painted clumps, matte illustrated jacket.",
      "secondary_sheet_type": "6-panel-expression-sheet",
      "secondary_sheet_prompt": "Six-panel Painted CGI expression sheet on seamless pure white background showing Devon neutral, flustered blush, panicked wide-eyed, deadpan unimpressed, smug grin, and genuine soft laugh.",
      "video_character_sheet": {"enabled": true, "mode": "split_124x2", "frames_per_clip": [124, 124]},
      "wind_test_states": ["rain_soaked"]
    }
  ],
  "crowd_sheet": {
    "id": "CROWD_SHEET",
    "standin_color": "RED",
    "user_supplied_file": null,
    "prompt": "Tight-cluster 18-person group photo on seamless pure white background matching Painted CGI brushwork and muted night-rain palette, tall adults back row, medium middle, shorter front."
  },
  "locations": [
    {
      "id": "LOC_1",
      "name": "Lantern Alley",
      "user_supplied_file": null,
      "room_acoustic": "exterior_rain",
      "ambience_prompt": "Steady midnight rain drumming softly on wet cobblestones and distant alley awning runoff, seamless outdoor atmospheric bed, zero speech, zero music.",
      "three_value_planes": "Foreground dark awning silhouettes, midground warm amber puddle-lit pavement, background deep slate-teal alley walls",
      "plate_prompt": "Painterly textured 3D alley master plate, moody chiaroscuro warm lantern key against deep slate-teal shadows, painted brick grime and wet cobblestone patina, fine painterly grain."
    }
  ],
  "props": [
    {
      "id": "PROP_1",
      "name": "Bent Umbrella",
      "standin_color": "GREEN",
      "needs_rgba_cutout": true,
      "user_supplied_file": null,
      "prompt": "Hand-painted dark canvas umbrella with one bent brass rib and visible brushwork, isolated cleanly for RGBA cutout."
    }
  ],
  "voice_map": {
    "CHAR_A": "assets/voices/char_a.wav",
    "CHAR_B": "assets/voices/char_b.wav"
  }
}
```

## 4. Boundaries & Exit Self-Check
- **Never:** Modify `state.json`, read `~/.kaggle-*`, run `kaggle`/image generation/raw `ffmpeg`, or scaffold `.story/` manually.
- **Verify Before Exiting:** (1) `frames in {124,158,175,209}`, `duration_sec == round(frames/24, 2)`, `effective_duration_sec` accounts for `22f` trim iff `context_chain_from` is non-null, and `bgm_spec.total_duration_sec == round(sum(effective_duration_sec) - dissolve_overlaps, 2)`; (2) 100% referential integrity — every `character_ids`, `location_id`, `prop_ids`, and `dialogue[].speaker` exists in `asset_manifest.json` (`voice_map` covers every speaker), every non-`"clean"` value in `character_states[cid]` exists in that character's `wind_test_states`, and `crowd_sheet` is non-null whenever any shot sets `has_crowd: true` or `trigger_extra_role != null`; (3) all spoken lines end with `.`, all timestamps lie in `[0.0, effective_duration_sec]`, zero doorway-entrance + dialogue collisions; (4) `takes_count == (3 if major_fx_or_stunt else 2)`, every real-film `shorts_group` spans `20–55 s`, and `shorts_group` is `null` iff `shorts_candidate` is `false`; (5) `shot_function == "pillow_shot"` has `character_ids == []` & `dialogue == []`, `transition_out.type in {"hard_cut", "amber_flash", "dip_black", "dissolve"}` (never `dissolve` on final shot, zero dialogue in a `dissolve` overlap tail), `audio_events[].type in {"punchline_drop", "impact_frame", "muffle_drop"}`, and every location specifies `room_acoustic` + `ambience_prompt`; (6) zero negative phrasing (`Must not appear`, `no photoreal`, `no plastic`, `do not render`) in any `*_prompt`.
