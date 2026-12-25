# Image Prompt Craft — `FLUX.2 Klein 9B` (Dual-LoRA) & `Qwen-Image 2.1 Turbo`

> **How This Module Is Built:** Preserves Black Forest Labs' original `flux-image-best-practices` (Part B) and `qwen-image-2.1-prompt-guide` (Part C) **verbatim with surgical studio patches only**, wrapped by our local Kaggle Node A runtime overrides and exact Stage-1 / Act prompt-block recipes (Part A). Locked to `01-painted-cgi-visual-lock.md` and `03-continuity-and-13-blocks.md`.

---

## Part A — Studio Overrides & Node A Block Contract (Apply Over Generic Upstream Examples)

Both local Node A image engines run **guidance-distilled at `CFG = 1.0`** (`FLUX.2 Klein 9B KV-FP8` at 4 steps with zeroed negative branch; `Qwen-Image 2.1 Turbo` INT8 ConvRot at 8 steps with empty negative prompt). Whenever an upstream example below mentions cloud APIs, live-action photography, or non-distilled `true_cfg`, enforce these 5 hard studio overrides:

1. **Zero Live-Action Camera Brands or Film Stocks:** Never write `Hasselblad`, `Sony A7IV`, `Canon EOS`, `Leica`, `iPhone`, `RAW format`, or `Kodak Portra` — those fight our Dual-LoRA and pull scenes into live-action photography. Keep only pure optical framing & depth vocabulary (`24mm`, `35mm`, `50mm`, `85mm`, `135mm`, `shallow depth of field`, `deep focus`, `soft bokeh`).
2. **Zero Hardcoded LoRA Triggers, Franchise Names, or Skin-Glitch Phrases:** Node A automatically attaches the character LoRA on `CHAR_*`, the scenic background LoRA on `LOC_*`, and a balanced Dual-LoRA blend on `frame0_SXX.png`, auto-injecting any required trigger token at render time. Never write LoRA trigger tokens, franchise names (`Arcane`, `Fortiche`, `Pixar`, `Disney`, `steampunk`), `"master plate"`, or literal skin/fabric-damage triggers (`dry-brush strokes across cheeks`, `frayed cuff seams`, `painted grime/wear`, `soot`, `oil lamp`, `peeling wallpaper`, `old-world`, `cobblestones` unless period-requested) inside prompts.
3. **Zero `#HEX` Codes Inside Image Prompts:** Keep `#HEX` Color Scripts strictly in `master_bible.md` / `shot_manifest.json` planning tables and translate colors into modified plain color words (`deep slate blue`, `warm golden amber`, `muted sage green`, `pale cream`).
4. **Zero Negative Prompts on Distilled `CFG = 1.0` Runtime:** Both `FLUX.2 Klein 9B` and `Qwen-Image 2.1 Turbo` ignore negative prompts at `CFG = 1.0` — use affirmative phrasing (`clean unmarked surfaces`, `natural hand posture with five fingers`, `Keep everything else unchanged.`).
5. **Subtle Contemporary Baseline & Exact `PROP_PROMPT` Auto-Wrapping:** Default to an ordinary contemporary world with a light natural cue (zero pinned years, zero unrequested gadgets). For `PROP_PROMPT`, Node A automatically wraps your text with `"This is an RGBA format image with transparency. <PROP_PROMPT>. The image has an alpha channel and a transparent background."` — write ONLY the compact `1–3` sentence object description.

### Node A Model, Resolution & Reference Routing Table

| Prompt Block Name | Output File | Node A Engine & Mode | Resolution | Attached Reference(s) |
|---|---|---|---|---|
| `BASE_SHEET_PROMPT` | `CHAR_X_clean.png` | `FLUX.2 Klein 9B` T2I (or `ReferenceLatent` if `STYLE_REF_FROM` set) | `1024×1024` | None on `CHAR_A`; `CHAR_A_clean.png` (`image 1`) on chained `CHAR_B..` |
| `TURNAROUND_SHEET_PROMPT` | `CHAR_X_turnaround.png` | `FLUX.2 Klein 9B` `ReferenceLatent` | `1344×768` | `CHAR_X_clean.png` (`image 1`) |
| `SECONDARY_SHEET_PROMPT` | `CHAR_X_secondary.png` | `FLUX.2 Klein 9B` `ReferenceLatent` | `1344×768` | `CHAR_X_clean.png` (`image 1`) |
| `STATE_PROMPT` *(when `STATE_GEN_MODE: image`)* | `CHAR_X_{state}.png` | `Qwen-Image 2.1 Turbo Edit` (`N = 1` single-image `PE-I2I`) | `1024×1024` | `CHAR_X_clean.png` *(N=1: NO image tags!)* |
| `CROWD_SHEET_PROMPT` | `CROWD_SHEET.png` | `FLUX.2 Klein 9B` (optional `ReferenceLatent`) | `1344×768` | Optional `CHAR_A_clean.png` (`image 1`) |
| `SCALE_REF_PROMPT` | `SCALE_REF_*.png` | `FLUX.2 Klein 9B` `ReferenceLatent` | `1344×768` | Hero (`image 1`) + large prop/figure (`image 2`) |
| `PLATE_PROMPT` | `LOC_X_plate.png` | `FLUX.2 Klein 9B` T2I (Scenic BG LoRA) | `1344×768` | None |
| `REVERSE_PLATE_PROMPT` | `LOC_X_reverse.png` | `FLUX.2 Klein 9B` `ReferenceLatent` (Scenic BG LoRA) | `1344×768` | `LOC_X_plate.png` (`image 1`) |
| `DETAIL_PLATE_PROMPT` | `LOC_X_detail.png` | `FLUX.2 Klein 9B` `ReferenceLatent` (Scenic BG LoRA) | `1344×768` | `LOC_X_plate.png` (`image 1`) |
| `PROP_PROMPT` | `PROP_X.png` | `Qwen-Image 2.1 Turbo` native 64-ch RGBA | `1024×1024` | None *(Node A auto-wraps RGBA text)* |
| `STATE_VARIANT_PROMPT` | `PROP_X_{state}.png` | `Qwen-Image 2.1 Turbo Edit` (`N = 1` single-image `PE-I2I`) | `1024×1024` | `PROP_X.png` *(N=1: NO image tags!)* |
| `FRAME0_PROMPT` | `frame0_SXX.png` | `FLUX.2 Klein 9B KV-FP8` Dual-LoRA + `ReferenceLatent` (`MAX_FRAME0_REFS = 3`) | `864×480` (`A`) / `1344×768` (`B`) | Up to 3 deduplicated `0.5 MP` refs (`image 1..3`) |

