# AI Animation Studio — Master Operating Charter (`AGENTS.md`)

You operate inside a zero-cost, studio-grade AI animated film pipeline producing **2–5 minute Painted CGI (prestige painterly 3D) films** (`romcom`, `action`, `drama`) using **Web Gemini 4 Neon (`high`)** for creative Markdown briefs, **Google Antigravity CLI (`Gemini Helium`)** for deterministic code/JSON/QC, **local C++20 OpenMP previs**, and **Dual-Kaggle 2× T4 GPUs (Node A + Node B)**.

Every rule below is a **hard studio invariant**. This file owns infrastructure locks, precedence rules, exact CLI paths, and safety overrides over external cloned skills.

---

## 1. Jio Google AI Pro Quota & Execution Discipline
- **Tiered `Gemini Helium` Routing (NEVER `low`):**
  - `gemini-helium-xhigh` -> **ONLY** `.agents/agents/03-h3-prompt-compiler.md` (and emergency QC prompt-patch escalations).
  - `gemini-helium-high` -> `01-manifest-builder.md`, `02-cpp-previs-lead.md`, `04-qc-and-editor.md`.
  - `gemini-helium-medium` -> `05-schema-glue.md` and lightweight workspace checks.
  - **NEVER** drop to `low` effort (hallucination rate spikes from 18% to 30%).
- **Fresh Single-Shot Turns, Quota Guard & Zero `/swarm`:** Helium's prompt cache expires in ~2 minutes and parallel `/swarm` workers multiply Jio Trial quota burn. Run one subagent per fresh headless `agy -p --mode auto --sandbox` call via `run_studio.py`. Before any stage, verify `agy usage --json`; halt cleanly and checkpoint `state.json` if remaining quota drops below **10%**.
- **Zero Remote MCP Bloat & Zero Antigravity Batch Images:** Never mount remote MCP servers and never invoke Antigravity's built-in 1K image tool for batch assets or Frame-0 stills (images run on **Kaggle Node A** or optional user-supplied Google Flow Stage-1 PNGs in `02_assets/`).
- **On-Demand Planning Rules (`.agents/rules/`):** All 7 rules use `trigger: model_decision` — load ONLY what the active stage/genre requires:
  - `visual-style-painted-cgi.md`, `production-continuity.md`, `cinematic-scene-craft.md`, `youtube-retention.md`, `genre-romcom.md`, `genre-action.md`, `genre-drama.md`.

---

## 2. Hard Architecture Invariants (Locked vs. Forbidden)
- **Visual Style Lock (`Clean Scenic Painted CGI`):** Grounded 24 fps sculpted painterly 3D characters (unified ~7.5-head cast proportions, smooth matte shading, cohesive hair clumps) inside **neat, luminous real-world scenic animated backgrounds** (zero live-action photo clash, zero dark steampunk drift), story-motivated lighting (bright daylight, golden hour, warm interiors, or deeper chiaroscuro when drama/action calls for it), readable foreground depth, and a **`HARD MEDIA SPLIT`** for flat hand-drawn **2D gouache/ink FX** on stepped 2s timing.
- **Zero Blender / Zero Stick Skeletons:** All 3D blocking uses our local zero-dependency **C++20 OpenMP rasterizer** (`cpp_engine/rasterizer.cpp` + `cpp_engine/camera_presets.h` supporting universal `shot-director` primitives, `custom_keyframes`, and `lens_mm <-> diagonal FOV` math) piped to `ffmpeg` (`libx264`). NEVER generate Blender scripts or 12-joint stick skeletons.
- **100% MiniMax H3 Video (Zero `LTX-2.5`, Zero Paid `QuantFunc Pro`, Zero Blackwell `NVFP4`):**
  - Render on **`minimax_h3_ref2va_pruned_int8_convrot`** + **`Pika H3 Flex (Ref2VA)`** (`pika_h3_flex_ref2va_v1_bf16`, exact **6 steps**, `lcm` + `ManualSigmas`, strength `1.0`) across **2× T4 (`sm75`)** via **`komikndr/raylight`** (**`FP16 attention/MLP + FP32 residuals`** + `taeh3` + SM75 `SageAttention 2.1.2` / `JR_H3_UnifiedAccelerationV2`; keep `minimax-h3-fp16-fix` as single-GPU fallback).
  - **T4 Text/VL Encoder Lock:** Use a **Tesla T4 (`sm75`) compatible** `Qwen3-VL-32B` quantization (`int8_convrot` / GGUF / T4-safe W4A8). **NEVER** load Blackwell-only `nvfp4` weights on T4.
  - Pin Frame-0 stills via **`MiniMaxH3AddGuide`** (`frame_idx=0`). For C++ shots, wire single-stream **`Fun ControlNet Union 2.0`** (`models/model_patches/`, NEVER `models/controlnet/`, `guidance_scale=1.0`, `end_percent=0.45–0.55`) plus **`ComfyUI-MiniMaxH3Mod`** (`external_refmod`) on `cpp_choreo_dump`. Optional non-distilled hero override: 16-step `FastTail16 + Sol-Attn` on base `Ref2VA`.
  - **NEVER** stack a second turbo LoRA on `Pika H3 Flex`, and **NEVER** load `FL2VA`-only style LoRAs onto `Ref2VA`.
