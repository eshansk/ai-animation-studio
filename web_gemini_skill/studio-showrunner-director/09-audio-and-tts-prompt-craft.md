# Audio, Score, Foley & TTS Prompt Craft (`ACE-Step 1.5`, `HunyuanVideo-Foley`, `Chatterbox-Turbo` & `Qwen3-TTS`)

> **How This Module Is Built:** Preserves the original prompt-craft sections from `badgids/Story-Film-Skills` (`ace-step-xl`, `dialogue-voice` & `audio-master`, Apache-2.0), official `ACE-Music/ACE-Step-1.5` (`Tutorial.md` Caption / Instrumental Structure / Metadata), official `resemble-ai/chatterbox` (`README.md` Turbo & Original Tips, MIT), `awesome-genmedia/skills` (`sound-effects` Categories / Prompt Tips / Pitfalls), `Tencent-Hunyuan/HunyuanVideo-Foley` (`README.md` 48 kHz VAE & Synchformer alignment), and `phazei/ComfyUI-HunyuanVideo-Foley` (`README.md` Text→Audio & Video→Audio modes) **verbatim with surgical studio patches only** (Parts B–D), wrapped by our local 4-stem `48 kHz` studio contract and exact prompt-block recipes (Part A). Locked to `02-cinematic-scene-craft.md`, `03-continuity-and-13-blocks.md`, `04-genre-profiles.md`, and `08-minimax-h3-video-prompt-craft.md`.

---

## Part A — Studio 4-Stem Audio Architecture & Hard Overrides

MiniMax H3's internal `32 kHz` audio is discarded completely during final mastering (`discard_video_audio: true`). Every film masters deterministically at **`48 kHz` stereo** from **4 clean stems** generated on Kaggle Node A:

| Stem | Prompt Block / Field | Where You Write It | Node A Engine & Mode | Hard Studio Rules |
|---|---|---|---|---|
| **Stem 1 — Dialogue (TTS)** | `dialogue[].text` + `emotion` + `start_sec` / `end_sec` + Voice Bible notes | Mode 1 Beat Sheet & Mode 2 `act_XX_notes.md` | `Chatterbox` / `Chatterbox-Turbo` (`romcom`/`action`) or `Qwen3-TTS-12Hz-1.7B-Base` `bf16` (`drama`) | End **EVERY** spoken line with `.` (`-16 LUFS`, 80 Hz HPF + `room_acoustic` convolution reverb in post). Do not stretch exact dialogue merely to fill a picture gap. |
| **Stem 2 — Shot Foley** | `### FOLEY_PROMPT` | Mode 2 (`act_XX_notes.md`, per shot `SXX`) | `HunyuanVideo-Foley` **Video→Audio** (`24 fps`, `48 kHz`, `CFG=4.5`, `50` steps, `+0.25 s` J/L tail) | Concrete physical contact materials & actions visible in the shot ONLY — **zero music, zero speech** (mixed `-6..-10 dB` under speech). |
| **Stem 3 — Continuous Score** | `BGM_PROMPT` + `BGM_MOOD` + `BPM` + `KEYSCALE` + `TIMESIGNATURE` | Mode 1 (`## BGM & SOUND DESIGN BRIEF`) | `ACE-Step 1.5` Turbo (`8` steps, `CFG=1.0`, `shift=3.0`, single continuous track) | **Pure instrumental ONLY** (Node A locks `lyrics=""` & `language="unknown"` and auto-appends the instrumental underscore suffix); `-22 LUFS` base bed sidechain-ducked `-8` to `-10 dB` under speech; keep BPM/key/meter in metadata fields rather than inside `BGM_PROMPT`. |
| **Stem 4 — Location Room-Tone** | `AMBIENCE_PROMPT` + `ROOM_ACOUSTIC` | Mode 1 (`## STAGE-1 ASSET BIBLE`, per `LOC_X`) | `HunyuanVideo-Foley` **Text→Audio** (`12.0 s` seamless `48 kHz` loop) | Continuous location atmosphere (`-26 LUFS` floor) preventing digital vacuum across hard cuts and `punchline_drop` silences — **zero speech, zero music**. |

