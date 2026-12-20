#!/usr/bin/env bash
# ==============================================================================
# AI Animation Studio — Sanitize Cloned Skills & Clean Legacy Rule Filenames
# 1) Removes legacy rule filenames (style-27-*, passport-rush-*, yt-retention-bible.md, fix_cloned_skills.sh)
# 2) Prunes 66 MB repo bloat in .agents/skills/ffmpeg-skill/ (keeps SKILL.md, scripts/, references/)
# 3) Replaces empty/Chinese playbooks in story-yt-playbooks/ with lean English reference notes
# 4) Replaces Blender/Chinese previs-spec.md in ai-film-backbone/ with our C++20 box-layout contract
# 5) Portably patches setup_studio.sh (harmless grep -q SIGPIPE + clean comment naming)
# ==============================================================================
set -euo pipefail

STUDIO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$STUDIO_ROOT"

echo "=== Sanitizing Cloned Skills & Cleaning Legacy Filenames ==="

# 1. Remove old legacy filenames so zero duplicate rules remain
echo "[1/5] Removing legacy rule/script filenames if present..."
for old in \
  ".agents/rules/style-27-painted-cgi.md" \
  ".agents/rules/passport-rush-bible.md" \
  ".agents/rules/yt-retention-bible.md" \
  "fix_cloned_skills.sh"; do
  if [ -f "$old" ]; then
    rm -f "$old"
    echo "      [REMOVED] $old"
  fi
done

# 2. Prune 66 MB bloat in ffmpeg-skill
FFMPEG_DIR=".agents/skills/ffmpeg-skill"
if [ -d "$FFMPEG_DIR" ]; then
  echo "[2/5] Pruning repo bloat inside $FFMPEG_DIR..."
  for item in .claude .github .agents .codex-plugin .cursor-plugin benchmarks demos docs tests examples .git site AGENTS.md skills assets brand evals fuzz .clusterfuzzlite bin changelog.d CHANGELOG.md README.ja.md README.md CONTRIBUTING.md CODE_OF_CONDUCT.md PRIVACY.md SECURITY.md gemini-extension.json glama.json server.json .snyk .npmignore; do
    rm -rf "$FFMPEG_DIR/$item"
  done
  rm -f ".agents/skills/story-maintenance/scripts/story.js"
  echo "      [OK] $FFMPEG_DIR size is now: $(du -sh "$FFMPEG_DIR" | cut -f1)"
else
  echo "[2/5] [SKIP] $FFMPEG_DIR not found."
fi

# 3. Replace empty claude-youtube/ & 100% Chinese drama-skills/
PLAYBOOKS_DIR=".agents/skills/story-yt-playbooks"
if [ -d "$PLAYBOOKS_DIR" ]; then
  echo "[3/5] Replacing empty/Chinese playbooks inside $PLAYBOOKS_DIR with lean English playbooks..."
  rm -rf "$PLAYBOOKS_DIR/references"
  mkdir -p "$PLAYBOOKS_DIR/references"
  cat << 'EOF' > "$PLAYBOOKS_DIR/references/short-drama-craft.md"
# Serialized Short-Drama & Retention Craft (English Reference)

## Conflict Engine
- Every 2–5 minute story needs ONE tangible external objective (fix the core, survive the rain, win the bet) colliding with ONE internal flaw (pride, guilt, secrecy).
- Escalate through **complication -> reversal -> forced choice** every 30–45 seconds; never solve a conflict with off-screen luck.

## Character & Dialogue Craft
- Give leads opposing communication rhythms (e.g., clipped stoic vs. fast defensive banter).
- Write subtext over exposition: characters talk *around* their real feeling until the climax forces a 1-line truth.
- Plant every physical prop (`PROP_1`, `PROP_2`) visually in Act 1 before it becomes decisive in Act 3.

## Hook & Climax Pairing
- Frame 1 opens mid-friction, echoing the Thumbnail's central tension without repeating the Title's wording.
- End on a clean 2–4 second twist/button reaction rather than a lingering wrap-up conversation.
EOF
  cat << 'EOF' > "$PLAYBOOKS_DIR/SKILL.md"
---
name: story-yt-playbooks
description: Lean English short-drama conflict, subtext, and retention reference playbook complementing yt-script, yt-package, yt-shorts, and story-maintenance.
---
# Story & Retention Playbooks (English Reference)

