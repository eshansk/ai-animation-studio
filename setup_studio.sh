#!/usr/bin/env bash
# ==============================================================================
# AI Animation Studio — Drop 1A (Final Audited): Studio Setup & Skill Installer
# Target: Google Antigravity CLI (Gemini Helium on Jio AI Pro)
#         + Web Gemini 4 Neon (high) Prompt Packs
#         + Local C++20 OpenMP Previs (NO Blender)
#         + Dual-Kaggle Node A & Node B (NO LTX-2.5, NO Remote MCP Bloat)
#         + Painted CGI + Production Continuity + 3-Stem Audio
#
# Safe to re-run (idempotent). Compatible with Ubuntu/Debian/WSL & macOS.
# ==============================================================================
set -euo pipefail

STUDIO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$STUDIO_ROOT"

TMP_CLONE_DIR="$STUDIO_ROOT/.tmp_repos"
cleanup() {
  rm -rf "$TMP_CLONE_DIR"
}
trap cleanup EXIT

echo "=================================================================="
echo "  AI Animation Studio — Drop 1A (Final Audited Setup)"
echo "  Root: $STUDIO_ROOT"
echo "=================================================================="

# ------------------------------------------------------------------------------
# 1. Create Complete Workspace Directory Tree
# ------------------------------------------------------------------------------
echo "[1/8] Creating workspace directories..."
mkdir -p \
  .agents/rules \
  .agents/agents \
  .agents/skills \
  .tools/story-cli \
  cpp_engine \
  audio_engine \
  kaggle_templates/workflows \
  kaggle_templates/nodeA_prep \
  kaggle_templates/nodeA_audio \
  kaggle_templates/nodeB_video \
  assets/voices \
  assets/sfx_music_fallback \
  projects \
  "$TMP_CLONE_DIR"

# ------------------------------------------------------------------------------
# 2. Verify Required Local System CLI Tools & Encoders
# ------------------------------------------------------------------------------
echo "[2/8] Checking required system CLI tools..."
REQUIRED_CMDS=(g++ ffmpeg ffprobe python3 node npm npx git)
MISSING=()
for cmd in "${REQUIRED_CMDS[@]}"; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    MISSING+=("$cmd")
  fi
done

