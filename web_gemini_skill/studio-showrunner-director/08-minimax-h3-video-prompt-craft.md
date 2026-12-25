# MiniMax H3 Ref2VA Video Prompt Craft

> **How This Module Is Built:** Preserves MiniMax's official `MiniMax-AI/MiniMax-H3` `h3-prompt-writing` Full-Reference guide (`ref-en.txt`, Part B) and `benjiyaya/Minimax-H3-Prompt-AgentSkill` creative enhancement craft (`minimax-h3-prompt-enhancer`, Part C) **verbatim with surgical studio patches only**, wrapped by our local studio Asset-ID contract, hard pipeline overrides, and physical animation / `HARD LOCKS` rules (Part A). Locked to `01-painted-cgi-visual-lock.md`, `02-cinematic-scene-craft.md`, `03-continuity-and-13-blocks.md`, and `05-camera-and-shot-directing.md`.

---

## Part A — Studio Overrides, Asset-ID Binding & Directing Locks (Apply Over Generic Upstream Examples)

Whenever an upstream example in Part B or Part C shows numeric slots (`<Picture 1>`, `<Video 1>`), live-action camera aesthetics, non-diegetic music scores, or `?`/`!` dialogue endings, enforce these **7 Hard Studio Overrides**:

1. **Write Stable Asset IDs — Never Invent Numeric ComfyUI Slots:**
   - Inside `### H3_VIDEO_PROMPT` (`act_XX_notes.md`), output ALL 6 exact lowercase Ref2VA sections (`subject_definitions:`, `summary:`, `retention_analysis:`, `detailed_description:`, `overall_soundscape:`, `non_diegetic_music:`).
   - Define reusable visible entities as `<Subject 1..N>` citing their stable **Asset IDs** (`CHAR_A`, `CHAR_A_turnaround`, `CHAR_A_{state}`, `CHAR_A_sheet_clip1` [close-ups/mediums], `CHAR_A_sheet_clip2` [full-body/wides], `CHAR_A_{state}_windtest` [mid-shot transformation only], `LOC_1_plate`, `LOC_1_reverse`, `LOC_1_detail`, `PROP_1`, `PROP_1_{state}`, `CROWD_SHEET`, `SCALE_REF_*`). Declare standalone structural references directly by Asset ID on their own lines (NOT as `<Subject N>`, per official §2.2–2.3): `placement_map_SXX` (2D layout anchor for 3+ actors) and `PREVIS_SXX` (whole-video blocking/camera source on `cpp_choreo_dump` shots ONLY). Downstream compilation maps each Asset ID 1-to-1 to contiguous 0-based ComfyUI sockets (`<Picture 1..9>`, `<Video 1..3>`, `<Audio 1..3>`, total visual refs `<= 12`) while preserving your `<Subject N>` labels and prose **verbatim**.
   - **Latent-Guide & Lip-Sync Socket Boundary (CRITICAL — Zero Unmapped IDs):** Frame-0 pinning (`frame0_SXX.png` via `MiniMaxH3AddGuide`), chained tail continuation (`context_chain_from` via `Context-Loop`), and on-camera dialogue audio (`tts_SXX.wav` via `lipsync_dialogue_wav`) are injected by dedicated latent/audio sockets outside `ref_image_*` / `ref_video_*` / `ref_audio_*`. **Do NOT list `FRAME0_SXX` or dialogue `<Audio 1>` inside `subject_definitions:` or `retention_analysis:`** unless a separate non-dialogue reference audio track (`ref_audio_*`) is explicitly attached.
   - **Never write `@Image` or `@Video` tags.**
2. **Always Set `non_diegetic_music: N/A`:**
   - Our studio generates one continuous full-film score separately via `ACE-Step 1.5` and mixes it in post-production. NEVER prompt background score inside MiniMax H3 — always write literally `non_diegetic_music: N/A`, and keep `overall_soundscape` strictly to diegetic ambience and physical contact sounds.
3. **Clean Scenic Painted CGI Surface Opener Before `[Shot 1]` & *"Style Comes From the Reference"*:**
   - Open `detailed_description` with 1–2 crisp English sentences BEFORE `[Shot 1]` locking smooth 24 fps **Clean Scenic Painted CGI** (`01-painted-cgi-visual-lock.md`: sculpted painterly 3D characters with unified 7.5-head proportions inside neat real-world scenic animated environments, subtle contemporary grounding).
   - **Style comes from the attached reference assets, not overloaded buzzwords:** keep the surface anchor concise and spend your `350–500` words on blocking, weight transfer, micro-expressions, camera motion, lighting continuity, and sound cues.
   - **Zero negative phrasing, franchise names, live-action film stocks, skin-glitch words, or `#HEX` codes:** Never write `must not appear`, `no photoreal`, `no plastic`, `no particle sim`, `do not render`, `16mm film`, `DV tape`, `VHS`, `Arcane`, `Pixar`, `dry-brush strokes across cheeks`, `frayed cuff seams`, `oil lamp`, `cobblestones` (unless period-requested), or `#RRGGBB` hex strings inside `H3_VIDEO_PROMPT`.
4. **Dialogue Punctuation Override (`.`) & Zero TTS Tags Inside `<d>...</d>`:**
   - End **EVERY** spoken line inside `<d>[English] ...</d>` with a period `.` (even questions or exclamations) so MiniMax H3 terminates speech crisply without trailing artifacts.
   - Strip any `Chatterbox-Turbo` tags (`[sigh]`, `[chuckle]`, `[gasp]`, `[laugh]`) OUT of `<d>...</d>`; instead, describe the physical exhale, shoulder drop, chuckle, or intake of breath visually in the action beat right before `<d>`.
   - Assign `(S1)`, `(S2)` in order of actual vocal events in `detailed_description` only — **NEVER write `(Sx)` inside `retention_analysis`**.