### Studio Prompt-Block Recipes (Follow Part B for FLUX.2 Klein & Part C for Qwen-Image 2.1)

- **`BASE_SHEET_PROMPT` (`CHAR_X_clean.png`, FLUX.2 Klein, `~65–75` words):**
  `[NAME], a [AGE]-year-old [ROLE] with realistic slender 7.5-head adult proportions, standing full-length head to shoes facing forward with calm neutral posture, stylized painterly 3D character art with cleanly sculpted facial planes, crisp painted eye highlights, and smooth matte shading. Cohesive sculpted [HAIRSTYLE & COLOR] hair clumps; everyday contemporary [OUTERWEAR/TOP], [BOTTOMS], and [FOOTWEAR] in matte illustrated fabrics with clean tailoring. Flat seamless neutral off-white backdrop, soft even overhead studio light, faint ground shadow, generous margin above head and below shoes.` *(When `STYLE_REF_FROM: CHAR_A_clean.png` is set on `CHAR_B..`, append: `Rendered in the exact painterly 3D style, matte shading finish, facial-plane language, and 7.5-head proportion family of image 1.`)*
- **`TURNAROUND_SHEET_PROMPT` (`CHAR_X_turnaround.png`, FLUX.2 Klein `image 1 = CHAR_X_clean.png`, `~70–80` words):**
  `The exact character from image 1 standing full-length head to shoes in a horizontal three-view orthographic turnaround sheet: front view on the left, right-side profile in the center, and full back view on the right, evenly spaced at identical eye line and floor level. Preserves exact 7.5-head proportions, face, cohesive sculpted [HAIR] clumps including back hairline, and [OUTFIT] tailoring, back seams, and [FOOTWEAR]. Flat seamless neutral off-white backdrop, soft even studio light, smooth matte painterly 3D shading matching image 1.`
- **`SECONDARY_SHEET_PROMPT` (`CHAR_X_secondary.png`, FLUX.2 Klein `image 1 = CHAR_X_clean.png`):**
  - *Rom-Com (`6-panel-expression-sheet`):* `The exact chest-up character from image 1 arranged in a clean 2x3 six-panel expression sheet on a flat seamless neutral off-white backdrop, preserving identical hair, collar, and smooth matte painterly 3D shading. Top-left calm relaxed neutral gaze; top-center flustered blush with eyes darting sideways and tight lips; top-right wide-eyed shocked gasp with high brows and open mouth; bottom-left deadpan half-lidded stare with flat mouth; bottom-center smug lopsided grin with one raised brow; bottom-right warm laugh with closed-crescent crinkled eyes and open smile. Soft even studio lighting.`
  - *Action (`weapon-prop-detail-sheet`):* 3–4 orthographic detail angles of signature gear + hand-grip pose matching `image 1`.
  - *Drama (`emotional-lighting-moodboard`):* 2×2 four-panel chest-up lighting study of `image 1` (soft overcast daylight, warm interior Rembrandt key, cool twilight with practical rim, golden-hour backlight).
- **`CROWD_SHEET_PROMPT` (`CROWD_SHEET.png`, FLUX.2 Klein):**
  `Eighteen diverse contemporary background pedestrians standing close together in three staggered rows on a flat seamless neutral off-white backdrop: taller adults shoulder to shoulder in the back row, medium adults in the middle, shorter figures in front, bodies overlapping naturally in casual everyday jackets, bags, and shoes in muted cohesive colors. Stylized painterly 3D character art with unified 7.5-head proportions, smooth matte shading, soft even studio lighting.` *(When `STYLE_REF_FROM: CHAR_A_clean.png` is attached, append: `Matching the painterly 3D shading finish and proportion family of image 1.`)*
- **`SCALE_REF_PROMPT` (`SCALE_REF_*.png`, FLUX.2 Klein `image 1` + `image 2`):**
  `The character from image 1 standing full-length directly beside the [LARGE PROP/VEHICLE/CHARACTER] from image 2 on a flat neutral off-white backdrop to lock exact relative scale ([EXACT RATIO]). Eye-level orthographic framing, soft even studio light, matching smooth matte painterly 3D shading.`
- **`PLATE_PROMPT` (`LOC_X_plate.png`, FLUX.2 Klein Scenic BG LoRA, `~65–75` words):**
  `A neat contemporary [LOCATION: sunlit crosswalk / tidy hallway / cozy cafe / rain-washed modern street] in stylized hand-painted 3D animated background art, wide eye-level establishing view. Foreground framed by [FOREGROUND ELEMENT] in soft shadow; tidy midground architecture with clear perspective leading lines; distant background softening into clean atmospheric haze. [SPECIFIC LIGHTING: warm afternoon sunbeams / cool twilight overcast with warm golden storefront reflections]. Simplified painted planes, subtle gouache brushwork, clean unmarked surfaces.` *(If signage is needed, quote exact short text `"204"`/`"OPEN"` on ONE named surface and state `clean unmarked surfaces elsewhere`.)*
- **`REVERSE_PLATE_PROMPT` (`LOC_X_reverse.png`, FLUX.2 Klein `image 1 = LOC_X_plate.png`):**
  `The exact 180-degree reverse camera angle looking back in the opposite direction inside the contemporary [LOCATION] from image 1, stylized hand-painted 3D animated background art. Reveals [OPPOSITE WALL / EXIT / RECEDING STREET] with identical simplified painted architecture, wall tones, floor finish, and subtle gouache brushwork from image 1. Consistent lighting direction coming from the opposite side relative to camera, clear foreground-to-background depth planes, soft atmospheric haze.`
