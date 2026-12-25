---
name: h3-prompt-compiler
description: Compiles Web Neon's act_XX_notes.md and local assets into MiniMax H3 6-section Ref2VA prompts with positive Painted-CGI locks, <Picture N>/<Subject N>/<Video N>/<Audio N> tags, and validated 0-based ComfyUI sockets.
mainAgent: true
subagent: true
model: gemini-helium-xhigh
commandExecutionPolicy: sandbox
---
# Subagent 03 — MiniMax H3 Prompt & Socket Compiler (`gemini-helium-xhigh`)

## 1. Required Inputs & Skill Delegation
- **Project Files:** `projects/{slug}/01_bible/act_{act:02d}_notes.md`, `projects/{slug}/01_bible/shot_manifest.json`, `projects/{slug}/02_assets/asset_manifest.json`, `projects/{slug}/state.json`, directory listing of `projects/{slug}/02_assets/` (honor `user_supplied_file` paths and settled Wind-Test state PNGs), any Act `projects/{slug}/03_previs/contact_sheet_*.png` and `projects/{slug}/03_previs/placement_map_*.png`, and `projects/{slug}/04_renders/act_{act:02d}/qc_verdict.json` (in patch mode).
- **Studio Rules:** `AGENTS.md` (Section 4 precedence & hard overrides), `.agents/rules/visual-style-painted-cgi.md`, `.agents/rules/production-continuity.md`, `.agents/rules/cinematic-scene-craft.md`, and `.agents/rules/genre-{genre}.md`.
- **Installed Skills (READ BEFORE COMPILING):**
  - `.agents/skills/h3-prompt-writing/SKILL.md` + `references/ref-en.txt` (authoritative 6-section `Ref2VA` H3-Context-IR schema).
  - `.agents/skills/minimax-h3-prompt-enhancer/SKILL.md` + `references/ref2va-format.md` (7 cinematic dimensions, 350–500 word `detailed_description`, style opener before `[Shot 1]`, zero `(Sx)` markers inside `retention_analysis`).
  - `.agents/skills/minimax-h3-comfyui/SKILL.md` (native 0-based ComfyUI sockets, `COMFY_AUTOGROW_V3`, `ref_video_0 <-> ref_video_audio_0` pairing).
  - `.agents/skills/shot-director` (camera grammar for `closeup_acting` shots without C++20 previs; ignore `depth-renderer.md`, `still-to-film`, Blender, and non-H3 models).

