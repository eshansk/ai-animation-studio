---
trigger: model_decision
description: Pure planning delta for romcom (romantic comedy in Painted CGI). Defines comedy pacing, shot mix, secondary sheet, camera tendencies, ControlNet/finishing overrides, and audio cues.
---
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
- **Camera Direction (Delegated to `.agents/skills/shot-director`):** Let `shot-director` freely choose any move and lens rationale (`cpp_engine/camera_presets.h` supports all universal cinematography primitives plus `custom_keyframes` splines). Rom-com beats typically favor deadpan slow push-ins, gentle handheld OTS drift, snappy crash zooms or whip reactions on blunders, shallow rack focuses from prop clues to blushing faces, and locked static two-shots for awkward silence.
- **ControlNet 2.0 Override:** Single stream (`layout` or `depth`), `strength: 0.70`, `end_percent: 0.45`.
- **Finishing Override:** `FastDerope` `motion_gate: 0.05` (auto-skips calm banter, cleans sudden slapstick), `Satsuei` `bloom_threshold: 0.85`.

## 5. Audio Direction & Manifest Event Schema
- **TTS Tone:** Lively conversational acting (`Chatterbox` exaggeration `0.55–0.75` for flustered/smug banter; `0.35–0.45` for sincere beats; may sparingly use the 9 verified `Chatterbox-Turbo` tags `[sigh]`, `[chuckle]`, `[gasp]`, etc., per `cinematic-scene-craft.md`).
- **Foley Palette:** Rain on umbrella, cup clinks, cloth rustle, chair creaks, quick sneaker scuffs, quiet sighs.
- **BGM, Silence & Subjective Drops:** Intimate close-mic felt upright piano with warm playful pizzicato/chamber accents (`-10 dB` sidechain duck under speech; continuous Stem-4 room-tone underneath). Tag deadpan freezes (`punchline_drop`: `{"type": "punchline_drop", "time_sec": 3.2, "duration_sec": 0.9}`) and stunned/overwhelmed emotional shutouts (`muffle_drop`: `{"type": "muffle_drop", "time_sec": 3.0, "duration_sec": 1.4}` -> 420 Hz low-pass in `assemble_3stem.py`).