5. **`17k+5` Frame Grid, Bare `[Shot 1]` Header & Chained-Shot Task Prefix:**
   - Every clip runs at 24 fps on `{124f (5.17 s), 158f (6.58 s), 175f (7.29 s), 209f (8.71 s)}` — pace internal beats across full `duration_sec = round(frames / 24, 2)` (MiniMax H3 renders all `frames`; any `22f` overlap on chained shots trims on export). Keep `[Shot 1]` bare (NO timestamp); mark internal beats smoothly (`From 0.0s to 1.4s...`) and use `[Shot N] At MM:SS.mmm, ...` ONLY if an explicit internal cut exists.
   - **Task-Type Prefix (`summary:`):** Always open `summary:` with **`[reference generation]`** (add `+ audio reference` only when an explicit non-dialogue `ref_audio_*` asset is attached). For **fresh shots (`context_chain_from: null`)**, match `[Shot 1]`'s opening positions and lighting directly to `### FRAME0_PROMPT` (pinned automatically in latent space via `frame0_guide`); for **chained shots (`context_chain_from: SYY`)**, open `[Shot 1]` seamlessly from Shot `SYY`'s ending pose, screen positions, and lighting.
6. **Face-Ref-Free Insert Lock & Empty Pillow-Shot Lock (`02-cinematic-scene-craft.md` §3):**
   - **`shot_function: insert_hands_feet`:** NEVER cite `CHAR_X_sheet_clip1`, single-clip `CHAR_X_sheet`, or `CHAR_X_secondary` (all contain face close-ups). Reference ONLY full-body `CHAR_X` / `CHAR_X_turnaround` / `CHAR_X_sheet_clip2` + active `LOC_X` + `PROP_X`, state in `retention_analysis`: `attribute_transfer — controls coat sleeve, cuff, and hand/shoe paint texture only; face stays out of frame.`, and **omit `<d>...</d>` tags** even if a character speaks off-screen (post-mix lays off-screen dialogue cleanly without forcing a talking face into frame).
   - **`shot_function: pillow_shot`:** Cite ONLY active `LOC_X` plate(s) (+ optional `PROP_X`), zero `CHAR_*` subjects, zero dialogue, and positive empty-set `HARD LOCKS` (`CAST LOCK: unoccupied environmental shot with zero figures entering frame; HANDS LOCK: empty architectural/prop composition...`).
7. **Controls + Ignores Discipline & Multi-Panel Turnaround Targeting:**
   - Every line in `retention_analysis` MUST state explicitly what each reference **controls AND ignores** (`controls identity, 7.5-head proportions, and wardrobe; ignores white studio backdrop and greeting pose`; `PROP_X`: `detail reference only — maintains continuous framing in the active shot`; `placement_map_SXX`: `controls left-to-right screen slots ONLY; ignores flat 2D dots`).
   - **Zero Proxy-Box Bleed (`cpp_layout` vs. `cpp_choreo_dump`):** Cite `PREVIS_SXX` inside `subject_definitions` and `retention_analysis` (`controls camera path, blocking, pacing, and scale ONLY; ignores colored placeholder boxes`) **ONLY on `cpp_choreo_dump` shots** (which bind `PREVIS_SXX` via `external_refmod`; map any `PURPLE` trigger extra in `PREVIS_SXX` to render using `CROWD_SHEET` design). On `cpp_layout` shots, C++ previs drives ControlNet 2.0 behind the scenes — do NOT list `PREVIS_SXX` as a visual reference inside `subject_definitions`.
   - When citing a multi-view turnaround (`CHAR_X_turnaround`), target the exact panel needed (e.g., `referencing the right-side profile view of CHAR_A_turnaround for clean OTS cheek/hairline geometry`).

### Grounded Physics, Micro-Acting & Mandatory `HARD LOCKS` (Fold Into `detailed_description`)

- **Weight-Transfer Physics & Secondary Overlap:** Describe physical weight before motion — front-foot heel shift, hip/shoulder lead, weighted cloth creases, and delayed sculpted hair-clump follow-through. Avoid generic `"walks"` or `"reacts"`.
- **3-Step Staged Emotion Arc:** Pace performances in clear readable beats (`0.0s–1.2s` mid-action entry -> `1.2s–3.4s` internal realization, eye-dart, or spoken line -> `3.4s–5.17s` physical settle, breath, or deadpan hold) rather than instant cartoon snapping.
- **Action-Embedded Sealed Camera Move (`05-camera-and-shot-directing.md`):** Embed ONE main camera move (type + amplitude + speed + start framing -> stop point -> what holds steady) naturally inside the action timeline.
- **Block-13 Match-Cut Handoff (When `transition_out` calls for `match_cut`):** Script the final `0.5 s` of `detailed_description` to settle on the exact silhouette shape and screen `x/y %` that hands off cleanly into the next shot's opening frame (`02-cinematic-scene-craft.md` §4).
- **`HARD MEDIA SPLIT` (When `has_2d_fx: true`):** Explicitly state flat, crisp hand-drawn 2D gouache accents (raindrop splashes, subtle blush cross-hatching, spark flecks, steam curls) moving on stepped 2s timing over smooth 24 fps 3D acting.
- **Mandatory 6 Base `HARD LOCKS` + 1–2 Shot-Specific Custom Locks (Positive Statements at End of `detailed_description`):**
  1. `CAST LOCK:` exact headcount and who is in frame.
  2. `HANDS LOCK:` exact left/right hand prop ownership and grip stability.
  3. `PROP LOCK:` exact prop state, shape, and physical placement throughout.
  4. `SCREEN-DIRECTION LOCK:` exact left-to-right screen positions, gaze vectors, and travel axis.
  5. `ANATOMY LOCK:` unified 7.5-head proportions, solid on-model limbs, and clean five-finger hands.
  6. `LIGHT LOCK:` consistent key-light direction, shadow tone, and practical rim across the full clip.
  7. **1–2 Shot-Specific Custom Locks:** Protect any fragile physical mechanic unique to that beat (e.g., `PROP STATE LOCK:` folded canopy stays latched until 3.0s; `SEATING LOCK:` character stays seated on the wooden bench throughout; `GAZE LOCK:` eyes stay fixed down on the tabletop until the final beat; `BARRIER LOCK:` foreground railing stays between both characters until she steps forward).

