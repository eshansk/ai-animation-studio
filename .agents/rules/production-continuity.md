---
trigger: model_decision
description: Studio continuity and staging planning rules (Stage-1 asset bible, Video Character Sheets, Wind-Test state clips, C++20 stand-in color legend, one-job reference roles, 12-block directing brief, HARD LOCKS).
---
# Production Continuity — Studio Staging & Asset Rules

> **Delegation:** Follow `AGENTS.md` for global locks (`17k+5` frame grid, `non_diegetic_music: N/A`, `<Picture N>`/`<Subject N>`/`<Video N>`/`<Audio N>` tags, and 3-way prompt precedence). Delegate camera moves and lens rationale to `.agents/skills/shot-director`, 6-section IR syntax to `h3-prompt-writing` + `minimax-h3-prompt-enhancer`, asset templates to `ai-film-backbone`, and QC/editing to `watch` + `ffmpeg-skill`.

## 1. Full Multi-Angle Stage-1 Recurring Asset Bible (Build Once Before Any Scene)
Build a **complete, mutually locked Stage-1 library (~20–30 assets)** upfront so characters, sets, and props survive every camera angle — while each individual shot binds ONLY the exact 3–5 references it needs:
- **Lead & Supporting Characters (`CHAR_A`, `CHAR_B`, ...):** Full-body front view (`CHAR_X_clean.png`, `1024×1024`) on seamless neutral light-grey/off-white with unified **7.5-head proportions** + mandatory **3-view orthographic turnaround** (`CHAR_X_turnaround.png`, `1344×768`: front, side profile, back derived via `ReferenceLatent` from `CHAR_X_clean.png`) + genre secondary sheet (`CHAR_X_secondary.png`, `1344×768`; rom-com: 6 unmistakably distinct expression silhouettes; action: weapon/prop sheet; drama: lighting moodboard). Chain supporting cast (`CHAR_B..`) and `CROWD_SHEET` via `style_ref_from: "CHAR_A_clean.png"` so the entire cast shares one unified movie look.
- **Contrasting Secondary Silhouettes:** Give paired supporting leads or rivals unmistakably distinct builds/heights/wardrobes (within the same 7.5-head anatomy family) so wide shots stay instantly readable.
- **Tight-Cluster Crowd Sheet (`CROWD_SHEET`):** ONE 15–20 person group photo tightly packed on clean neutral white (tall back row, medium middle, shorter front, matching film palette) whenever public/group beats appear so background extras never drift across cuts.
- **Multi-Angle 3-Value-Plane Location Kits (`LOC_1`, `LOC_2`, ...):** Primary establishing view (`LOC_X_plate.png`, `1344×768`) with explicit light/midtone/dark value planes + **mandatory 180° reverse view** (`LOC_X_reverse.png`, derived via `ReferenceLatent` from `LOC_X_plate.png`) + optional hero focal angle (`LOC_X_detail.png`, e.g., doorway/counter/table). Unify clashing paint grain or lighting via targeted Qwen-Image 2.1 surgical edits rather than rerolling geometry from scratch.
- **Hero Props, State Variants & Optional Scale Sheet:** `PROP_X.png` (`1024×1024` Qwen-Image 2.1 RGBA) + optional `PROP_X_{state}.png` (`state_variants` via Qwen-Image 2.1 Edit for open/closed/damaged states) + optional `SCALE_REF_*.png` whenever extreme size/height contrast matters.

## 2. Stage-1 Living Reference Recipes (White-Void Studio Clips)
- **Video Character Sheet (Per Main Lead, `0.5 MP`, 24 fps):**
  - *Default T4 Split (Two `124f` / `5.17 s` clips):* Clip 1 = chest-up static greeting + micro-expressions (locks face & acting); Clip 2 = full-body head-to-shoes **360° clockwise orbit** at chest height with subtle in-place weight shifts (feet planted, never turning to follow camera).
  - *Single-Clip Exception (`277f` / `11.54 s` or `294f` / `12.25 s`, 1 hard cut at `4.0 s`):* Combines Clip 1 (`0–4 s`) and Clip 2 (`4–12 s`) in one pass when T4 memory permits.
- **Smart Altered Character States (`state_gen_mode: "image" | "windtest"`):**
  - *Fast Image Default (`"image"`, ~40–55 s/GPU on Node A):* Generate recurring altered states (`CHAR_A_rain_soaked.png`, `CHAR_A_disheveled.png`, etc.) on Node A via single-image `Qwen-Image 2.1 Turbo Edit` (`N = 1`, zero image tags per `web_gemini_skill/studio-showrunner-director/07-image-prompt-craft.md`) from `CHAR_A_clean.png` without burning ~15 min of Node B video quota.
  - *Targeted Vertical 3:4 Wind-Test (`"windtest"`, `576×768` on Node B):* Use a locked-off vertical 3:4 white-void video wind-test (body, pose, hands, and expression statue-still; extract settled frame `CHAR_A_{state}.png`) ONLY if Node A image-edit drifts facial proportions OR a shot needs a **mid-shot physical transformation** using the entire before-and-after `{cid}_{state}_windtest.mp4` video as `<Video N>`.