Read `references/short-drama-craft.md` when drafting or auditing multi-act conflict arcs and dialogue subtext. Delegate hook scoring to `yt-script`, title linting to `yt-package`, Shorts cutting to `yt-shorts`, and continuity audits to `story-maintenance`.
EOF
  echo "      [OK] Cleaned $PLAYBOOKS_DIR (0 CJK waste, 0 empty dirs)."
else
  echo "[3/5] [SKIP] $PLAYBOOKS_DIR not found."
fi

# 4. Replace Blender/Chinese previs-spec.md & annotate whitebox-previs-executor.md
BACKBONE_REF=".agents/skills/ai-film-backbone/references"
if [ -d "$BACKBONE_REF" ]; then
  echo "[4/5] Replacing Chinese/Blender previs-spec.md with English C++20 contract..."
  cat << 'EOF' > "$BACKBONE_REF/previs-spec.md"
# Local C++20 Box-Layout Previs Contract (Replaces Legacy Blender/Chinese Spec)

- **Engine:** `cpp_engine/rasterizer.cpp` + `cpp_engine/camera_presets.h` (C++20 OpenMP -> `ffmpeg` `libx264`). Zero Blender, zero rigged stick skeletons.
- **Stand-Ins:** Color-coded 3D bounding boxes (`ORANGE`=Lead A, `BLUE`=Lead B, `BLACK`/`WHITE`=rivals, `RED`=crowd, `PURPLE`=trigger extra, `GREEN`/`PINK`=hero prop/vehicle).
- **Outputs per C++-tagged shot (`cpp_layout` or `cpp_choreo_dump`):**
  1. `layout_{shot_id}.mp4` (color-coded 3D boxes + environment)
  2. `env_depth_{shot_id}.mp4` / `env_wire_{shot_id}.mp4` (characters hidden; includes dark foreground silhouette framing)
  3. `placement_map_{shot_id}.png` (2D color-dot map whenever 3+ characters overlap)
  4. `contact_sheet_{shot_id}.png` (6 evenly spaced frames for pre-Kaggle visual QC)
- **Camera Contract:** Camera moves and lens rationale come from `.agents/skills/shot-director`, mapped to universal primitives (`static`, `dolly`, `truck`, `pedestal`, `pan`, `tilt`, `orbit`, `crane`, `tracking`, `whip_pan`, `crash_zoom`, `handheld_drift`, `custom_keyframes`) and exact `lens_mm <-> diagonal FOV` math (36mm full-frame).
EOF
  if [ -f "$BACKBONE_REF/whitebox-previs-executor.md" ]; then
    if ! grep -q "STUDIO OVERRIDE: ZERO BLENDER" "$BACKBONE_REF/whitebox-previs-executor.md"; then
      TMP_WB="$(mktemp)"
      {
        echo "> **STUDIO OVERRIDE: ZERO BLENDER.** Use ONLY the spatial gating, pass-through checks, and contact-sheet verification gates below. Ignore all Blender script names (\`blender_previs_adapter.py\`, \`run_blender_rigged_fight.py\`); execute via \`cpp_engine/rasterizer.cpp\` per \`previs-spec.md\`."
        echo ""
        cat "$BACKBONE_REF/whitebox-previs-executor.md"
      } > "$TMP_WB"
      mv "$TMP_WB" "$BACKBONE_REF/whitebox-previs-executor.md"
    fi
  fi
  echo "      [OK] Sanitized $BACKBONE_REF/previs-spec.md and whitebox-previs-executor.md."
else
  echo "[4/5] [SKIP] $BACKBONE_REF not found."
fi

# 5. Portably patch setup_studio.sh (works on Linux & macOS without BSD sed quirks)
if [ -f "setup_studio.sh" ]; then
  echo "[5/5] Patching setup_studio.sh (pipefail SIGPIPE fix + clean header naming)..."
  python3 - << 'PYEOF'
from pathlib import Path
p = Path("setup_studio.sh")
txt = p.read_text(encoding="utf-8")
txt = txt.replace(
    'ffmpeg -hide_banner -encoders 2>/dev/null | grep -q "libx264"',
    'ffmpeg -hide_banner -encoders 2>/dev/null | grep "libx264" >/dev/null',
)
txt = txt.replace("Style 27: Painted CGI + Passport Rush Continuity", "Painted CGI + Studio Production Continuity")
txt = txt.replace("Style 27 Painted CGI", "Painted CGI")
p.write_text(txt, encoding="utf-8")
PYEOF
  echo "      [OK] setup_studio.sh updated."
else
  echo "[5/5] [SKIP] setup_studio.sh not found."
fi

echo "=== Skill Sanitization & Naming Cleanup Complete! ==="