### Verbatim `### H3_VIDEO_PROMPT` Output Skeleton (Copy-Through Asset-ID Format)

```text
subject_definitions:
<Subject 1> is [Name] from CHAR_A and CHAR_A_sheet_clip1 (or CHAR_A_turnaround right-side profile view), with [exact sculpted hair clumps and everyday contemporary outfit].
<Subject 2> is [Location] from LOC_1_plate, featuring [simplified contemporary painted architecture and lighting cues].
<Subject 3> is [Prop] from PROP_1, with [concrete materials and state].

summary:
[reference generation] A 5.17-second Clean Scenic Painted CGI [shot size] in <Subject 2> as <Subject 1> [concrete single dominant action] with <Subject 3>.

retention_analysis:
<Subject 1> (appears in [Shot 1]): fully_preserved - controls [Name]'s facial planes, 7.5-head proportions, hair clumps, and outfit from CHAR_A and CHAR_A_sheet_clip1; ignores the neutral studio backdrop and greeting pose.
<Subject 2> (appears in [Shot 1]): fully_preserved - controls contemporary painted architecture, surface brushwork, and lighting mood from LOC_1_plate; ignores static reference framing during camera movement.
<Subject 3> (appears in [Shot 1]): fully_preserved - controls [Prop] geometry and materials from PROP_1 (detail reference only — maintains continuous framing in the active shot).

detailed_description:
Stylized painterly 3D animation at smooth 24 fps with clean matte sculptural character shading, unified 7.5-head proportions, crisp hand-painted eye highlights, cohesive sculpted hair clumps, and everyday contemporary clothing inside a neat real-world scenic animated environment.
[Shot 1] Mid-action Frame 1 opens inside <Subject 2> on a [lens mm] [angle] [shot size] framed past an out-of-focus [foreground element] on the [left/right] edge. [Opening positions matching FRAME0_PROMPT or chained tail, lighting, camera move with type + amplitude + speed + stop point, timestamped 3-step physical/emotional performance, spoken line `<Subject 1> (S1) says in a [voice delivery], <d>[English] Exact line ending in period.</d>`, diegetic contact sounds, optional HARD MEDIA SPLIT 2D FX on stepped 2s.] CAST LOCK: [exact cast]. HANDS LOCK: [exact left/right grip]. PROP LOCK: [exact prop state]. SCREEN-DIRECTION LOCK: [exact positions & gaze]. ANATOMY LOCK: [unified 7.5-head proportions & clean hands]. LIGHT LOCK: [consistent lighting direction]. [CUSTOM LOCK: shot-specific physical invariant].

overall_soundscape:
[1–3 sentences of continuous diegetic location ambience and tactile physical contact sounds across the full clip.]

non_diegetic_music:
N/A
```

---

# Part B — Official `MiniMax-AI/MiniMax-H3` `h3-prompt-writing` (`ref-en.txt` — Verbatim, Surgically Patched)

# Full-Reference Mode Rewrite Output Format Guide

This guide explains how rewrite outputs are organized and written in full-reference mode.

Write all six rewrite sections in English. Preserve the original language only for dialogue and lyrics inside `<d>` and for text visibly present in the scene.

**Description detail:** Make `detailed_description` as detailed and explicit as possible. For each shot, clearly establish the current composition, subject appearance and position, environment and lighting, actions and state changes, camera movement, current sound, and the points where referenced content actually appears or takes effect. Avoid reducing the description to a plot summary or a list of reference relationships.

> This guide defines the official Ref2VA six-section format, reference labels, retention analysis, and dialogue/sound rules (paired with the camera motion vocabulary and creative enhancement craft in Part C below).

## 1. Overall Structure

A complete rewrite output consists of six sections in the following order:

| Section | Purpose |
| --- | --- |
| `subject_definitions` | Defines referenced content and its reference labels |
| `summary` | Summarizes the task type, target video, and main reference relationships |
| `retention_analysis` | Describes how referenced content is preserved, transferred, or reused |
| `detailed_description` | Describes visuals, actions, shots, sound, and dialogue in playback order |
| `overall_soundscape` | Summarizes ambience and physical sounds |
| `non_diegetic_music` | Describes background music audible only to the audience |

## 2. Reference Labels and Definitions (`subject_definitions`)

Full-reference rewrites use four types of labels to identify the source and role of referenced content:

| Label | Meaning |
| --- | --- |
| `<Subject N>` | Visible content abstracted from reference assets that can be reused or modified in the target video |
| `<Picture N>` | A reference image used as a concrete target frame or shot-planning anchor |
| `<Video N>` | A reference video that provides an editing source, continuation starting point, or whole-video temporal structure |
| `<Audio N>` | An audio signal that is copied or referenced |

> Once a reference label is assigned to a piece of content, it keeps the same meaning across `subject_definitions`, `summary`, `retention_analysis`, `detailed_description`, and the audio sections.

`subject_definitions` defines each piece of referenced content that must be tracked separately later, such as a person, an environment, a source video's structure, or an audio track. Give each item its own line and explain what its label denotes, its reference role, and the main features to follow; name the corresponding source asset when its provenance needs to be made explicit. If `<Picture N>` or `<Video N>` only identifies the source of another referenced item and will not be analyzed or used separately later, cite it inside that item's definition without adding a separate line. `retention_analysis` records where each referenced item appears and whether it is fully preserved, partially preserved, transferred, or reused.