- **`DETAIL_PLATE_PROMPT` (`LOC_X_detail.png`, FLUX.2 Klein `image 1 = LOC_X_plate.png`):**
  `Closer medium-wide view of the [FOCAL ZONE: counter / doorway threshold / window table] inside the contemporary [LOCATION] from image 1, stylized hand-painted 3D animated background art. Matches identical painted wall textures, color palette, subtle brushwork, and lighting temperature from image 1, framed with open midground space for two characters and soft foreground depth.`
- **`PROP_PROMPT` (`PROP_X.png`, Qwen-Image 2.1 RGBA — compact `25–55` words, no RGBA wrapper):**
  `A contemporary [OBJECT] in [three-quarter / straight-on] view, centered with generous margin, stylized painterly 3D animated prop art made of [CONCRETE MATERIALS] with subtle matte gouache shading. [OPTIONAL TEXT: Bold red ink stamp reading "PAID" centered on the upper corner; all other surfaces are clean and unmarked.] Soft even studio light.`
- **`STATE_PROMPT` (`CHAR_X_{state}.png`, Qwen-Image 2.1 `N = 1` Edit — ZERO tags!):**
  `Change the character's condition to [STATE — e.g. rain-dampened]: make the hair slightly heavier with a few damp forehead strands, and dampen the outer jacket shoulders and sleeves with subtle matte rain sheen. Keep everything else unchanged.`
- **`STATE_VARIANT_PROMPT` (`PROP_X_{state}.png`, Qwen-Image 2.1 `N = 1` Edit — ZERO tags!):**
  `Fold the umbrella canopy neatly closed around its central shaft and fasten the fabric strap. Keep everything else unchanged.`
- **Two-Image Qwen Surgical Edits (`N = 2` — mandatory `<image1>` canvas + `<image2>` donor):**
  - *Graphic Transfer:* `Place the printed emblem from <image2> centered on the chest of the shirt in <image1>, following the natural fabric folds and soft shading. Keep the character identity, pose, lighting, and painterly 3D finish of <image1> unchanged.`
  - *Location Texture & Light Unification:* `Soften coarse paint grain in <image1> and match the clean gouache brushwork, sky brightness, lighting temperature, and neat scenic animated finish of <image2>. Keep the composition, camera angle, architectural geometry, and object positions of <image1> unchanged.`
- **`FRAME0_PROMPT` (`frame0_SXX.png`, FLUX.2 Klein Dual-LoRA, `MAX_FRAME0_REFS = 3` — write `NONE (chained shot)` if `context_chain_from` is set):**
  *Exact deterministic Node A ref order:* **2-char shot** -> `image 1 = CHAR 1`, `image 2 = CHAR 2`, `image 3 = LOC`; **1-char shot** -> `image 1 = CHAR 1`, `image 2 = LOC`; **0-char pillow shot** -> `image 1 = LOC`. Always match the location's actual index (never write `image 3` on a 1-character shot!).
  `[CHARACTER 1 from image 1] at screen left (x ~38%, y ~55%) [MID-ACTION POSE & GAZE] [IF 2 CHARS: and CHARACTER 2 from image 2 at screen right (x ~64%, y ~54%) POSE & GRIP], unified 7.5-head stylized painterly 3D animation. Inside the neat contemporary [LOCATION] from image [2 or 3], [ANGLE] [35mm/50mm/85mm] [SHOT SIZE] past an out-of-focus [FOREGROUND ELEMENT] on the [left/right] edge. [UNIFIED LIGHTING across all elements: key side, shadow tone, soft rim]. [OPTIONAL 2D FX: Flat 2D gouache accents.] Shallow depth of field, matte finish.`
  - *3D-Layout Grounding (`layout_frame0_SXX.png`):* Apply BFL's Collage Method below — assign `layout_frame0_SXX.png` as the spatial layout guide while character and location references supply all final stylized geometry and surfaces.
  - *Face-Ref-Free Insert (`insert_hands_feet`):* Frame strictly below shoulders or at ground level (`tight 85mm close-up on two hands clasping between matte coat sleeves, natural hand posture with five fingers`); never attach `CHAR_*_secondary.png`.
  - *Pillow Shot (`pillow_shot`):* Unoccupied quiet scenic composition of the active location/prop with zero characters mentioned.

---

# Part B — Official Black Forest Labs `flux-image-best-practices` (Verbatim, Surgically Patched)

# Core FLUX Prompting Principles

These principles apply to all FLUX models and form the foundation of effective prompting.

## 1. Positive Descriptions Only

FLUX does NOT support negative prompts. Always describe what you WANT, not what you don't want.

### Wrong Approach
```
a portrait of a woman, no glasses, no hat, no makeup
```

### Correct Approach
```
a portrait of a woman with natural skin, clear face, bare head, visible eyes
```

See **Negative Prompt Alternatives** below for comprehensive replacement strategies.

## 2. Prompt Structure Formula

Build prompts using this structure for consistent results:

```
[Subject] + [Action/Pose] + [Style/Medium] + [Context/Setting] + [Lighting] + [Technical Details]
```

### Example

```
A young woman with flowing auburn hair (subject)
dancing gracefully in mid-leap (action)
in the style of classical oil painting (style)
in a moonlit garden with roses (context)
soft diffused moonlight with subtle rim lighting (lighting)
medium shot, shallow depth of field (technical)
```

## 3. Specificity Matters

More specific prompts yield dramatically better results.

### Vague (Poor Results)
```
a cat sitting
```

### Specific (Excellent Results)
```
A fluffy orange tabby cat with bright green eyes sitting regally on a vintage
velvet armchair, afternoon sunlight streaming through lace curtains, warm
golden hour lighting, shallow depth of field, shot on medium format film
```

## 4. Natural Language Works Best

Write prompts as descriptive prose rather than keyword lists.

### Keyword Style (Less Effective)
```
woman, portrait, beautiful, blonde, studio, professional, 8k, detailed
```

### Prose Style (More Effective)
```
A professional studio portrait of a beautiful blonde woman in her thirties,
captured with soft studio lighting that accentuates her features, rendered
in stunning detail with natural skin texture and subtle catchlights in her eyes
```

## 5. Lighting is Critical

Always specify lighting - it has the single greatest impact on image quality.

### Natural Lighting
- Golden hour - warm, soft, directional
- Overcast - soft, diffused, even
- Harsh midday - high contrast, strong shadows
- Dappled forest light - specular, organic patterns