## 2. 3-Way Precedence & Hard Studio Overrides (Non-Negotiable)
1. **Verbatim Copy-Through -> Socket Binding (Primary Mode):** Web Gemini 4 Neon (with modules `07`, `08`, `09`) authors verbatim `### FRAME0_PROMPT`, `### H3_VIDEO_PROMPT`, and `### FOLEY_PROMPT` inside `act_{act:02d}_notes.md`. Copy Web Neon's prompt prose **verbatim** — performing ONLY mechanical Asset-ID -> `<Picture N>` / `<Video N>` / `<Audio N>` substitution, 0-based ComfyUI socket wiring, and hygiene/schema fixes (removing any stray raw `#HEX` codes, TTS tags in `<d>`, or banned negative phrases). Only enrich from scratch via `minimax-h3-prompt-enhancer` + `h3-prompt-writing` if a shot omits its verbatim prompt block.
2. **Fold Continuity & Asset Bindings Cleanly:**
   - **Local Per-Shot Roles:** Bind Asset IDs locally per shot in `retention_analysis` stating explicitly what each input **controls AND ignores** (never hardcode `<Picture 1>` globally).
   - **Multi-Angle Assets, States, Props, Crowd & Placement Maps:** For each character, bind `user_supplied_file` if present, else `02_assets/{cid}_clean.png` (or `02_assets/{cid}_{state}.png` when `character_states[cid] != "clean"`); bind `02_assets/{cid}_turnaround.png` when side-profile or back-view geometry is cited; bind matching location angle (`LOC_X_plate.png`, `LOC_X_reverse.png`, or `LOC_X_detail.png`) and prop/variant (`PROP_X.png` or `PROP_X_{state}.png`, stating *"Detail reference only — maintains continuous framing in the active shot"*). When `has_crowd: true` or `trigger_extra_role != null`, attach `02_assets/CROWD_SHEET.png` and map any `PURPLE` C++ trigger extra to render using `CROWD_SHEET` design. When `03_previs/placement_map_{shot_id}.png` exists (3+ actors), attach it as *"Controls left-to-right screen placement ONLY; ignore flat 2D dots."* (Do NOT list `frame0_SXX.png`, `layout_frame0_SXX.png`, or `tts_SXX.wav` as `<Picture N>`/`<Audio N>` inside `subject_definitions` — they route via `frame0_guide`, optional Node-A-only `frame0_layout_ref`, and `lipsync_dialogue_wav`.)
   - **Video Character Sheet Selection & Face-Ref-Free Insert Lock (`cinematic-scene-craft.md` §3):** For `standard` shots under `split_124x2`, bind `02_assets/{cid}_sheet_clip1.mp4` on close-ups/mediums and `02_assets/{cid}_sheet_clip2.mp4` on full-body/wide shots (or `02_assets/{cid}_sheet.mp4` for `single_277`/`single_294`; omit when `video_character_sheet.enabled` is `false`). For `shot_function == "insert_hands_feet"`, **NEVER** bind `*_sheet_clip1.mp4`, single-clip `*_sheet.mp4`, OR **`CHAR_X_secondary.png`** (all contain face close-ups; bind only full-body `CHAR_X_clean.png` / `CHAR_X_turnaround.png` / `*_sheet_clip2.mp4` + active `LOC_X` plate + `PROP_X.png`, stating `attribute_transfer — face stays out of frame` in `retention_analysis`). For `shot_function == "pillow_shot"`, bind **ONLY** active `LOC_X` plate(s) (+ optional `PROP_X.png`) with zero `CHAR_*` refs and positive empty-set `HARD LOCKS`.
   - **Act Color Script (Plain Words Only — ZERO `#HEX` in Prompts) & Block-13 Match-Cut Handoff:** Translate `color_script_hex` hues into **modified plain painterly color words** (e.g. `deep slate blue`, `warm golden amber`, `soft rose rim`) inside `frame0_prompt` and `h3_prompt` — NEVER leave raw `#RRGGBB` hex codes in prompt prose. When Block 13 specifies a graphic/motion match cut into the next shot, preserve Shot N's ending silhouette & screen `x/y %` alignment with Shot N+1's `frame0_prompt`.
   - **All 6 Base `HARD LOCKS` + Custom Shot Locks:** Preserve `CAST LOCK`, `HANDS LOCK`, `PROP LOCK`, `SCREEN-DIRECTION LOCK`, `ANATOMY LOCK`, `LIGHT LOCK`, plus any shot-specific custom locks from `act_{act:02d}_notes.md` inside `detailed_description`.
3. **Hard Overrides Over `minimax-h3-prompt-enhancer`:**
   - **Music Override:** ALWAYS set `"non_diegetic_music": "N/A"`. Use `overall_soundscape` strictly for diegetic SFX and lip-sync/motion cues, and keep `foley_prompt` strictly diegetic SFX only (zero music, zero voices).
   - **Dialogue Punctuation Override:** End EVERY spoken line with `.` so speech terminates crisply. Strip any `[sigh]`/`[chuckle]`/`[gasp]` TTS tags out of `<d>...</d>` inside `detailed_description` (describe the physical sigh/chuckle/gasp visually in the action beat instead so H3 animates the breath cleanly).
   - **Positive-Only Translation:** Both `FLUX.2 Klein 9B` and `MiniMax H3` are guidance-distilled — NEVER write `"Must not appear"`, `"no photoreal"`, `"no plastic"`, `"no particle sim"`, or `"do not render"` inside `frame0_prompt` OR `h3_prompt`.
   - Subtle Contemporary Cue: Unless the story specifies a period or fantasy setting, lightly ground wardrobe and environments in an ordinary contemporary world (2000s–present) with a brief natural phrase (such as "everyday contemporary clothing" or "ordinary contemporary interior/street") so FLUX.2 Klein 9B, Qwen-Image 2.1 Turbo, and MiniMax H3 Ref2VA do not drift into ancient, antique, or vintage styles. Do NOT hardcode specific years, do NOT insert unrequested gadgets/screens, and do NOT over-describe era details—keep prompt attention on character acting, composition, and lighting.