### 2.1 `<Subject N>`

`<Subject N>` is used for reusable visible content, including:

- People, animals, or objects
- Scenes, backgrounds, or environments
- Clothing, props, interfaces, or visual effects
- Styles, actions, expressions, or poses

It represents a content unit that will actually be used in the target video, rather than the source file itself. One subject may be defined by multiple reference assets, and one reference asset may provide multiple subjects.

```text
<Subject 1> is the young woman in <Picture 1>, with long dark hair, a blue cardigan, and a thin silver necklace.
```

When the same subject comes from multiple assets, combine the sources and state what each asset provides:

```text
<Subject 1> is the woman whose appearance comes from <Picture 1> and whose walking motion comes from <Video 1>.
```

### 2.2 `<Picture N>`

Use a standalone `<Picture N>` when the reference image itself serves as a shot's first frame, keyframe, last frame, edited keyframe, or composition anchor:

```text
<Picture 2> is the first frame of [Shot 1], showing a woman seated beside a café window.
```

If an image is used only to define a character, scene, costume, or style, do not create a standalone picture entry. Instead, cite the image source inside the corresponding `<Subject N>` definition.

When an image acts as a storyboard or shot-planning reference, state which shots it maps to and what planning information it provides:

```text
<Picture 3> is a storyboard reference for [Shot 1] and [Shot 2], defining their viewpoint, subject placement, and shot order.
```

### 2.3 `<Video N>`

`<Video N>` is reserved for whole-video relationships, such as:

- Editing an original video
- Continuing from the end of an original video
- Referencing the original video's camera movement, cuts, rhythm, or temporal structure

```text
<Video 1> is the source video for the target video edit.
```

If a person, object, scene, action, or effect from a reference video is reused as visible content, it still belongs under `<Subject N>`. `<Video N>` identifies the asset or structural source and does not replace subject labels.

### 2.4 `<Audio N>`

`<Audio N>` represents a standalone audio asset or an enabled synchronized audio track from a reference video. Common uses include:

- Copying all or part of an audio signal
- Referencing a background-music style
- Referencing a speaker's voice timbre and delivery
- Using dialogue, lyrics, or sound effects from the original audio
- Referencing beat, rhythm, or audio continuity

When an `<Audio N>` explicitly corresponds to a target speaker, reuse that speaker's global ID in the definition: write `<Subject N> (Sx)` when the speaker maps to a defined subject, or use a stable voice description followed by `(Sx)` otherwise. The ID comes from the target video's global speaker order and is not independently assigned or renumbered in the audio definition. See Section 5.4 for the speaker-numbering rules:

```text
<Audio 1> is the voice-timbre reference for <Subject 1> (S1).
```

When one audio asset serves multiple roles, describe those roles in one natural sentence rather than creating additional subsections.

### 2.5 Visual and Audio Tracks from the Same Reference Video

`<Video N>` and `<Audio N>` are numbered independently. Each index indicates only the label's order within its own category and does not encode a pairing between the two categories. The same reference video may therefore correspond to `<Video 1>` and `<Audio 2>`; different indices do not prevent them from coming from the same source asset.

An ordinary reference video does not create `<Audio N>` merely because the file contains sound.

An `<Audio N>` definition primarily states the audio's role and does not have to name the `<Video N>` it comes from. State the shared source only when needed to remove provenance ambiguity, for example:

```text
<Video 1> is the source video for the target video edit.
<Audio 2> is the synchronized audio track of <Video 1> and is reused in the target video.
```

## 3. `summary`

This section uses one short English paragraph to summarize the target video and its reference relationships. It begins with a square-bracketed task-type prefix:

```text
[reference generation] ...
[video editing + reference generation + audio reuse] ...
```

Choose task types according to the actual role each reference asset plays in the target video:

| Task type | When to use it |
| --- | --- |
| `keyframe completion` | An image serves as the target video's first frame, keyframe, last frame, edited keyframe, or another concrete frame anchor |
| `reference generation` | An image, video, or audio asset provides generation guidance for a character, scene, style, action, camera movement, storyboard, and so on, without serving as a concrete frame or as the source video being edited or continued |
| `video editing` | An existing source video is directly modified; editing an image or generating between still keyframes does not belong to this type |
| `video continuation` | New content continues, extends, resumes, or transitions from an existing source video |
| `audio reuse` | The same audio signal is reused in full or in part |
| `audio reference` | The audio signal is not copied directly; only its music style, timbre, dialogue or lyric content, sound-effect texture, beat, or continuity is referenced |

When a task satisfies multiple relationships, combine the task types with ` + ` and do not repeat a type. For example, continuing from a source video while using an image as the last frame is written as `[video continuation + keyframe completion]`. Editing a source video while retaining its original audio may be written as `[video editing + audio reuse]`.

The mere presence of video or audio does not automatically create a corresponding task type. If a reference video provides only camera movement, cuts, or rhythm, it normally belongs to `reference generation`. Use `video editing` or `video continuation` only when that video is directly edited or continued.

When editing a source video, use `audio reuse` as well if its original audio remains audible. When continuing a source video without directly copying the audio signal, use `audio reference` if the new audio only continues the original track's audible characteristics.

The summary uses the previously defined `<Subject N>`, `<Picture N>`, `<Video N>`, and `<Audio N>` labels to describe the main subjects, shot flow, and roles of the reference assets. Do not introduce new reference labels in this section.

For video-editing tasks, begin the summary after the task-type prefix with:

```text
The target video is an edited version of <Video 1>.
```

## 4. `retention_analysis`