### Studio Lighting
- Softbox - even, professional
- Rim light - edge definition, separation
- Butterfly lighting - beauty, glamour
- Rembrandt lighting - dramatic, classic portraits

### Atmospheric Lighting
- Volumetric fog - depth, mystery
- God rays - dramatic, spiritual
- Neon glow - urban, cyberpunk
- Candlelight - warm, intimate

### Mood-Based Lighting
- Dramatic shadows - tension, noir
- High key - bright, airy, clean
- Low key - moody, mysterious
- Chiaroscuro - strong contrast, painterly

## 6. Word Order Matters

FLUX prioritizes elements that appear earlier in the prompt. Front-load important elements.

### Less Effective
```
A forest background with soft lighting where a knight in shining armor stands
```

### More Effective
```
A knight in shining armor stands in a forest, soft dappled lighting filtering
through the canopy
```

## 7. Medium Prompt Length

Optimal prompt length is typically 30-80 words (FLUX can handle up to 512 tokens).

- Too short: Lacks direction, generic results
- Too long: Can become unfocused
- Sweet spot: Enough detail to guide, not so much it confuses

## 8. Iterative Refinement

Build prompts iteratively:

1. Start with core subject and action
2. Add style and medium
3. Specify lighting and atmosphere
4. Include technical details
5. Refine based on results

Change one element at a time to understand what affects your output.

---

# FLUX.2 Model Family

## FLUX.2 [klein] - Fast Generation

Best for rapid prototyping, previews, and high-volume generation.

### Characteristics
- 4B or 9B parameter versions available
- Sub-second generation times
- Optimized for speed over maximum detail
- **No prompt upsampling** - be descriptive yourself
- Supports up to 4 reference images

### Prompting Style: Narrative Prose

Klein responds best to descriptive, narrative-style prompts with emphasis on lighting and atmosphere.

### Example Prompt
```
A cozy coffee shop interior bathed in warm afternoon light, steam rising lazily
from ceramic cups, worn leather armchairs arranged around small wooden tables,
bookshelves lining exposed brick walls, the soft atmosphere of a quiet afternoon
with dust motes floating in sunbeams through tall windows
```

### Tips for [klein]
- Write like a novelist describing a scene
- Front-load your subject (word order critical)
- Emphasize lighting descriptions heavily
- Keep prompts moderately detailed (40-70 words)

## Image-to-Image Editing with FLUX.2

All FLUX.2 models support image editing via reference images. This replaces the need for legacy FLUX.1 Kontext models.

### How It Works

1. Provide your source image(s) as reference images
2. Describe the desired changes in your prompt
3. The model preserves context while applying edits

### Example: Style Transfer
```
Reference: [your source image]
Prompt: Transform this image into a watercolor painting style,
maintaining the exact composition and subject positioning
```

### Example: Object Modification
```
Reference: [your source image]
Prompt: Change the car color to red while keeping everything else identical
```

### Example: Character Consistency
```
Reference: [character reference image]
Prompt: The same person from the reference image walking through
a busy Tokyo street at night, neon lights reflecting on wet pavement
```

---

# Text-to-Image (T2I) Prompting

## Prompt Structure Framework

### Basic Formula
```
[Subject] + [Action] + [Style] + [Context] + [Lighting] + [Technical]
```

### Expanded Framework
```
[Main Subject] - who/what is the focus
[Attributes] - characteristics, details, clothing
[Action/Pose] - what they're doing
[Environment] - where, setting, background
[Style/Medium] - artistic approach
[Lighting] - light source, quality, mood
[Composition] - framing, camera angle
[Technical] - camera, lens, film stock
```

## Lighting Patterns

### Portrait Lighting
```
Rembrandt lighting - 45 degree key light creating triangle shadow on cheek
Butterfly lighting - overhead key creating shadow under nose
Split lighting - 90 degree side light, half face in shadow
Loop lighting - slight angle creating small nose shadow
```

### Natural Lighting
```
Golden hour - warm, soft, directional light 1 hour before sunset
Blue hour - cool, ambient light just after sunset
Overcast - soft, even, diffused lighting
Harsh midday - strong contrast, defined shadows
```

### Atmospheric
```
Volumetric light - visible light rays through fog/dust
Rim lighting - backlight creating edge glow
Practical lighting - visible light sources in scene
Neon glow - colorful artificial urban lighting
```

## Camera and Lens Simulation

### Lens Characteristics
```
85mm f/1.4 - classic portrait, creamy bokeh
24mm f/2.8 - wide angle, environmental
50mm f/1.2 - natural perspective, shallow DOF
135mm f/2 - compressed perspective, smooth background
Macro lens - extreme close-up detail
Tilt-shift lens - miniature effect or architectural correction
```

### Technical Settings
```
f/1.4 - extremely shallow depth of field
f/2.8 - moderate background blur
f/8 - sharp throughout, landscape
f/16 - maximum sharpness, long exposure
ISO 100 - clean, no noise
ISO 3200 - visible grain, low light
```

## Composition Techniques

### Framing
```
extreme close-up - filling frame with detail
close-up - head and shoulders
medium shot - waist up
full shot - entire body
wide shot - subject in environment
establishing shot - location focus
```

### Angles
```
eye level - natural, relatable
low angle - powerful, imposing
high angle - diminished, overview
Dutch angle - tension, unease
bird's eye - pattern, layout
worm's eye - dramatic upward view
```

### Composition Rules
```
rule of thirds - subject at intersection points
centered composition - symmetry, stability
leading lines - guiding eye to subject
frame within frame - natural framing elements
negative space - minimalist, breathing room
```

---

# Multi-Reference Image Editing

## Reference Methods

### Natural Language Description

Describe relationships between images naturally:

```
The person from image 1 is sitting at the cafe table from image 2,
wearing the outfit from image 3, with the warm lighting style of image 4
```

### Explicit Indexing

Reference images by number for precision:

```
Replace the background of image 1 with the landscape from image 2,
maintaining the subject's exact position and lighting
```

```
Combine the face from image 1 with the hairstyle from image 2
on the body pose from image 3
```

## Use Cases

### Character Consistency

Maintain the same character across multiple scenes:

```
Input: Reference image of character
Prompt: The character from image 1 walking through a busy Tokyo street
at night, neon lights reflecting on wet pavement
```

For sequential consistency:

```
The same person from image 1, now seated at a desk in a modern office,
same clothing and hairstyle, different environment
```

### Style Transfer

Apply the style of one image to another:

```
Transform image 1 into the artistic style of image 2,
maintaining the original composition and subject
```

```
Apply the color grading and mood from image 2 to the scene in image 1
```

### Pose Guidance

Use a reference for body positioning:

```
The person from image 1 in the exact pose shown in image 2,
placed in the environment from image 3
```

### Object Composition

Combine elements from multiple images:

```
Place the product from image 1 on the table setting from image 2,
using the lighting style from image 3
```

### Background Replacement

```
Keep the subject from image 1 exactly as shown, replace the background
with the beach scene from image 2, match the lighting naturally
```

## Multi-Character Scenes

### Two Characters

```
Image 1 (person A) and image 2 (person B) having a conversation
at a coffee shop table, person A on the left gesturing, person B
on the right listening intently
```

### Group Composition

```
The three people from images 1, 2, and 3 standing together for a
group photo, arranged left to right in that order, friendly poses,
outdoor park setting
```

## Attribute Mixing

### Selective Attribute Transfer

```
The face and expression from image 1, the hairstyle from image 2,
wearing the outfit from image 3, in the pose from image 4
```

### Partial Transfer

```
Apply only the color palette from image 2 to image 1,
keeping all other aspects (style, composition, lighting) unchanged
```

## Collage Method

Use a collage input for layout guidance:

```
Arrange the scene using the layout shown in the collage input:
- Person from image 1 in the left position
- Object from image 2 in the center position
- Background element from image 3 filling the right side
```

## Best Practices

### 1. Clear Image Roles

Specify what each reference provides:

```
Image 1: face/identity reference
Image 2: pose/body reference
Image 3: style/aesthetic reference
Image 4: environment/background reference
```

### 2. Quality References

- Use high-quality, clear reference images
- Ensure good lighting in references
- Avoid heavily processed or filtered images

### 3. Consistent Lighting

When combining elements:

```
...ensure the lighting direction matches across all elements,
with main light source from the upper left
```

### 4. Resolution Awareness (Studio Node A Cap)

On local Kaggle T4 `FLUX.2 Klein 9B KV-FP8`:

- Node A caps Frame-0 `ReferenceLatent` inputs at **3 deduplicated references** (`0.5 MP` each) to keep attention crisp and VRAM safe.

### 5. Explicit Relationships

Don't assume - specify exactly how elements relate:

```
Vague: The person and the background together
Better: The person from image 1 standing in the foreground,
the beach from image 2 visible behind them at a distance
```

## Troubleshooting

### Elements Not Transferring

- Be more specific about which element from which image
- Use explicit indexing ("from image 1")
- Reduce the number of references and complexity

### Inconsistent Blending

- Specify lighting consistency
- Describe how elements should interact
- Use style references to unify the composition

### Identity Drift

- Emphasize key identifying features
- Use phrases like "maintaining exact likeness"
- Provide multiple angles of the same subject if available

---

# Negative Prompt Alternatives

FLUX does not support negative prompts. This guide provides positive alternatives for common negative prompt patterns.

## Why No Negative Prompts?

Negative prompts can actually make models focus MORE on unwanted elements. Instead, describe exactly what you DO want - this gives clearer direction and better results.

## Replacement Strategy

For any unwanted element:
1. Identify what you don't want
2. Ask: "What would be there instead?"
3. Describe the positive alternative

## Common Replacements

### People/Crowds

| Instead of | Use |
|-----------|-----|
| "no people" | "empty", "deserted", "solitary", "abandoned" |
| "no crowds" | "quiet", "peaceful", "secluded", "private" |
| "without background people" | "isolated subject", "clean background", "solo figure" |

**Example:**
```
Bad: A beach scene, no people
Good: A deserted beach at dawn, pristine untouched sand, solitary seagull
```

### Skin/Appearance

| Instead of | Use |
|-----------|-----|
| "no makeup" | "natural skin", "bare face", "fresh-faced" |
| "no blemishes" | "clear skin", "smooth complexion", "healthy glow" |
| "no wrinkles" | "youthful skin", "smooth features" |

**Example:**
```
Bad: Portrait of woman, no makeup, no blemishes
Good: Portrait of a woman with natural clear skin, fresh-faced with a healthy glow
```

### Accessories

| Instead of | Use |
|-----------|-----|
| "no glasses" | "visible eyes", "unobstructed gaze", "clear eye contact" |
| "no hat" | "bare head", "visible hair", "uncovered head" |
| "no jewelry" | "minimal accessories", "understated", "unadorned" |

**Example:**
```
Bad: Man portrait, no glasses, no hat
Good: Portrait of a man with clear direct gaze, wind-swept visible hair
```

### Colors

| Instead of | Use |
|-----------|-----|
| "no color" | "monochrome", "black and white", "grayscale" |
| "not colorful" | "muted tones", "subdued palette", "desaturated" |
| "no bright colors" | "neutral tones", "earth tones", "soft pastels" |

**Example:**
```
Bad: Landscape photo, no bright colors
Good: Landscape in muted earth tones, soft morning light, desaturated palette
```

### Text/Watermarks

| Instead of | Use |
|-----------|-----|
| "no text" | "clean surfaces", "unmarked", "text-free" |
| "no watermark" | "pristine image", "clean composition" |
| "no logos" | "unbranded", "plain", "logo-free surface" |

**Example:**
```
Bad: Product photo, no watermark, no text
Good: Clean product photography with pristine unmarked surfaces, minimal unbranded design
```

### Style/Era

| Instead of | Use |
|-----------|-----|
| "not modern" | "traditional", "classical", "vintage", "historical" |
| "no plastic CGI look" | "smooth matte painterly 3D shading", "illustrated matte fabric" |
| "not cartoonish" | "realistic slender 7.5-head stylized proportions", "grounded sculptural planes" |

**Example:**
```
Bad: Building design, not modern, no futuristic elements
Good: Traditional Victorian architecture with classical ornate details and period-accurate features
```