### 6 Hard Studio Overrides (Apply Over Generic Upstream Examples)

1. **Pure Instrumental Film Score Only (`ACE-Step 1.5` ComfyUI Contract):** Node A automatically forces `lyrics=""`, `language="unknown"`, and appends the clean instrumental underscore suffix (`instrumental cinematic film score, no vocals, ...`) to prevent phantom singing over dialogue. Never write sung lyrics, vocal descriptions, BPM, or key inside `BGM_PROMPT` — focus `BGM_PROMPT` strictly on genre, instrumentation, timbre texture, closeness, and Act-to-Act temporal evolution (turning style shifts into evolution rather than mixing conflicting tags). Set `KEYSCALE` in exact `"{Note} major"` / `"{Note} minor"` form (lowercase `major`/`minor`, e.g. `G major`, `A minor`, `D minor`) and `TIMESIGNATURE` strictly as a single digit: `"4"` (4/4), `"3"` (3/4), `"6"` (6/8), or `"2"` (2/4).
2. **Continuous Room-Tone & Acoustic Space Lock (`ROOM_ACOUSTIC`):** Every `LOC_X` in Mode 1 MUST define both a 12-second `AMBIENCE_PROMPT` and one exact `ROOM_ACOUSTIC` value strictly from `{"exterior_rain", "small_room", "hallway", "exterior_open", "dry"}` so post-production convolution reverb seats dialogue naturally inside the space.
3. **HunyuanVideo-Foley `CFG≈4.5` Positive Discipline:** Unlike guidance-distilled FLUX.2/MiniMax H3, HunyuanVideo-Foley supports a `negative_prompt` socket (which Node A automatically populates to suppress speech, music, and distortion). Keep your positive `FOLEY_PROMPT` and `AMBIENCE_PROMPT` focused strictly on concrete physical materials, movement contacts, and room air — never paste API prefixes (`"Generate a sound effect:"`), mention speech/music in positive text, or specify arbitrary durations that conflict with the `24 fps` shot clip or `12 s` room-tone bed.
4. **Genre TTS Routing & Strict Tag Separation (`Chatterbox-Turbo` vs. `Qwen3-TTS 1.7B Base`):**
   - **Rom-Com & Action (`Chatterbox` + `Chatterbox-Turbo` Split):** Standard `Chatterbox` runs on untagged lines and maps `dialogue[].emotion` automatically to `(exaggeration, cfg_weight)`: use sincere/soft cues (`sincere`, `tender`, `soft`, `quiet`, `hushed`, `whisper`, `calm`, `warm`, `sad`, `worn`, `vulnerable`) for gentle pacing (`romcom`: `0.40 / 0.50`, `action`: `0.55 / 0.45`), intense cues (`shout`, `urgent`, `panic`, `scream`, `yell`, `angry`, `furious`, `breathless`, `explosive`, `growl`) for dramatic punch (`action`: `0.80 / 0.30`, `romcom`: `0.72 / 0.38`), or conversational banter (`romcom`: `0.65 / 0.42`, `action`: `0.72 / 0.35`). On English `romcom`/`action` lines ONLY, adding one of the **9 verified `Chatterbox-Turbo` tags** (`[clear throat]`, `[sigh]`, `[shush]`, `[cough]`, `[groan]`, `[sniff]`, `[gasp]`, `[chuckle]`, `[laugh]`) inside a sentence ending with `.` (e.g., `"[sigh] Fine, take the umbrella."`) routes that line automatically to `Chatterbox-Turbo` (zero `exaggeration`/`cfg_weight` knobs). **CRITICAL:** Strip all 9 tags out of MiniMax H3 `<d>...</d>` in `08-minimax-h3-video-prompt-craft.md` and animate the physical breath/chuckle visibly outside `<d>`.
   - **Drama (`Qwen3-TTS-12Hz-1.7B-Base` `bf16` primary, NEVER FP8):** Uses `VoiceClone` mode (reference voice clip from `voice_map` + exact `ref_text` transcript so `x_vector_only` stays `false` for maximum vocal fidelity). Unlike `CustomVoice`/`VoiceDesign` or `Chatterbox-Turbo`, **`VoiceClone` does NOT support `--instruct` emotion prompts or bracketed `[sigh]`/`[gasp]` tags** (tags would be spoken aloud!). Convey emotion through natural sentence rhythm, short clauses, punctuation, and deliberate `1–3 s` pauses before decisive lines.