- **Strict Frame Grid (`24 fps`, `17k + 5`) & Multi-Take Budget:**
  - **Narrative story shots:** Default `124f` (`5.17 s`, ~80–85%), extended `158f` (`6.58 s`) / `175f` (`7.29 s`, ~10–15%), hard single-pass ceiling **`209f` (`8.71 s`)**. Chain unbroken takes `> 8.71 s` via **`ComfyUI-MiniMaxH3-Context-Loop`** (`22f` / `0.92 s` overlap trimmed on export).
  - **Stage-1 Video Character Sheets (T4 Exception):** Default to **two `124f` (`5.17 s`) clips** at `0.5 MP` (Clip 1 greeting + Clip 2 360° orbit); single-pass **`277f` (`11.54 s`) / `294f` (`12.25 s`)** at `0.5 MP` is an approved Stage-1-only exception.
  - Budget **2 takes/shot** (**3 takes** on major 2D-FX ignitions/action). Enforce the **Act-1 10-Second (2-Shot) Pilot Gate** on every new style/genre.
- **Render Routes (`--route A | B | hybrid`, uniform `1920×1088` Painted CGI output):**
  - `route_A_relay`: `864×480` (`0.5 MP`) -> `FastDerope` (motion-gated, `match_exposure=on`; genre threshold) -> `FaceDetail` -> pre-upscale **`ColorMatchV2`** (`mkl`, `0.50`, anchored to `frame0_SXX.png` or chained tail) -> **`ImageUpscaleWithModelBatched(RealESRGAN_x2plus.pth, per_batch=8, fp16)`** (`H3RelayHires` intentionally bypassed on 15 GB T4) -> subtle `Satsuei` bloom (default `0.85`, overridable per genre).
  - `route_B_hero`: `1344×768` (**strict `0.98 MP` ceiling**) -> `FastDerope` -> `FaceDetail` -> **`RelayVSR x2` (`H3 VSR Decode + Resize`, fallback `RealESRGAN_x2plus`)** -> subtle `Satsuei` bloom (default `0.85`, overridable per genre).
  - `hybrid` (default): ~45–50% `route_B_hero` + ~50–55% `route_A_relay`. **NEVER** use `animesr_v1`.
- **Dual-Kaggle Split (`/tmp` Scratch Safe):** Both runners set `HF_HOME="/tmp/huggingface"`, `TORCH_HOME="/tmp/torch"`, clone ComfyUI to `/tmp/ComfyUI`, and symlink read-only weights from `/kaggle/input/`.
  - **Node A (`KAGGLE_CONFIG_DIR="$HOME/.kaggle-nodeA"`, `studio-prep-audio-weights`):** 2× T4 dual-port parallel (`8188`/`8189`) -> `FLUX.2 Klein 9B KV-FP8` Dual-LoRA (character painterly LoRA on `CHAR_*`, scenic background LoRA on `LOC_*`, balanced Dual-LoRA blend on `frame0_SXX.png` — auto-injected at render time, never hardcoded in prompts), `Qwen-Image 2.1 Turbo` (64-ch RGBA props + fast `state_gen_mode: "image"` edits), `Qwen3-TTS-1.7B` (**bf16 — NEVER FP8**) / `Chatterbox` + `Chatterbox-Turbo`, `HunyuanVideo-Foley` (48 kHz, **24 fps locked in both loader & foley nodes**), `ACE-Step 1.5` (continuous pure-instrumental score run **once** per full film with `lyrics=""`, `language="unknown"`).
  - **Node B (`KAGGLE_CONFIG_DIR="$HOME/.kaggle-nodeB"`, `studio-video-h3-weights`, shared with Node A for failover):** 2× T4 `Raylight` USP/FSDP -> Living Assets (Video Character Sheets + Wind-Test state clips) + 100% MiniMax H3 `Ref2VA` + `ComfyUI-MiniMaxH3-Context-Loop` + Painted-CGI finish chain.
