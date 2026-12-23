---
trigger: model_decision
description: Studio continuity and staging planning rules (Stage-1 asset bible, Video Character Sheets, Wind-Test state clips, C++20 stand-in color legend, one-job reference roles, 12-block directing brief, HARD LOCKS).
---
# Production Continuity — Studio Staging & Asset Rules

> **Delegation:** Follow `AGENTS.md` for global locks (`17k+5` frame grid, `non_diegetic_music: N/A`, `<Picture N>`/`<Subject N>`/`<Video N>`/`<Audio N>` tags, and 3-way prompt precedence). Delegate camera moves and lens rationale to `.agents/skills/shot-director`, 6-section IR syntax to `h3-prompt-writing` + `minimax-h3-prompt-enhancer`, asset templates to `ai-film-backbone`, and QC/editing to `watch` + `ffmpeg-skill`.

## 1. Stage-1 Recurring Asset Bible (Build Once Before Any Scene)
- **Lead Characters (`CHAR_A`, `CHAR_B`, ...):** Full-body front view on seamless pure white, soft even overhead light, faint ground shadow, zero clutter — paired with the genre's secondary sheet (rom-com: 6-panel expression sheet; action: weapon/prop sheet; drama: emotional-lighting moodboard).
- **Contrasting Secondary Silhouettes:** Give paired supporting leads or rivals unmistakably distinct builds/heights/coats so wide shots stay instantly readable.
- **Tight-Cluster Crowd Sheet (`CROWD_SHEET`):** ONE 15–20 person group photo tightly packed on pure white (tall back row, medium middle, shorter front, matching film palette) so background extras never drift across cuts.
- **3-Value-Plane Location Master Plates (`LOC_1`, `LOC_2`, ...):** Explicit light mass / midtone / dark mass and foreground / midground / background depth separation. Unify clashing paint grain via targeted surgical edits rather than rerolling from scratch.

## 2. Stage-1 Living Reference Recipes (White-Void Studio Clips)
- **Video Character Sheet (Per Main Lead, `0.5 MP`, 24 fps):**
  - *Default T4 Split (Two `124f` / `5.17 s` clips):* Clip 1 = chest-up static greeting + micro-expressions (locks face & acting); Clip 2 = full-body head-to-shoes **360° clockwise orbit** at chest height with subtle in-place weight shifts (feet planted, never turning to follow camera).
  - *Single-Clip Exception (`277f` / `11.54 s` or `294f` / `12.25 s`, 1 hard cut at `4.0 s`):* Combines Clip 1 (`0–4 s`) and Clip 2 (`4–12 s`) in one pass when T4 memory permits.
- **Locked-Off Wind-Test / State-Change Clips:** For recurring altered states (rain-soaked, disheveled, soot-stained, battle-scuffed), animate a locked-off white-void clip from the clean base image where **body, pose, hands, and expression remain statue-still** while wind/rain/debris moves ONLY hair and clothing until settled; extract the settled final frame (`CHAR_A_rain_soaked.png`, `CHAR_A_scuffed.png` matching lowercase `wind_test_states`).

## 3. C++20 Stand-In Color Legend & 2D Placement Maps
For `cpp_layout` and `cpp_choreo_dump` shots (`cpp_engine/rasterizer.cpp`, zero Blender, zero stick skeletons):
- `ORANGE` (`#FF8C00`) = Lead A (`CHAR_A`)
- `BLUE` (`#1E90FF`) = Lead B (`CHAR_B`)
- `BLACK` (`#1A1A1A`) / `WHITE` (`#F2F2F2`) = Primary Rival Pair or Secondary Leads
- `RED` (`#DC2626`) = Background Crowd / Henchmen (`CROWD_SHEET`)
- `PURPLE` (`#9333EA`) = **Special Trigger Extra** (flags the exact crowd actor performing a gag/action in the blockout; prompt maps `PURPLE` to render using `RED` `CROWD_SHEET` character design)
- `GREEN` (`#16A34A`) / `PINK` (`#EC4899`) = Hero Vehicle or Giant Dynamic Prop
- **2D Color-Dot Placement Map:** Emit `placement_map_{shot_id}.png` whenever **3+ characters overlap** so left-to-right slots never swap.

## 4. Local Per-Shot `REFERENCE ROLES` (Asset IDs -> `<Picture N>` / `<Video N>`)
Web Neon references inputs by **Asset ID** (`CHAR_A`, `LOC_1`, `PROP_1`, `PREVIS_S01`); `03-h3-prompt-compiler` binds them locally per shot to exact `<Picture N>` / `<Subject N>` / `<Video N>` / `<Audio N>` tags (never hardcode `<Picture 1>` to Lead A). Every shot's `retention_analysis` MUST state what each input **controls AND ignores**:
- C++ blockout (`<Video N>`) -> **Controls:** camera path, blocking, pacing, scale ONLY. **Ignores:** colored boxes and placeholder geometry.
- Video Character Sheet (`<Video N>`) -> **Controls:** face, proportions, Painted-CGI finish, costume ONLY. **Ignores:** white void, greeting pose, studio lighting.
- State / Frame-0 Guide (`<Picture N>`) -> **Controls:** current physical state and Frame-1 spatial composition.
- Location Plate (`<Picture N>`) -> **Controls:** architecture, materials, painted texture, chiaroscuro palette ONLY. **Ignores:** static reference framing during camera moves.
- Detail / Prop Insert (`<Picture N>`) -> **Controls:** grip or detail ONLY (*"Detail reference only — does NOT introduce separate close-up cuts"*).

## 5. Web Neon 13-Block Directing Brief & `HARD LOCKS`
Every Web Neon Act brief (`act_XX_notes.md`) covers these 13 creative blocks (which `03-h3-prompt-compiler` compiles into `h3-prompt-writing`'s 6-section `Ref2VA` IR):
`SCENE CONTEXT` -> `REFERENCE ROLES` -> `LOCATION MAP` -> `MID-ACTION FIRST FRAME (x/y % + subject scale + #HEX Color Script)` -> `FORMAT & DURATION` -> `OPTICS (shot-director lens rationale; e.g., ~29°/85mm tight, ~47°/50mm normal, ~63°/35mm wide, ~84°/24mm dynamic)` -> `CAMERA (shot-director move + stop point)` -> `ACTION TIMING (beat seconds + staged reaction order)` -> `STYLE & 2D FX` -> `PHYSICS` -> `SINGLE-KEY LIGHTING` -> `DIEGETIC AUDIO (NO MUSIC)` + **`HARD LOCKS`** -> `TRANSITION OUT` (Block 13 per `cinematic-scene-craft.md`).

- **Cut-Timing Rule:** Internal cuts inside one `Pika H3 Flex` clip can shift `0.2–0.3 s`; place razor-tight comedic punchlines on explicit single-shot cut boundaries trimmed locally via `ffmpeg-skill`.
- **Mandatory `HARD LOCKS` (Folded into `detailed_description`):** `CAST LOCK` (exact headcount), `HANDS LOCK` (left/right prop ownership), `PROP LOCK` (intact state/spot), `SCREEN-DIRECTION LOCK` (travel/left-right axis), `ANATOMY LOCK` (solid on-model limbs), `LIGHT LOCK` (consistent key direction).
- **Editorial Discipline:** Cherry-pick the strongest opening from Take 1 into the sharpest reaction from Take 2; on delicate crowded rom-com punchlines, render clean foreground acting first and add slow background passersby in an optional edit pass if extras distract. Assemble rolling Act rough cuts (`04_renders/act_XX/`) before final mastering.