## 3. C++20 Stand-In Color Legend & 2D Placement Maps
For `cpp_layout` and `cpp_choreo_dump` shots (`cpp_engine/rasterizer.cpp`, zero Blender, zero stick skeletons):
- `ORANGE` (`#FF8C00`) = Lead A (`CHAR_A`)
- `BLUE` (`#1E90FF`) = Lead B (`CHAR_B`)
- `BLACK` (`#1A1A1A`) / `WHITE` (`#F2F2F2`) = Primary Rival Pair or Secondary Leads
- `RED` (`#DC2626`) = Background Crowd / Henchmen (`CROWD_SHEET`)
- `PURPLE` (`#9333EA`) = **Special Trigger Extra** (flags the exact crowd actor performing a gag/action in the blockout; prompt maps `PURPLE` to render using `RED` `CROWD_SHEET` character design)
- `GREEN` (`#16A34A`) / `PINK` (`#EC4899`) = Hero Vehicle or Giant Dynamic Prop (keep giant moving props as simple colored blocks so the video model obeys layout scale and route)
- **2D Color-Dot Placement Map:** Emit `placement_map_{shot_id}.png` whenever **3+ characters overlap** so left-to-right slots never swap.
- **Frame-0 Layout Snapshot (`layout_frame0_{shot_id}.png`):** Exported alongside C++20 previs whenever a complex set or angle benefits from 3D-layout-to-painted-plate grounding.

## 4. Local Per-Shot `REFERENCE ROLES` (Asset IDs -> `<Picture N>` / `<Video N>`)
Web Neon references inputs by **Asset ID** (`CHAR_A`, `LOC_1`, `PROP_1`, `PREVIS_S01`); `03-h3-prompt-compiler` binds them locally per shot to exact `<Picture N>` / `<Subject N>` / `<Video N>` / `<Audio N>` tags (never hardcode `<Picture 1>` to Lead A). Every shot's `retention_analysis` MUST state what each input **controls AND ignores**:
- C++ blockout (`<Video N>`) -> **Controls:** camera path, blocking, pacing, scale ONLY. **Ignores:** colored boxes and placeholder geometry.
- Video Character Sheet (`<Video N>`) -> **Controls:** face, proportions, Painted-CGI finish, costume ONLY. **Ignores:** white void, greeting pose, studio lighting.
- Multi-View Turnaround (`CHAR_X_turnaround` -> `<Picture N>`) -> **Controls:** exact side-profile or back-view costume/hair silhouette (point to the specific panel needed!).
- State / Frame-0 Guide (`<Picture N>`) -> **Controls:** current physical state and Frame-1 spatial composition.
- Location Angle (`LOC_X_plate` / `LOC_X_reverse` / `LOC_X_detail` -> `<Picture N>`) -> **Controls:** architecture, materials, painted texture, and lighting direction for that camera angle ONLY. **Ignores:** static reference framing during camera moves.
- Detail / Prop Insert (`<Picture N>`) -> **Controls:** grip or detail ONLY (*"Detail reference only — does NOT introduce separate close-up cuts"*).

## 5. Web Neon Verbatim Prompt Contract, 13-Block Directing Brief & `HARD LOCKS`
Web Gemini 4 Neon is the **primary prompt author** (Subagents `01` and `03` copy Neon's prompt text verbatim and handle only JSON packaging, schema checks, and socket binding):
- **Mode 1 (`master_bible.md`):** Output copy-ready Stage-1 prompts (`BASE_SHEET_PROMPT`, `TURNAROUND_SHEET_PROMPT`, `SECONDARY_SHEET_PROMPT`, `STATE_PROMPT`, `CROWD_SHEET_PROMPT`, `SCALE_REF_PROMPT`, `PLATE_PROMPT`, `REVERSE_PLATE_PROMPT`, `DETAIL_PLATE_PROMPT`, `PROP_PROMPT`, `STATE_VARIANT_PROMPT`, `AMBIENCE_PROMPT`, `BGM_PROMPT`).
- **Mode 2 (`act_XX_notes.md`):** Every shot covers all 13 creative blocks: `SCENE CONTEXT` -> `REFERENCE ROLES` -> `LOCATION MAP` -> `MID-ACTION FIRST FRAME (x/y % + subject scale)` -> `FORMAT & DURATION` -> `OPTICS (shot-director lens rationale; e.g., ~29°/85mm tight, ~47°/50mm normal, ~63°/35mm wide, ~84°/24mm dynamic)` -> `CAMERA (shot-director move + stop point)` -> `ACTION TIMING (beat seconds + staged reaction order)` -> `STYLE & 2D FX` -> `PHYSICS` -> `LIGHTING` -> `DIEGETIC AUDIO (NO MUSIC)` + **`HARD LOCKS`** -> `TRANSITION OUT` (Block 13 per `cinematic-scene-craft.md`), followed by verbatim `### FRAME0_PROMPT`, `### H3_VIDEO_PROMPT` (6-section IR using Asset IDs), and `### FOLEY_PROMPT`.
- **Cut-Timing Rule:** Internal cuts inside one `Pika H3 Flex` clip can shift `0.2–0.3 s`; place razor-tight comedic punchlines on explicit single-shot cut boundaries trimmed locally via `ffmpeg-skill`.
- **Mandatory 6 Base `HARD LOCKS` + Shot-Specific Custom Locks:** `CAST LOCK` (exact headcount), `HANDS LOCK` (left/right prop ownership), `PROP LOCK` (intact state/spot), `SCREEN-DIRECTION LOCK` (travel/left-right axis), `ANATOMY LOCK` (solid on-model limbs), `LIGHT LOCK` (consistent key direction) — PLUS **1–2 shot-specific custom locks** for fragile physical mechanics (e.g., `PROP STATE LOCK`, `SEATING LOCK`, `GAZE LOCK`).
- **Editorial Discipline:** Cherry-pick the strongest opening from Take 1 into the sharpest reaction from Take 2; promote winning mid-production frames to `02_assets/` when anchoring follow-up shots; on delicate crowded rom-com punchlines, render clean foreground acting first and add slow background passersby in an optional edit pass if extras distract. Assemble rolling Act rough cuts (`04_renders/act_XX/`) before final mastering.