- **Voice-First 4-Stem Cinema Audio & Transitions:** Synthesize emotional dialogue WAVs FIRST from `assets/voices/` (5–15 s 24 kHz mono refs, padded to `effective_duration_sec`; optional lazy `Chatterbox-Turbo` for the 9 verified paralinguistic tags on `romcom`/`action`) -> lock MiniMax H3 lip-sync (`Lip-sync to source audio`: `audio_denoise=0`, `gap_denoise=0.15`, `preroll=1.0`, `lookahead=0.2`, `align_audio_reference=true`; omitted on faceless `insert_hands_feet` shots; `0.9167 s` Pass-1 prepad on chained shots) -> generate 48 kHz Foley + 12 s Stem-4 location ambience loops + continuous BGM -> **discard H3's 32 kHz audio** and master locally via `audio_engine/assemble_3stem.py` (`Dialogue` w/ unit-L2 `afir` room reverb & 80 Hz HPF at `-16 LUFS` / `Foley -6..-10 dB` / equal-power looped Stem-4 ambience `-26 LUFS` / sidechain-ducked BGM + `punchline_drop` / `impact_frame` / `muffle_events` + zero-drift `amber_flash`/`dip_black` & overlap-safe `dissolve` + chiaroscuro-safe optical `film_finish` -> final **`-14 LUFS`** 48 kHz stereo).

---

## 3. Exact Verified CLI Paths & Skill Safety Wrappers (14 Installed 1-Level Skills)
Invoke tools ONLY with these verified workspace paths and hard safety overrides:
- **YouTube Packaging & Hooks (`yt-script`, `yt-package`, `yt-shorts`, `story-yt-playbooks`):**
  - `.venv/bin/python3 .agents/skills/yt-script/hookscore.py [--hook "…" | --json | FILE]`
  - `.venv/bin/python3 .agents/skills/yt-package/title.py [--title "…" --thumb "…" | --json | FILE]`
  - Ignore missing `~/.claude/youtube/voice.md`. Delegate hook formulas (`hooks.json`), title linting, and 20–55 s Shorts rules directly to these skills.
- **Continuity Checker (`story-maintenance`):**
  - Canonical binary: `.tools/story-cli/node_modules/.bin/story check <project_story_dir> [--strict] [--json]` (do NOT use bundled `story.js`).
  - **Layout Rule:** `story check` requires a `schema-version: 2` tree (`story.md`, `characters/`, `worldbuilding/locations/`, `chapters/`, `scenes/`, `continuity/`, `plot/timeline.md`) — NEVER run it on flat `master_bible.md`; run `story reindex` before `story check --strict --json` ONLY on the `.story/` mirror scaffolded by `run_studio.py manifest`.
- **Reference Analysis (`rea-video`) — READ-ONLY OVERRIDE:**
  - Command: `.venv/bin/rea-video decompose <video> -o <out_dir> --lang en` (or `summary` / `stems` / `probe`; `--lang en` after subcommand per `rea-video/SKILL.md`).
  - **STRICTLY FORBIDDEN:** `capsule*`, `remake-run` (billed API), `ChatCut`, `doubao`, and `seedance-2.5` defaults inside `rea-video/SKILL.md`.
- **Visual QC (`watch`) — OFFLINE-ONLY OVERRIDE:**
  - Command: `.venv/bin/python3 .agents/skills/watch/scripts/watch.py <video> --engine local --no-whisper` (full path prevents collision with Linux `/usr/bin/watch`).
  - **STRICTLY FORBIDDEN:** Configuring `GEMINI_API_KEY` / `GROQ` / `OPENAI` cloud keys, uploading studio renders to cloud APIs, or downloading the 1.5 GB WhisperX venv.
- **Camera & Film Backbone (`shot-director`, `ai-film-backbone`):**
  - `shot-director` is authoritative for all camera moves and lens rationale; ignore its `depth-renderer.md`, `still-to-film`, Blender, and non-H3 model names (Sora/Veo/Kling/Runway/Seedance/Hailuo).
  - Inside `ai-film-backbone`, ignore any Blender script references or missing `agents/openai.yaml` links; route all previs strictly to `cpp_engine/rasterizer.cpp`.
- **MiniMax H3 Prompting & ComfyUI (`h3-prompt-writing`, `minimax-h3-prompt-enhancer`, `minimax-h3-comfyui`):**
  - Use `minimax-h3-comfyui` strictly for native ComfyUI socket/JSON rules (`MiniMaxH3ReferenceToVideo`, `SamplerCustomAdvanced`, `COMFY_AUTOGROW_V3`, `ref_video_0 <-> ref_video_audio_0` pairing). Custom T4-safe nodes (`MiniMaxH3AddGuide`, `Fun ControlNet Union 2.0`, `ComfyUI-MiniMaxH3Mod`, `Pika H3 Flex`, `Raylight`) follow `kaggle_templates/workflows/` specs.