if [ ${#MISSING[@]} -gt 0 ]; then
  echo "[ERROR] Missing required tools: ${MISSING[*]}"
  echo "  Ubuntu/Debian/WSL: sudo apt update && sudo apt install -y g++ ffmpeg python3 python3-venv python3-pip nodejs npm git"
  echo "  macOS (Homebrew):  brew install gcc ffmpeg python node git"
  exit 1
fi

# Check Node >= 18 (required by story-skills CLI & npx skills)
NODE_MAJOR="$(node -p 'process.versions.node.split(".")[0]')"
if [ "$NODE_MAJOR" -lt 18 ]; then
  echo "[ERROR] Node.js >= 18 is required (found v$NODE_MAJOR)."
  exit 1
fi

# Check python3 venv + ensurepip (common Ubuntu/WSL missing package trap)
if ! python3 -c "import venv, ensurepip" >/dev/null 2>&1; then
  echo "[ERROR] Python venv/ensurepip missing. Run: sudo apt install -y python3-venv"
  exit 1
fi

# Check FFmpeg libx264 encoder (required for C++20 RGB24 -> MP4 pipe in Drop 2)
if ! ffmpeg -hide_banner -encoders 2>/dev/null | grep "libx264" >/dev/null; then
  echo "[WARN] FFmpeg does not list libx264. Install full ffmpeg build before Drop 2."
else
  echo "      [OK] FFmpeg + libx264 verified."
fi

# Verify C++20 + OpenMP compiler capability
echo "      Verifying C++20 + OpenMP support..."
CXX_TEST_SRC="$TMP_CLONE_DIR/cxx20_test.cpp"
CXX_TEST_BIN="$TMP_CLONE_DIR/cxx20_test"
cat << 'EOF' > "$CXX_TEST_SRC"
#include <vector>
#include <cstdint>
int main() {
    std::vector<uint8_t> buf(16, 1);
    int sum = 0;
    #pragma omp parallel for reduction(+:sum)
    for (int i = 0; i < 16; ++i) sum += buf[i];
    return (sum == 16) ? 0 : 1;
}
EOF

if g++ -std=c++20 -O2 -fopenmp "$CXX_TEST_SRC" -o "$CXX_TEST_BIN" 2>/dev/null && "$CXX_TEST_BIN"; then
  echo "      [OK] g++ supports C++20 + OpenMP."
elif g++ -std=c++20 -O2 "$CXX_TEST_SRC" -o "$CXX_TEST_BIN" 2>/dev/null && "$CXX_TEST_BIN"; then
  echo "      [WARN] g++ supports C++20, but -fopenmp failed (single-threaded CPU fallback still works)."
else
  echo "[ERROR] g++ does not support C++20. Upgrade GCC (>= 10) or Clang (>= 14)."
  exit 1
fi

# ------------------------------------------------------------------------------
# 3. Create Isolated Python Virtual Environment (.venv — PEP 668 Safe)
# ------------------------------------------------------------------------------
echo "[3/8] Setting up isolated Python virtual environment (.venv)..."
if [ ! -d "$STUDIO_ROOT/.venv" ]; then
  python3 -m venv "$STUDIO_ROOT/.venv"
fi

VENV_PY="$STUDIO_ROOT/.venv/bin/python3"
VENV_PIP="$STUDIO_ROOT/.venv/bin/pip"

"$VENV_PY" -m pip install --upgrade --quiet pip
"$VENV_PIP" install --upgrade --quiet kaggle yt-dlp pillow jsonschema
echo "      [OK] Installed kaggle, yt-dlp, pillow, jsonschema into .venv"

# ------------------------------------------------------------------------------
# 4. Install Local Deterministic Story Continuity CLI (danjdewhurst/story-skills)
#    Installed locally in .tools/story-cli (no sudo npm -g required)
# ------------------------------------------------------------------------------
echo "[4/8] Installing local 'story' continuity CLI (.tools/story-cli)..."
if npm install --silent --no-audit --no-fund --prefix "$STUDIO_ROOT/.tools/story-cli" story-skills 2>/dev/null; then
  if [ -x "$STUDIO_ROOT/.tools/story-cli/node_modules/.bin/story" ]; then
    echo "      [OK] Installed local 'story' CLI -> .tools/story-cli/node_modules/.bin/story"
  fi
else
  echo "      [WARN] Could not install npm package 'story-skills' (check network; continuity CLI optional)."
fi

# ------------------------------------------------------------------------------
# 5. Prepare Isolated Dual-Kaggle Credential Folders (Node A & Node B)
# ------------------------------------------------------------------------------
echo "[5/8] Preparing Dual-Kaggle credential directories (Node A & Node B)..."
for node in nodeA nodeB; do
  CFG_DIR="$HOME/.kaggle-$node"
  mkdir -p "$CFG_DIR"
  chmod 700 "$CFG_DIR"
  UPPER_NODE="$(printf '%s' "$node" | tr '[:lower:]' '[:upper:]')"

  if [ ! -f "$CFG_DIR/access_token" ] && [ ! -f "$CFG_DIR/kaggle.json" ]; then
    printf 'PASTE_YOUR_%s_KGAT_TOKEN_HERE\n' "$UPPER_NODE" > "$CFG_DIR/access_token"
    chmod 600 "$CFG_DIR/access_token"
    echo "      [ACTION NEEDED] Paste your $node Kaggle API token into: $CFG_DIR/access_token"
  else
    [ -f "$CFG_DIR/access_token" ] && chmod 600 "$CFG_DIR/access_token"
    [ -f "$CFG_DIR/kaggle.json" ] && chmod 600 "$CFG_DIR/kaggle.json"
    echo "      [OK] Found existing credentials in $CFG_DIR (permissions locked to 600)"
  fi
done

# ------------------------------------------------------------------------------
# 6. Install Vetted Open-Source Skills (STRICTLY 1-Level Deep & CLI-Only)
#    Every installed skill MUST live at .agents/skills/<name>/SKILL.md
#    so Antigravity discovers it cleanly while staying well under 20k tokens.
# ------------------------------------------------------------------------------
echo "[6/8] Installing vetted Agent Skills (strict 1-level Antigravity layout)..."

clone_shallow() {
  local repo="$1"
  local folder="$2"
  local dest="$TMP_CLONE_DIR/$folder"
  rm -rf "$dest"
  if git clone --depth 1 --quiet "https://github.com/${repo}.git" "$dest" 2>/dev/null; then
    return 0
  else
    echo "      [WARN] Could not clone https://github.com/${repo}.git"
    return 1
  fi
}

install_skill_dir() {
  local src="$1"
  local name="$2"
  local dst="$STUDIO_ROOT/.agents/skills/$name"
  if [ -d "$src" ] && [ -f "$src/SKILL.md" ]; then
    rm -rf "$dst"
    cp -r "$src" "$dst"
    rm -rf "$dst/.git" "$dst/mcp" "$dst/.claude-plugin"
    echo "      [OK] Skill installed (1-level) -> .agents/skills/$name/"
    return 0
  fi
  return 1
}

# 6a. JuneYaooo/rea-video (skill lives at skills/rea-video/ + optional Python CLI)
if clone_shallow "JuneYaooo/rea-video" "rea-video"; then
  install_skill_dir "$TMP_CLONE_DIR/rea-video/skills/rea-video" "rea-video" \
    || install_skill_dir "$TMP_CLONE_DIR/rea-video" "rea-video" || true
  if [ -f "$TMP_CLONE_DIR/rea-video/pyproject.toml" ]; then
    "$VENV_PIP" install --quiet --no-build-isolation "$TMP_CLONE_DIR/rea-video" 2>/dev/null \
      || "$VENV_PIP" install --quiet "$TMP_CLONE_DIR/rea-video" 2>/dev/null \
      || echo "      [INFO] rea-video Python CLI will auto-install on first run."
  fi
fi

# 6b. bradautomates/claude-video (watch skill ONLY)
if clone_shallow "bradautomates/claude-video" "claude-video"; then
  install_skill_dir "$TMP_CLONE_DIR/claude-video/skills/watch" "watch" || true
fi

# 6c. AustinZ21/cinematic-skills (shot-director ONLY; explicitly skip Blender/WebGL still-to-film)
if clone_shallow "AustinZ21/cinematic-skills" "cinematic-skills"; then
  install_skill_dir "$TMP_CLONE_DIR/cinematic-skills/skills/shot-director" "shot-director" \
    || install_skill_dir "$TMP_CLONE_DIR/cinematic-skills/shot-director" "shot-director" || true
fi

# 6d. MiniMax-AI/MiniMax-H3 (ONLY h3-prompt-writing; skip the 8 Hub/Canvas skills)
if clone_shallow "MiniMax-AI/MiniMax-H3" "minimax-h3"; then
  for sub in "skills/h3-prompt-writing" "h3-prompt-writing" ".agents/skills/h3-prompt-writing"; do
    install_skill_dir "$TMP_CLONE_DIR/minimax-h3/$sub" "h3-prompt-writing" && break || true
  done
fi

# 6e. benjiyaya/Minimax-H3-Prompt-AgentSkill (SKILL.md at repo root)
if clone_shallow "benjiyaya/Minimax-H3-Prompt-AgentSkill" "h3-enhancer"; then
  install_skill_dir "$TMP_CLONE_DIR/h3-enhancer" "minimax-h3-prompt-enhancer" || true
fi

# 6f. hkhdair/minimax-h3-comfyui-skill (SKILL.md at repo root)
if clone_shallow "hkhdair/minimax-h3-comfyui-skill" "h3-comfyui"; then
  install_skill_dir "$TMP_CLONE_DIR/h3-comfyui" "minimax-h3-comfyui" || true
fi

# 6g. shepsci/kaggle-skill (CLI skill lives at skills/kaggle/; zero 76-tool MCP)
if clone_shallow "shepsci/kaggle-skill" "kaggle-skill"; then
  install_skill_dir "$TMP_CLONE_DIR/kaggle-skill/skills/kaggle" "kaggle" \
    || install_skill_dir "$TMP_CLONE_DIR/kaggle-skill" "kaggle" || true
fi

# 6h. kajisho5/ffmpeg-skill (CLI mode ONLY; mcp/ stripped by install_skill_dir)
if clone_shallow "kajisho5/ffmpeg-skill" "ffmpeg-skill"; then
  install_skill_dir "$TMP_CLONE_DIR/ffmpeg-skill" "ffmpeg-skill" || true
fi

# 6i. Jakeschincariol/youtube-agent-skill (ONLY 3 skills: yt-script w/ hookscore.py, yt-package w/ title.py, yt-shorts)
if clone_shallow "Jakeschincariol/youtube-agent-skill" "youtube-agent-skill"; then
  for ymod in yt-script yt-package yt-shorts; do
    install_skill_dir "$TMP_CLONE_DIR/youtube-agent-skill/skills/$ymod" "$ymod" || true
  done
fi

# 6j. danjdewhurst/story-skills (ONLY story-maintenance skill to avoid 25-skill token bloat)
if clone_shallow "danjdewhurst/story-skills" "story-skills"; then
  for sub in "skills/story-maintenance" "story-maintenance"; do
    install_skill_dir "$TMP_CLONE_DIR/story-skills/$sub" "story-maintenance" && break || true
  done
fi

# 6k. 62656456/ai-film-skills (Extract ONLY the 7 English guides + previs-spec into 1 lean English skill)
if clone_shallow "62656456/ai-film-skills" "ai-film-skills"; then
  BACKBONE="$STUDIO_ROOT/.agents/skills/ai-film-backbone"
  rm -rf "$BACKBONE"
  mkdir -p "$BACKBONE/references"
  for mod in director-agent character-asset scene-asset prop-asset ai-storyboard-director produce-ai-video whitebox-previs-executor; do
    if [ -f "$TMP_CLONE_DIR/ai-film-skills/docs/skills/en/${mod}.md" ]; then
      cp "$TMP_CLONE_DIR/ai-film-skills/docs/skills/en/${mod}.md" "$BACKBONE/references/${mod}.md"
    fi
  done
  if [ -f "$TMP_CLONE_DIR/ai-film-skills/experimental/whitebox-previs-executor/references/previs-spec.md" ]; then
    cp "$TMP_CLONE_DIR/ai-film-skills/experimental/whitebox-previs-executor/references/previs-spec.md" \
       "$BACKBONE/references/previs-spec.md"
  fi
  cat << 'EOF' > "$BACKBONE/SKILL.md"
---
name: ai-film-backbone
description: English studio production reference contracts (director-agent, character/scene/prop-asset, ai-storyboard-director, produce-ai-video, and whitebox-previs-executor) adapted for C++20 previs and MiniMax H3.
---
# AI Film Production Backbone (On-Demand English References)

Load ONLY the single reference file required for the active stage:
- Story & direction: `references/director-agent.md`
- Recurring character, location & prop sheets: `references/character-asset.md`, `references/scene-asset.md`, `references/prop-asset.md`
- Shot package & storyboard rules: `references/ai-storyboard-director.md`, `references/produce-ai-video.md`
- 3D previs gating (routed to our local C++20 rasterizer, NEVER Blender): `references/whitebox-previs-executor.md`, `references/previs-spec.md`
EOF
  echo "      [OK] Installed lean English backbone -> .agents/skills/ai-film-backbone/"
fi

# 6l. Reference-Only Playbooks (AgriciDaniel/claude-youtube + zenstory-ai/drama-skills)
#     Stored under one single reference skill so 0 extra SKILL.md overhead is incurred.
PLAYBOOKS="$STUDIO_ROOT/.agents/skills/story-yt-playbooks"
rm -rf "$PLAYBOOKS"
mkdir -p "$PLAYBOOKS/references/claude-youtube" "$PLAYBOOKS/references/drama-skills"

if clone_shallow "AgriciDaniel/claude-youtube" "claude-youtube"; then
  for sub in hook thumbnail script yt-hook yt-thumbnail yt-script; do
    for base in "$TMP_CLONE_DIR/claude-youtube" "$TMP_CLONE_DIR/claude-youtube/skills"; do
      [ -d "$base/$sub" ] && cp -r "$base/$sub" "$PLAYBOOKS/references/claude-youtube/"
    done
  done
fi

if clone_shallow "zenstory-ai/drama-skills" "drama-skills"; then
  find "$TMP_CLONE_DIR/drama-skills" -maxdepth 4 -type f \
    \( -name "*playbook*.md" -o -name "*craft*.md" -o -name "*hook*.md" \) \
    -exec cp {} "$PLAYBOOKS/references/drama-skills/" \; 2>/dev/null || true
fi

cat << 'EOF' > "$PLAYBOOKS/SKILL.md"
---
name: story-yt-playbooks
description: On-demand YouTube retention, hook/thumbnail craft, and serialized short-drama conflict playbooks extracted from claude-youtube and drama-skills.
---
# Story & YouTube Retention Playbooks (References Only)

Read files under `references/claude-youtube/` and `references/drama-skills/` strictly when refining hooks, thumbnail pairings, or serialized conflict arcs. Ignore any non-English automation scripts.
EOF
echo "      [OK] Installed reference playbooks -> .agents/skills/story-yt-playbooks/"

# ------------------------------------------------------------------------------
# 6z. Run Studio Sanitizer (Prune Skill Bloat & Replace Legacy Refs)
# ------------------------------------------------------------------------------
if [ -x "$STUDIO_ROOT/sanitize_skills.sh" ]; then
  "$STUDIO_ROOT/sanitize_skills.sh"
fi

# ------------------------------------------------------------------------------
# 7. Audit 1-Level Discovery & Antigravity 20,000-Token Customization Budget
# ------------------------------------------------------------------------------
echo "[7/8] Auditing 1-level skill layout & Antigravity 20,000-token budget..."
"$VENV_PY" - << 'PYEOF'
from pathlib import Path

root = Path(".")
skills_root = root / ".agents/skills"
top_skills = sorted([d for d in skills_root.iterdir() if d.is_dir()]) if skills_root.exists() else []

valid_skills = []
broken_skills = []
for d in top_skills:
    sm = d / "SKILL.md"
    if sm.exists():
        valid_skills.append(sm)
    else:
        broken_skills.append(d.name)

targets = []
if (root / "AGENTS.md").exists():
    targets.append(root / "AGENTS.md")
targets.extend(sorted((root / ".agents/agents").glob("*.md")))
targets.extend(valid_skills)

total_chars = sum(len(p.read_text(encoding="utf-8", errors="ignore")) for p in targets)
approx_tokens = total_chars // 4

print(f"      Valid 1-level skills installed: {len(valid_skills)}")
for sm in valid_skills:
    print(f"        - {sm.parent.name} ({len(sm.read_text(encoding='utf-8', errors='ignore').splitlines())} lines)")

if broken_skills:
    print(f"      [WARN] Folders missing top-level SKILL.md: {broken_skills}")

print(f"      Estimated combined metadata footprint: ~{approx_tokens} tokens (Antigravity cap: 20,000).")
if approx_tokens > 18000:
    print("      [WARN] Approaching 20k cap — trim verbose SKILL.md bodies into references/.")
else:
    print("      [OK] Safely within Antigravity's 20,000-token customization ceiling.")
PYEOF

# ------------------------------------------------------------------------------
# 8. Verify Antigravity CLI (agy) & Print One-Time Setup Checklist
# ------------------------------------------------------------------------------
echo "[8/8] Checking Antigravity CLI (agy)..."
if command -v agy >/dev/null 2>&1; then
  agy --version || true
else
  echo "      [WARN] 'agy' CLI not found in PATH yet. Install Google Antigravity CLI before running studio stages."
fi

echo ""
echo "=================================================================="
echo "  Drop 1A Setup Complete!"
echo "  Next manual checks (one-time):"
echo "    1) Paste Kaggle tokens into ~/.kaggle-nodeA/access_token and ~/.kaggle-nodeB/access_token"
echo "    2) Run: agy update && agy models && agy usage --json"
echo "    3) Inside agy /config: Default = Gemini Helium (high), Usage Indicators = ON, Overages = Never"
echo "    4) Inside agy /permissions: Allow workspace files + g++, ffmpeg, ffprobe, python3, kaggle, yt-dlp, story"
echo "=================================================================="