5. **Dialogue Placement & Timing Hard Locks:**
   - End **EVERY** spoken line with a period `.` (even questions/exclamations) so TTS and MiniMax H3 close phrases cleanly without trailing breath artifacts.
   - Never combine a doorway entrance + dialogue in the same shot.
   - Never place dialogue inside the final `duration_sec` tail of a `dissolve` shot.
   - Zero dialogue on `shot_function: pillow_shot`. On `shot_function: insert_hands_feet`, off-screen dialogue still generates `tts_SXX.wav` for post-mix while omitting `<d>...</d>` and `lipsync_dialogue_wav` in MiniMax H3.
   - Keep action combat lines ultra-short (`3–6` words max); keep rom-com/drama lines comfortably inside the shot's `effective_duration_sec` window (`~2.2–2.6` words/second conversational pacing) without rushing or stretching.
6. **3 Deterministic Emotional Audio Events (`audio_events[]` per `02-cinematic-scene-craft.md`):**
   - `punchline_drop`: hard-mutes BGM to `-60 dB` cosine ramp (`0.6–1.8 s`) on deadpan freezes or confessions while Stem-4 room tone keeps the space alive.
   - `impact_frame`: adds `+2.5 dB` sub-160 Hz transient weight (`0.25–0.4 s`) on physical hits, slams, or 2D-FX ignitions.
   - `muffle_drop`: smooth cosine-enveloped `420 Hz` low-pass filter (`1.2–3.0 s`) applied across the summed 4-stem mix right before the `-14.0 LUFS` broadcast loudness master for subjective overwhelmed shutouts.

### Copy-Ready Studio Audio Prompt Recipes

- **Mode 1 `## BGM & SOUND DESIGN BRIEF` (`ACE-Step 1.5` Pure Instrumental):**
  - *Rom-Com Example:*
    - `BGM_PROMPT:` `Pure instrumental acoustic chamber score, intimate close-mic felt upright piano with soft wooden hammer warmth, sparse delicate chords, gentle playful pizzicato strings, wide breathing space between phrases, subtle acoustic wood resonance, warm natural studio room.`
    - `BGM_MOOD:` `intimate close-mic felt upright piano with playful pizzicato warmth`
    - `BPM:` `104` | `KEYSCALE:` `G major` | `TIMESIGNATURE:` `4` *(4/4; Node A enforces `lyrics=""`, `language="unknown"`)*
  - *Drama / Sci-Fi Thriller Example:*
    - `BGM_PROMPT:` `Pure instrumental minimalist chamber thriller score, sustained low solo cello ostinato, sparse close-mic felt piano chords, subtle dark atmospheric pad resonance, unhurried restrained tension slowly warming in the final phrase, wide dynamic silence.`
    - `BGM_MOOD:` `restrained low cello ostinato with sparse felt piano and dark atmospheric tension`
    - `BPM:` `76` | `KEYSCALE:` `A minor` | `TIMESIGNATURE:` `4`
  - *Action Example:*
    - `BGM_PROMPT:` `Pure instrumental hybrid orchestral thriller score, taut low cello ostinato, driving muted taiko and dark analog pulse, sharp metallic percussion accents building steadily across three phrases toward a tense rhythmic climax, crisp cinematic mix.`
    - `BGM_MOOD:` `driving hybrid-orchestral low cello ostinato with crisp percussive tension`
    - `BPM:` `128` | `KEYSCALE:` `D minor` | `TIMESIGNATURE:` `4`
