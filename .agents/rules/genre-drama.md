---
trigger: model_decision
description: Pure planning delta for drama, thriller, or sci-fi character piece in Painted CGI. Defines pacing, shot mix, secondary sheet, camera tendencies, ControlNet/finishing overrides, and audio cues.
---
# Genre Profile — Drama / Sci-Fi Thriller (Planning Delta)

## 1. Story & Emotional Performance Rhythm
- **Conflict Engine:** Unspoken subtext, moral fracture, and quiet dread building toward one irreversible choice.
- **Pacing:** Use **`158f` (`6.58 s`)** or **`175f` (`7.29 s`)** when a slow rack focus or 3-second silent hesitation carries the emotional turn; keep standard coverage at `124f` (`5.17 s`).
- **Micro-Acting:** Favor restrained glances, jaw tension, trembling fingers, slow exhales, and half-lit profiles emerging from shadow over overt shouting.

## 2. Shot Mix & Hybrid Route Targets
- **Previs Split:** `closeup_acting` **~55%** (skip C++20; pure Frame-0 + lip-sync for macro painted-CGI eye highlights & practical glow on skin) | `cpp_layout` **~40%** (character-free `Env-Depth` slow pushes past hanging silhouettes, doorframe reveals, circling two-shots) | `cpp_choreo_dump` **~5%** (rare physical lunges).
- **Hybrid Route (`--route hybrid`):** `route_B_hero` **~50%** (0–15s hook, `158f`/`175f` rack-focus close-ups, practical-glow ignition/reveal [budget **3 takes**], emotional climax) | `route_A_relay` **~50%** (atmospheric inserts & secondary coverage).

## 3. Stage-1 Secondary Asset & Palette Accents
- **Secondary Sheet:** Mandatory **3-view turnaround sheet** (`CHAR_X_turnaround.png`) + **emotional-lighting keyframe moodboard** (showing warm key vs. cool shadow vs. practical rim sculpting the lead's face) alongside clean everyday contemporary sets and hero props.
- **Chiaroscuro Accent:** Maximum shadow sculpture (half-faces carved in dark teal/blue, single motivated light pooling across desks/floors, painted dust motes, flat 2D hand-drawn energy/smoke breaking stillness at the climax).

## 4. Camera Tendencies & Node-B Overrides
- **Camera Direction (Delegated to `.agents/skills/shot-director`):** Let `shot-director` freely choose any move and lens rationale (`cpp_engine/camera_presets.h` supports all universal cinematography primitives plus `custom_keyframes` splines). Drama beats typically favor creeping slow pushes past dark foreground silhouettes, telephoto rack focuses between eyes and objects, layered doorframe depth frames, meditative circling two-shots, and low-angle emotional reveals.
- **ControlNet 2.0 Override:** `depth` (characters hidden from depth buffer), `strength: 0.70`, `end_percent: 0.45`.
- **Finishing Override:** `FastDerope` `motion_gate: 0.06`, `Satsuei` `bloom_threshold: 0.85`.

## 5. Audio Direction & Manifest Event Schema
- **TTS Tone:** Worn, intimate, hushed natural acting (`Qwen3-TTS-1.7B` bf16 primary; `Chatterbox` exaggeration `0.25–0.40` if used). Hold deliberate 1–3 s pauses before decisive lines.
- **Foley Palette:** Ticking clock, harmonic electrical hum, metallic switch clicks, swaying hanging tools, quiet breathing, soft deep detonation resolving into a pure tone.
- **BGM & Tension Cues:** Continuous low cello ostinato / dark atmospheric score (`-8 dB` gentle sidechain duck under speech). Use `audio_events` sparingly for breath-holding silence before a reveal (`{"type": "punchline_drop", "time_sec": 3.0, "duration_sec": 1.2}`) or climax ignition (`{"type": "impact_frame", "time_sec": 1.8, "duration_sec": 0.4}`).
