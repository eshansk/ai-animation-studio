---
trigger: model_decision
description: Visual planning rule for Painted CGI (prestige painterly 3D animation). Load for Web Neon briefs, Frame-0 prompt design, and positive H3 surface translation.
---
# Painted CGI — Visual Planning Lock (Prestige Painterly 3D)

> **Scope:** Visual surface, lighting, and media-split planning only. Infrastructure and finishing locks live in `AGENTS.md`; prompt serialization lives in `h3-prompt-writing` + `minimax-h3-prompt-enhancer`.

## 1. Visual DNA Lock
Every shot renders as **grounded 24 fps stylized 3D animation (`AnimeCadence` OFF) uniting sculpted painterly 3D characters with neat, real-world scenic animated backgrounds**:
- **Skin & Faces (`CHAR_*`):** Cleanly sculpted facial planes (defined cheekbones, crisp nose-bridge planes, structured expressive eyebrows), smooth matte painterly shading with soft warm-to-cool shadow falloff, and crisp hand-painted specular eye highlights.
- **Unified Cast Anatomy Lock:** Every young-adult and adult character across the cast shares consistent, realistic **slender ~7.5-head stylized proportions** and matching facial-plane language (zero caricature bobblehead drift between leads and supporting cast).
- **Hair & Cloth:** Hair sculpted in **cohesive painted clumps** with delayed overlapping follow-through (never thin individual photoreal strands). Everyday clothing wears matte illustrated textile weave, clean tailoring, and natural creases.
- **Neat Real-World Scenic Environments & Style Parity (`LOC_*`):** Clean, luminous, lived-in real-world scenic animated environments (tidy interiors, sunlit sidewalks, cozy cafes, rain-washed modern streets, painted daylight skies, or crisp evening reflections) with simplified architectural planes, subtle brushwork, and atmospheric depth haze matching the stylized characters (never raw live-action photography and never dark medieval/steampunk fantasy ruins). Kaggle Node A automatically loads the dedicated scenic background LoRA and injects its trigger token at render time — do NOT hardcode LoRA trigger tokens in prompts.
- **Story-Driven Lighting (Not Forced Dark Gloom):** Match lighting to the story and genre — bright natural daylight, golden-hour sunbeams, warm interior lamps, or crisp evening rain reflections for rom-com/slice-of-life; deeper directional chiaroscuro and colored practical rim accents strictly when tense, dramatic, or action beats call for them.
- **Foreground Depth & Live-Action Sensibility:** Frame wide and medium shots past readable out-of-focus foreground depth objects (doorway edges, railings, foliage, umbrella ribs, cafe tables) with subtle documentary breathing and fine painterly finish.
- **Prompt Hygiene (Zero Glitch, Vintage, or Franchise Triggers):** NEVER put franchise/studio names (`Arcane`, `Fortiche`, `Pixar`, `Disney`, `steampunk`), literal skin-damage/artifact phrases (`dry-brush strokes across cheeks`, `frayed cuff seams`, `painted grime/wear`, `soot`, `oil lamp`, `peeling wallpaper`, `old-world`, `cobblestones` unless period-requested), `"master plate"`, LoRA trigger tokens, or raw `#HEX` codes inside FLUX.2 / Qwen-Image / MiniMax H3 prompts (keep `#HEX` strictly in planning tables).

### Contemporary Setting Baseline
- Default to an everyday contemporary world (roughly 2000s–present) unless the user's story idea explicitly asks for a historical, vintage, or fantasy era.
- Use only a light, brief cue (e.g., "everyday contemporary setting" or "casual present-day clothing")—just enough to prevent drift into ancient, antique, retro, or period-piece aesthetics.
- Do NOT pin specific years (such as 2025/2026), do NOT add unrequested gadgets or tech props, and do NOT over-describe modern clothing, furniture, or objects; keep the era as a quiet background assumption so FLUX.2, Qwen-Image 2.1, and MiniMax H3 stay focused on character acting, framing, and emotion.