- **Mode 1 `AMBIENCE_PROMPT` + `ROOM_ACOUSTIC` (Per `LOC_X`, `12 s` HunyuanVideo-Foley Text→Audio):**
  - *Exterior Rain (`ROOM_ACOUSTIC: exterior_rain`):* `Steady evening rain pattering evenly on wet city pavement and distant street drainage, soft breeze brushing storefront awnings, continuous outdoor ambient room-tone bed.`
  - *Small Interior (`ROOM_ACOUSTIC: small_room`):* `Quiet contemporary apartment room tone, soft distant refrigerator hum, faint muffled city air outside closed glass windows, steady intimate indoor ambient bed.`
  - *Hallway (`ROOM_ACOUSTIC: hallway`):* `Still modern apartment corridor ambience, faint overhead fluorescent ballast hum, soft enclosed hallway air resonance, steady continuous room-tone bed.`
  - *Open Exterior (`ROOM_ACOUSTIC: exterior_open`):* `Gentle afternoon neighborhood breeze rustling leafy street trees, very distant muted urban traffic wash, occasional faint birdsong, continuous open-air ambient bed.`
  - *Dry / Close Space (`ROOM_ACOUSTIC: dry`):* `Ultra-quiet close-mic studio room tone with subtle soft air presence, clean neutral dry ambient bed.`
- **Mode 2 `### FOLEY_PROMPT` (Per Shot `SXX`, `24 fps` HunyuanVideo-Foley Video→Audio — Concrete Physical Contact Only):**
  - *Formula:* `[Primary physical contact sound + exact material] + [Secondary movement/cloth/prop sound] + [Subtle spatial texture matching ROOM_ACOUSTIC].`
  - *Example (Interior Dialogue Beat):* `Ceramic coffee mug set crisply onto a matte wooden tabletop, soft cotton jacket sleeve rustle, light wooden chair creak on hardwood floor, quiet soft exhale.`
  - *Example (Rain Street Beat):* `Wet rubber sneaker squeak turning on damp pavement, crisp metal umbrella catch click, steady raindrop patter on taut nylon canopy, soft damp coat sleeve brush.`

---

# Part B — Official `ACE-Step 1.5` Prompt Craft (`ace-step-xl` + `Tutorial.md` — Verbatim, Surgically Patched)

# ACE-Step 1.5 XL Prompting

ACE-Step XL uses the same control pattern as ACE-Step 1.5 with a larger 4B DiT decoder.

## Core fields

- `task_type`: usually `text2music`, or another supported transform task when the source cue requires it
- `caption`: overall genre, instruments, mood, atmosphere, timbre, vocal identity, production, and progression
- `lyrics`: lyric text plus section and temporal performance information. For instrumental score, use `[Instrumental]` and structure markers as needed
- `bpm`: 30 to 300 when a fixed tempo matters
- `keyscale`: musical key when useful
- `timesignature`: meter when useful

## Workflow

1. Read music cue and score motif rules.
2. Put global musical identity in `caption`.
3. Put time-varying structure, section changes, performance shifts, and lyrics in `lyrics`.
4. Do not overload caption with a second-by-second timeline that belongs in structure.
5. Output `BGM_PROMPT` (pure caption), `BGM_MOOD`, `BPM`, `KEYSCALE`, and `TIMESIGNATURE` (`4` / `3` / `6` / `2`) under `## BGM & SOUND DESIGN BRIEF` in `master_bible.md` (Node A enforces `lyrics=""` and `language="unknown"` for pure instrumental underscores).

## Done

Global musical identity and temporal structure are separated cleanly, and the prompt reflects the cue's dramatic job and hit points.

---

#### About Caption: The Most Important Input

**Caption is the most important factor affecting generated music.**

It supports multiple input formats: simple style words, comma-separated tags, complex natural language descriptions. We've trained to be compatible with various formats, ensuring text format doesn't significantly affect model performance.

**Common Dimensions for Caption Writing:**