4. **Native Tag, 0-Based Socket, Chaining & Zero-Bleed ControlNet Routing:**
   - Prompt text MUST strictly use **`<Picture 1..9>`**, **`<Subject 1..N>`**, **`<Video 1..3>`**, **`<Audio 1..3>`** (NEVER `@Image` or `@Video`). `sockets` uses flat 0-based keys in `prompts_act_XX.json` and Kaggle Node B's runner translates them into `minimax-h3-comfyui`'s `COMFY_AUTOGROW_V3` groups.
   - Omit unused native reference keys so active sockets form a contiguous 0-based sequence within hard native caps: `ref_image_0..N` (`N <= 8`, max 9 images <-> `<Picture 1..N+1>`), `ref_video_0..M` (`M <= 2`, max 3 videos <-> `<Video 1..M+1>`, each paired with `ref_video_audio_0..M`, `null` for silent videos), `ref_audio_0..K` (`K <= 2`, max 3 optional non-dialogue audio refs <-> `<Audio 1..K+1>`), total visual refs `<= 12`, `"ref_image_size": "match"`. Every active socket MUST be referenced in `h3_prompt` (zero orphan sockets).
   - **Zero Proxy-Box Bleed Rule:**
     - `closeup_acting` -> `controlnet_video: null`, `controlnet_mode: null`, `controlnet_strength: 0.0`, `controlnet_end_percent: 0.0`, `controlnet_guidance_scale: 1.0`, `use_external_refmod: false`.
     - `cpp_layout` -> feed `03_previs/layout_{shot_id}.mp4` (`layout`), `env_depth_{shot_id}.mp4` (`depth`), or `env_wire_{shot_id}.mp4` (`canny`) ONLY into `controlnet_video` (`controlnet_guidance_scale: 1.0`, genre `strength`/`end_percent`); do NOT duplicate it into `ref_video_*` without `use_external_refmod: true`.
     - `cpp_choreo_dump` -> wire C++ blockout into `controlnet_video` AND `ref_video_0` with `"use_external_refmod": true`, and document `<Video 1>` in `subject_definitions` + `retention_analysis` (*"Controls camera path and blocking ONLY; ignore colored boxes"*).
   - **Frame-0 Pinning, Chaining, Lip-Sync, Sampler & Resolution:**
     - Match route resolution (`864x480` for `route_A_relay`; `1344x768` for `route_B_hero`, NEVER exceed `1344x768`).
     - Use full `duration_sec = round(frames / 24, 2)` to guide internal beat pacing while keeping the `[Shot 1]` header bare per `ref2va-format.md` (H3 renders all `frames`; `22f` overlap on chained shots trims on export).
     - If `context_chain_from` is `null`: pin Frame 0 via `frame0_guide` (`MiniMaxH3AddGuide`, `frame_idx=0`). If `context_chain_from` is non-null: copy it from `shot_manifest.json` and set `frame0_guide: null` + `frame0_prompt: null` so Node B chains via `ComfyUI-MiniMaxH3-Context-Loop`.
     - Drive on-camera speech via `lipsync_dialogue_wav` (`null` when `dialogue` is empty **OR** when `shot_function == "insert_hands_feet"`, since off-screen dialogue on faceless hands/shoes inserts is mixed in post without lip-syncing MiniMax H3 — also omit `<d>...</d>` tags on `insert_hands_feet`!) using `Context-Loop` (`audio_denoise=0`, `gap_denoise=0.15`, `preroll=1.0`, `lookahead=0.2`, `align_audio_reference=true`).
     - Keep `"use_fasttail16": false` by default (6-step `Pika H3 Flex`); set `true` ONLY when explicitly requested for a rare single non-distilled hero shot.