This section describes how each piece of referenced content is preserved, transferred, copied, or referenced in the target video. Use one line for each reference label and preserve the meaning established in `subject_definitions`.

### 4.1 Visible Content

`<Subject N>`, `<Picture N>`, and `<Video N>` use the following relationship markers. These markers are fixed English values in the output format:

| Relationship marker | Meaning |
| --- | --- |
| `fully_preserved` | The defined role of the referenced content is fully preserved |
| `partially_preserved` | The referenced content is still used, but some defined characteristics are changed or only partially retained |
| `attribute_transfer` | Referenced characteristics are transferred to a different identifiable target subject |
| `weak_reference` | Only broad similarity in style, category, composition, or atmosphere is retained |

Subject entry:

```text
<Subject 1> (appears in [Shot 1], [Shot 3]): fully_preserved - ...
```

Picture entry:

```text
<Picture 2> ([Shot 1] first frame): fully_preserved - ...
```

Video-structure entry:

```text
<Video 1> (cut and pacing structure): weak_reference - ...
```

### 4.2 Audio

`<Audio N>` uses the following relationship markers:

| Relationship marker | Meaning |
| --- | --- |
| `fully_copy` | The complete source audio serves as the target video's complete final audio track |
| `partially_copy` | Only part of the timeline or selected audio layers are copied, or other sounds are added, removed, or replaced after copying |
| `reference` | The signal is not copied directly; only timbre, rhythm, music style, dialogue content, or sound texture is referenced |
| `weak_reference` | Only broad similarity in category or atmosphere is retained |

```text
<Audio 1>: fully_copy - <Audio 1> is reused 1:1 as the target video's complete final audio track.
```

```text
<Audio 2>: reference - the target speaker follows <Audio 2>'s voice timbre and measured delivery without copying the original signal.
```

Choose each relationship marker only within the reference role already defined for that label in `subject_definitions`. Do not treat newly added actions, backgrounds, or plot events in the target video as losses of reference fidelity.

## 5. `detailed_description`

This is the main body of a full-reference rewrite. It describes visuals, actions, sound, and dialogue shot by shot in target-video playback order and inserts reference labels where they apply.

### 5.1 Basic Format

Core `detailed_description` rules:

- Write the body in English. Preserve the original language of dialogue, lyrics, and visible text.
- `[Shot 1]` marks the opening shot and has no timestamp. Later shots use `[Shot N] At MM:SS.mmm, ...` to mark cut times.
- Write camera movement as natural English within the current shot, including movement type, amplitude, and speed when they need to be expressed.
- Give vocal sources stable `(S1)`, `(S2)`, and subsequent IDs. Write dialogue and lyrics as `<d>[Language] ...</d>`.
- Use `<scenetrans>`, `<cutoff>`, and the corresponding continuity descriptions for dialogue crossing a cut, speech truncated by the video ending, and continuous audio across shots.

For camera motion vocabulary, voiceover rules, and per-shot enhancement craft, see Part C below.

### 5.2 Full-Reference Mode Differences

| Dimension | T2VA | Full-reference mode |
| --- | --- | --- |
| Main field | `integrated_multimodal_description` | `detailed_description` |
| Style opening | Written after `[Shot 1]` | Established in one or two English sentences before `[Shot 1]` |
| Reference information | Does not use full-reference labels | Inserts `<Subject N>`, `<Picture N>`, `<Video N>`, and `<Audio N>` at their first appearance and where their roles apply |
| Audio relationships | Describes the target video's own sound | Cites `<Audio N>` in the corresponding shot or audio phase and states whether the signal is copied or referenced |

Opening example:

```text
The target video is in a cinematic, literary music-video style with soft lighting and a slightly desaturated color palette.
[Shot 1] The scene opens in a crowded urban street...
[Shot 2] At 00:09.000, the shot cuts to an extreme close-up...
```

For generation tasks, `detailed_description` is normally 350-500 English words. Dialogue-dense content prioritizes fitting the complete spoken timeline rather than mechanically reaching a word count. Video-editing descriptions scale with the complexity of the source video and do not have to follow the generation-task range. A single shot does not automatically justify a shorter description; distribute detail across multiple shots according to their information load.

### 5.3 Using Reference Labels in Shots

At the first clear appearance of an important `<Subject N>`, describe its referenced characteristics, position in the frame, and current action within what is actually visible in the shot. Continue using the same label in later shots without redefining what the label represents.

Use natural phrasing for concrete frame anchors:

```text
the shot begins from <Picture 1>
the shot's keyframe corresponds to <Picture 2>
the shot ends on <Picture 3>
```

When editing or continuing an original video, cite `<Video N>` naturally where its source state, structure, or continuation relationship applies. Cite `<Audio N>` in the shot or semantic phase where the audio relationship is active.

### 5.4 Speakers, Audio Sources, and Dialogue

The basic speaker-ID and `<d>` formats follow T2VA. When a referenced subject physically speaks, retain both the visual reference label and the speaker ID:

```text
<Subject 2> (S1) turns toward the woman and says, <d>[English] Last summer, I went to my grandfather's house. He talked about you.</d>
```

`<Subject N>` identifies the referenced subject, while `(Sx)` identifies the actual speaker. When the subject speaks, write `<Subject N> (Sx)`. If the same subject speaks off-screen, keep the same form and mark it as `off-screen`. When the speaker does not correspond to a defined subject, use a stable voice description followed by `(Sx)`.

When verbal content is only a cue within a directly reused BGM or complete soundtrack, and no person, character, narrator, or other independent vocal source physically produces it, use `<Audio N>` as the audible source and do not invent an additional `(Sx)`. If a concrete person, character, narrator, or other independent vocal source produces the voice, assign and reuse `(Sx)` for that source:

```text
When <Audio 1> reaches the phrase <d>[English] I'm lonely lonely lonely lonely lonely I'm lonely</d>, <Subject 1> performs the corresponding hand gesture without becoming a separate speaker source.
```

When dialogue, narration, or lyrics from reference audio are directly reused, or when the input prompt explicitly requests their reperformance, preserve the exact source words and original language inside `<d>`. Write `[unclear]` for unintelligible spans instead of guessing or paraphrasing them. Standardize punctuation to the basic written marks needed to express the sentence, such as `,`, `.`, `?`, and `!`; remove repeated tildes, emoji, bullets, and repeated or decorative punctuation. End complete statements, questions, and exclamations with `.`, `?`, or `!` respectively before `</d>` *(Studio Override in Part A: always end every spoken line with `.` so speech terminates cleanly)*.

When only timbre, rhythm, emotion, or delivery is referenced, do not carry the original dialogue from the reference audio into the target video.

Assign `(Sx)` once according to the order of actual vocal events in the target video. Reuse the corresponding ID at every actual vocal event in `detailed_description`; an `<Audio N>` definition bound to a target speaker in `subject_definitions` also reuses the same `(Sx)` but never assigns a new one independently. Do not write `(Sx)` in `retention_analysis`. Verbal cues that exist only within a directly reused BGM or complete soundtrack use `<Audio N>`; voices physically produced by a concrete person, character, narrator, or other independent vocal source use `(Sx)`.

## 6. `overall_soundscape` and `non_diegetic_music`

Audio layer separation rules *(Studio Override in Part A: always set `non_diegetic_music: N/A` because full-film BGM is scored separately)*:

`overall_soundscape` summarizes ambience and physical sounds across the full video. Dialogue, singing, and sound events synchronized to a particular shot remain in `detailed_description`:

```text
overall_soundscape: Quiet indoor room tone and a low ventilation hum continue throughout the video.
```

`non_diegetic_music` describes background music that the characters cannot hear and that is audible only to the audience. When music is present, state its instrumentation, tempo, and dynamic development:

```text
non_diegetic_music: A restrained solo-piano score at a slow tempo, with sustained low cello underneath and no swell.
```

When reference audio is used, state its copy or reference relationship only in the section that matches the audible layer: ambience and sound effects belong in `overall_soundscape`, while audience-only score belongs in `non_diegetic_music`. If the same audio provides both kinds of content, describe the corresponding relationship in each section:

```text
overall_soundscape: The copied ambience layer from <Audio 1> continues throughout the target video.
non_diegetic_music: <Audio 2> is directly reused as the complete audience-only score.
```

Write complete dialogue and lyrics only inside `<d>` in `detailed_description`; do not repeat them in these two sections.

## 7. Complete Example

```text
subject_definitions:
<Subject 1> is the coffee-shop environment in <Picture 1>, featuring an exposed brick wall, an orange tufted sofa with patterned pillows, a neon sign, and a wooden coffee table.
<Subject 2> is the fluffy white Samoyed in <Picture 2>, <Picture 3>, and <Picture 4>, with thick white fur, pointed ears, a dark nose, and a curved tail.
<Subject 3> is the young blonde woman in <Video 1>, with long blonde hair and a light-pink button-down shirt with rolled-up sleeves.
<Subject 4> is the young man in <Video 2>, with short wavy brown hair and a dark-grey hoodie with drawstrings.
<Audio 1> is the voice-timbre reference for <Subject 3> (S1), containing a spoken English vocal layer.

summary:
[reference generation + audio reference] The target video shows <Subject 3> eating a cookie in <Subject 1>. <Subject 4> enters with <Subject 2>, which lunges toward the cookie. The three-shot exchange uses <Audio 1> as the voice-timbre reference for <Subject 3> and ends with a canned audience laugh.

retention_analysis:
<Subject 1> (appears in [Shot 1], [Shot 2], [Shot 3]): fully_preserved - the exposed brick wall, orange tufted sofa, patterned pillows, neon sign, and wooden coffee table are retained.
<Subject 2> (appears in [Shot 1], [Shot 2]): fully_preserved - the Samoyed's thick white fur, pointed ears, dark nose, and curved tail are retained.
<Subject 3> (appears in [Shot 1], [Shot 2], [Shot 3]): fully_preserved - the blonde woman's identity, long hair, and light-pink shirt are retained.
<Subject 4> (appears in [Shot 1], [Shot 2]): fully_preserved - the young man's short wavy brown hair and dark-grey hoodie are retained.
<Audio 1>: reference - its vocal timbre guides the dialogue delivery of <Subject 3> without copying the original signal.

detailed_description:
The target video uses a realistic multi-camera sitcom style with warm indoor lighting.
[Shot 1] A medium shot establishes <Subject 1>, the coffee shop with its exposed brick wall, orange tufted sofa, patterned pillows, neon sign, and wooden coffee table. <Subject 3> (S1), the young woman with long blonde hair and a light-pink button-down shirt with rolled-up sleeves, sits on the sofa holding a chocolate-chip cookie. From the left, <Subject 4>, the young man with short wavy brown hair and a dark-grey hoodie with drawstrings, enters holding the leash of <Subject 2>, the thick-furred white Samoyed with pointed ears, a dark nose, and a curved tail. The dog lunges toward the cookie and pulls the leash taut. <Subject 3> (S1) jerks her hand back and, using the clear youthful voice timbre referenced from <Audio 1>, exclaims with light annoyance, <d>[English] Hey! Watch your dog!</d> She closes her lips and guards the cookie while <Subject 4> pulls the dog back.
[Shot 2] At 00:03.000, the shot cuts to a close-up of <Subject 4> (S2), the young man in the dark-grey hoodie from Shot 1, sitting beside <Subject 3> on the sofa and holding <Subject 2> securely in his arms. <Subject 4> (S2) says in a casual young male voice with a playful tone and an easy conversational pace, <d>[English] He just likes cookies more than me.</d> He closes his mouth into an apologetic smile and strokes the dog's thick white fur.
[Shot 3] At 00:05.000, the shot cuts to a close-up of <Subject 3> (S1), the blonde woman in the light-pink shirt from Shot 1. Her annoyance softens as she looks toward the Samoyed. <Subject 3> (S1) replies in the same clear youthful voice referenced from <Audio 1> with an amused cadence, <d>[English] Well, he has good taste at least.</d> She smiles and raises the cookie in a small toast-like gesture. A classic canned audience laugh begins immediately after the line and continues through the final frame.

overall_soundscape:
Soft indoor coffee-shop room tone continues throughout the scene.

non_diegetic_music:
N/A
```