| Dimension | Examples |
|-----------|----------|
| **Style/Genre** | pop, rock, jazz, electronic, hip-hop, R&B, folk, classical, lo-fi, synthwave |
| **Emotion/Atmosphere** | melancholic, uplifting, energetic, dreamy, dark, nostalgic, euphoric, intimate |
| **Instruments** | acoustic guitar, piano, synth pads, 808 drums, strings, brass, electric bass |
| **Timbre Texture** | warm, bright, crisp, muddy, airy, punchy, lush, raw, polished |
| **Era Reference** | 80s synth-pop, 90s grunge, 2010s EDM, vintage soul, modern trap |
| **Production Style** | lo-fi, high-fidelity, live recording, studio-polished, bedroom pop |
| **Vocal Characteristics** | female vocal, male vocal, breathy, powerful, falsetto, raspy, choir |
| **Speed/Rhythm** | slow tempo, mid-tempo, fast-paced, groovy, driving, laid-back |
| **Structure Hints** | building intro, catchy chorus, dramatic bridge, fade-out ending |

**Some Practical Principles:**

1. **Specific beats vague** — "sad piano ballad with female breathy vocal" works better than "a sad song."

2. **Combine multiple dimensions** — Single-dimension descriptions give the model too much room to play; combining style+emotion+instruments+timbre can more precisely anchor your desired direction.

3. **Use references well** — "in the style of 80s synthwave" or "reminiscent of Bon Iver" can quickly convey complex aesthetic preferences.

4. **Texture words are useful** — Adjectives like warm, crisp, airy, punchy can influence mixing and timbre tendencies.

5. **Don't pursue perfect descriptions** — Caption is a starting point, not an endpoint. Write a general direction first, then iterate based on results.

6. **Description granularity determines freedom** — More omitted descriptions give the model more room to play, more random factor influence; more detailed descriptions constrain the model more. Decide specificity based on your needs—want surprises? Write less. Want control? Write more details.

7. **Avoid conflicting words** — Conflicting style combinations easily lead to degraded output. For example, wanting both "classical strings" and "hardcore metal" simultaneously—the model will try to fuse but usually not ideal. Especially when `thinking` mode is enabled, LM has weaker caption generalization than DiT. When prompting is unreasonable, the chance of pleasant surprises is smaller.

   **Ways to resolve conflicts:**
   - **Repetition reinforcement** — Strengthen the elements you want more in mixed styles by repeating certain words
   - **Conflict to evolution** — Transform style conflicts into temporal style evolution. For example: "Start with soft strings, middle becomes noisy dynamic metal rock, end turns to hip-hop"—this gives the model clear guidance on how to handle different styles, rather than mixing them into a mess

---

#### About Lyrics: The Temporal Script

If Caption describes the music's "overall portrait"—style, atmosphere, timbre—then **Lyrics is the music's "temporal script"**, controlling how music unfolds over time.

Lyrics is not just lyric content. It carries:
- **Structure tags** ([Intro], [Main Theme], [Bridge], [Outro]...)
- *(Studio Override in Part A: Node A enforces `lyrics=""` and `language="unknown"` for pure instrumental underscores — describe musical progression inside `BGM_PROMPT` rather than writing a lyrics block)*
- **Instrumental sections** ([guitar solo], [drum break]...)
- **Energy changes** ([building energy], [explosive drop]...)

**Structure Tags are Key**

Structure tags (Meta Tags) are the most powerful tool in Lyrics. They tell the model: "What is this section, how should it be performed?"

**Common Structure Tags:**

| Category | Tag | Description |
|----------|-----|-------------|
| **Basic Structure** | `[Intro]` | Opening, establish atmosphere |
| | `[Verse]` / `[Verse 1]` | Verse, narrative progression |
| | `[Pre-Chorus]` | Pre-chorus, build energy |
| | `[Chorus]` | Chorus, emotional climax |
| | `[Bridge]` | Bridge, transition or elevation |
| | `[Outro]` | Ending, conclusion |
| **Dynamic Sections** | `[Build]` | Energy gradually rising |
| | `[Drop]` | Electronic music energy release |
| | `[Breakdown]` | Reduced instrumentation, space |
| **Instrumental Sections** | `[Instrumental]` | Pure instrumental, no vocals |
| | `[Guitar Solo]` | Guitar solo |
| | `[Piano Interlude]` | Piano interlude |
| **Special Tags** | `[Fade Out]` | Fade out ending |
| | `[Silence]` | Silence |

