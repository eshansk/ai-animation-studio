---
trigger: model_decision
description: Painted CGI x A Silent Voice cinematic scene craft rule (Act #HEX Color Scripts, Naoko Yamada unspoken staging/inserts/pillow shots, face-ref-free insert lock, Block 13 TRANSITION OUT, and Kensuke Ushio sound/silence/muffle direction).
---
# Cinematic Scene Craft — Painted CGI × *A Silent Voice*

> **Strict Visual-vs-Grammar Lock (NEVER Confuse These Two):**
> - **Visual Look = Clean Scenic Painted CGI:** Grounded 24 fps sculpted 3D characters with matte painterly shading inside neat, luminous real-world scenic animated environments, story-motivated lighting (bright daylight, golden hour, warm interiors, or crisp evening rain — deeper chiaroscuro when drama/action calls for it), readable foreground depth, and `HARD MEDIA SPLIT` flat hand-drawn 2D FX on stepped 2s. **NEVER** drift into live-action photography, Pixar toy plastic, or dark steampunk grime.
> - **Directing, Transitions & Sound = *A Silent Voice* (Naoko Yamada × Kensuke Ushio):** Borrow camera empathy, unspoken physical subtext, emotional cut grammar, and tactile silence/music design — rendered entirely inside our Painted CGI look.

## 1. Act-to-Act Color Script (Planning Table Only — Plain Color Words in Prompts)
Do NOT leave lighting static across Acts. In `master_bible.md` and `shot_manifest.json`, define a per-Act Color Script (hex codes are strictly for planning continuity — translate them into natural painterly color words inside FLUX.2, Qwen-Image, and MiniMax H3 prompts; adapt freely to bright daylight or golden-hour settings for sunlit stories — evening example below):
- **Act 1 (Friction / Guarded Distance):** Cool desaturated slate-blue shadows (`#1B2A38`), damp steel midtones (`#4A5C6A`), restrained practical tungsten key (`#D89A4E`).
- **Act 2 (Complication / Unspoken Tension):** Deep indigo-teal shadow recesses (`#16222E`), sharpened contrasting rim light (crimson-magenta `#C94A6A` or pale cyan `#5EA8B8`) isolating faces in chiaroscuro.
- **Act 3 (Emotional Thaw / Payoff):** Shadows lift slightly into warm slate-plum (`#2A2433`), motivated golden-amber key light (`#E8A847`) and soft rose-amber bounce (`#DF8B72`) climbing cheekbones and cloth folds while keeping dark foreground silhouettes intact.

## 2. Naoko Yamada Unspoken Visual Subtext (Break Talking-Head Monotony)
In every ~1-minute Act (10–12 shots), intentionally weave **2–4 non-dialogue / subtext beats** instead of cutting back and forth between centered faces:
- **Feet, Shoes & Hands Inserts (`shot_function: "insert_hands_feet"`):** Drop the camera below eye level to read inner hesitation — inward-turned wet sneakers pausing at a curb, fingers white-knuckling an umbrella shaft, two hands reaching for the same latch and pulling back.
- **Foreground Emotional Barriers (`cpp_layout`):** When characters are guarded or bickering, place a real painted foreground object physically dividing them across the frame (umbrella shaft, bridge railing bar, doorframe edge, wet glass mullion) or offset their vertical height on steps/curbs. Remove the divider only at the emotional breakthrough.
- **Cropped Shy Framing & Negative Space:** When a character avoids eye contact or feels flustered, crop the taller/intimidating character's eyes above the top frame edge or park the protagonist off-center against clean architectural negative space — then snap to balanced eye-level framing when pride drops.
- **Reflections & Symbolic Motifs:** Mirror emotional beats in rain puddles, shop glass, or umbrella ribs; echo recurring props (`PROP_1`) across Acts.
- **Quiet Pillow Shots (`shot_function: "pillow_shot"`):** Insert 1–2 short breathing shots per film (`124f` trimmed cleanly or held still — rain ripples in a pavement puddle, sunlit curtains swaying, streetlamp light trembling on wet asphalt, no characters, no speech) immediately after a heavy line so the emotion lands before the next scene.
- **Graphic 2D Emotional Metaphors (`HARD MEDIA SPLIT`):** Use flat jagged 2D hand-drawn ink/gouache marks on stepped 2s (blush cross-hatching, tiny shock sparks, floating rain-glint motes) over smooth 24 fps 3D acting — strictly as painted graphic overlays, never cartoonish body distortion.

## 3. Face-Ref-Free Insert & Pillow-Shot Routing Lock (CRITICAL)
To stop `FLUX.2` and `MiniMax H3` from forcing unwanted faces into inserts or empty environmental beats:
- **`shot_function: "insert_hands_feet"`:** **NEVER** attach `CHAR_X_sheet_clip1.mp4`, single-clip `CHAR_X_sheet.mp4`, OR **`CHAR_X_secondary.png`** (all contain face close-ups!) to `ref_video_*` or `ref_image_*`. Attach only full-body `CHAR_X_clean.png` (or `CHAR_X_turnaround.png` / `CHAR_X_sheet_clip2.mp4`) + active `LOC_X` plate + active `PROP_X.png`, and state explicitly in `retention_analysis`: `attribute_transfer — controls coat sleeve, cuff, shoe/hand paint texture only; face stays out of frame.` If a character speaks off-screen during an `insert_hands_feet` shot, Node A still generates `tts_{shot_id}.wav` for post-mix, but Subagent 03 MUST set `sockets.lipsync_dialogue_wav: null` and omit `<d>...</d>` tags so MiniMax H3 never hallucinates a talking face into frame.
- **`shot_function: "pillow_shot"`:** Set `character_ids: []`, `character_states: {}`, `dialogue: []`, and `previs_mode: "closeup_acting"` (unless complex camera tracking needs `cpp_layout`). Attach **ONLY** active `LOC_X` plate(s) (`LOC_X_plate.png` / `LOC_X_reverse.png` / `LOC_X_detail.png`, + optional `PROP_X.png`), zero `CHAR_*` references, and write positive empty-set `HARD LOCKS` (`CAST LOCK: unoccupied environmental pillow shot with zero figures entering frame; HANDS LOCK: empty architectural/prop composition...`).

## 4. Block 13 — `TRANSITION OUT -> NEXT SHOT` (Explicit Cut Grammar)
Every shot in `act_XX_notes.md` MUST end with **Block 13: `TRANSITION OUT`** choosing one verified transition type (keep 80%+ of cuts as crisp `hard_cut` so special transitions hit hard):

| `transition_out.type` | `duration_sec` | Timeline Clock Effect | When to Use It |
|---|---|---|---|
| `hard_cut` | `0.0` | `0.000 s` (exact) | Default banter, snappy comedic timing, sudden smash-cut to awkward silence. Pair with J/L audio overlap (`0.20–0.45 s`). |
| `amber_flash` | `0.25–0.40` | `0.000 s` (zero-drift dip via `#FFE8C2`) | Memory flash, warm sunlight/lamp flare overwhelm, emotional realization without bleaching shadow depth. |
| `dip_black` | `0.35–0.50` | `0.000 s` (zero-drift dip) | Major Act break, passage of time, quiet breath after a heavy confession. |
| `dissolve` | `0.35–0.50` | Overlaps next shot by `duration_sec` (`xfade=fade`) | Rare tender passage-of-time or reflection bridge (max 1–2 per film; **NEVER** place dialogue inside the final `duration_sec` tail, and **NEVER** on the final shot of the film). |

- **Graphic / Motion Match Cut (uses `hard_cut`):** Script Shot N's final `0.5 s` silhouette and screen `x/y %` (e.g., closing umbrella curve at center `x=50%`) to match Shot N+1's `MID-ACTION FIRST FRAME` / `frame0_prompt` (e.g., arched bridge railing or sliding train door at `x=50%`).

## 5. Kensuke Ushio Sound, Silence & Subjective Audio Craft
- **Sparse Close-Mic Felt-Piano Score (`bgm_spec`):** For rom-com/drama, prompt `ACE-Step 1.5` using pure positive instrumental phrasing (NEVER negative tokens like `"no vocals"`/`"no drums"` — Node A forces `lyrics=""` and `language="unknown"` automatically): *"pure instrumental acoustic chamber score, intimate close-mic felt upright piano with soft wooden hammer warmth, sparse delicate chords, gentle chamber strings, wide breathing space, warm natural studio room."* Let `assemble_3stem.py` carve the dramatic pauses deterministically.
- **Continuous Stem-4 Location Room-Tone (`ambience_prompt` + `room_acoustic`):** Give every location in `asset_manifest.json` a concrete 12-second positive ambient bed (`ambience_prompt`, e.g., *"steady evening rain pattering softly on wet city pavement and distant street drainage, continuous outdoor ambient room-tone bed"*) plus its acoustic space (`exterior_rain`, `small_room`, `hallway`, `exterior_open`, or `dry`) so dialogue sits naturally inside the room via convolution reverb and hard cuts never drop into digital vacuum.
- **Tactile Micro-Foley (`foley_prompt`):** Always specify physical contact materials (wet rubber sneaker squeak on tile, crisp umbrella catch click, damp coat brush, gentle exhale, ceramic mug clink) — never vague "ambient sounds".
- **3 Deterministic Emotional Audio Events (`shot_manifest.json -> audio_events[]`):**
  1. `punchline_drop`: Hard-mutes BGM to dead silence (`-60 dB` cosine ramp) for `0.6–1.8 s` on deadpan freezes, awkward realizations, or confessions (while Stem-4 room tone keeps the world breathing!).
  2. `impact_frame`: Adds `+2.5 dB` sub-160 Hz transient weight on physical hits, slams, or 2D-FX ignitions.
  3. `muffle_drop`: Smooth cosine-enveloped **low-pass filter (`420 Hz`)** across the mix for `1.2–3.0 s` — recreating *A Silent Voice*'s signature subjective "underwater / social-anxiety shutout" moment right when a character gets overwhelmed or stunned.
- **Optional Expressive Voice Tags (`Chatterbox-Turbo` Only):** On English `romcom`/`action` dialogue lines only, you may sparingly insert verified paralinguistic cues (`[clear throat]`, `[sigh]`, `[shush]`, `[cough]`, `[groan]`, `[sniff]`, `[gasp]`, `[chuckle]`, `[laugh]`) inside a spoken sentence ending with `.` (e.g., `"[sigh] Fine, take the umbrella."`). Never invent unsupported tags.
