# Genre Profile — Rom-Com (Planning Delta)

## 1. Story & Comedy Rhythm
- **Conflict Engine:** High-friction banter masking vulnerability underneath pride (rivals-to-crush, forced proximity, prideful sabotage, earnest overthinking).
- **Pacing:** Alternate snappy `124f` (`5.17 s`) banter exchanges with **1.5–2.5 s awkward-silence reaction holds** carried by macro eye-darts, blushes, and deadpan stares.
- **Staged Reaction Arc:** Build comedy in 3 readable steps: *calm/confusion -> sudden internal realization -> contained physical freeze or sharp punchline* (never instant cartoonish flailing).

## 2. Shot Mix & Hybrid Route Targets
- **Previs Split:** `closeup_acting` **~65%** (skip C++20; pure Frame-0 + lip-sync for eye/brow acting) | `cpp_layout` **~30%** (awkward two-shots, walk-and-talks) | `cpp_choreo_dump` **~5%** (spills, trips, slapstick).
- **Hybrid Route (`--route hybrid`):** `route_B_hero` **~45%** (0–15s hook, macro eye-contact/confession close-ups, 2D-FX blush/steam gags, final twist button) | `route_A_relay` **~55%** (OTS banter, reaction cutaways, inserts).

## 3. Stage-1 Secondary Asset & Palette Accents
- **Secondary Sheet:** Mandatory **3-view turnaround sheet** (`CHAR_X_turnaround.png`) + **6-panel comedic expression sheet** per lead on clean neutral off-white (`neutral`, `flustered blush`, `panicked wide-eyed`, `deadpan unimpressed`, `smug grin`, `genuine soft laugh` — 6 unmistakably distinct silhouettes).
- **Lighting & Color Accent:** Bright natural daylight, warm interior lamps, or crisp evening rain reflections in neat scenic real-world settings; gentle warm amber/rose practical accents for flustered/tender turns and cool slate shadows for deadpan rejection gags; 2D hand-drawn FX for subtle blush cross-hatching, steam curls, raindrop bursts, and tiny comedic spark flecks.

## 4. Camera Tendencies & Node-B Overrides
- **Camera Direction (Delegated to `05-camera-and-shot-directing.md`):** Let `shot-director` freely choose any move and lens rationale (`cpp_engine/camera_presets.h` supports all universal cinematography primitives plus `custom_keyframes` splines). Rom-com beats typically favor deadpan slow push-ins, gentle handheld OTS drift, snappy crash zooms or whip reactions on blunders, shallow rack focuses from prop clues to blushing faces, and locked static two-shots for awkward silence.
- **ControlNet 2.0 Override:** Single stream (`layout` or `depth`), `strength: 0.70`, `end_percent: 0.45`.
- **Finishing Override:** `FastDerope` `motion_gate: 0.05` (auto-skips calm banter, cleans sudden slapstick), `Satsuei` `bloom_threshold: 0.85`.

## 5. Audio Direction & Manifest Event Schema
- **TTS Tone:** Lively conversational acting (`Chatterbox` exaggeration `0.55–0.75` for flustered/smug banter; `0.35–0.45` for sincere beats; may sparingly use the 9 verified `Chatterbox-Turbo` tags `[sigh]`, `[chuckle]`, `[gasp]`, etc., per `02-cinematic-scene-craft.md`).
- **Foley Palette:** Rain on umbrella, cup clinks, cloth rustle, chair creaks, quick sneaker scuffs, quiet sighs.
- **BGM, Silence & Subjective Drops:** Intimate close-mic felt upright piano with warm playful pizzicato/chamber accents (`-10 dB` sidechain duck under speech; continuous Stem-4 room-tone underneath). Tag deadpan freezes (`punchline_drop`: `{"type": "punchline_drop", "time_sec": 3.2, "duration_sec": 0.9}`) and stunned/overwhelmed emotional shutouts (`muffle_drop`: `{"type": "muffle_drop", "time_sec": 3.0, "duration_sec": 1.4}` -> 420 Hz low-pass in `assemble_3stem.py`).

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
- **Camera Direction (Delegated to `05-camera-and-shot-directing.md`):** Let `shot-director` freely choose any move and lens rationale (`cpp_engine/camera_presets.h` supports all universal cinematography primitives plus `custom_keyframes` splines). Action beats typically favor low-angle tracking chases, dynamic orbits around clashing fighters, whip pans on dashes/projectiles, steep dive tilts, foreground lateral sweeps, and physical impact jolts.
- **ControlNet 2.0 Override:** Single stream (`layout`, `depth`, or `canny`), `strength: 0.75–0.80`, `end_percent: 0.50–0.55`.
- **Finishing Override:** `FastDerope` `motion_gate: 0.04` (active smear cleanup), `Satsuei` `bloom_threshold: 0.82` (accentuates glowing 2D sparks/arcs).

## 5. Audio Direction & Manifest Event Schema
- **TTS Tone:** Breathless, urgent, low-growl or shouted callouts (`Chatterbox` exaggeration `0.65–0.85`). Keep combat lines ultra-short (3–6 words max).
- **Foley Palette:** Concrete footfalls, sharp cloth snaps, metallic blade rings, spark crackles, concussive air-burst whooshes, gritty knee slides.
- **BGM & Impact Cues:** Driving hybrid-orchestral / dark-synth-percussion continuous score (`-9 dB` sidechain duck under speech). Tag every major clash, landing, or explosion in `shot_manifest.json` -> `audio_events`:
  `{"type": "impact_frame", "time_sec": 2.6, "duration_sec": 0.3}` (applies `+2..3 dB` low-end transient accent + subtle `0.15–0.25 s` J/L cut overlap in `assemble_3stem.py`).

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
- **Camera Direction (Delegated to `05-camera-and-shot-directing.md`):** Let `shot-director` freely choose any move and lens rationale (`cpp_engine/camera_presets.h` supports all universal cinematography primitives plus `custom_keyframes` splines). Drama beats typically favor creeping slow pushes past dark foreground silhouettes, telephoto rack focuses between eyes and objects, layered doorframe depth frames, meditative circling two-shots, and low-angle emotional reveals.
- **ControlNet 2.0 Override:** `depth` (characters hidden from depth buffer), `strength: 0.70`, `end_percent: 0.45`.
- **Finishing Override:** `FastDerope` `motion_gate: 0.06`, `Satsuei` `bloom_threshold: 0.85`.

## 5. Audio Direction & Manifest Event Schema
- **TTS Tone:** Worn, intimate, hushed natural acting (`Qwen3-TTS-1.7B` bf16 primary; `Chatterbox` exaggeration `0.25–0.40` if used). Hold deliberate 1–3 s pauses before decisive lines.
- **Foley Palette:** Ticking clock, harmonic electrical hum, metallic switch clicks, swaying hanging tools, quiet breathing, soft deep detonation resolving into a pure tone.
- **BGM & Tension Cues:** Continuous low cello ostinato / dark atmospheric score (`-8 dB` gentle sidechain duck under speech). Use `audio_events` sparingly for breath-holding silence before a reveal (`{"type": "punchline_drop", "time_sec": 3.0, "duration_sec": 1.2}`) or climax ignition (`{"type": "impact_frame", "time_sec": 1.8, "duration_sec": 0.4}`).