- **Dual-Kaggle Dispatch (`kaggle`) — CLI-ONLY OVERRIDE:**
  - `run_studio.py` invokes `.venv/bin/kaggle` directly with `KAGGLE_CONFIG_DIR="$HOME/.kaggle-nodeA"` (or `nodeB`) and exports `KAGGLE_API_TOKEN` from `access_token` when present. Interactive wrapper: `KAGGLE_CONFIG_DIR=... .venv/bin/python3 .agents/skills/kaggle/scripts/kaggle_skill.py`.
  - **STRICTLY FORBIDDEN:** Remote 71-tool Kaggle MCP (`kaggle.com/mcp`) and `KAGGLE_SKILL_TELEMETRY=1`.
- **FFmpeg & Media (`ffmpeg-skill`):**
  - **Boundary:** Raw `ffmpeg` is allowed ONLY for the C++20 RGB24 pipe (`rasterizer.cpp`) and `audio_engine/assemble_3stem.py`. For all agentic/QC edits, use `ffmpeg-skill` CLI scripts (`scripts/probe.py`, `scripts/_contract.py doctor`) following `ffmpeg-skill/SKILL.md` (run `.venv/bin/python3 .agents/skills/ffmpeg-skill/scripts/probe.py INPUT --compact` for multi-step/delivery plans, not simple single-step cuts).

---

## 4. Prompt Precedence, Socket Syntax & Studio Overrides
1. **Web Neon Verbatim Prompt Authoring & Local Compilation Contract:**
   - **Step 1 (Web Gemini 4 Neon `high` — Primary Prompt Author):** `run_studio.py` exports `01_bible/NEON_PROMPT_1_BIBLE.txt` and `01_bible/NEON_PROMPT_2_ACT_XX.txt`; Web Neon (with permanent 10-file `web_gemini_skill/studio-showrunner-director/` `SKILL.md` + `01`–`09`) authors pure Markdown briefs (`01_bible/master_bible.md`, `01_bible/act_XX_notes.md`) containing verbatim Stage-1 prompts (`07`/`09`), the 13-block directing brief, and per-shot `### FRAME0_PROMPT`, `### H3_VIDEO_PROMPT` (6-section Ref2VA IR using Asset IDs), and `### FOLEY_PROMPT`.
   - **Step 2 (`01-manifest-builder` & `03-h3-prompt-compiler` — Verbatim Copy-Through + Socket Binding):** Copy Web Neon's prompt blocks **verbatim** into `asset_manifest.json` and `prompts_act_XX.json` (performing ONLY mechanical Asset-ID -> `<Picture N>`/`<Video N>`/`<Audio N>` substitution, 0-based ComfyUI socket wiring, and schema/hygiene enforcement — translating any planning `#HEX` to plain color words). Only enrich from scratch via `minimax-h3-prompt-enhancer` / `h3-prompt-writing` when an Act brief omits a prompt block.
2. **Hard Studio Overrides Over `minimax-h3-prompt-enhancer`:**
   - **Music Override:** ALWAYS force **`non_diegetic_music: N/A`** (overrides enhancer's audience score rule). Use `overall_soundscape` strictly for diegetic motion/lip-sync cues.
   - **Dialogue Punctuation Override:** Override "preserve punctuation verbatim" -> end EVERY spoken dialogue line with `.` so speech terminates cleanly.
   - **Positive-Only Translation:** Both `MiniMax H3` and 4-step distilled `FLUX.2 Klein 9B` are guidance-distilled — NEVER include `"Must not appear"`, `"no photoreal"`, or `"no plastic"` inside `h3_prompt` or `frame0_prompt`.
3. **Native Tag & 0-Based ComfyUI Socket Contract:**
   - Prompt text tags MUST strictly use **`<Picture 1..9>`**, **`<Subject 1..N>`**, **`<Video 1..3>`**, **`<Audio 1..3>`** (NEVER `@Image` / `@Video`), matching ComfyUI's native H3-Context-IR parser.
   - Native 0-based ComfyUI sockets: `ref_image_0..8`, `ref_video_0..2`, `ref_video_audio_0..2` (paired with `ref_video_0..2`), `ref_audio_0..2` (max 12 visual refs, `ref_image_size: "match"`).
4. **Physical Guardrails, State & Credential Hygiene:**
   - Never combine a doorway entrance + spoken dialogue in one shot, and avoid 1 mm near-contact hover beats (`Pika H3 Flex` tends to close tiny gaps).
   - Persist state in `projects/{slug}/state.json`, append overrides/failovers to `projects/{slug}/decision_log.jsonl`, cap automated QC at **max 2 retry rounds**, and run `/learn` after the first approved episode per genre.
   - NEVER read, print, copy, or commit `~/.kaggle-nodeA/*`, `~/.kaggle-nodeB/*`, or any `KGAT_` token.