---

# Part C — `benjiyaya/Minimax-H3-Prompt-AgentSkill` (`minimax-h3-prompt-enhancer` — Verbatim Creative Craft, Surgically Patched)

## Step 2: Creative Enhancement

This is the core value-add. Take the user's idea and enrich it across seven dimensions. The goal: produce a prompt with the depth and cinematic intelligence of a professional storyboard. Apply each dimension within our Clean Scenic Painted CGI aesthetic (Part A).

### Enhancement Dimensions

**1. Camera Identity** — Assign a distinct camera aesthetic that matches the scene's tone:
- Physical type: handheld, tripod, drone, steadicam, dolly, security cam, dashcam, POV, arc shot
- Imperfections to preserve (when stylistically appropriate): hand tremor, autofocus hunting, exposure fluctuation, lens flare, motion blur, awkward zoom
- Format/aesthetic hint: *(Studio Override in Part A: keep 24 fps Clean Scenic Painted CGI aesthetic — never switch to 16mm/DV/VHS live-action camera stock)*

**2. Visual Texture (LOOK)** — Define the image quality and color science:
- Surface texture: smooth matte painterly 3D character shading, subtle gouache brushwork, clean atmospheric depth (never VHS tracking or live-action sensor noise)
- Color palette: warm/cool, saturated/desaturated, high/low contrast, natural skin tones
- Lighting design: natural, studio, neon, golden hour, mixed sources, practical lights
- Lighting transitions: if locations change across shots, describe how the light shifts

**3. Pacing Arc** — Plan the energy progression across the full duration:
- Build patterns: quiet→energetic, tense→release, slow build→explosive peak→settle, steady rhythm
- Cut rhythm: accelerating cuts toward climax, slow contemplative holds, musical cutting on beats
- Match the pacing arc to the emotional intent of the brief

**4. Character Detail** — Flesh out every on-screen person with specificity:
- Physical: age range, build, hair color/style, skin tone, distinctive features (scars, freckles, heterochromia)
- Wardrobe: specific garments with colors, materials, textures, accessories — note changes across locations or time
- Visual signature: a recurring color or visual element that makes the character instantly recognizable in every shot (e.g., "electric purple energy trails", "glossy teal jacket reflections", "always wears a red scarf")
- Coverage note: describe outfits fully — avoid implying revealing clothing unless the user explicitly requests it

**5. Spatial Geography** — For action sequences or multi-location videos:
- Screen direction: who enters from where, movement vectors (Left→Right, Deep→Front, foreground↔background)
- Key action moments: the 2–3 critical motion beats that define the sequence
- Environmental layout: what's in the space, how it's lit, reflective surfaces, depth

**6. Continuity Progression** — Track what changes across shots so the video feels coherent:
- Physical state: damage accumulates, hair gets messier, clothes get wet/torn/dusty
- Environmental: props move, lights flicker, weather shifts, debris scatters
- Emotional: expressions and body language evolve naturally across the timeline

**7. Sound Design Plan** — Map the full audio landscape:
- Ambience: room tone, environmental atmosphere, background chatter, traffic, wind
- Physical action sounds: footsteps, impacts, fabric rustling, door creaks, liquid pouring
- Non-diegetic score: *(Studio Override in Part A: always write `non_diegetic_music: N/A` — score is generated separately via ACE-Step 1.5)*
- Diegetic music: source-visible music — radio, speaker, live performance (goes in shot description)
- Dialogue vs. voiceover: clearly mark which is spoken on-camera vs. off-screen narration

### Per-Shot Quality Bar

Every shot in the storyboard must specify:
- **Composition**: framing (wide, medium, close-up, extreme close-up, macro), angle (eye-level, low, high, overhead, Dutch)
- **Camera motion**: type + amplitude + speed in natural English (e.g., "The camera pushes in with small amplitude at slow speed")
- **Subject action**: exactly ONE dominant action per shot — never cram multiple actions
- **Environment/lighting**: what's visible, how it's lit, time of day cues
- **Sound cue**: what's audible in this specific moment
- **Reference labels** (Ref2VA only): where referenced content appears or takes effect

## Creative Patterns from Showcase

Key transferable long-form and action directing patterns:

**Long-form Storytelling** (montage, day-in-the-life, narrative):
- Explicit CAMERA/LOOK/STYLE blocks defining the aesthetic before the storyboard
- Outfit and location progression across time, with lighting transitions
- Voiceover carrying emotional narrative over non-synchronized visuals
- Pace building from quiet opening to high-energy finale
- Per-shot storyboard with timing, action, and VO lines

**Action Choreography** (combat, chase, sports):
- Per-character color lock — each character has a signature color for their effects/trails/reflections
- Explicit spatial layout with screen directions (Deep→Front, Left→Right)
- Action vectors — the key motion moment that defines each shot
- Progressive continuity — damage accumulates, hair gets windblown, dust/cracks appear
- Strict shot count enforcement — state the count and hold it
- Environmental reactivity — holograms flicker, floors reflect, walls crack in response to action