**Combining Tags: Use Moderately**

Structure tags can be combined with `-` for finer control:

```
[Chorus - anthemic]
This is the chorus lyrics
Dreams are burning

[Bridge - whispered]
Whisper those words softly
```

This works better than writing `[Chorus]` alone—you're telling the model both what this section is (Chorus) and how to sing it (anthemic).

**⚠️ Note: Don't stack too many tags.**

```
❌ Not recommended:
[Chorus - anthemic - stacked harmonies - high energy - powerful - epic]

✅ Recommended:
[Chorus - anthemic]
```

Stacking too many tags has two risks:
1. The model might mistake tag content as lyrics to sing
2. Too many instructions confuse the model, making effects worse

**Principle**: Keep structure tags concise; put complex style descriptions in Caption.

**⚠️ Key: Maintain Consistency Between Caption and Lyrics**

**Models are not good at resolving conflicts.** If descriptions in Caption and Lyrics contradict, the model gets confused and output quality decreases.

```
❌ Conflict example:
Caption: "violin solo, classical, intimate chamber music"
Lyrics: [Guitar Solo - electric - distorted]

✅ Consistent example:
Caption: "violin solo, classical, intimate chamber music"
Lyrics: [Violin Solo - expressive]
```

**Checklist:**
- Instruments in Caption ↔ Instrumental section tags in Lyrics
- Emotion in Caption ↔ Energy tags in Lyrics
- Vocal description in Caption ↔ Vocal control tags in Lyrics *(omitted for pure instrumental film scores)*

Think of Caption as "overall setting" and Lyrics as "shot script"—they should tell the same story.

**Energy and Emotion Tags:**

| Tag | Effect |
|-----|--------|
| `[high energy]` | High energy, passionate |
| `[low energy]` | Low energy, restrained |
| `[building energy]` | Increasing energy |
| `[explosive]` | Explosive energy |
| `[melancholic]` | Melancholic |
| `[euphoric]` | Euphoric |
| `[dreamy]` | Dreamy |
| `[aggressive]` | Aggressive |

**Writing Instrumental Music**

If generating pure instrumental music without vocals:

```
[Instrumental]
```

Or use structure tags to describe instrumental development:

```
[Intro - ambient]

[Main Theme - piano]

[Climax - powerful]

[Outro - fade out]
```

---

#### About Music Metadata: Optional Fine Control

Set `BPM`, `KEYSCALE`, and `TIMESIGNATURE` explicitly alongside `BGM_PROMPT` in `master_bible.md` using these official control ranges:

| Parameter | Control Range | Description |
|-----------|--------------|-------------|
| `bpm` | 30–300 | Tempo. Common distribution: slow songs 60–80, mid-tempo 90–120, fast songs 130–180 |
| `keyscale` | Key | e.g., `C Major`, `Am`, `F# Minor`. Affects overall pitch and emotional color |
| `timesignature` | Time signature | `4/4` (`4`, most common), `3/4` (`3`, waltz), `6/8` (`6`, swing feel) *(pass single digit `"4"`/`"3"`/`"6"`/`"2"` to Node A)* |
| `vocal_language` | Language | Vocal language. LM usually auto-detects from lyrics |
| `duration` | Seconds | Target duration. Actual generation may vary slightly |

**Understanding Control Boundaries**

These parameters are **guidance** rather than **precise commands**:

- **BPM**: Common range (60–180) works well; extreme values (like 30 or 280) have less training data, may be unstable
- **Key**: Common keys (C, G, D, Am, Em) are stable; rare keys may be ignored or shifted
- **Time signature**: `4/4` is most reliable; `3/4`, `6/8` usually OK; complex signatures (like `5/4`, `7/8`) are advanced, effects vary by style
- **Duration**: Short songs (30–60s) and medium length (2–4min) are stable; very long generation may have repetition or structure issues

**The Model's "Reference" Approach**