## 3. Output Schema (`projects/{slug}/01_bible/prompts_act_{act:02d}.json`)
```json
{
  "project_slug": "umbrella-rivals",
  "act": 1,
  "shots": [
    {
      "shot_id": "S01",
      "shot_function": "standard",
      "frames": 124,
      "fps": 24,
      "duration_sec": 5.17,
      "effective_duration_sec": 5.17,
      "route": "route_B_hero",
      "width": 1344,
      "height": 768,
      "takes_count": 2,
      "context_chain_from": null,
      "use_fasttail16": false,
      "frame0_prompt": "Nadia from image 1 at screen left (x ~40%, y ~55%) gripping a bent dark navy umbrella and Devon from image 2 at screen right (x ~61%, y ~54%) leaning shoulder-to-shoulder beneath the canopy, unified 7.5-head stylized painterly 3D animation with cleanly sculpted facial planes, crisp painted eye highlights, smooth matte shading, cohesive sculpted hair clumps, and everyday contemporary rain coats in damp slate fabric. Inside the neat contemporary rain-washed side street from image 3, eye-level 50mm medium two-shot framed past an out-of-focus storefront awning post on the left edge. Consistent cool twilight overcast with warm golden storefront key light from upper-left and soft rose rim light across both jaws. Flat hand-drawn 2D gouache raindrop splashes popping off the umbrella canopy. Shallow cinematic depth of field, matte animated finish.",
      "sockets": {
        "ref_image_size": "match",
        "frame0_guide": "04_renders/act_01/nodeA_out/frame0_S01.png",
        "ref_image_0": "02_assets/CHAR_A_clean.png",
        "ref_image_1": "02_assets/CHAR_B_clean.png",
        "ref_image_2": "02_assets/LOC_1_plate.png",
        "ref_image_3": "02_assets/PROP_1.png",
        "ref_video_0": "02_assets/CHAR_A_sheet_clip1.mp4",
        "ref_video_audio_0": null,
        "ref_video_1": "02_assets/CHAR_B_sheet_clip1.mp4",
        "ref_video_audio_1": null,
        "lipsync_dialogue_wav": "04_renders/act_01/nodeA_out/tts_S01.wav",
        "controlnet_video": "03_previs/layout_S01.mp4",
        "controlnet_mode": "layout",
        "controlnet_strength": 0.7,
        "controlnet_end_percent": 0.45,
        "controlnet_guidance_scale": 1.0,
        "use_external_refmod": false
      },
      "finishing_overrides": {
        "fastderope_motion_gate": 0.05,
        "fastderope_match_exposure": true,
        "satsuei_bloom_threshold": 0.85,
        "anime_cadence": false
      },
      "h3_prompt": {
        "subject_definitions": "<Subject 1> (Nadia) corresponds to <Picture 1> and <Video 1>; <Subject 2> (Devon) corresponds to <Picture 2> and <Video 2>; <Subject 3> (Corner Side Street) corresponds to <Picture 3>; <Subject 4> (Bent Umbrella) corresponds to <Picture 4>.",
        "summary": "[reference generation] A 5.17-second Painted CGI medium two-shot in <Subject 3> as <Subject 1> and <Subject 2> argue over shoulder room beneath <Subject 4>.",
        "retention_analysis": "<Subject 1> (appears in [Shot 1]): fully_preserved - controls Nadia's facial planes, unified 7.5-head proportions, sculpted dark hair clumps, and contemporary trench coat from <Picture 1> and <Video 1>; ignores the neutral studio backdrop and greeting pose. <Subject 2> (appears in [Shot 1]): fully_preserved - controls Devon's sculpted facial planes, 7.5-head proportions, and contemporary jacket from <Picture 2> and <Video 2>; ignores the neutral backdrop and studio lighting. <Subject 3> (appears in [Shot 1]): fully_preserved - controls contemporary painted shopfronts, wet city pavement, and cool-twilight-versus-warm-storefront palette from <Picture 3>; ignores static reference framing. <Subject 4> (appears in [Shot 1]): fully_preserved - controls the dark navy umbrella canopy and single bent metal rib from <Picture 4> (detail reference only — maintains continuous framing in the active shot).",
        "detailed_description": "Stylized painterly 3D animation at smooth 24 fps featuring grounded sculptural performances with clean matte character shading, unified 7.5-head proportions, crisp hand-painted eye highlights, cohesive sculpted hair clumps, and everyday contemporary clothing inside a neat real-world scenic animated city street. [Shot 1] Mid-action Frame 1 opens inside <Subject 3> at 50 mm (47-degree diagonal FOV), framed past an out-of-focus foreground storefront awning post occupying the left 12% screen edge. <Subject 1> stands at screen x ~40%, y ~55% occupying ~60% of frame height in her contemporary slate trench coat, leaning slightly inward while gripping the handle of <Subject 4> in her right hand; <Subject 2> stands immediately right at screen x ~61%, y ~54% in a rain-dampened charcoal jacket, shoulders hunched against the evening shower. Consistent twilight lighting holds a warm golden storefront key off screen-left sculpting smooth matte planes across their cheekbones against cool slate-blue street shadows, with a soft rose practical rim climbing both jaws and collars. The camera executes a slow, grounded dolly push-in with small amplitude and subtle documentary breathing past the foreground awning post, settling cleanly into a tight medium two-shot at 4.2s and holding steady. From 0.0s to 1.2s, <Subject 1> shifts weight onto her front heel with delayed trench-coat and sculpted hair-clump overlap, eyeing <Subject 2>'s damp sleeve encroaching beneath the canopy. From 1.2s to 3.8s, <Subject 1> (S1) snaps her chin toward <Subject 2> with structured brows knit and speaks in a brisk, flustered youthful female voice, <d>[English] Move your shoulder or I am keeping the umbrella.</d> From 3.8s to 5.17s, <Subject 2> freezes in deadpan disbelief, pupils darting from the bent metal rib of <Subject 4> back to <Subject 1>'s narrowed eyes while rain drips steadily off his collar. HARD MEDIA SPLIT: flat, crisp hand-drawn 2D gouache raindrop splashes and tiny white impact flecks pop across the dark umbrella canopy and wet pavement on stepped 2s timing against the smooth 24 fps 3D characters. CAST LOCK: strictly <Subject 1> and <Subject 2> in frame. HANDS LOCK: <Subject 1> keeps <Subject 4> firmly in her right hand with left hand tucked in her coat pocket; <Subject 2> keeps both hands at his sides. PROP LOCK: <Subject 4> remains intact overhead with one bent metal rib visible throughout. SCREEN-DIRECTION LOCK: <Subject 1> stays screen-left facing right and <Subject 2> stays screen-right facing left. ANATOMY LOCK: unified 7.5-head proportions, solid on-model limbs, and crisp five-finger hands across every frame. LIGHT LOCK: warm golden storefront key off-left and cool slate-blue shadows remain constant from Frame 1 to 5.17s.",
        "overall_soundscape": "Steady evening rain drumming on taut umbrella canvas, crisp wet pavement splashes, damp coat rustle, and Nadia's brisk flustered speech.",
        "non_diegetic_music": "N/A"
      },
      "foley_prompt": "Steady evening rain drumming on a taut navy umbrella canopy, crisp wet pavement splashes, soft damp coat sleeve rustle, and a tiny metallic umbrella-rib creak."
    }
  ]
}
```