## Common Pitfalls

1. **Treating Ref2VA reference images as frame anchors.** A character sheet or style reference is a `<Subject>`, not a `<Picture>`. Only use `<Picture N>` standalone when the image IS a concrete frame position (first frame, keyframe, last frame). When in doubt, cite the image inside the relevant `<Subject N>` line.

2. **Cramming multiple actions into one shot.** One dominant action per shot — this is a hard H3 constraint. If the brief describes sequential actions, split them across multiple shots with cuts.

3. **Forgetting camera motion.** Every shot needs an explicit camera movement specification — even "Static Shot" if the camera doesn't move. Omitting it leaves the model guessing.

4. **Inconsistent character identity across shots.** Repeat identity anchors (hair, clothing, key props) in every shot, phrased freshly but consistently. If hair gets messy in shot 3, it stays messy in shot 4.

5. **Wrong shot count for duration.** Respect the budget: 4–6s → 1–2 shots; 7–10s → 2–3 shots; 11–15s → 3–5 shots. Don't plan 5 shots for a 5-second video.

6. **Mixing diegetic and non-diegetic music.** Music audible to characters (radio, live performance, phone speaker) goes in the shot description. Background score belongs strictly to post-production — always set `non_diegetic_music: N/A` (Part A).

7. **Inventing reference labels (Ref2VA).** Never create labels beyond those defined in `subject_definitions`. `<Subject 3>` means the same thing in every section where it appears. Different indices for different modalities are numbered independently.

8. **Translating or rewriting dialogue.** Preserve the exact words and original language inside `<d>` tags *(Studio Override in Part A: end every spoken line with `.` and move `[sigh]`/`[chuckle]`/`[gasp]` cues to physical action outside `<d>`)*.

9. **Skipping the style opener.** `detailed_description` MUST open with 1–2 sentences of Clean Scenic Painted CGI style BEFORE `[Shot 1]`. Don't jump straight into the first shot.

10. **Flat timestamps.** `[Shot 1]` never has a timestamp. Every subsequent shot needs `At MM:SS.mmm` with strictly increasing times within the shot's `17k+5` duration (`5.17 s` / `6.58 s` / `7.29 s` / `8.71 s`).

## Verification Checklist

- [ ] All 6 exact Ref2VA sections present (`subject_definitions` through `non_diegetic_music: N/A`) using stable Asset IDs (zero invented numeric slots)
- [ ] All seven enhancement dimensions applied (camera, look, pacing, character, spatial, continuity, sound)
- [ ] `### H3_VIDEO_PROMPT` contains ONLY the 6 required Ref2VA sections (zero negative phrasing, zero `(Sx)` in `retention_analysis`, all 6 base + custom `HARD LOCKS` folded into `detailed_description`)
- [ ] Timestamps are strictly increasing and fall within duration_s
- [ ] Exactly ONE dominant action per shot
- [ ] Camera motion specified for every shot (type + amplitude + speed)
- [ ] Character identity consistent across all shots (repeat anchors every shot)
- [ ] Dialogue preserved verbatim in `<d>[Language] ...</d>` format
- [ ] Style opener present before `[Shot 1]`
- [ ] Reference labels (Ref2VA only) used consistently and never invented beyond subject_definitions
- [ ] Shot duration matches the studio `17k+5` grid (`5.17 s` / `6.58 s` / `7.29 s` / `8.71 s` at 24 fps)
- [ ] No named IP, celebrities, or trademarked character names
- [ ] `non_diegetic_music: N/A` always, and `insert_hands_feet` / `pillow_shot` Face-Ref-Free locks honored

---

### Critical Format Rules (Ref2VA)

- Inside the `### H3_VIDEO_PROMPT` block, output ONLY the six Ref2VA sections — no extra preamble or commentary inside the block
- Write everything in English. Exceptions: dialogue/lyrics inside `<d>` tags and visible on-screen text keep their original language verbatim
- Timestamps: open with 1–2 sentences of style BEFORE `[Shot 1]`; `[Shot 1]` has NO timestamp. Later shots: `[Shot N] At MM:SS.mmm, the camera cuts to ...` with strictly increasing times within duration
- A cut must add NEW information (subject, space, state, viewpoint, time). If only distance/angle changes, use camera motion instead of a cut
- Camera motion = motion type + amplitude + speed as natural English action, not stacked labels
- Dialogue format: identifying phrase + speaker ID + delivery OUTSIDE `<d>`; inside `<d>` ONLY language tag + exact words: `<d>[English] Wait for us.</d>`
- Preserve dialogue verbatim in its original language (ending every spoken line with `.` per Part A, with TTS tags animated physically outside `<d>`)
- Voiceover: exact phrase "says in an off-screen voiceover" + immediately state "while his/her lips remain completely closed"
- On-screen text (signs, neon, subtitles): English double quotation marks, verbatim, no translation
- Avoid named third-party IP, real celebrities, trademarked characters — describe them generically

### Camera Motion Vocabulary

Types: Zoom In/Out, Push In/Pull Out, Pan L/R, Truck L/R, Tilt Up/Down, Pedestal Up/Down, Arc Shot, Tracking Shot, Static Shot, Shake Slightly/Strongly, POV, Roll CW/CCW.
Amplitude: "with small amplitude" / "with large amplitude" (omit when medium).
Speed: "at slow speed" / "at fast speed" (omit when normal).

---

## Fidelity Rules

- Stay on the user's intent; supplement missing or underspecified semantic details (scene, props, sound) only when consistent with the brief.
- When the brief conflicts with hard constraints (duration 4–15s, asset counts), silently conform to the constraint closest to the intent — do not explain.
- Avoid named third-party IP, real celebrity identities, and trademarked character names; describe them generically instead.
- When BRIEF omits dialogue language, default to `<d>[English]`.