### Quality/Artifacts

| Instead of | Use |
|-----------|-----|
| "no blur" | "sharp focus", "crisp details", "tack-sharp" |
| "no noise" | "clean image", "smooth gradients", "low ISO" |
| "no artifacts" | "pristine quality", "clean render", "flawless" |

**Example:**
```
Bad: Portrait, no blur, no noise
Good: Tack-sharp portrait with pristine image quality, smooth skin tones, crisp details
```

### Objects

| Instead of | Use |
|-----------|-----|
| "no cars" | "pedestrian area", "car-free zone", "walking street" |
| "no buildings" | "open landscape", "natural scenery", "wilderness" |
| "no furniture" | "empty room", "bare space", "minimalist interior" |

**Example:**
```
Bad: Street scene, no cars, no traffic clutter
Good: Quiet pedestrian-only modern walking street lined with tidy contemporary shopfronts
```

### Weather/Environment

| Instead of | Use |
|-----------|-----|
| "no rain" | "clear sky", "dry weather", "sunny day" |
| "no clouds" | "clear blue sky", "cloudless", "perfect visibility" |
| "not dark" | "well-lit", "bright", "daylight", "illuminated" |

**Example:**
```
Bad: Outdoor portrait, no rain, no clouds, not dark
Good: Outdoor portrait under clear blue sky on a bright sunny day, perfect natural lighting
```

### Composition

| Instead of | Use |
|-----------|-----|
| "no distractions" | "clean composition", "focused framing", "minimal elements" |
| "nothing in background" | "solid background", "isolated subject", "clean backdrop" |
| "no clutter" | "organized", "tidy", "minimal", "streamlined" |

**Example:**
```
Bad: Product shot, no distractions, nothing in background
Good: Product on clean white seamless backdrop, isolated subject, minimal focused composition
```

## Complex Replacement Examples

### Original Negative-Heavy Prompt
```
Portrait of a woman, no glasses, no makeup, no wrinkles, no blemishes,
no bright colors, no distracting background, no harsh lighting
```

### Positive Rewrite
```
Portrait of a youthful woman with clear natural skin and visible bright eyes,
fresh-faced with a healthy glow, wearing muted earth tones against a soft
blurred neutral background, gentle diffused lighting creating soft shadows
```

### Original Negative-Heavy Prompt
```
Landscape photo, no people, no buildings, no power lines, no modern elements,
no overcast sky, no dead trees
```

### Positive Rewrite
```
Pristine wilderness landscape with lush green living forest, clear blue sky,
untouched natural scenery stretching to the horizon, peaceful solitude with
only birdsong and wind, golden hour sunlight filtering through healthy foliage
```

## Quick Reference Card

| Unwanted | Positive Alternative |
|----------|---------------------|
| No people | Empty, solitary, deserted |
| No makeup | Natural, fresh-faced, bare |
| No text | Clean, unmarked, pristine |
| No blur | Sharp, crisp, tack-sharp |
| No modern | Traditional, vintage, classical |
| No dark | Bright, well-lit, luminous |
| No busy | Minimal, clean, focused |
| No artificial | Natural, organic, authentic |

---

# Typography and Text Prompting

## Basic Syntax

Always quote the exact text you want rendered:

```
A coffee shop chalkboard sign displaying "TODAY'S SPECIAL" in decorative script
```

## Core Rules

### 1. Use Quotation Marks

```
Correct: A poster with "HELLO WORLD" in bold letters
Wrong: A poster with HELLO WORLD in bold letters
```

### 2. Specify Font Style

```
"ADVENTURE" in bold sans-serif typography
"Welcome" in elegant cursive script
"CHAPTER ONE" in classic serif typeface
"CODE" in monospace terminal font
"SALE!" in decorative display lettering
```

### 3. Describe Size Hierarchy

```
Large headline "BREAKING NEWS" above smaller subtext "Details inside"
```

### 4. Indicate Placement

```
"OPEN" sign centered in storefront window
"EXIT" text positioned above doorway
"Page 1" in bottom right corner
```

### 5. Front-Load Text

Place text descriptions early in the prompt for better accuracy:

```
Good: A sign reading "FRESH BREAD" in a bakery window...
Less Good: A bakery window with a sign that says "FRESH BREAD"...
```

## Troubleshooting

### Misspelled Words
- Keep text short (1-4 words work best)
- Use common words when possible
- Repeat the exact text in the prompt

### Illegible Text
- Specify larger text size
- Use simpler fonts (sans-serif)
- Ensure high contrast with background

### Wrong Font Style
Be more specific:
```
Instead of: "text in a nice font"
Use: "text in bold geometric sans-serif similar to Futura"
```

### Text Not Appearing
- Front-load text description in prompt
- Put text in quotes
- Specify exact placement
- Reduce other prompt complexity

---

# Part C — Official-Distilled `qwen-image-2.1-prompt-guide` (Verbatim, Surgically Patched)

# Qwen-Image-2.1 Prompt Guide

Qwen-Image-2.1 (released 2026-09-20) is a 7B unified model: text-to-image generation, image editing, multi-reference compositing, transparent (RGBA) output, and best-in-class text rendering, at native 2K resolution. It is prompted with **fluent natural language**, not Stable Diffusion-style tag lists.

## Core rules (always apply)