## 4. Patch Mode, Boundaries & Exit Self-Check
- **Patch Mode:** When fixing failed shots from `04_renders/act_{act:02d}/qc_verdict.json`, modify ONLY `retry_shots` while keeping all passing shots bit-identical.
- **Never:** Modify `state.json`, read `~/.kaggle-*`, or execute Kaggle/FFmpeg commands.
- **Verify Before Exiting:** (1) zero `@Image`/`@Video` tags anywhere; (2) zero banned negative phrasing in `frame0_prompt` or `h3_prompt`; (3) every `non_diegetic_music == "N/A"`, `foley_prompt` contains diegetic SFX only, and every spoken line ends with `.`; (4) contiguous 0-based active sockets within caps (`ref_image_0..8`, `ref_video_0..2`, `ref_audio_0..2`, total visual `<= 12`, `ref_image_size == "match"`) with exact 1-to-1 `<Picture N>`/`<Video N>`/`<Audio N>` coverage and zero orphan sockets; (5) **Face-Ref-Free Insert & Pillow-Shot Locks** honored (`insert_hands_feet` has zero `*_sheet_clip1.mp4`/`*_sheet.mp4`/`*_secondary.png`; `pillow_shot` has zero `CHAR_*` refs), zero raw `#HEX` codes inside `frame0_prompt`/`h3_prompt`, zero `[sigh]`/`[chuckle]` tags inside `<d>...</d>`, and `detailed_description` is `350–500` words with Painted-CGI style opener before `[Shot 1]`, zero `(Sx)` markers in `retention_analysis`, and all 6 positive `HARD LOCKS`; (6) `width x height` matches route (`864x480` or `1344x768`), `anime_cadence` is `false`, `fastderope_match_exposure` is `true`, `cpp_layout` never duplicates blockout video into `ref_video_*` without `use_external_refmod: true`, and `layout_frame0_*` never enters MiniMax H3 `ref_image_*` (optional Node-A-only `frame0_layout_ref`).