The model doesn't mechanically execute `bpm=120`, but rather:
1. Uses `120 BPM` as an **anchor point**
2. Samples from distribution near this anchor
3. Final result might be 118 or 122, not exactly 120

It's like telling a musician "around 120 tempo"—they'll naturally play in this range, not rigidly follow a metronome.

**When Do You Need Manual Settings?**

| Scenario | Suggestion |
|----------|------------|
| Daily generation | Don't worry, let LM auto-infer |
| Clear tempo requirement | Manually set `bpm` |
| Specific style (e.g., waltz) | Manually set `timesignature=3/4` |
| Need to match other material | Manually set `bpm` and `duration` |
| Pursue specific key color | Manually set `keyscale` |

**Tip**: If you manually set metadata but generation results clearly don't match—check if there's conflict with Caption/Lyrics. For example, Caption says "slow ballad" but `bpm=160`, the model gets confused.

**Recommended Practice**: Don't write tempo, BPM, key, and other metadata information in Caption. These should be set through dedicated metadata parameters (`bpm`, `keyscale`, `timesignature`, etc.), not described in Caption. Caption should focus on style, emotion, instruments, timbre, and other musical characteristics, while metadata information is handled by corresponding parameters.

---

# Part C — Dialogue Voice Bible & TTS Tuning (`dialogue-voice` + `audio-master` + `resemble-ai/chatterbox` — Verbatim, Surgically Patched)

# Dialogue Voice

## Workflow

1. Read the studio rules, character bible (`CHAR_A`, `CHAR_B`, ...), screenplay beat sheet, canon, and continuity.
2. Assign one stable voice identity per recurring character (`CHAR_A`, `CHAR_B`, ...). Use the canonical speech signature for cadence, habitual delivery behavior, and language style, while keeping acoustic timbre/accent/reference-audio identity in the voice bible.
3. Document each recurring speaker in `master_bible.md` with vocal age range, register, texture, cadence, accent or dialect only when decided, speech habits, emotional range, and forbidden drift.
4. Record every spoken cue in `master_bible.md` / `act_XX_notes.md` with exact screenplay text ending in `.`, scene, speaker, language, delivery intent, timing target, and genre TTS model.
5. Do not rewrite dialogue merely to make TTS easier without updating the screenplay.

## Mastering Guard (`audio-master` — Verbatim)

Do not estimate a rendered waveform path. Do not treat cue descriptions as audio. Do not stretch exact dialogue merely to fill a picture gap.

## Done

Every spoken dialogue line in scope maps to one character voice identity (`CHAR_A`, `CHAR_B`, ...) and exact text source, with delivery intent and timing targets aligned to the shot duration.

---

# Chatterbox & Chatterbox-Turbo Official Guidance (`resemble-ai/chatterbox` — Verbatim)

For low-latency English voice agents, **Chatterbox-Turbo** is our most efficient model. Built on a streamlined 350M parameter architecture, **Turbo** delivers high-quality speech with less compute and VRAM than our previous models. We have also distilled the speech-token-to-mel decoder, previously a bottleneck, reducing generation from 10 steps to just **one**, while retaining high-fidelity audio output.

**Paralinguistic tags** are now native to the Turbo model, allowing you to use `[cough]`, `[laugh]`, `[chuckle]`, and more to add distinct realism. While Turbo was built primarily for low-latency voice agents, it excels at narration and creative workflows.

## Original Chatterbox Tips
- **General Use (TTS and Voice Agents):**
  - Ensure that the reference clip matches the specified language tag. Otherwise, language transfer outputs may inherit the accent of the reference clip’s language. To mitigate this, set `cfg_weight` to `0`.
  - The default settings (`exaggeration=0.5`, `cfg_weight=0.5`) work well for most prompts across all languages.
  - If the reference speaker has a fast speaking style, lowering `cfg_weight` to around `0.3` can improve pacing.

- **Expressive or Dramatic Speech:**
  - Try lower `cfg_weight` values (e.g. `~0.3`) and increase `exaggeration` to around `0.7` or higher.
  - Higher `exaggeration` tends to speed up speech; reducing `cfg_weight` helps compensate with slower, more deliberate pacing.