## 2. HARD MEDIA SPLIT — 2D Hand-Drawn FX Over 3D
- **3D Layer:** Smooth 24 fps grounded character acting, costumes, props, and sets (`AnimeCadence` OFF).
- **2D FX Layer:** Smoke curls, spark flecks, magic/energy wisps, rain impact splashes, shockwave rings, and ignition blooms render as **flat, jagged hand-drawn 2D gouache and ink elements** composited over 3D on **stepped 2s timing**.
- **Frame-0 FX Baking:** Paint initial 2D hand-drawn accents directly into Frame 0 (`FLUX.2 Klein 9B` Dual-LoRA) so MiniMax H3 inherits the exact 2D-vs-3D contrast across all frames.

## 3. Guidance-Distilled Positive Surface Translation Table
Rewrite every visual exclusion into positive Painted-CGI surface descriptors before compiling `frame0_prompt` or `h3_prompt`:

| Negative Exclusion (NEVER in prompts) | Positive Painted-CGI Replacement |
|---|---|
| `Must not appear: photoreal skin / pores` | `clean matte painterly 3D character shading with soft sculptural facial planes and subtle warm-to-cool shadow falloff` |
| `No plastic clean CG surfaces` | `matte illustrated textile weave, soft painted surface shading, and subtle tactile brushwork across props and architecture` |
| `No smooth particle simulations for FX` | `HARD MEDIA SPLIT: flat, crisp hand-drawn 2D gouache raindrop splashes, blush accents, smoke curls, or spark flecks moving on stepped 2s timing over grounded 3D characters` |
| `No flat toon shading` | `grounded 3D sculptural volume, dimensional light modeling, and soft atmospheric depth across simplified painted planes` |
| `No photoreal live-action background` | `stylized hand-painted 3D animated background art with simplified architectural geometry, soft painterly washes, and clean atmospheric haze` |
| `No motion-capture float` | `weighted, grounded physical performance with deliberate anticipation, settle, and natural inertia` |

## 4. Frame-0 Surface Blueprint (`FLUX.2 Klein 9B` Dual-LoRA — Follow `web_gemini_skill/studio-showrunner-director/07-image-prompt-craft.md` for Exact `image 1..3` Ref Indexing)
`[MID-ACTION SUBJECTS from image 1 / image 2, 7.5-HEAD PROPORTIONS & SCREEN POSITION], stylized painterly 3D animation still in a clean modern animated film aesthetic with smooth matte shading, crisp painted eye highlights, cohesive sculpted hair clumps, and everyday contemporary clothing in matte illustrated fabrics. Inside [NEAT SCENIC CONTEMPORARY LOCATION from image 2 or 3] with simplified painted architectural planes and soft atmospheric depth. [UNIFIED STORY-MOTIVATED LIGHTING in plain color words: natural daylight / golden-hour sunbeams / warm interior lamp / cool twilight rain reflections]. Subtle out-of-focus [FOREGROUND DEPTH ELEMENT] framing [LEFT/RIGHT] edge. [OPTIONAL: Flat hand-drawn 2D gouache accents.] Shallow cinematic depth of field, cohesive matte animated finish.`

## 5. Good vs. Bad H3 Surface Snippet
- **BAD:** `A girl holds an umbrella in an old-world cobblestone alley. Photorealism must not appear. No plastic CG, visible dry-brush strokes across cheeks, frayed seams, #1B2A38 shadows, dramatic music.`
- **GOOD:** `Stylized painterly 3D animation at smooth 24 fps with clean matte sculptural shading, crisp hand-painted eye highlights, cohesive sculpted hair clumps, and everyday contemporary clothing set inside a neat rain-washed city street with simplified painted shopfronts and soft atmospheric depth. Cool twilight overcast fills the street while warm golden storefront light glows across her cheek and coat shoulder, framed past a dark out-of-focus railing on the left edge. HARD MEDIA SPLIT: crisp flat hand-drawn 2D gouache raindrop splashes pop off the umbrella edge on stepped 2s timing while her 3D fingers tighten steadily on the handle.`