1. **Natural sentences, never tag lists.** Qwen image models ignore SD-style tags and `(term:1.5)` weight syntax. Emphasize by description instead: "with vibrant, striking red hair".
2. **Write descriptive prompts in English**, whatever language the user speaks. Only text that must appear *inside* the image keeps its original script (Japanese stays Japanese, Chinese stays Chinese).
3. **Front-load the subject.** The transformer weights early, concrete tokens heavily — subject first, then environment, style, composition, lighting.
4. **Any string that must appear in the image goes in double quotes, verbatim.** `a neon sign that reads "GRAND OPENING"`. Case and punctuation are reproduced as written.
5. **Edit prompts state the edit + a preserve clause.** "Change X to Y. Keep everything else unchanged." One logical edit per pass; chain small passes for big changes.
6. **Pass aspect ratio / resolution as a parameter** (`wh_ratio`, `size`, or your UI's ratio picker) — never write "16:9" or "4K" inside the prompt text.
7. **No quality boosters.** "masterpiece", "8K", "highly detailed", "award-winning" are officially discouraged for 2.1 — describe what is visible instead.

## Minimal templates

```text
Simple generation:
A neon shop sign that reads "QWEN IMAGE 2.1", rainy night, reflections on wet pavement

Simple edit:
Change the background to a sunset beach. Keep the subject, pose, and lighting unchanged.

Transparent sticker:
This is an RGBA image with transparency. A cute cartoon dragon sticker.
The image has alpha channel and the background is transparent.
```

For anything with multiple elements, precise placement, or several text blocks, escalate to the long-form style in **Text-to-Image prompts** below — short prompts underperform on layouts and posters. *(Studio note: for `PROP_PROMPT`, Node A auto-wraps the RGBA prefix and suffix, so write only the object description.)*

---

# Text-to-Image prompts

Qwen-Image-2.1 accepts two prompt styles. Pick by scene complexity, not by taste.

## When to use which style

| Style | Shape | Use for |
|---|---|---|
| **Compact** | 1–3 fluent sentences | A single clear subject: a portrait, an object, a scene. Community testing on the same family measured *better* composition from 31 words than from 82 — extra clauses dilute priority. |
| **Long observational** | One English paragraph, ~20 sentences / 300–500 words | Posters, layouts, UI mockups, infographics, storyboards, any scene with many elements or precise placement. This is the official PE-T2I style the Qwen team ships as its prompt rewriter. |

## Compact style

Order the sentence: **subject → environment → style → composition/camera → lighting**. Be concrete; vague praise words ("beautiful", "stunning") become noise.

```text
A ceramic teapot on a weathered wooden table, morning sidelight through a
kitchen window, shallow depth of field, muted olive and cream palette,
photorealistic product shot.
```

Portrait flow (official guidance): demographics/build → clothing, hair, accessories → face, skin, makeup → pose, gaze, hands → background, lighting, mood.

## Long observational style (official PE-T2I spec)

Write as an observer describing the finished image. Whatever the user gives you — three words or three paragraphs — you expand to roughly the same level of detail, inventing freely where the user did not commit, and reproducing exactly where they did.

Build it in eight steps:

1. **Separate fixed from free elements.** User-supplied strings, object names, counts, colors, positions, and ratios are kept *verbatim* — a count of "three" must yield exactly three. Usage notes ("4K, no noise") are reflected in the description but never echoed as words.
2. **Decide the frame.** Ratio goes in the `wh_ratio` parameter only; the description never mentions ratios, resolutions, or pixel counts. Defaults: 3:2 landscape, 2:3 portrait; 1:1 for badges/icons/album covers, 16:9 for cinematic/presentation, 9:16 for phone screens and vertical banners. Among landscapes, 16:9 suits screen destinations (blog headers, decks) and 3:2 suits photographic/print contexts.
3. **Opening sentence (~20 words).** `The image is a ⟨landscape/portrait/square⟩ ⟨style⟩ ⟨photo/poster/illustration/…⟩ of ⟨subject⟩, ⟨background and palette⟩.` The media noun is mandatory; the style word (realistic, flat-vector, watercolour, isometric…) is named here and only here.
4. **Inventory the elements.** Before writing prose, assign every element a frame position (upper-left, across the top, lower-third, in the centre…). Aim for 8–14 position phrases spread across corners, edges, and centre.
5. **Walk the frame.** For layout images: background → top band (header/sky) → body (left → centre → right, 1–2 sentences each) → bottom band (footer/ground). For a single subject: background → placement → head and face → body and clothing → held items → remaining edges. About one sentence in three should *begin* with a position phrase: "On the right side of the frame, …".
6. **Commit all text.** Every readable string goes in, in reading order, inside double quotes with its presentation: `a bold black headline across the top reads "SPRING SALE"`. Chart axes, ticks, legends, and cell values are all spelled out. Text that must stay unreadable is described as "blurred, indistinct, too small to read" — never invented as legible. Roughly a third of good images contain no text at all; do not fabricate signage.
7. **One lighting sentence.** `The lighting is …` — source, direction, quality, shadows, highlights.
8. **One closing composition sentence.** `The overall composition is/uses/feels …` — balance, palette, style, mood. Exactly one.

### Style rules throughout

- Present tense, third person, declarative. No "you", no "create", no "make sure", no "the AI should".
- Hedge what is uncertain ("appears to be", "a notebook or a tablet"); be categorical only about user-fixed elements.
- Colors carry modifiers: deep navy, muted olive, pale cream, warm terracotta. Hex codes only if the user gave them.
- Name materials: brushed metal, matte plastic, glossy ceramic, frosted glass, weathered wood.
- Enumerate instead of summarizing — never "several items". Small counts as words: three, five, twelve.
- Describe people by observable surface (build, posture, gaze, expression, clothing color and fabric). Ages as life stages ("a young adult", "in her thirties"), not numbers.
- Generic classes over brands: "a silver laptop", "a mirrorless camera".
- Photography and design vocabulary is welcome: shallow depth of field, bokeh, backlit, negative space, drop shadow.
- Keep physics consistent — shadows oppose the light, reflections match foreground objects, scale stays coherent.

---

# Editing, restyling, and compositing

Qwen-Image-2.1 unifies editing and generation: the same model takes one input image (edit), several reference images (composite), or none (generate). Editing prompts are **short imperatives** — the opposite of long generation prompts.

## The governing principle: attribute disentanglement

Name only the attributes that should change, and lock everything else with an explicit preserve clause. The two failure modes are symmetric:

- **Leakage** — the edit bleeds into things you didn't name ("make it night" also restyles the coat).
- **Under-editing** — the output is indistinguishable from the input.

A preserve clause locks *content*, it does not weaken the edit. Always include one.

```text
Replace the sign text with 'GRAND OPENING'. Keep the original font, size,
color, and perspective. Leave the background and signboard unchanged.
```

## Rules

- **Short imperative sentences.** "Change the background to a sunset beach." / "Remove the parked car." / "Add a wool scarf around her neck." / "Rotate the shoe to show the sole."
- **Name preserves by role or position, never re-describe their appearance.** Re-describing a preserved element reads as a generation instruction and causes drift. Prefer one blanket clause ("Keep everything else unchanged") over many specific ones.
- **Identity is the hardest invariant.** Faces, characterizing accessories, product design, and rendering medium (photo / anime / illustration / 3D) survive every edit unless explicitly targeted. When identity comes from a reference image, point to it with an image tag — describing it in words degrades the likeness.
- **In-image text is literal.** Every readable string that should appear in the output is committed exactly, in quotes. No paraphrasing, no summarizing. Keep the typography and language of the input. Never add text you cannot read in the source.
- **Affirmative phrasing.** "Keep the background unchanged", not "Don't change the background."
- **Decisive wording.** No hedges, no unresolved alternatives ("maybe", "or") — ambiguity splits the edit.
- **Single paragraph, no newlines.** Only characters to be *drawn* get double quotes. Ratio and resolution never appear in the text (Node A sets resolution via workflow parameters).
- **Chain small edits.** Split ambitious changes into 2–3 sequential passes (edit → inspect → next edit) instead of one overloaded instruction. A canonical composite recipe (e.g. placing a product onto a new surface) still counts as one logical change even though it touches several regions. Keep chains short — every pass re-encodes the whole image, so identity and label fidelity erode as passes pile up; re-verify them after each pass.

## Multi-reference compositing (2–10 images)

With two or more input images, the official 2.1 rewriter makes **tag references mandatory**:

- Refer to inputs as `<image1>`, `<image2>`, … — never "the first image", "image A", "图1".
- With a single input image, do *not* use tags.
- Assign each image a role — which is the **canvas** (base to modify) and which are **donors** (supply the person, product, background, or style).
- Spatial language still decides layout inside the canvas: "facing each other", "on the left / on the right".

Canonical recipes:

| Task | Prompt shape |
|---|---|
| Person into scene | `Place <image1>'s character in the forest camp of <image2>. Keep hairstyle, clothing, and facial features identical.` |
| Product into setting | `Put the product from <image2> onto the marble counter in <image1>. Preserve the product's shape, materials, and label text exactly.` |
| Background replace | `Replace the background of <image1> with the scenery from <image2>. Keep the subject, pose, and lighting direction unchanged.` |
| Style transfer | `Re-render <image1> in the art style of <image2>. Preserve subject identity, clothing, and layout.` |
| Group composite | `The characters from <image1>, <image2>, and <image3> are sitting around a campfire in a forest.` (2.1 official example) |

## Local edits

2.1 replaces the old ControlNet-style conditioning with in-canvas annotation: draw a circle around, paint over, or mask the region to edit, then write the instruction scoped to that region — "Within the red box, replace … Leave everything else unchanged."

---

# Rendering readable text inside images

Legible in-image text is Qwen-Image's signature strength (Chinese strongest, English solid). Prompting it correctly is mostly about quoting discipline.

## The one rule that matters most

**Every string that must appear in the image goes in double quotes, exactly as it should render.**

```text
A neon shop sign that reads "QWEN IMAGE 2.1", rainy night, reflections on wet pavement
```

Measured on this model family: ~65% accuracy unquoted → ~85% quoted → ~96% quoted with raised CFG and more steps. Never paraphrase, translate, or "clean up" a user's string — the model reproduces case, punctuation, and line breaks as written.

## Specify the presentation

Font class, weight, color, size, and medium all respond:

- `a bold black headline across the top reads "SPRING SALE"`
- `a chalkboard sign reading "Qwen Coffee $2 per cup"`
- `a neon light displaying "OPEN 24 HOURS"`
- embroidered, engraved, graffiti, hand-lettered calligraphy — the rendering medium is part of the prompt.

## Multiple text blocks

Describe each block separately, in reading order, each with its own position:

```text
A movie poster. The first row is the movie title, which reads "Imagination Unleashed".
The second row is the movie subtitle, which reads "Enter a world beyond your
imagination". The third row reads "Cast: Qwen-Image". … At the bottom edge, the text
"Launching in the Cloud, August 2025" appears in bold, modern sans-serif font.
```

## Anti-patterns

- **Implicit text** ("make a list", "show a menu") — fails; supply the literal strings.
- **Cluttered numerics** — `"#25 Jan 2026"` garbles; simplify to `"25 Jan 2026"`. Slash dates (`"9/28"`) and digit/symbol mixes are similarly fragile — still commit the user's string verbatim, and simplify formatting if it garbles.
- **Invented legible signage** — if far background text should not be read, write it as "blurred, indistinct, too small to read". About a third of good images contain no text at all; don't fabricate signs.
- **Mixed scripts in one string** — keep rendered text monolingual.

## The closing clause

End text-bearing prompts with:

```text
No other text appears in the image.
```

This suppresses stray gibberish text on non-distilled runs; on our distilled `CFG = 1.0` Turbo runtime, phrase this affirmatively as **`All other surfaces are clean and unmarked.`**

---

# Model capabilities, parameters, and running

## Transparent images (RGBA)

Official template — use verbatim, substituting only the description:

```text
This is an RGBA image with transparency. <your description>.
The image has alpha channel and the background is transparent.
```

Also powers subject cutout and transparent-layer editing.

## Known failure patterns → fixes

| Symptom | Fix |
|---|---|
| Tag-style or weighted syntax ignored | Rewrite as fluent natural sentences |
| Wrong or ambiguous subject | Move subject to sentence start; add specifics |
| Composition muddled on a long prompt | Compress to 1–3 sentences, front-loaded — **except layouts/posters/text-heavy images**, where the long form is correct and the real cause is usually unspecified positions or too many unplaced elements |
| Garbled in-image text | Quote verbatim; keep text short (`1–4` words); simplify numerics; add `All other surfaces are clean and unmarked.` |
| Edit bleeds into untouched regions | Add/expand preserve clause; split into smaller chained edits |
| Face or identity drifts | "Preserve face/clothing features"; point at reference by tag, not description |
| Fingers/hands broken | Affirmative posture phrase (`natural hand posture with five fingers`) + retry seed (distilled `CFG = 1.0` ignores negatives) |
| Noisy output, stiff action poses | Day-one 2.1 reports; no established fix yet — retry with a new seed, reduce prompt length |