---

# Part D — Foley & Ambience Craft (`sound-effects` + `ComfyUI-HunyuanVideo-Foley` — Verbatim, Surgically Patched)

## Sound Effect Categories

| Category | Examples | Typical Duration |
|----------|----------|-----------------|
| **Nature** | Rain, thunder, wind, birds, ocean waves, fire crackling | 3-30 sec |
| **Impacts** | Punch, crash, explosion, slam, shatter, thud | 0.5-3 sec |
| **Mechanical** | Engine start, gear shift, hydraulic press, clock ticking | 1-10 sec |
| **UI / Digital** | Notification ping, button click, error buzz, level up chime | 0.1-2 sec |
| **Foley** | Footsteps, cloth rustle, paper crumple, pouring liquid | 1-5 sec |
| **Transitions** | Whoosh, swoosh, riser, reverse cymbal, stinger | 0.5-3 sec |
| **Sci-Fi** | Laser blast, warp drive, force field hum, alien chatter | 0.5-5 sec |
| **Horror** | Creaking floorboard, whisper, distant scream, heartbeat | 1-10 sec |
| **Cartoon** | Boing, splat, slide whistle, comedy honk | 0.5-2 sec |
| **Ambient** | Coffee shop murmur, office hum, city traffic, subway | 10-30 sec |

## Prompt Tips

### Sound Effect Prompt Formula

```
[what it is] + [material/texture] + [environment/space]
```

### Describing Sound Qualities

| Quality | Keywords |
|---------|----------|
| **Bright** | crisp, sharp, metallic, ringing, clear |
| **Dark** | deep, rumbling, low, muffled, thick |
| **Wet** | reverb, echo, spacious, cavernous, underwater |
| **Dry** | close-mic, tight, crisp dry acoustic, intimate |
| **Distorted** | overdriven, gritty, clipped, saturated |
| **Clean** | pure, pristine, digital, polished |

### Studio Duration Routing (Overrides Generic Duration Text)

Do NOT write arbitrary seconds inside `FOLEY_PROMPT` or `AMBIENCE_PROMPT` — Node A passes exact length natively: `FOLEY_PROMPT` syncs frame-by-frame to the rendered `24 fps` shot clip (`5.17–8.71 s`), and `AMBIENCE_PROMPT` renders a continuous `12 s` seamless room-tone bed.

### Layering Instructions

Request multiple elements in one effect:

```
"A thunderclap with: initial crack, rolling rumble that
fades over 5 seconds, light rain in the background throughout"
```

## Common Pitfalls

- **Mismatched visual timing** occurs when `FOLEY_PROMPT` lists actions not visible in the clip — describe ONLY physical contacts actually occurring in the shot.
- **Too vague** ("a cool sound") produces generic results. Describe the sound with physical detail.
- **Expecting exact replication** of specific copyrighted sounds is unreliable. Describe the characteristics instead.
- **Ignoring the environment** produces context-free sounds. Mention reverb, room size, and distance for realism.
- **Overloaded requests** with too many simultaneous elements may produce muddy audio. Layer complex scenes from individual effects.

---

## HunyuanVideo-Foley Dual-Mode Mechanics (`Tencent-Hunyuan` & `phazei/ComfyUI-HunyuanVideo-Foley` — Verbatim)

* Self-developed 48kHz audio VAE perfectly reconstructs sound effects, music, and vocals, achieving professional-grade audio generation quality.
* **Temporal Alignment**: Synchformer-based frame-level synchronization with gated modulation.
* **Hunyuan‑Foley Dependencies Loader** – loads DAC‑VAE, SigLIP2, Synchformer, and CLAP.
* **Hunyuan‑Foley Sampler** – makes the audio. Images are **optional** (works great as **Text→Audio**). Supports **negative prompt** and **batching**.
* For **Text→Audio**, leave the image input empty. For **Video→Audio**, connect an image sequence and set `frame_rate`.
* Tweak **Prompt** and **Negative Prompt**. Leave sampler on **Euler**, `CFG≈4.5`, `Steps≈50`.
