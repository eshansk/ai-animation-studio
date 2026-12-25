---
trigger: model_decision
description: Pure planning delta for action (fights, chases, sci-fi/fantasy combat in Painted CGI). Defines choreography pacing, shot mix, secondary sheet, camera tendencies, ControlNet/finishing overrides, and audio cues.
---
# Genre Profile — Action (Planning Delta)

## 1. Story & Choreography Rhythm
- **Conflict Engine:** Escalating tactical problem-solving under lethal or high-stakes pressure — every beat shifts spatial advantage (high ground lost, weapon disarmed, environment weaponized).
- **Geography & Real-Time Weight:** Lock left-to-right spatial geography on Frame 1 (`SCREEN-DIRECTION LOCK`) and run combat in **real time** (no floaty slow-motion). Convey force via anticipation crouches, weighted heel strikes, camera impact jolts, and explosive **2D hand-drawn spark/shockwave FX** on stepped 2s timing.

## 2. Shot Mix & Hybrid Route Targets
- **Previs Split:** `closeup_acting` **~20%** (stare-downs, breath beats, battle callouts) | `cpp_layout` **~50%** (chases, rooftop leaps, orbiting face-offs) | `cpp_choreo_dump` **~30%** (multi-fighter clashes with `external_refmod` early decay).
- **Hybrid Route (`--route hybrid`):** `route_B_hero` **~50%** (0–15s hook, major 2D-over-3D FX clashes/ignitions [budget **3 takes**], hero wide choreography, climax blow) | `route_A_relay` **~50%** (whip-cuts, weapon-grip/footwork inserts, reaction flashes).

## 3. Stage-1 Secondary Asset & Palette Accents
- **Secondary Sheet:** Mandatory **3-view turnaround sheet** (`CHAR_X_turnaround.png`) + **weapon/hero-prop detail sheet** (RGBA cutout via `Qwen-Image 2.1` when isolated) + altered battle-worn state frame per lead (`state_gen_mode: "image"` default on Node A, or vertical 3:4 `"windtest"` fallback) + unmistakably contrasting rival silhouettes.
- **Chiaroscuro Accent:** Deep industrial teal/charcoal shadows cut by stark directional amber/crimson/electric-magenta rim lights; sweep dark foreground silhouettes (girders, vents, railings) across the lens for velocity.

## 4. Camera Tendencies & Node-B Overrides
- **Camera Direction (Delegated to `.agents/skills/shot-director`):** Let `shot-director` freely choose any move and lens rationale (`cpp_engine/camera_presets.h` supports all universal cinematography primitives plus `custom_keyframes` splines). Action beats typically favor low-angle tracking chases, dynamic orbits around clashing fighters, whip pans on dashes/projectiles, steep dive tilts, foreground lateral sweeps, and physical impact jolts.
- **ControlNet 2.0 Override:** Single stream (`layout`, `depth`, or `canny`), `strength: 0.75–0.80`, `end_percent: 0.50–0.55`.
- **Finishing Override:** `FastDerope` `motion_gate: 0.04` (active smear cleanup), `Satsuei` `bloom_threshold: 0.82` (accentuates glowing 2D sparks/arcs).

## 5. Audio Direction & Manifest Event Schema
- **TTS Tone:** Breathless, urgent, low-growl or shouted callouts (`Chatterbox` exaggeration `0.65–0.85`). Keep combat lines ultra-short (3–6 words max).
- **Foley Palette:** Concrete footfalls, sharp cloth snaps, metallic blade rings, spark crackles, concussive air-burst whooshes, gritty knee slides.
- **BGM & Impact Cues:** Driving hybrid-orchestral / dark-synth-percussion continuous score (`-9 dB` sidechain duck under speech). Tag every major clash, landing, or explosion in `shot_manifest.json` -> `audio_events`:
  `{"type": "impact_frame", "time_sec": 2.6, "duration_sec": 0.3}` (applies `+2..3 dB` low-end transient accent + subtle `0.15–0.25 s` J/L cut overlap in `assemble_3stem.py`).
