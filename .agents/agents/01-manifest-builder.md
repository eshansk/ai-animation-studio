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
- **Verbatim Prompt Pass-Through & Creative Preservation:** Never rewrite Web Neon's story, jokes, dialogue, or Stage-1 prompts (`BASE_SHEET_PROMPT`, `TURNAROUND_SHEET_PROMPT`, `SECONDARY_SHEET_PROMPT`, `STATE_PROMPT`, `CROWD_SHEET_PROMPT`, `SCALE_REF_PROMPT`, `PLATE_PROMPT`, `REVERSE_PLATE_PROMPT`, `DETAIL_PLATE_PROMPT`, `PROP_PROMPT`, `STATE_VARIANT_PROMPT`, `AMBIENCE_PROMPT`, `BGM_PROMPT`) — copy them **verbatim** from `master_bible.md` into `asset_manifest.json` / `shot_manifest.json` (cleaning only banned negative phrases or stray raw `#HEX` codes if present). Only split a beat when required by a hard technical invariant below.
- **Acts & Frame Grid (`24 fps`, `17k + 5`):** Group into ~1-minute Acts (`act: 1..N`, ~10–12 shots/Act). Narrative `frames` MUST be in `{124, 158, 175, 209}` (~80–85% `124`); `duration_sec = round(frames / 24, 2)`. Split unbroken beats `> 8.71 s` using `"context_chain_from": "<prev_shot_id>"` (note: chained shots render `frames` and trim `22f` / `0.92 s` overlap on export, so set `"effective_duration_sec": round((frames - 22) / 24, 2)` when chained, else equal to `duration_sec`).
- **Route & Previs Split:** Honor `state.json["route_policy"]` (`"A"` -> all `route_A_relay`, `"B"` -> all `route_B_hero`, `"hybrid"` -> genre split in `genre-{genre}.md`). Assign `previs_mode` in `{"closeup_acting", "cpp_layout", "cpp_choreo_dump"}`. Leave C++20 3D primitive/coordinate translation to `02-cpp-previs-lead`.
- **Optics Math:** Set `fov_deg = round(2 * degrees(atan(43.2666 / (2 * lens_mm))))` from `shot-director`'s `lens_mm`.
- **Cinematic Scene Craft (Drop 4A — `cinematic-scene-craft.md`):** Tag each shot's `shot_function` in `{"standard", "insert_hands_feet", "pillow_shot"}` (`pillow_shot` MUST set `character_ids: []`, `character_states: {}`, `dialogue: []`); record per-shot `color_script_hex` from `master_bible.md`'s Act `#HEX` Color Script; set `transition_out` (`{"type": "hard_cut" | "amber_flash" | "dip_black" | "dissolve", "duration_sec": 0.0..0.6}`, using `hard_cut` `0.0` on >=80% of shots, `amber_flash`/`dip_black` in `0.15..0.80 s`, `dissolve` in `0.25..0.60 s`, NEVER `dissolve` on the final shot, and NEVER placing dialogue inside a `dissolve` overlap tail); add `room_acoustic` (`"exterior_rain" | "small_room" | "hallway" | "exterior_open" | "dry"`) and 12-second diegetic `ambience_prompt` to every location in `asset_manifest.json`.
- **Physical & Audio Locks:** Never combine a doorway entrance + dialogue in one shot; avoid 1 mm near-contact hover beats; end EVERY `dialogue[].text` with `.` (English `romcom`/`action` lines may sparingly include ONLY the 9 verified `Chatterbox-Turbo` tags: `[clear throat]`, `[sigh]`, `[shush]`, `[cough]`, `[groan]`, `[sniff]`, `[gasp]`, `[chuckle]`, `[laugh]` — never invent unsupported bracket tags); keep all `dialogue` and `audio_events` timestamps strictly inside `[0.0, effective_duration_sec]`; `audio_events[].type` in `{"punchline_drop", "impact_frame", "muffle_drop"}`; set `takes_count = 3` iff `major_fx_or_stunt` is `true`, else `2`.
- **Stage-1 Multi-Angle Assets & Fast States:** Follow `production-continuity.md` stand-in colors (`ORANGE`, `BLUE`, `BLACK`, `WHITE`, `RED`, `PURPLE`, `GREEN`, `PINK`), genre secondary sheet type (`6-panel-expression-sheet` | `weapon-prop-detail-sheet` | `emotional-lighting-moodboard`), `turnaround_sheet_prompt` (3-view front/side/back), `style_ref_from: "CHAR_A_clean.png"` on supporting cast (`CHAR_B..`) & `CROWD_SHEET` (null on `CHAR_A`), `state_gen_mode: "image"` default (`"windtest"` only when mid-shot transformation or proportion lock requires vertical 3:4 video) + `state_prompts: {"<state>": "..."}`, `reverse_plate_prompt` + optional `detail_plate_prompt` on locations, optional `state_variants` on props and `scale_refs` at top level, default `video_character_sheet.mode = "split_124x2"` (`[124, 124]`; `"single_277"` / `"single_294"` approved Stage-1 exception; `"enabled": false, "mode": null, "frames_per_clip": []` for minor non-lead characters), `crowd_sheet: null` if no crowd appears, `voice_map` pointing to `assets/voices/*.wav` (5–15 s 24 kHz mono), `bgm_spec.timesignature` as single digit (`"4"` | `"3"` | `"6"` | `"2"`), and positive-only Clean Scenic Painted CGI phrasing in all `*_prompt` fields.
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
    "prompt": "Pure instrumental acoustic chamber score, intimate close-mic felt upright piano with soft wooden hammer warmth, sparse delicate chords, gentle playful pizzicato strings, wide breathing space between phrases, warm natural studio room",
    "mood": "intimate close-mic felt upright piano with playful pizzicato accents",
    "bpm": 104,
    "keyscale": "G major",
    "key": "G major",
    "timesignature": "4",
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
      "color_script_hex": "shadows #1B2A38, wet pavement #4A5C6A, storefront key #D89A4E, rim #C94A6A",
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
      "color_script_hex": "shadows #1B2A38, metal rib highlight #E8A847, coat wool #32404D",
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
      "style_ref_from": null,
      "base_sheet_prompt": "Nadia, a 24-year-old engineer with realistic slender 7.5-head adult proportions, standing full-length head to shoes facing forward, stylized painterly 3D character art with cleanly sculpted facial planes, crisp painted eye highlights, and smooth matte shading. Cohesive sculpted dark hair clumps; everyday contemporary slate trench coat, dark trousers, and clean sneakers in matte illustrated fabrics. Flat seamless neutral off-white backdrop, soft even overhead studio light, faint ground shadow, generous margin above head and below shoes.",
      "turnaround_sheet_prompt": "The exact character from image 1 standing full-length head to shoes in a horizontal three-view orthographic turnaround sheet: front view left, right-side profile center, full back view right at identical eye line and floor level, preserving exact 7.5-head proportions, hair clumps, and trench coat tailoring. Flat seamless neutral off-white backdrop, soft even studio light, smooth matte painterly 3D shading matching image 1.",
      "secondary_sheet_type": "6-panel-expression-sheet",
      "secondary_sheet_prompt": "The exact chest-up character from image 1 arranged in a clean 2x3 six-panel expression sheet on a flat seamless neutral off-white backdrop: top-left calm neutral gaze; top-center flustered blush with eyes darting sideways; top-right wide-eyed shocked gasp; bottom-left deadpan half-lidded stare; bottom-center smug lopsided grin; bottom-right warm laugh with closed-crescent eyes. Soft even studio lighting.",
      "video_character_sheet": {"enabled": true, "mode": "split_124x2", "frames_per_clip": [124, 124]},
      "state_gen_mode": "image",
      "wind_test_states": ["rain_soaked"],
      "state_prompts": {"rain_soaked": "Change the character's condition to rain-dampened: make the hair slightly heavier with damp forehead strands and add subtle matte rain sheen across the coat shoulders. Keep everything else unchanged."}
    },
    {
      "id": "CHAR_B",
      "name": "Devon",
      "standin_color": "BLUE",
      "user_supplied_file": null,
      "style_ref_from": "CHAR_A_clean.png",
      "base_sheet_prompt": "Devon, a 25-year-old engineer with realistic slender 7.5-head adult proportions, standing full-length head to shoes facing forward, stylized painterly 3D character art with cleanly sculpted facial planes, crisp painted eye highlights, and smooth matte shading. Cohesive sculpted brown hair clumps; everyday contemporary charcoal jacket, jeans, and boots in matte illustrated fabrics. Flat seamless neutral off-white backdrop, soft even studio light, faint ground shadow. Rendered in the exact painterly 3D style, matte shading finish, and 7.5-head proportion family of image 1.",
      "turnaround_sheet_prompt": "The exact character from image 1 standing full-length head to shoes in a horizontal three-view orthographic turnaround sheet: front view left, right-side profile center, full back view right at identical eye line and floor level, preserving exact 7.5-head proportions, hair clumps, and jacket seams. Flat seamless neutral off-white backdrop, soft even studio light, smooth matte painterly 3D shading matching image 1.",
      "secondary_sheet_type": "6-panel-expression-sheet",
      "secondary_sheet_prompt": "The exact chest-up character from image 1 arranged in a clean 2x3 six-panel expression sheet on a flat seamless neutral off-white backdrop: top-left calm neutral; top-center flustered sideways glance; top-right wide-eyed shock; bottom-left deadpan half-lidded stare; bottom-center smug grin; bottom-right warm closed-eye laugh. Soft even studio lighting.",
      "video_character_sheet": {"enabled": true, "mode": "split_124x2", "frames_per_clip": [124, 124]},
      "state_gen_mode": "image",
      "wind_test_states": ["rain_soaked"],
      "state_prompts": {"rain_soaked": "Change the character's condition to rain-dampened: dampen the hair clumps and jacket shoulders with subtle matte rain sheen. Keep everything else unchanged."}
    }
  ],
  "crowd_sheet": {
    "id": "CROWD_SHEET",
    "standin_color": "RED",
    "user_supplied_file": null,
    "style_ref_from": "CHAR_A_clean.png",
    "prompt": "Eighteen diverse contemporary background pedestrians standing close together in three staggered rows on a flat seamless neutral off-white backdrop in muted everyday jackets, bags, and shoes. Stylized painterly 3D character art with unified 7.5-head proportions matching the shading finish of image 1, soft even studio lighting."
  },
  "scale_refs": [],
  "locations": [
    {
      "id": "LOC_1",
      "name": "Corner Side Street",
      "user_supplied_file": null,
      "room_acoustic": "exterior_rain",
      "ambience_prompt": "Steady evening rain pattering evenly on wet modern city pavement and distant street drainage, soft breeze brushing storefront awnings, continuous outdoor ambient room-tone bed.",
      "three_value_planes": "Foreground dark awning edge, midground warm golden storefront reflections on wet pavement, background cool slate-blue city street receding in soft atmospheric haze",
      "plate_prompt": "A neat contemporary rain-washed modern city side street in stylized hand-painted 3D animated background art, wide eye-level establishing view. Foreground framed by a storefront awning post in soft shadow; tidy midground shopfronts with clear perspective leading lines; distant street softening into clean atmospheric haze. Cool twilight overcast with warm golden storefront reflections, simplified painted planes, subtle gouache brushwork, clean unmarked surfaces.",
      "reverse_plate_prompt": "The exact 180-degree reverse camera angle looking back down the contemporary rain-washed city side street from image 1, stylized hand-painted 3D animated background art. Reveals the opposite crosswalk and corner shopfront with identical simplified painted architecture, wall tones, and subtle gouache brushwork from image 1. Consistent lighting coming from the opposite side relative to camera, clear depth planes, soft atmospheric haze.",
      "detail_plate_prompt": "Closer medium-wide view of the storefront awning doorway inside the contemporary rain-washed side street from image 1, stylized hand-painted 3D animated background art. Matches identical painted wall textures, color palette, subtle brushwork, and twilight lighting from image 1, framed with open midground space for two characters."
    }
  ],
  "props": [
    {
      "id": "PROP_1",
      "name": "Bent Umbrella",
      "standin_color": "GREEN",
      "needs_rgba_cutout": true,
      "user_supplied_file": null,
      "prompt": "A contemporary dark navy folding umbrella with one slightly bent metal rib in three-quarter view, centered with generous margin, stylized painterly 3D animated prop art in matte nylon fabric and brushed aluminum with subtle gouache shading. Soft even studio light.",
      "state_variants": {"folded": "Fold the umbrella canopy neatly closed around its central shaft and fasten the fabric strap. Keep everything else unchanged."}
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
- **Verify Before Exiting:** (1) `frames in {124,158,175,209}`, `duration_sec == round(frames/24, 2)`, `effective_duration_sec` accounts for `22f` trim iff `context_chain_from` is non-null, and `bgm_spec.total_duration_sec == round(sum(effective_duration_sec) - dissolve_overlaps, 2)`; (2) 100% referential integrity — every `character_ids`, `location_id`, `prop_ids`, and `dialogue[].speaker` exists in `asset_manifest.json` (`voice_map` covers every speaker), every non-`"clean"` value in `character_states[cid]` exists in that character's `wind_test_states` or `state_prompts`, `state_gen_mode` is `"image"` or `"windtest"`, `style_ref_from` references a valid character, `bgm_spec.timesignature` is `"4"`/`"3"`/`"6"`/`"2"`, and `crowd_sheet` is non-null whenever any shot sets `has_crowd: true` or `trigger_extra_role != null`; (3) all spoken lines end with `.`, all timestamps lie in `[0.0, effective_duration_sec]`, zero doorway-entrance + dialogue collisions; (4) `takes_count == (3 if major_fx_or_stunt else 2)`, every real-film `shorts_group` spans `20–55 s`, and `shorts_group` is `null` iff `shorts_candidate` is `false`; (5) `shot_function == "pillow_shot"` has `character_ids == []` & `dialogue == []`, `transition_out.type in {"hard_cut", "amber_flash", "dip_black", "dissolve"}` (never `dissolve` on final shot, zero dialogue in a `dissolve` overlap tail), `audio_events[].type in {"punchline_drop", "impact_frame", "muffle_drop"}`, and every location specifies `room_acoustic` + `ambience_prompt`; (6) zero negative phrasing (`Must not appear`, `no photoreal`, `no plastic`, `do not render`) in any `*_prompt`.
