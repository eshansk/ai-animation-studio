---
trigger: model_decision
description: Visual planning rule for Painted CGI (prestige painterly 3D animation). Load for Web Neon briefs, Frame-0 prompt design, and positive H3 surface translation.
---
# Painted CGI — Visual Planning Lock (Prestige Painterly 3D)

> **Scope:** Visual surface, lighting, and media-split planning only. Infrastructure and finishing locks live in `AGENTS.md`; prompt serialization lives in `h3-prompt-writing` + `minimax-h3-prompt-enhancer`.

## 1. Visual DNA Lock
Every shot renders as **grounded 3D sculptural performance at 24 fps wearing hand-painted 2D oil and gouache textures**:
- **Skin & Faces:** Angular sculpted planes (defined cheekbones, crisp nose-bridge planes, structured expressive eyebrows), visible directional oil-and-gouache brushstrokes in skin tones and shadow falloff, subtle painted freckles/imperfections, hand-painted crisp specular eye highlights.
- **Hair & Cloth:** Hair sculpted in **heavy painted clumps** with delayed overlapping follow-through (never thin individual photoreal strands). Clothing wears thick illustrated textile weave, matte creases, frayed seams, and painted grime/wear.
- **Environments & Props:** Hand-painted patina, soot, and brush-stroked weathering across architecture and props — matte painterly surfaces across every material.
- **Chiaroscuro Dual-Key Lighting:** One strong motivated warm key light (oil lamp, tungsten bulb, sunset, streetlamp) against deep cool teal/slate shadows, plus a bold colored practical rim/bounce accent (magenta, cyan, amber) climbing the jaw, nose bridge, and cloth folds.
- **Foreground Silhouettes & Live-Action Sensibility:** Frame wide and medium shots past dark out-of-focus foreground silhouette objects (hanging tools, doorway edges, railings, umbrella ribs) with subtle documentary breathing and fine painterly grain.

### Contemporary Setting Baseline
- Default to an everyday contemporary world (roughly 2000s–present) unless the user's story idea explicitly asks for a historical, vintage, or fantasy era.
- Use only a light, brief cue (e.g., "everyday contemporary setting" or "casual present-day clothing")—just enough to prevent drift into ancient, antique, retro, or period-piece aesthetics.
- Do NOT pin specific years (such as 2025/2026), do NOT add unrequested gadgets or tech props, and do NOT over-describe modern clothing, furniture, or objects; keep the era as a quiet background assumption so FLUX.2, Qwen-Image 2.1, and MiniMax H3 stay focused on character acting, framing, and emotion.

## 2. HARD MEDIA SPLIT — 2D Hand-Drawn FX Over 3D
- **3D Layer:** Smooth 24 fps grounded character acting, costumes, props, and sets (`AnimeCadence` OFF).
- **2D FX Layer:** Smoke curls, spark flecks, magic/energy wisps, rain impact splashes, shockwave rings, and ignition blooms render as **flat, jagged hand-drawn 2D gouache and ink elements** composited over 3D on **stepped 2s timing**.
- **Frame-0 FX Baking:** Paint initial 2D hand-drawn wisps/sparks directly into Frame 0 (`FLUX.2 Klein 9B` + painterly CGI style LoRA) so MiniMax H3 inherits the exact 2D-vs-3D contrast across all frames.

## 3. Guidance-Distilled Positive Surface Translation Table
Rewrite every visual exclusion into positive Painted-CGI surface descriptors before compiling `frame0_prompt` or `h3_prompt`:

| Negative Exclusion (NEVER in prompts) | Positive Painted-CGI Replacement |
|---|---|
| `Must not appear: photoreal skin / pores` | `matte hand-painted oil-and-gouache skin planes with visible directional dry-brush strokes across cheeks, jaw, and shadow falloff` |
| `No plastic clean CG surfaces` | `thick matte illustrated cloth weave, hand-painted metallic patina, and brush-stroked architectural grime` |
| `No smooth particle simulations for FX` | `HARD MEDIA SPLIT: flat, jagged hand-drawn 2D painted smoke curls, spark flecks, and gouache energy wisps moving on stepped 2s timing over grounded 3D characters` |
| `No flat toon shading` | `rich 3D sculptural volume, deep warm-vs-cool chiaroscuro shadow modeling, and painted light pooling across faceted surfaces` |
| `No saturated cheerful lighting` | `moody theatrical chiaroscuro with one motivated warm key light, deep slate-teal shadows, and a colored practical rim accent` |
| `No motion-capture float` | `weighted, grounded physical performance with deliberate anticipation, settle, and natural inertia` |

## 4. Frame-0 Prompt Pattern (`FLUX.2 Klein 9B` + Painterly CGI LoRA)
`Painterly textured 3D animation, prestige-series hybrid look. [MID-ACTION SUBJECT & SCREEN POSITION]. Sculpted 3D character wearing hand-painted oil-and-gouache textures, visible directional brushstrokes in skin shadow falloff, painted eye highlights, hair in sculpted painted clumps, matte illustrated cloth weave. Moody chiaroscuro lighting: single motivated warm key light against deep slate-teal shadows, [COLORED] practical rim light climbing the jaw and collar. Dark out-of-focus [FOREGROUND SILHOUETTE] framing [LEFT/RIGHT] edge. [OPTIONAL: Flat hand-drawn 2D gouache sparks/wisps hovering in midground.] Live-action depth of field, fine painterly grain.`

## 5. Good vs. Bad H3 Surface Snippet
- **BAD:** `A girl holds a glowing orb. Photorealism must not appear. No plastic CG, no particle sim, anime style, dramatic music.`
- **GOOD:** `Painterly textured 3D animation with matte oil-and-gouache skin planes and visible directional brushstrokes across her jaw and shadow falloff; painted eye highlights; hair sculpted in heavy painted clumps. Moody chiaroscuro lit by one warm tungsten lamp off-left and a bright magenta practical glow climbing from the core onto her chin, framed past dark out-of-focus hanging tools on the left edge. HARD MEDIA SPLIT: flat, jagged hand-drawn 2D magenta energy wisps and painted spark flecks curl off the core on stepped 2s timing while her 3D fingers tighten steadily on the casing.`
