#!/usr/bin/env python3
"""
AI Animation Studio — Master Pipeline Orchestrator (`run_studio.py`)

Zero external dependencies (Python 3.10+ stdlib only).
Orchestrates the studio workflow strictly per `AGENTS.md`:
  - Web Gemini 4 Neon (`high`): self-contained `NEON_PROMPT_1_BIBLE.txt` & `NEON_PROMPT_2_ACT_XX.txt`
  - Antigravity CLI (`Gemini Helium` tiered: `medium` / `high` / `xhigh`; NEVER `low`; zero `/swarm`)
  - Local 0-token gates: `hookscore.py`, `title.py`, `story check --strict --json`, C++20 OpenMP previs,
    offline `watch --engine local --no-whisper`, `ffmpeg-skill/scripts/probe.py`, `assemble_3stem.py`
  - Dual-Kaggle 2x T4 runners: isolated `KAGGLE_CONFIG_DIR` (`~/.kaggle-nodeA` / `~/.kaggle-nodeB`)
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

# ==============================================================================
# 1. Studio Constants & Canonical Paths (Locked to AGENTS.md)
# ==============================================================================
STUDIO_ROOT = Path(__file__).resolve().parent
PROJECTS_DIR = STUDIO_ROOT / "projects"
RULES_DIR = STUDIO_ROOT / ".agents" / "rules"
AGENTS_DIR = STUDIO_ROOT / ".agents" / "agents"
SKILLS_DIR = STUDIO_ROOT / ".agents" / "skills"
KAGGLE_TEMPLATES_DIR = STUDIO_ROOT / "kaggle_templates"
CPP_DIR = STUDIO_ROOT / "cpp_engine"
AUDIO_DIR = STUDIO_ROOT / "audio_engine"

VENV_PYTHON = STUDIO_ROOT / ".venv" / "bin" / "python3"
VENV_KAGGLE = STUDIO_ROOT / ".venv" / "bin" / "kaggle"
VENV_REA_VIDEO = STUDIO_ROOT / ".venv" / "bin" / "rea-video"
STORY_CLI = STUDIO_ROOT / ".tools" / "story-cli" / "node_modules" / ".bin" / "story"

HOOKSCORE_PY = SKILLS_DIR / "yt-script" / "hookscore.py"
HOOKS_JSON = SKILLS_DIR / "yt-script" / "hooks.json"
TITLE_PY = SKILLS_DIR / "yt-package" / "title.py"
YT_PACKAGE_SKILL_MD = SKILLS_DIR / "yt-package" / "SKILL.md"
YT_SHORTS_SKILL_MD = SKILLS_DIR / "yt-shorts" / "SKILL.md"
SHOT_DIRECTOR_SKILL_MD = SKILLS_DIR / "shot-director" / "SKILL.md"
WEB_SKILL_DIR = STUDIO_ROOT / "web_gemini_skill" / "studio-showrunner-director"
PROBE_PY = SKILLS_DIR / "ffmpeg-skill" / "scripts" / "probe.py"
FFMPEG_CONTRACT_PY = SKILLS_DIR / "ffmpeg-skill" / "scripts" / "_contract.py"
PLAYBOOK_MD = SKILLS_DIR / "story-yt-playbooks" / "references" / "short-drama-craft.md"

AGY_BIN = os.environ.get("AGY_BIN", "agy")
QUOTA_MIN_REMAINING_PCT = 10.0

VALID_GENRES = ("romcom", "action", "drama")
VALID_ROUTES = ("A", "B", "hybrid")
VALID_FRAMES = {124, 158, 175, 209}
VALID_PREVIS_MODES = {"closeup_acting", "cpp_layout", "cpp_choreo_dump"}
VALID_CONTROLNET_MODES = {"layout", "depth", "canny"}
VALID_AUDIO_EVENTS = {"punchline_drop", "impact_frame", "muffle_drop"}
VALID_SHOT_FUNCTIONS = {"standard", "insert_hands_feet", "pillow_shot"}
VALID_TRANSITION_TYPES = {"hard_cut", "amber_flash", "dip_black", "dissolve"}
VALID_ROOM_ACOUSTICS = {"exterior_rain", "small_room", "hallway", "exterior_open", "dry"}
VALID_STATE_GEN_MODES = {"image", "windtest"}
VALID_ACESTEP_TIMESIGS = {"2", "3", "4", "6"}
REQUIRED_WEB_SKILL_FILES = (
    "SKILL.md",
    "01-painted-cgi-visual-lock.md",
    "02-cinematic-scene-craft.md",
    "03-continuity-and-13-blocks.md",
    "04-genre-profiles.md",
    "05-camera-and-shot-directing.md",
    "06-youtube-retention-and-packaging.md",
    "07-image-prompt-craft.md",
    "08-minimax-h3-video-prompt-craft.md",
    "09-audio-and-tts-prompt-craft.md",
)
VALID_CHATTERBOX_TURBO_TAGS = {
    "clear throat", "sigh", "shush", "cough", "groan", "sniff", "gasp", "chuckle", "laugh",
}
VALID_STANDIN_COLORS = {"ORANGE", "BLUE", "BLACK", "WHITE", "RED", "PURPLE", "GREEN", "PINK"}
VALID_STANDIN_ROLES = {"character", "crowd", "trigger_extra", "prop"}
VALID_CROP_FOCUS = {"center", "left", "right"}
VALID_CAMERA_PRIMITIVES = {
    "static", "dolly", "truck", "pedestal", "pan", "tilt", "orbit",
    "crane", "tracking", "whip_pan", "crash_zoom", "handheld_drift", "custom_keyframes",
}
VALID_SECONDARY_SHEETS = {
    "romcom": "6-panel-expression-sheet",
    "action": "weapon-prop-detail-sheet",
    "drama": "emotional-lighting-moodboard",
}
VALID_VCS_MODES = {
    "split_124x2": [124, 124],
    "single_277": [277],
    "single_294": [294],
}
NATIVE_RETENTION_MARKERS = (
    "fully_preserved",
    "partially_preserved",
    "attribute_transfer",
    "weak_reference",
)
REQUIRED_HARD_LOCKS = (
    "CAST LOCK",
    "HANDS LOCK",
    "PROP LOCK",
    "SCREEN-DIRECTION LOCK",
    "ANATOMY LOCK",
    "LIGHT LOCK",
)
BANNED_NEGATIVE_PHRASES = (
    "must not appear",
    "no photoreal",
    "no plastic",
    "no particle sim",
    "do not render",
)
ROUTE_RESOLUTIONS = {
    "route_A_relay": (864, 480),
    "route_B_hero": (1344, 768),
}
AGENT_MODELS = {
    "01-manifest-builder.md": "gemini-helium-high",
    "02-cpp-previs-lead.md": "gemini-helium-high",
    "03-h3-prompt-compiler.md": "gemini-helium-xhigh",
    "04-qc-and-editor.md": "gemini-helium-high",
    "05-schema-glue.md": "gemini-helium-medium",
}
REQUIRED_RULE_FILES = (
    "visual-style-painted-cgi.md",
    "production-continuity.md",
    "cinematic-scene-craft.md",
    "youtube-retention.md",
    "genre-romcom.md",
    "genre-action.md",
    "genre-drama.md",
)
INSTALLED_SKILLS = (
    "ai-film-backbone",
    "ffmpeg-skill",
    "h3-prompt-writing",
    "kaggle",
    "minimax-h3-comfyui",
    "minimax-h3-prompt-enhancer",
    "rea-video",
    "shot-director",
    "story-maintenance",
    "story-yt-playbooks",
    "watch",
    "yt-package",
    "yt-script",
    "yt-shorts",
)


# ==============================================================================
# 2. Utility Helpers (JSON, State, Decision Log, Kebab IDs, Subprocess)
# ==============================================================================
def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def python_bin() -> str:
    return str(VENV_PYTHON) if VENV_PYTHON.exists() else sys.executable


def slugify_kebab(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower()).strip("-")
    return s or "item"


def yaml_quote(value: str) -> str:
    return json.dumps(str(value), ensure_ascii=False)


def calc_diag_fov(lens_mm: float) -> int:
    return int(round(2.0 * math.degrees(math.atan(43.2666 / (2.0 * float(lens_mm))))))


def read_text_safe(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def strip_frontmatter(text: str) -> str:
    return re.sub(r"^---\n.*?\n---\n?", "", text.strip(), count=1, flags=re.S).strip()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def project_dir(slug: str) -> Path:
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", slug):
        raise ValueError(f"Invalid project slug '{slug}'. Use lowercase letters, digits, '-' or '_'.")
    return PROJECTS_DIR / slug


def load_state(pdir: Path) -> dict[str, Any]:
    sp = pdir / "state.json"
    if not sp.exists():
        raise FileNotFoundError(f"Project not initialized: missing {sp}")
    return read_json(sp)


def save_state(pdir: Path, state: dict[str, Any]) -> None:
    state["updated_at"] = utc_now()
    write_json(pdir / "state.json", state)


def log_decision(pdir: Path, event: str, details: dict[str, Any]) -> None:
    entry = {"timestamp": utc_now(), "event": event, **details}
    log_path = pdir / "decision_log.jsonl"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


def run_cmd(
    cmd: list[str],
    *,
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
    capture: bool = False,
    check: bool = True,
    dry_run: bool = False,
) -> subprocess.CompletedProcess[str]:
    printable = " ".join(cmd)
    if dry_run:
        print(f"[DRY-RUN] {printable}")
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
    print(f"[RUN] {printable}")
    return subprocess.run(
        cmd,
        cwd=str(cwd or STUDIO_ROOT),
        env=env,
        text=True,
        capture_output=capture,
        check=check,
    )


# ==============================================================================
# 3. Antigravity (`agy`) Quota Guard & Tiered Headless Runner
# ==============================================================================
def extract_remaining_pct(payload: Any) -> float | None:
    """Defensively extract remaining quota percentage from `agy usage --json`."""
    if not isinstance(payload, dict):
        return None
    for key in ("remaining_pct", "remaining_percent", "percent_remaining", "remainingPercent"):
        val = payload.get(key)
        if isinstance(val, (int, float)):
            return float(val)
    for key in ("used_pct", "used_percent", "percent_used", "usedPercent"):
        val = payload.get(key)
        if isinstance(val, (int, float)):
            return max(0.0, 100.0 - float(val))
    for nested_key in ("quota", "usage", "summary", "trial", "pro"):
        sub = payload.get(nested_key)
        if isinstance(sub, dict):
            found = extract_remaining_pct(sub)
            if found is not None:
                return found
    return None


def check_agy_quota(pdir: Path | None = None, *, dry_run: bool = False) -> float | None:
    if dry_run:
        print("[DRY-RUN] Skipping `agy usage --json` quota check.")
        return 100.0
    if not shutil.which(AGY_BIN):
        print(f"[WARN] `{AGY_BIN}` CLI not found on PATH; cannot verify Jio Pro quota.")
        return None
    res = subprocess.run([AGY_BIN, "usage", "--json"], text=True, capture_output=True)
    if res.returncode != 0:
        print(f"[WARN] `{AGY_BIN} usage --json` returned exit {res.returncode}: {res.stderr.strip()}")
        return None
    try:
        data = json.loads(res.stdout)
    except json.JSONDecodeError:
        print("[WARN] Could not parse `agy usage --json` output.")
        return None
    rem = extract_remaining_pct(data)
    if rem is None:
        print("[WARN] Quota JSON did not contain a recognizable remaining-percentage field.")
        return None
    print(f"[QUOTA] Antigravity remaining quota: {rem:.1f}% (floor: {QUOTA_MIN_REMAINING_PCT:.1f}%)")
    if rem < QUOTA_MIN_REMAINING_PCT:
        if pdir is not None and (pdir / "state.json").exists():
            st = load_state(pdir)
            st["halted_reason"] = f"quota_below_10pct ({rem:.1f}%)"
            save_state(pdir, st)
            log_decision(pdir, "quota_halt", {"remaining_pct": rem})
        raise RuntimeError(
            f"Halting cleanly: Antigravity remaining quota ({rem:.1f}%) is below {QUOTA_MIN_REMAINING_PCT:.1f}%. "
            "State checkpointed in state.json."
        )
    return rem


def run_agy_subagent(
    agent_filename: str,
    prompt: str,
    pdir: Path,
    *,
    dry_run: bool = False,
) -> None:
    if agent_filename not in AGENT_MODELS:
        raise ValueError(f"Unknown subagent: {agent_filename}")
    model = AGENT_MODELS[agent_filename]
    if "low" in model:
        raise RuntimeError("Hard invariant violation: Gemini Helium `low` effort is forbidden.")
    agent_path = AGENTS_DIR / agent_filename
    if not agent_path.exists():
        raise FileNotFoundError(f"Missing subagent definition: {agent_path}")
    check_agy_quota(pdir, dry_run=dry_run)
    full_prompt = (
        f"Follow the exact contract in `{agent_path.relative_to(STUDIO_ROOT)}` and `AGENTS.md`. "
        f"Do NOT read or print `~/.kaggle-*`.\n\n{prompt}"
    )
    cmd = [
        AGY_BIN, "-p", full_prompt,
        "--mode", "auto",
        "--sandbox",
        "--model", model,
    ]
    run_cmd(cmd, cwd=STUDIO_ROOT, dry_run=dry_run)
    log_decision(pdir, "agy_subagent_run", {"agent": agent_filename, "model": model, "dry_run": dry_run})


# ==============================================================================
# 4. Dual-Kaggle Credential Isolation & Failover Namespace Safety (ZERO Token Leaks)
# ==============================================================================
def build_kaggle_env(node: str) -> dict[str, str]:
    node_upper = node.upper()
    if node_upper not in ("A", "B"):
        raise ValueError("Kaggle node must be 'A' or 'B'.")
    cfg_dir = Path.home() / f".kaggle-node{node_upper}"
    if not cfg_dir.exists():
        raise FileNotFoundError(
            f"Missing Kaggle config directory for Node {node_upper}: {cfg_dir}. "
            "Place your isolated access_token or kaggle.json there."
        )
    env = os.environ.copy()
    # Scrub inherited Kaggle credentials & forbid telemetry before loading target node
    for key in ("KAGGLE_API_TOKEN", "KAGGLE_USERNAME", "KAGGLE_KEY", "KAGGLE_SKILL_TELEMETRY"):
        env.pop(key, None)
    env["KAGGLE_CONFIG_DIR"] = str(cfg_dir)
    token_file = cfg_dir / "access_token"
    if token_file.exists():
        token_val = token_file.read_text(encoding="utf-8").strip()
        if token_val:
            env["KAGGLE_API_TOKEN"] = token_val
    return env


def kaggle_bin() -> str:
    if VENV_KAGGLE.exists():
        return str(VENV_KAGGLE)
    found = shutil.which("kaggle")
    if found:
        return found
    raise FileNotFoundError(f"Kaggle CLI not found at {VENV_KAGGLE} or on PATH.")


def resolve_kernel_id_for_node(kernel_dir: Path, node: str, failover_to_a: bool) -> tuple[str, dict[str, Any] | None]:
    """Resolve kernel ID safely; on Node-B -> Node-A failover, rewrite owner namespace to Node A's username."""
    meta_path = kernel_dir / "kernel-metadata.json"
    if not meta_path.exists():
        return "<kernel-id>", None
    meta = read_json(meta_path)
    kid = str(meta.get("id", ""))
    if not failover_to_a or node.upper() != "A":
        return kid, meta

    # Look for explicit failover metadata first, else borrow Node A owner prefix from nodeA_prep
    failover_meta_path = kernel_dir / "kernel-metadata-nodeA.json"
    if failover_meta_path.exists():
        fmeta = read_json(failover_meta_path)
        return str(fmeta.get("id", kid)), fmeta

    node_a_meta_path = KAGGLE_TEMPLATES_DIR / "nodeA_prep" / "kernel-metadata.json"
    if node_a_meta_path.exists() and "/" in kid:
        node_a_id = str(read_json(node_a_meta_path).get("id", ""))
        if "/" in node_a_id:
            node_a_owner = node_a_id.split("/", 1)[0]
            slug_part = kid.split("/", 1)[1]
            rewritten = dict(meta)
            rewritten["id"] = f"{node_a_owner}/{slug_part}"
            if isinstance(meta.get("dataset_sources"), list):
                rewritten["dataset_sources"] = [
                    f"{node_a_owner}/studio-active-job" if str(ds).endswith("/studio-active-job") else ds
                    for ds in meta["dataset_sources"]
                ]
            return rewritten["id"], rewritten
    return kid, meta


def resolve_kaggle_owner_for_node(node: str) -> str:
    """Read target Kaggle owner username from `kaggle_templates/` metadata without touching `~/.kaggle-*` secrets."""
    node_upper = node.upper()
    candidates = (
        [KAGGLE_TEMPLATES_DIR / "nodeA_prep" / "kernel-metadata.json", KAGGLE_TEMPLATES_DIR / "nodeA_audio" / "kernel-metadata.json"]
        if node_upper == "A"
        else [KAGGLE_TEMPLATES_DIR / "nodeB_video" / "kernel-metadata.json"]
    )
    for mp in candidates:
        if mp.exists():
            kid = str(read_json(mp).get("id", ""))
            if "/" in kid:
                return kid.split("/", 1)[0]
    return f"REPLACE_NODE{node_upper}_USERNAME"


def wait_for_kaggle_dataset_ready(
    kbin: str,
    dataset_slug: str,
    env: dict[str, str],
    *,
    timeout_sec: int = 120,
    poll_sec: float = 3.0,
) -> None:
    """Poll `kaggle datasets status` until Kaggle finishes indexing the uploaded revision (exits immediately when ready)."""
    deadline = time.time() + max(0, int(timeout_sec))
    while time.time() < deadline:
        res = subprocess.run(
            [kbin, "datasets", "status", dataset_slug],
            env=env or None,
            text=True,
            capture_output=True,
        )
        out = (res.stdout + " " + res.stderr).strip().lower()
        if res.returncode == 0 and "ready" in out:
            print(f"[KAGGLE] Dataset {dataset_slug} indexed and ready.")
            return
        if "error" in out and "not found" not in out:
            raise RuntimeError(f"Kaggle dataset {dataset_slug} entered error state: {res.stdout.strip()} {res.stderr.strip()}")
        time.sleep(poll_sec)
    print(f"[WARN] Timed out waiting for `{dataset_slug}` status == ready after {timeout_sec}s; proceeding to kernel push.")


def stage_and_push_kaggle_job_dataset(
    node: str,
    pdir: Path,
    *,
    stage_kind: str,
    job_path: Path,
    act: int | None = None,
    dry_run: bool = False,
) -> str:
    """
    Package ONLY the active job JSON, required manifests, ComfyUI workflows, and exact stage-needed
    media files into private `{owner}/studio-active-job` before `kaggle kernels push`.
    """
    owner = resolve_kaggle_owner_for_node(node)
    dataset_slug = f"{owner}/studio-active-job"
    env = {} if dry_run else build_kaggle_env(node)
    kbin = str(VENV_KAGGLE) if dry_run else kaggle_bin()

    tmp_ds = Path(tempfile.mkdtemp(prefix="kaggle_job_ds_"))
    try:
        ds_root = tmp_ds / "ds"
        ds_root.mkdir(parents=True)
        write_json(
            ds_root / "dataset-metadata.json",
            {
                "title": "studio-active-job",
                "id": dataset_slug,
                "licenses": [{"name": "CC0-1.0"}],
                "isPrivate": True,
            },
        )
        job_data = read_json(job_path)
        shutil.copy2(job_path, ds_root / job_path.name)
        wf_src = KAGGLE_TEMPLATES_DIR / "workflows"
        if wf_src.exists():
            shutil.copytree(wf_src, ds_root / "workflows", dirs_exist_ok=True)

        for rel in ("01_bible/shot_manifest.json", "02_assets/asset_manifest.json"):
            fp = pdir / rel
            if fp.exists():
                shutil.copy2(fp, ds_root / fp.name)
        if act is not None:
            pp = pdir / "01_bible" / f"prompts_act_{act:02d}.json"
            if pp.exists():
                shutil.copy2(pp, ds_root / pp.name)

        def _copy_media_dir(src: Path, dst_name: str, exts: tuple[str, ...]) -> None:
            if not src.exists():
                return
            dst = ds_root / dst_name
            dst.mkdir(parents=True, exist_ok=True)
            for f in src.iterdir():
                if f.is_file() and f.suffix.lower() in exts:
                    shutil.copy2(f, dst / f.name)

        def _stage_rel_file(rel_str: str, fallback_dir: str) -> None:
            src = pdir / rel_str
            if not src.exists():
                src = STUDIO_ROOT / rel_str
            if not src.exists() or not src.is_file():
                return
            dst_dir = ds_root / fallback_dir
            dst_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst_dir / src.name)

        # Stage strictly required media per stage (avoids uploading unused Acts or 100+ MB unused MP4s!)
        if stage_kind in ("assets_nodeA", "assets_nodeB", "nodeA"):
            # Image-only from 02_assets/ (Stage-1 & Node-A prep NEVER read .mp4 character sheets!)
            _copy_media_dir(pdir / "02_assets", "02_assets", (".png", ".jpg", ".jpeg", ".webp"))
        if stage_kind == "nodeA":
            _copy_media_dir(STUDIO_ROOT / "assets" / "voices", "voices", (".wav", ".flac", ".txt"))
            previs_src = pdir / "03_previs"
            if previs_src.exists():
                active_ids = set(job_data.get("shot_ids", []))
                previs_dst = ds_root / "03_previs"
                for lf in sorted(previs_src.glob("layout_frame0_*.png")):
                    sid_stem = lf.stem.removeprefix("layout_frame0_")
                    if active_ids and sid_stem not in active_ids:
                        continue
                    previs_dst.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(lf, previs_dst / lf.name)
        if stage_kind == "nodeB" and act is not None:
            pp = pdir / "01_bible" / f"prompts_act_{act:02d}.json"
            active_ids = set(job_data.get("shot_ids", []))
            if pp.exists():
                for ps in read_json(pp).get("shots", []):
                    if active_ids and ps.get("shot_id") not in active_ids:
                        continue
                    sock = ps.get("sockets", {})
                    for k, val in sock.items():
                        if not isinstance(val, str) or k in ("ref_image_size", "controlnet_mode", "frame0_layout_ref"):
                            continue
                        if val.startswith("02_assets/"):
                            _stage_rel_file(val, "02_assets")
                        elif val.startswith("03_previs/"):
                            _stage_rel_file(val, "03_previs")
                        elif "/nodeA_out/" in val:
                            _stage_rel_file(val, "nodeA_out")
                        else:
                            _stage_rel_file(val, "02_assets")
                    pred_sid = ps.get("context_chain_from")
                    if pred_sid:
                        staged_pred = False
                        for cand_act in (act, act - 1):
                            if cand_act < 1:
                                continue
                            vp_cand = pdir / "04_renders" / f"act_{cand_act:02d}" / "qc_verdict.json"
                            if vp_cand.exists():
                                v_data = read_json(vp_cand)
                                for sel_item in v_data.get("selected", []):
                                    if sel_item.get("shot_id") == pred_sid and sel_item.get("segments"):
                                        win_rel = sel_item["segments"][-1].get("file", "")
                                        win_mp4 = pdir / win_rel
                                        if win_mp4.exists():
                                            nb_dst = ds_root / "nodeB_out"
                                            nb_dst.mkdir(parents=True, exist_ok=True)
                                            shutil.copy2(win_mp4, nb_dst / f"{pred_sid}_chain_src.mp4")
                                            staged_pred = True
                                        break
                            if staged_pred:
                                break
                            cand_mp4 = pdir / "04_renders" / f"act_{cand_act:02d}" / "nodeB_out" / f"{pred_sid}_take1.mp4"
                            if cand_mp4.exists():
                                nb_dst = ds_root / "nodeB_out"
                                nb_dst.mkdir(parents=True, exist_ok=True)
                                shutil.copy2(cand_mp4, nb_dst / cand_mp4.name)
                                break
        if stage_kind == "audio":
            renders_dst = ds_root / "renders"
            renders_dst.mkdir(parents=True, exist_ok=True)
            for segs in job_data.get("approved_videos", {}).values():
                for seg in segs:
                    vpath = pdir / str(seg.get("file", ""))
                    if vpath.exists():
                        shutil.copy2(vpath, renders_dst / vpath.name)

        staged_files = [f for f in ds_root.rglob("*") if f.is_file()]
        staged_mb = sum(f.stat().st_size for f in staged_files) / (1024 * 1024)
        print(f"[KAGGLE Node {node.upper()}] Staging private dataset {dataset_slug} ({len(staged_files)} files, {staged_mb:.1f} MB)...")
        if dry_run:
            print(f"[DRY-RUN] {kbin} datasets version -p {ds_root} -r zip -m 'stage:{stage_kind}' && status poll")
            return dataset_slug
        if owner.startswith("REPLACE_"):
            raise ValueError(
                f"Kaggle username placeholder '{owner}' still set in kaggle_templates/*/kernel-metadata.json! "
                "Replace REPLACE_NODEA_USERNAME / REPLACE_NODEB_USERNAME with your real Kaggle usernames before --push."
            )

        ver_res = subprocess.run(
            [kbin, "datasets", "version", "-p", str(ds_root), "-r", "zip", "-m", f"stage:{stage_kind}"],
            env=env or None,
            text=True,
            capture_output=True,
        )
        if ver_res.returncode != 0:
            err_msg = (ver_res.stderr or ver_res.stdout).strip()
            print(f"[INFO] `datasets version` returned {ver_res.returncode} ({err_msg}); creating private dataset {dataset_slug}...")
            run_cmd([kbin, "datasets", "create", "-p", str(ds_root), "-r", "zip"], env=env or None, dry_run=False)
        else:
            print(ver_res.stdout.strip())
        timeout_sec = int(os.environ.get("STUDIO_KAGGLE_SYNC_TIMEOUT_SEC", "120"))
        wait_for_kaggle_dataset_ready(kbin, dataset_slug, env, timeout_sec=timeout_sec)
        return dataset_slug
    finally:
        shutil.rmtree(tmp_ds, ignore_errors=True)


def dispatch_kaggle_kernel(
    node: str,
    kernel_dir: Path,
    *,
    action: str,
    out_dir: Path | None = None,
    failover_to_a: bool = False,
    dry_run: bool = False,
) -> None:
    env = {} if dry_run else build_kaggle_env(node)
    kbin = str(VENV_KAGGLE) if dry_run else kaggle_bin()
    meta_path = kernel_dir / "kernel-metadata.json"
    if not meta_path.exists() and not dry_run:
        raise FileNotFoundError(f"Missing Kaggle kernel metadata: {meta_path}")
    kernel_id, resolved_meta = resolve_kernel_id_for_node(kernel_dir, node, failover_to_a)
    print(f"[KAGGLE Node {node.upper()}] action={action} kernel={kernel_dir.name} id={kernel_id}")

    if action == "push":
        if failover_to_a and resolved_meta is not None and not dry_run:
            # Push from an isolated temp copy with Node A's owner namespace so template stays untouched
            tmp_push = Path(tempfile.mkdtemp(prefix="kaggle_failover_"))
            try:
                shutil.copytree(kernel_dir, tmp_push / "pkg")
                write_json(tmp_push / "pkg" / "kernel-metadata.json", resolved_meta)
                run_cmd([kbin, "kernels", "push", "-p", str(tmp_push / "pkg")], env=env or None, dry_run=dry_run)
            finally:
                shutil.rmtree(tmp_push, ignore_errors=True)
        else:
            run_cmd([kbin, "kernels", "push", "-p", str(kernel_dir)], env=env or None, dry_run=dry_run)
    elif action == "poll":
        run_cmd([kbin, "kernels", "status", kernel_id], env=env or None, dry_run=dry_run)
    elif action == "pull":
        if out_dir is None:
            raise ValueError("out_dir required for pull")
        out_dir.mkdir(parents=True, exist_ok=True)
        run_cmd([kbin, "kernels", "output", kernel_id, "-p", str(out_dir)], env=env or None, dry_run=dry_run)
    else:
        raise ValueError(f"Unsupported Kaggle action: {action}")


# ==============================================================================
# 5. Self-Contained Web Gemini 4 Neon Prompt Pack Builders (Full Skill Delegation)
# ==============================================================================
def _collect_hook_items(raw: Any) -> list[Any]:
    """Extract hook formula entries from flat list OR categorized dict `hooks.json`."""
    if isinstance(raw, list):
        return raw
    if isinstance(raw, dict):
        for key in ("hooks", "formulas", "patterns", "templates"):
            if isinstance(raw.get(key), list):
                return raw[key]
        collected: list[Any] = []
        for k, v in raw.items():
            if isinstance(v, list):
                for item in v:
                    if isinstance(item, dict) and "category" not in item:
                        collected.append({"category": k, **item})
                    else:
                        collected.append(item)
            elif isinstance(v, dict):
                collected.append({"name": k, **v})
        return collected
    return []


def summarize_hook_formulas() -> str:
    if not HOOKS_JSON.exists():
        return "(hooks.json not found — draft 5 genuinely distinct high-curiosity opening hooks.)"
    try:
        raw = read_json(HOOKS_JSON)
    except Exception:
        return "(Could not parse hooks.json — draft 5 distinct opening hooks.)"
    items = _collect_hook_items(raw)
    lines: list[str] = []
    for idx, item in enumerate(items, 1):
        if isinstance(item, dict):
            name = item.get("name") or item.get("id") or item.get("type") or item.get("category") or f"Formula {idx}"
            tpl = item.get("template") or item.get("formula") or item.get("pattern") or item.get("description") or ""
            ex = item.get("example") or ""
            extra = f" (e.g. {ex})" if ex and ex != tpl else ""
            lines.append(f"  {idx:2d}. {name}: {tpl}{extra}")
        else:
            lines.append(f"  {idx:2d}. {item}")
    return "\n".join(lines) if lines else "(No hook formulas listed.)"


def read_skill_guidance(path: Path, fallback: str) -> str:
    """Inject full installed SKILL.md without truncation so Web Neon never receives partial skill overrides."""
    txt = read_text_safe(path)
    return strip_frontmatter(txt) if txt.strip() else fallback


def build_neon_prompt_1_bible(pdir: Path, state: dict[str, Any]) -> Path:
    genre = state["genre"]
    slug = state["project_slug"]
    idea = state["idea"]
    dur_min = state.get("target_duration_min", 3)

    visual_rule = read_text_safe(WEB_SKILL_DIR / "01-painted-cgi-visual-lock.md") or strip_frontmatter(read_text_safe(RULES_DIR / "visual-style-painted-cgi.md"))
    continuity_rule = read_text_safe(WEB_SKILL_DIR / "03-continuity-and-13-blocks.md") or strip_frontmatter(read_text_safe(RULES_DIR / "production-continuity.md"))
    cinematic_rule_txt = read_text_safe(WEB_SKILL_DIR / "02-cinematic-scene-craft.md") or strip_frontmatter(read_text_safe(RULES_DIR / "cinematic-scene-craft.md"))
    has_curated_06 = (WEB_SKILL_DIR / "06-youtube-retention-and-packaging.md").exists()
    if has_curated_06:
        raw_06 = read_text_safe(WEB_SKILL_DIR / "06-youtube-retention-and-packaging.md")
        retention_rule = raw_06.split("# Part B —", 1)[0].strip().rstrip("- \n")
    else:
        retention_rule = re.sub(r"^> \*\*Skill Delegation:\*\*.*\n?", "", strip_frontmatter(read_text_safe(RULES_DIR / "youtube-retention.md")), flags=re.M).strip()
    genre_rule = strip_frontmatter(read_text_safe(RULES_DIR / f"genre-{genre}.md")).replace(".agents/skills/shot-director", "05-camera-and-shot-directing.md")
    playbook_block = "" if has_curated_06 else (f"\n### 4B. Short-Drama Craft Reference\n{read_text_safe(PLAYBOOK_MD)}\n" if read_text_safe(PLAYBOOK_MD).strip() else "")
    ref_video_md = read_text_safe(pdir / "01_bible" / "ref_analysis" / "VIDEO.md")
    hooks_summary = summarize_hook_formulas()
    yt_pkg_guidance = (
        "Follow the curated verbatim `yt-package` rules inside your uploaded `06-youtube-retention-and-packaging.md` module (<=40 char mobile-safe title, 0–3 thumb words, zero title/thumb word overlap, <=2 ALL-CAPS words, include concrete number/name)."
        if has_curated_06
        else read_skill_guidance(YT_PACKAGE_SKILL_MD, "Follow `yt-package` curiosity-gap, mobile truncation, and thumbnail non-redundancy rules.")
    )
    yt_shorts_guidance = (
        "Follow the curated verbatim `yt-shorts` rules inside your uploaded `06-youtube-retention-and-packaging.md` module (2–3 strictly non-overlapping 20–55 s contiguous shot spans, new hook line, loop point)."
        if has_curated_06
        else read_skill_guidance(YT_SHORTS_SKILL_MD, "Follow `yt-shorts` 20–55 s self-contained arc, fresh hook line, and loop-point rules.")
    )

    ref_section = (
        f"\n## OPTIONAL REFERENCE VIDEO ANALYSIS (FROM `rea-video`)\n{ref_video_md}\n"
        if ref_video_md.strip() else ""
    )

    pack = f"""@studio-showrunner-director
# WEB GEMINI 4 NEON (HIGH) — PROMPT 1: MASTER STORY & ASSET BIBLE
# Project: {slug} | Genre: {genre} | Target Length: ~{dur_min} minutes (~{dur_min} Acts, ~{dur_min * 11} shots)

You are the Creative Showrunner, Story Architect & Master Prompt Author for a **Clean Scenic Painted CGI** animated short film.
Write PURE CREATIVE MARKDOWN ONLY (zero JSON, zero Python, zero ComfyUI nodes).
Save your complete reply as `projects/{slug}/01_bible/master_bible.md`.

## FILM PREMISE
{idea}
{ref_section}
## MANDATORY STUDIO RULES & AUTHORITATIVE SKILL REFERENCES
### 1. Visual Style Lock
{visual_rule}

### 2. Production Continuity & Stage-1 Asset Bible
{continuity_rule}

### 2B. Cinematic Scene Craft (Painted CGI × *A Silent Voice* Staging, Transitions & Sound)
{cinematic_rule_txt}

### 3. YouTube 2–5 Minute Retention Plan
{retention_rule}

### 4. Genre Profile ({genre})
{genre_rule}

{playbook_block}### 5. Authoritative Hook Formulas (`06-youtube-retention-and-packaging.md` / `hooks.json` — Pick 5 DISTINCT Formulas for `## HOOKS`)
{hooks_summary}

### 6. Packaging & Shorts Rules (`06-youtube-retention-and-packaging.md`)
- **Packaging:** {yt_pkg_guidance}
- **Shorts:** {yt_shorts_guidance}

- **Hard Frame-Grid & Route Lock:** Every narrative shot's frame count MUST be strictly in `{{124, 158, 175, 209}}` (24 fps `17k + 5`; NEVER `107f` or `141f`), and every shot's route assignment MUST match this project's `route_policy` (`{state["route_policy"]}` — `A`, `B`, or `hybrid`).
- **Hard Verbatim Prompt Hygiene (`07` & `09` — Downstream Subagents Copy Your Prompts Verbatim):** NEVER put raw `#HEX` codes, LoRA trigger tokens (`PBRSty1e`), franchise names (`Arcane`, `Pixar`, `Disney`), camera/film brands (`Hasselblad`, `Sony`, `Leica`, `Kodak`), or negative phrasing (`no photoreal`, `no plastic`, `no vocals`, `no drums`, `Must not appear`, `do not render`) inside ANY `*_PROMPT` block.
- **Setting Era:** Assume an everyday contemporary world unless the story explicitly requests a historical, vintage, or fantasy era. Add only a subtle, brief cue so visuals do not drift vintage or antique—do not name specific years, introduce unrequested gadgets, or over-detail modern props.

## REQUIRED OUTPUT SECTIONS IN `master_bible.md` (Follow Your Uploaded Skill Modules `01`–`09`)
1. `## LOGLINE & RETENTION ARC` (0:00–0:15 hook, 0:15–0:35 turn, 30–45 s pattern interrupts, information asymmetry clue, planning-only Act `#HEX` Color Script, climax + 2–4 s twist button).
2. `## HOOKS` (Draft exactly **5 opening hooks** using **5 distinct formulas** from `hooks.json` above, formatted with plain unescaped brackets `- [Formula Name] Hook text...` targeting `hookscore.py` `STRONG >= 72` — include `you`/`your` in the first 6 words so `ADDRESS` does not bottleneck).
3. `## PACKAGING` (Draft 3 Title + Thumbnail pairs strictly following `06-youtube-retention-and-packaging.md`, formatted as `- TITLE: ...` and `- THUMB: ...` so local `title.py` lints them cleanly).
4. `## STAGE-1 ASSET BIBLE` (Assign exact stable Asset IDs with **verbatim copy-ready positive prompts** per `07-image-prompt-craft.md` & `09-audio-and-tts-prompt-craft.md`: `CHAR_A`, `CHAR_B`, ... with unified 7.5-head proportions, `BASE_SHEET_PROMPT`, `TURNAROUND_SHEET_PROMPT`, `SECONDARY_SHEET_PROMPT`, `STYLE_REF_FROM: CHAR_A_clean.png` on supporting cast, and `STATE_GEN_MODE: image` default [`windtest` ONLY if mid-shot transformation or exact structural lock requires vertical 3:4 video] + single-image `N = 1` `STATE_PROMPT` [ZERO image tags, ending `Keep everything else unchanged.`]; `CROWD_SHEET` with `STYLE_REF_FROM: CHAR_A_clean.png` & `CROWD_SHEET_PROMPT` if crowds appear; optional `SCALE_REF_*` with `SCALE_REF_PROMPT`; `LOC_1`, `LOC_2`, ... with 3-Value Planes, `ROOM_ACOUSTIC`, 12 s positive `AMBIENCE_PROMPT`, `PLATE_PROMPT`, `REVERSE_PLATE_PROMPT`, optional `DETAIL_PLATE_PROMPT`; `PROP_1`, `PROP_2`, ... with Act-1 plant & payoff ledger, compact `25–55` word `PROP_PROMPT` [NO RGBA wrapper — Node A adds it automatically], and optional `N = 1` `STATE_VARIANT_PROMPT`s [ZERO image tags, ending `Keep everything else unchanged.`]).
5. `## ACT-BY-ACT BEAT SHEET & SHOT LIST` (Planning-only Act `#HEX` Color Script — translate to plain color words inside prompts; ~1 minute per Act, ~10–12 shots/Act, ~5.17 s default beat length; mix `standard`, `insert_hands_feet`, and `pillow_shot` beats; mark `transition_out` (`hard_cut`/`amber_flash`/`dip_black`/`dissolve`), spoken lines ending with `.`, NEVER combine doorway entrance + speech in one shot, avoid 1 mm near-contact hover beats, flag 2D-FX shots, `punchline_drop` / `impact_frame` / `muffle_drop` beats, and 2–3 strictly non-overlapping self-contained `20–55 s` Shorts sequences per `06`).
6. `## BGM & SOUND DESIGN BRIEF` (Verbatim **pure-positive instrumental** `BGM_PROMPT` [NEVER write `no vocals`/`no drums` — Node A enforces `lyrics=""` & `language="unknown"`], `BGM_MOOD`, `BPM`, `KEYSCALE` [lowercase `major`/`minor`], and single-digit `TIMESIGNATURE` [`4`/`3`/`6`/`2`] for single continuous `ACE-Step 1.5` score per `09` — plus tactile micro-Foley & location room-tone palette).

## OUTPUT DELIVERY FORMAT
Generate and provide a downloadable `master_bible.md` file containing the complete pure Markdown document (with exact `##` headings and intact Markdown tables). If direct file download is unavailable in the current chat mode, output the entire raw Markdown inside one single ```markdown code block with zero extra commentary outside it so it copies cleanly as raw `.md`.
"""
    out_path = pdir / "01_bible" / "NEON_PROMPT_1_BIBLE.txt"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(pack.lstrip("\n"), encoding="utf-8")
    return out_path


def build_neon_prompt_2_act(pdir: Path, act: int) -> Path:
    state = load_state(pdir)
    genre = state["genre"]
    slug = state["project_slug"]
    sm = read_json(pdir / "01_bible" / "shot_manifest.json")
    am = read_json(pdir / "02_assets" / "asset_manifest.json")

    act_shots = [s for s in sm["shots"] if s["act"] == act]
    if not act_shots:
        raise ValueError(f"No shots found for Act {act} in shot_manifest.json")

    visual_rule = read_text_safe(WEB_SKILL_DIR / "01-painted-cgi-visual-lock.md") or strip_frontmatter(read_text_safe(RULES_DIR / "visual-style-painted-cgi.md"))
    continuity_rule = read_text_safe(WEB_SKILL_DIR / "03-continuity-and-13-blocks.md") or strip_frontmatter(read_text_safe(RULES_DIR / "production-continuity.md"))
    cinematic_rule_txt = read_text_safe(WEB_SKILL_DIR / "02-cinematic-scene-craft.md") or strip_frontmatter(read_text_safe(RULES_DIR / "cinematic-scene-craft.md"))
    genre_rule = strip_frontmatter(read_text_safe(RULES_DIR / f"genre-{genre}.md")).replace(".agents/skills/shot-director", "05-camera-and-shot-directing.md")
    shot_dir_guidance = (
        "Use the complete curated verbatim `shot-director` manual inside your uploaded `05-camera-and-shot-directing.md` module (positive-only camera holds, dialogue/Foley pacing on the 17k+5 grid, 22 camera moves, Nolan time-and-space grammar, and failure checklist)."
        if (WEB_SKILL_DIR / "05-camera-and-shot-directing.md").exists()
        else read_skill_guidance(SHOT_DIRECTOR_SKILL_MD, "Follow `shot-director`: specify shot size, angle/height, lens & focus, one purposeful camera move, holds, and screen direction.")
    )

    def _char_asset_tag(c: dict[str, Any]) -> str:
        extras: list[str] = []
        if c.get("turnaround_sheet_prompt"):
            extras.append("+turnaround")
        st_list = sorted(set(c.get("wind_test_states") or []) | set((c.get("state_prompts") or {}).keys()))
        if st_list:
            extras.append("+states:" + "/".join(st_list))
        ext = (", " + ", ".join(extras)) if extras else ""
        return f"{c['id']} ({c['name']}, {c['standin_color']}{ext})"

    def _prop_asset_tag(p: dict[str, Any]) -> str:
        sv = p.get("state_variants")
        v_keys = list(sv.keys()) if isinstance(sv, dict) else ([str(x.get("state")) for x in sv if isinstance(x, dict) and x.get("state")] if isinstance(sv, list) else [])
        v_str = "/".join(v_keys)
        ext = f", +variants:{v_str}" if v_str else ""
        return f"{p['id']} ({p['name']}{ext})"

    asset_lines = [
        f"- Characters: {', '.join(_char_asset_tag(c) for c in am['characters'])}",
        f"- Locations: {', '.join(l['id'] + ' (' + l['name'] + (', +reverse' if l.get('reverse_plate_prompt') else '') + (', +detail' if l.get('detail_plate_prompt') else '') + ')' for l in am['locations'])}",
        f"- Props: {', '.join(_prop_asset_tag(p) for p in am['props'])}",
    ]
    if am.get("crowd_sheet"):
        asset_lines.append("- Crowd: CROWD_SHEET (RED; PURPLE = trigger extra rendered via CROWD_SHEET)")
    if am.get("scale_refs"):
        asset_lines.append(f"- Scale Refs: {', '.join(sr.get('id', 'SCALE_REF') for sr in am['scale_refs'])}")

    shot_rows = []
    for s in act_shots:
        dl = " | ".join(f"{d['speaker']}: \"{d['text']}\" ({d['start_sec']}–{d['end_sec']}s)" for d in s["dialogue"]) or "None"
        states_str = ", ".join(f"{k}={v}" for k, v in s.get("character_states", {}).items()) or "clean"
        ev_str = ", ".join(f"{e['type']}@{e['time_sec']}s({e['duration_sec']}s)" for e in s.get("audio_events", [])) or "None"
        crowd_str = f"crowd={s.get('has_crowd', False)}, trigger={s.get('trigger_extra_role') or 'None'}"
        chain_str = f" | ChainFrom: {s['context_chain_from']}" if s.get("context_chain_from") else ""
        fn_str = s.get("shot_function", "standard")
        tr = s.get("transition_out") or {"type": "hard_cut", "duration_sec": 0.0}
        tr_str = f"{tr.get('type', 'hard_cut')}({tr.get('duration_sec', 0.0)}s)"
        hex_str = f" | ColorScript: {s['color_script_hex']}" if s.get("color_script_hex") else ""
        previs_pngs: list[str] = []
        for p_pfx in ("layout_frame0", "placement_map"):
            if (pdir / "03_previs" / f"{p_pfx}_{s['shot_id']}.png").exists():
                previs_pngs.append(f"{p_pfx}_{s['shot_id']}.png")
        pv_str = f" | PrevisPNGs: {','.join(previs_pngs)}" if previs_pngs else ""
        shot_rows.append(
            f"- **{s['shot_id']}** [{fn_str}] | {s['frames']}f ({s['duration_sec']}s, eff {s['effective_duration_sec']}s){chain_str} | "
            f"{s['route']} | {s['previs_mode']} | {s['lens_mm']}mm ({s['fov_deg']}°) | "
            f"Loc: {s['location_id']}{hex_str}{pv_str} | Cast: {','.join(s['character_ids']) or 'None'} ({states_str}) | "
            f"Props: {','.join(s['prop_ids']) or 'None'} | {crowd_str} | 2D FX: {s['has_2d_fx']} | "
            f"AudioEvents: {ev_str} | TransOut: {tr_str} | Camera: {s['camera_move']} | Dialogue: {dl}"
        )

    pack = f"""@studio-showrunner-director
# WEB GEMINI 4 NEON (HIGH) — PROMPT 2: ACT {act:02d} 13-BLOCK DIRECTING BRIEF
# Project: {slug} | Genre: {genre} | Act {act:02d} ({len(act_shots)} shots)

Write PURE CREATIVE MARKDOWN ONLY (zero JSON, zero ComfyUI sockets).
Save your complete reply as `projects/{slug}/01_bible/act_{act:02d}_notes.md`.

## LOCKED ASSET IDs (Reference Inputs by Asset ID Only — Never Hardcode Slot Numbers)
{chr(10).join(asset_lines)}

## ACT {act:02d} SHOT MANIFEST (Follow Exact Shot IDs, Durations, Cast, States, Audio Events, and Dialogue)
{chr(10).join(shot_rows)}

## STUDIO RULES TO HONOR
### 1. Visual Style (Positive-Only Painted CGI & HARD MEDIA SPLIT)
{visual_rule}

### 2. Continuity & Stage-1 Asset Rules
{continuity_rule}

### 3. Genre Profile ({genre})
{genre_rule}

### 4. Cinematic Scene Craft (Painted CGI × *A Silent Voice* Staging, Transitions & Sound)
{cinematic_rule_txt}

### 5. Authoritative Camera Grammar (`05-camera-and-shot-directing.md`)
{shot_dir_guidance}

## REQUIRED FORMAT PER SHOT (`## SHOT SXX`)
- **Setting Era:** Assume an everyday contemporary world unless the story explicitly requests a historical, vintage, or fantasy era. Add only a subtle, brief cue so visuals do not drift vintage or antique—do not name specific years, introduce unrequested gadgets, or over-detail modern props.
- **Hard Verbatim Prompt Hygiene (`07`, `08`, `09`):** Downstream subagents copy your 3 prompt blocks **verbatim**. NEVER include raw `#HEX` codes (translate ColorScript `#HEX` into plain painterly color words), LoRA trigger tokens (`PBRSty1e`), franchise names (`Arcane`, `Pixar`, `Disney`), camera/film brands (`Hasselblad`, `Sony`, `Leica`, `Kodak`), or negative phrasing (`no photoreal`, `no plastic`, `Must not appear`, `do not render`) inside `FRAME0_PROMPT`, `H3_VIDEO_PROMPT`, or `FOLEY_PROMPT`.
For EVERY shot listed above, output all **13 directing blocks** PLUS **3 verbatim copy-ready prompt blocks** (`07`, `08`, `09`) using positive-only Clean Scenic Painted CGI language, ending EVERY spoken dialogue line with `.`, and NEVER requesting background music inside the shot (`DIEGETIC AUDIO (NO MUSIC)`):
1. `SCENE CONTEXT`
2. `REFERENCE ROLES` (State what each Asset ID **controls AND ignores**; cite `_turnaround` panels, `_reverse`/`_detail` plates, altered state PNGs, prop variants, `CROWD_SHEET`, `placement_map_SXX`, and `PREVIS_SXX` on `cpp_choreo_dump` shots ONLY; honor Face-Ref-Free Insert [NEVER cite `CHAR_*_secondary` or `*_sheet_clip1`] & Pillow-Shot [zero `CHAR_*`] locks!)
3. `LOCATION MAP`
4. `MID-ACTION FIRST FRAME` (exact screen `x/y %` + subject scale + lighting mood)
5. `FORMAT & DURATION`
6. `OPTICS`
7. `CAMERA` (exact start -> end -> speed -> what holds steady, honoring the manifest's `shot-director` move)
8. `ACTION TIMING` (second-by-second beats + 3-step staged reaction + `punchline_drop`/`impact_frame`/`muffle_drop` timing)
9. `STYLE & 2D FX` (clean positive Painted-CGI finish + `HARD MEDIA SPLIT` 2D FX on stepped 2s if `has_2d_fx: true`)
10. `PHYSICS` (weighted cloth, cohesive sculpted hair clumps, weight-transfer inertia)
11. `LIGHTING` (story-motivated key, shadow tone, practical rim, foreground depth — plain color words in prompts)
12. `DIEGETIC AUDIO (NO MUSIC)` + **`HARD LOCKS`** (all 6 base locks + 1–2 shot-specific custom locks)
13. `TRANSITION OUT` (`hard_cut`, `amber_flash`, `dip_black`, `dissolve`, graphic `match_cut` handoff, or `j_cut`/`l_cut` audio bridge)
- **`### FRAME0_PROMPT`** (or `NONE (chained shot)` iff `context_chain_from` is set; clean subject-first positive `FLUX.2 Klein 9B` prompt per `07` matching Node A's exact `MAX_FRAME0_REFS = 3` ref order: **2-char shot** -> `image 1 = CHAR 1`, `image 2 = CHAR 2`, `image 3 = LOC`; **1-char shot** -> `image 1 = CHAR 1`, `image 2 = LOC`; **0-char pillow shot** -> `image 1 = LOC`; never write `image 3` on a 1-char shot; when `layout_frame0_SXX.png` is listed and used for blocking, it takes the final ref slot)
- **`### H3_VIDEO_PROMPT`** (complete 6-section `Ref2VA` IR per `08` using stable Asset IDs, `[reference generation]` summary, `350–500` word `detailed_description` with bare `[Shot 1]`, all 6 base + 1–2 custom `HARD LOCKS`, `.` ending every `<d>` line, ZERO `[sigh]`/`[chuckle]` TTS tags inside `<d>` [describe the breath visually instead], **OMIT `<d>...</d>` completely on `insert_hands_feet` shots** [off-screen dialogue mixes in post without H3 lip-sync], and `non_diegetic_music: N/A`)
- **`### FOLEY_PROMPT`** (concrete 24 fps diegetic contact SFX only per `09` — zero music, zero speech).

## OUTPUT DELIVERY FORMAT
Generate and provide a downloadable `act_{act:02d}_notes.md` file containing the complete pure Markdown document (with exact `##` headings and intact Markdown tables). If direct file download is unavailable in the current chat mode, output the entire raw Markdown inside one single ```markdown code block with zero extra commentary outside it so it copies cleanly as raw `.md`.
"""
    out_path = pdir / "01_bible" / f"NEON_PROMPT_2_ACT_{act:02d}.txt"
    out_path.write_text(pack.lstrip("\n"), encoding="utf-8")
    return out_path


# ==============================================================================
# 6. Local 0-Token Gates (`hookscore.py`, `title.py`, `.story/` + `story check`)
# ==============================================================================
def run_local_youtube_gates(pdir: Path) -> dict[str, Any]:
    bible_text = read_text_safe(pdir / "01_bible" / "master_bible.md")
    report: dict[str, Any] = {"hooks": [], "titles": [], "warnings": []}
    py = python_bin()

    hooks_match = re.search(r"^##\s+HOOKS\s*\n(.*?)(?=^##\s+|\Z)", bible_text, re.M | re.S)
    hook_lines: list[str] = []
    if hooks_match:
        for line in hooks_match.group(1).splitlines():
            clean = re.sub(r"^\s*(?:[-*]|\d+[.)])\s*(?:\\?\[[^\]]+\\?\]\s*)?", "", line).strip()
            if len(clean) >= 12:
                hook_lines.append(clean)
    if HOOKSCORE_PY.exists() and hook_lines:
        for h in hook_lines[:10]:
            res = subprocess.run([py, str(HOOKSCORE_PY), "--hook", h, "--json"], text=True, capture_output=True)
            entry: dict[str, Any] = {"hook": h, "exit_code": res.returncode}
            try:
                entry["result"] = json.loads(res.stdout)
            except json.JSONDecodeError:
                entry["stdout"] = res.stdout.strip()
            report["hooks"].append(entry)
    elif not hook_lines:
        report["warnings"].append("No hook bullets parsed under `## HOOKS` in master_bible.md.")

    titles = re.findall(r"^\s*[-*]\s*TITLE:\s*(.+)$", bible_text, re.M)
    thumbs = re.findall(r"^\s*[-*]\s*THUMB(?:NAIL)?:\s*(.+)$", bible_text, re.M)
    default_thumb = thumbs[0].strip() if thumbs else ""
    if TITLE_PY.exists() and titles:
        for idx, t in enumerate(titles[:10]):
            th = thumbs[idx].strip() if idx < len(thumbs) else default_thumb
            cmd = [py, str(TITLE_PY), "--title", t.strip()]
            if th:
                cmd.extend(["--thumb", th])
            cmd.append("--json")
            res = subprocess.run(cmd, text=True, capture_output=True)
            entry = {"title": t.strip(), "thumb": th, "exit_code": res.returncode}
            try:
                entry["result"] = json.loads(res.stdout)
            except json.JSONDecodeError:
                entry["stdout"] = res.stdout.strip()
            report["titles"].append(entry)
    elif not titles:
        report["warnings"].append("No `- TITLE:` entries parsed under `## PACKAGING` in master_bible.md.")

    write_json(pdir / "01_bible" / "local_gates_report.json", report)
    return report


def scaffold_story_mirror(pdir: Path, sm: dict[str, Any], am: dict[str, Any]) -> Path:
    """Deterministically scaffolds a `schema-version: 2` `.story/` tree for `story check`."""
    story_dir = pdir / ".story"
    if story_dir.exists():
        shutil.rmtree(story_dir)
    for sub in (
        "characters",
        "worldbuilding/locations",
        "chapters",
        "scenes",
        "continuity/clues",
        "continuity/promises",
        "continuity/questions",
        "plot",
        "glossary",
    ):
        (story_dir / sub).mkdir(parents=True, exist_ok=True)

    slug = sm["project_slug"]
    story_id = slugify_kebab(slug)
    genre = sm["genre"]
    (story_dir / "story.md").write_text(
        f"---\ntitle: {yaml_quote(slug)}\nschema-version: 2\ngenre: {yaml_quote(genre)}\n"
        f"status: planning\nthemes:\n  - conflict\npov: third-person-limited\ntense: present\n---\n\n"
        f"# {slug}\n\nAuto-generated continuity mirror from `shot_manifest.json`.\n",
        encoding="utf-8",
    )

    # Required story/v2 registries (populated/updated immediately by `story reindex`)
    (story_dir / "characters" / "_index.md").write_text(
        f"---\ntype: character-registry\nstory: {story_id}\n---\n\n# Characters\n\n"
        "## Registry\n\n| Name | Role | Status | File |\n|------|------|--------|------|\n"
        "| *No characters yet* | | | |\n\n## Relationship Map\n\n*No relationships defined yet.*\n\n"
        "## Family Trees\n\n*No family trees defined yet.*\n",
        encoding="utf-8",
    )
    (story_dir / "worldbuilding" / "_index.md").write_text(
        f"---\ntype: world-registry\nstory: {story_id}\n---\n\n# Worldbuilding\n\n"
        "## World Overview\n\n*Auto-generated mirror.*\n\n"
        "## Locations\n\n| Name | Type | Region | File |\n|------|------|--------|------|\n"
        "| *No locations yet* | | | |\n\n"
        "## Systems\n\n| Name | Type | File |\n|------|------|------|\n| *No systems yet* | | |\n\n"
        "## Factions\n\n| Name | Type | Status | File |\n|------|------|--------|------|\n| *No factions yet* | | | |\n\n"
        "## Artifacts\n\n| Name | Type | Status | File |\n|------|------|--------|------|\n| *No artifacts yet* | | | |\n",
        encoding="utf-8",
    )
    (story_dir / "plot" / "_index.md").write_text(
        f"---\ntype: plot-registry\nstory: {story_id}\nstructure: three-act\n---\n\n# Plot Structure\n\n"
        "## Story Structure\n\n**Model:** Three-Act Structure\n\n"
        "## Arcs\n\n| Name | Type | Status | File |\n|------|------|--------|------|\n| *No arcs yet* | | | |\n\n"
        "## Theme Tracking\n\n| Theme | Arcs | Chapters |\n|-------|------|----------|\n| *No themes tracked yet* | | |\n",
        encoding="utf-8",
    )
    (story_dir / "chapters" / "_index.md").write_text(
        f"---\ntype: chapter-registry\nstory: {story_id}\n---\n\n# Chapters\n\n"
        "## Registry\n\n| # | Title | POV | Status | Word Count | File |\n|---|-------|-----|--------|------------|------|\n"
        "| *No chapters yet* | | | | | |\n\n## Total Word Count: 0\n",
        encoding="utf-8",
    )
    (story_dir / "scenes" / "_index.md").write_text(
        f"---\ntype: scene-registry\nstory: {story_id}\n---\n\n# Scenes\n\n"
        "## Registry\n\n| Chapter | Scene | Title | POV | Status | File |\n|---------|-------|-------|-----|--------|------|\n"
        "| *No scenes yet* | | | | | |\n",
        encoding="utf-8",
    )
    (story_dir / "continuity" / "state.md").write_text(
        f"---\ntype: continuity-state\nstory: {story_id}\ncurrent-chapter: 0\n"
        "character-state: []\nobject-state: []\nknowledge-state: []\n---\n\n# Continuity State\n",
        encoding="utf-8",
    )
    (story_dir / "continuity" / "questions" / "_index.md").write_text(
        f"---\ntype: question-registry\nstory: {story_id}\n---\n\n# Continuity Questions\n\n"
        "## Registry\n\n| Question | Status | Introduced | File |\n|----------|--------|------------|------|\n"
        "| *No questions yet* | | | |\n",
        encoding="utf-8",
    )
    (story_dir / "continuity" / "promises" / "_index.md").write_text(
        f"---\ntype: promise-registry\nstory: {story_id}\n---\n\n# Promises And Payoffs\n\n"
        "## Registry\n\n| Promise | Status | Planted | File |\n|---------|--------|---------|------|\n"
        "| *No promises yet* | | | |\n",
        encoding="utf-8",
    )
    (story_dir / "continuity" / "clues" / "_index.md").write_text(
        f"---\ntype: clue-registry\nstory: {story_id}\n---\n\n# Clue Ledger\n\n"
        "## Registry\n\n| Clue | Status | Planted | File |\n|------|--------|---------|------|\n"
        "| *No clues yet* | | | |\n",
        encoding="utf-8",
    )
    (story_dir / "glossary" / "_index.md").write_text(
        f"---\ntype: glossary-registry\nstory: {story_id}\n---\n\n# Glossary\n\n"
        "## Registry\n\n| Term | Category | File |\n|------|----------|------|\n| *No terms yet* | | |\n",
        encoding="utf-8",
    )

    char_kebab: dict[str, str] = {}
    for idx, c in enumerate(am.get("characters", [])):
        cid = slugify_kebab(c["id"])
        char_kebab[c["id"]] = cid
        role = "protagonist" if idx == 0 else "supporting"
        (story_dir / "characters" / f"{cid}.md").write_text(
            f"---\nname: {yaml_quote(c['name'])}\nrole: {role}\nstatus: alive\n"
            f"aliases: []\nrelationships: []\nlocations: []\ntags: []\narc: \"\"\n---\n\n"
            f"# {c['name']} ({c['id']})\n\nStand-in color: {c['standin_color']}.\n",
            encoding="utf-8",
        )

    loc_kebab: dict[str, str] = {}
    for loc in am.get("locations", []):
        lid = slugify_kebab(loc["id"])
        loc_kebab[loc["id"]] = lid
        (story_dir / "worldbuilding" / "locations" / f"{lid}.md").write_text(
            f"---\nname: {yaml_quote(loc['name'])}\ntype: other\nregion: \"\"\n"
            f"population: \"\"\ncontrolled-by: \"\"\nnotable-characters: []\ntags: []\nstatus: unknown\n---\n\n"
            f"# {loc['name']} ({loc['id']})\n\n{loc.get('three_value_planes', '')}\n",
            encoding="utf-8",
        )

    acts = sorted({int(s["act"]) for s in sm.get("shots", [])})
    timeline_lines = [
        "---",
        "type: timeline",
        f"story: {story_id}",
        "---",
        "",
        "# Story Timeline",
        "",
        "| When | Event | Arc | Chapter |",
        "|------|-------|-----|---------|",
    ]
    prop_first_act: dict[str, int] = {}
    for act in acts:
        act_shots = [s for s in sm["shots"] if int(s["act"]) == act]
        act_chars = sorted({char_kebab.get(c, slugify_kebab(c)) for s in act_shots for c in s.get("character_ids", [])})
        act_locs = sorted({loc_kebab.get(s["location_id"], slugify_kebab(s["location_id"])) for s in act_shots})
        chars_act_yaml = ", ".join(act_chars)
        locs_act_yaml = ", ".join(act_locs)
        (story_dir / "chapters" / f"chapter-{act:02d}.md").write_text(
            f"---\ntitle: {yaml_quote(f'Act {act}')}\nnumber: {act}\npov: \"\"\n"
            f"locations: [{locs_act_yaml}]\ncharacters: [{chars_act_yaml}]\nmentions: []\n"
            f"arcs-advanced: []\nstatus: outline\nmode: \"\"\ndate: \"\"\ntime: \"\"\nword-count: 0\n---\n\n"
            f"# Chapter {act}: Act {act}\n\n## Outline\n\nAuto-generated mirror for Act {act}.\n\n---\n\n## Chapter Text\n",
            encoding="utf-8",
        )
        for idx, s in enumerate(act_shots, 1):
            sc_id = f"chapter-{act:02d}-scene-{idx:02d}"
            chars_yaml = ", ".join(char_kebab.get(c, slugify_kebab(c)) for c in s.get("character_ids", []))
            loc_id = loc_kebab.get(s["location_id"], slugify_kebab(s["location_id"]))
            for raw_pid in s.get("prop_ids", []):
                prop_first_act.setdefault(raw_pid, act)
            (story_dir / "scenes" / f"{sc_id}.md").write_text(
                f"---\nchapter: \"chapter-{act:02d}\"\nscene: {idx}\ntitle: {yaml_quote(s['shot_id'])}\n"
                f"location: {yaml_quote(loc_id)}\ncharacters: [{chars_yaml}]\nstatus: outline\n---\n\n"
                f"# {s['shot_id']}\n\nCamera: {s['camera_move']}\n",
                encoding="utf-8",
            )
            timeline_lines.append(
                f"| Act {act} / {s['shot_id']} | {s['effective_duration_sec']}s @ {s['location_id']} | main | chapter-{act:02d} |"
            )

    for p in am.get("props", []):
        pid = slugify_kebab(p["id"])
        planted_act = prop_first_act.get(p["id"])
        if planted_act is not None:
            clue_status = "planted"
            planted_val = f"chapter-{planted_act:02d}"
        else:
            clue_status = "planned"
            planted_val = ""
        (story_dir / "continuity" / "clues" / f"{pid}.md").write_text(
            f"---\ntitle: {yaml_quote(p['name'])}\nstatus: {clue_status}\n"
            f"planted: {yaml_quote(planted_val)}\npayoff: \"\"\n"
            f"significance-delayed: false\ncharacters: []\narcs: []\n---\n\n"
            f"# {p['name']} ({p['id']})\n",
            encoding="utf-8",
        )

    (story_dir / "plot" / "timeline.md").write_text("\n".join(timeline_lines) + "\n", encoding="utf-8")
    return story_dir


def run_story_check(pdir: Path, story_dir: Path) -> dict[str, Any]:
    if not STORY_CLI.exists():
        print(f"[WARN] Canonical story CLI not found at {STORY_CLI}; skipping continuity check.")
        return {"skipped": True, "reason": "story_cli_missing"}
    reindex_res = subprocess.run(
        [str(STORY_CLI), "reindex", str(story_dir)],
        cwd=str(STUDIO_ROOT),
        text=True,
        capture_output=True,
    )
    if reindex_res.returncode != 0:
        print(f"[WARN] `story reindex` returned exit {reindex_res.returncode}: {reindex_res.stderr.strip()}")
    res = subprocess.run(
        [str(STORY_CLI), "check", str(story_dir), "--strict", "--json"],
        cwd=str(STUDIO_ROOT),
        text=True,
        capture_output=True,
    )
    out: dict[str, Any] = {"reindex_exit_code": reindex_res.returncode, "exit_code": res.returncode}
    try:
        out["report"] = json.loads(res.stdout)
    except json.JSONDecodeError:
        out["stdout"] = res.stdout.strip()
        out["stderr"] = res.stderr.strip()
    if res.returncode != 0:
        print(f"[WARN] `story check --strict --json` returned exit {res.returncode} (inspect local_gates_report.json).")
    else:
        print("[OK] `story check --strict --json` passed cleanly.")
    return out


# ==============================================================================
# 7. Deterministic Schema Validators (Enforce All 5 Subagent Exit Self-Checks)
# ==============================================================================
def _check_no_banned_negatives(text: str, label: str, errors: list[str]) -> None:
    low = text.lower()
    for bad in BANNED_NEGATIVE_PHRASES:
        if bad in low:
            errors.append(f"{label}: contains banned negative phrase '{bad}'")


def validate_manifests(sm: dict[str, Any], am: dict[str, Any], expected_route_policy: str) -> list[str]:
    errors: list[str] = []
    genre = sm.get("genre")
    if genre not in VALID_GENRES:
        errors.append(f"shot_manifest.genre '{genre}' not in {VALID_GENRES}")
    if sm.get("fps") != 24:
        errors.append(f"shot_manifest.fps must be 24, got {sm.get('fps')}")
    if sm.get("route_policy") != expected_route_policy:
        errors.append(f"shot_manifest.route_policy '{sm.get('route_policy')}' != state '{expected_route_policy}'")

    char_map = {c["id"]: c for c in am.get("characters", [])}
    loc_ids = {l["id"] for l in am.get("locations", [])}
    prop_ids = {p["id"] for p in am.get("props", [])}
    voice_map = am.get("voice_map", {})
    voice_ids = set(voice_map.keys())

    for cid, vpath in voice_map.items():
        if not (str(vpath).startswith("assets/voices/") and str(vpath).endswith(".wav")):
            errors.append(f"asset_manifest.voice_map[{cid}] should point to 'assets/voices/*.wav', got '{vpath}'")

    exp_sec_sheet = VALID_SECONDARY_SHEETS.get(genre or "")
    for c in am.get("characters", []):
        cid = c.get("id", "?")
        if c.get("standin_color") not in VALID_STANDIN_COLORS:
            errors.append(f"asset_manifest: invalid standin_color on {cid}")
        if exp_sec_sheet and c.get("secondary_sheet_type") not in (None, exp_sec_sheet):
            errors.append(f"asset_manifest: {cid}.secondary_sheet_type '{c.get('secondary_sheet_type')}' != '{exp_sec_sheet}'")
        vcs = c.get("video_character_sheet", {})
        if vcs.get("enabled"):
            mode = vcs.get("mode")
            if mode not in VALID_VCS_MODES or vcs.get("frames_per_clip") != VALID_VCS_MODES[mode]:
                errors.append(f"asset_manifest: {cid}.video_character_sheet invalid mode/frames: {vcs}")
        elif vcs.get("enabled") is False:
            if vcs.get("mode") is not None or vcs.get("frames_per_clip") != []:
                errors.append(f"asset_manifest: {cid} disabled video_character_sheet must use mode=null, frames_per_clip=[]")
        sg_mode = c.get("state_gen_mode")
        if sg_mode is not None and sg_mode not in VALID_STATE_GEN_MODES:
            errors.append(f"asset_manifest: {cid}.state_gen_mode '{sg_mode}' not in {sorted(VALID_STATE_GEN_MODES)}")
        sref = c.get("style_ref_from")
        if sref is not None:
            sref_id = Path(str(sref)).name.removesuffix("_clean.png")
            if sref_id not in char_map:
                errors.append(f"asset_manifest: {cid}.style_ref_from '{sref}' does not match any character id")
            elif sref_id == cid:
                errors.append(f"asset_manifest: {cid}.style_ref_from cannot reference itself ('{sref}')")
        for k in ("base_sheet_prompt", "turnaround_sheet_prompt", "secondary_sheet_prompt"):
            if c.get(k):
                _check_no_banned_negatives(c[k], f"{cid}.{k}", errors)
        if isinstance(c.get("state_prompts"), dict):
            for st_k, st_p in c["state_prompts"].items():
                if st_p:
                    _check_no_banned_negatives(str(st_p), f"{cid}.state_prompts.{st_k}", errors)
    if am.get("crowd_sheet"):
        cs_ref = am["crowd_sheet"].get("style_ref_from")
        if cs_ref is not None and Path(str(cs_ref)).name.removesuffix("_clean.png") not in char_map:
            errors.append(f"asset_manifest: crowd_sheet.style_ref_from '{cs_ref}' does not match any character id")
        if am["crowd_sheet"].get("prompt"):
            _check_no_banned_negatives(am["crowd_sheet"]["prompt"], "crowd_sheet.prompt", errors)
    for sr in am.get("scale_refs", []) or []:
        if isinstance(sr, dict) and sr.get("prompt"):
            _check_no_banned_negatives(sr["prompt"], f"{sr.get('id', 'SCALE_REF')}.prompt", errors)
    for l in am.get("locations", []):
        for lk in ("plate_prompt", "reverse_plate_prompt", "detail_plate_prompt", "ambience_prompt"):
            if l.get(lk):
                _check_no_banned_negatives(l[lk], f"{l['id']}.{lk}", errors)
        if l.get("room_acoustic") is not None and l.get("room_acoustic") not in VALID_ROOM_ACOUSTICS:
            errors.append(f"asset_manifest: {l['id']}.room_acoustic '{l.get('room_acoustic')}' not in {sorted(VALID_ROOM_ACOUSTICS)}")
    for p in am.get("props", []):
        if p.get("prompt"):
            _check_no_banned_negatives(p["prompt"], f"{p['id']}.prompt", errors)
        sv = p.get("state_variants")
        if isinstance(sv, dict):
            for vk, vp in sv.items():
                if vp:
                    _check_no_banned_negatives(str(vp), f"{p['id']}.state_variants.{vk}", errors)
        elif isinstance(sv, list):
            for vitem in sv:
                if isinstance(vitem, dict) and vitem.get("prompt"):
                    _check_no_banned_negatives(vitem["prompt"], f"{p['id']}.state_variants.{vitem.get('state', '?')}", errors)

    tot_eff = 0.0
    dissolve_overlap_sum = 0.0
    prev_shot_dissolve_dur = 0.0
    shots_list = sm.get("shots", [])
    seen_shots: set[str] = set()
    acts_seen: set[int] = set()
    shorts_durs: dict[str, float] = {}
    shorts_closed: set[str] = set()
    prev_sg: str | None = None
    needs_crowd = False

    for s_idx, s in enumerate(shots_list):
        sid = s.get("shot_id", "?")
        if sid in seen_shots:
            errors.append(f"Duplicate shot_id: {sid}")
        chain_from = s.get("context_chain_from")
        if chain_from is not None and chain_from not in seen_shots:
            errors.append(f"{sid}: context_chain_from '{chain_from}' does not reference an earlier shot_id")
        seen_shots.add(sid)
        if isinstance(s.get("act"), int):
            acts_seen.add(s["act"])

        frames = s.get("frames")
        if frames not in VALID_FRAMES:
            errors.append(f"{sid}: invalid frames={frames} (must be in {sorted(VALID_FRAMES)})")
        else:
            exp_dur = round(frames / 24.0, 2)
            if s.get("duration_sec") != exp_dur:
                errors.append(f"{sid}: duration_sec {s.get('duration_sec')} != {exp_dur}")
            exp_eff = round((frames - 22) / 24.0, 2) if chain_from else exp_dur
            if s.get("effective_duration_sec") != exp_eff:
                errors.append(f"{sid}: effective_duration_sec {s.get('effective_duration_sec')} != {exp_eff}")
            tot_eff += exp_eff

        route = s.get("route")
        if expected_route_policy == "A" and route != "route_A_relay":
            errors.append(f"{sid}: route must be route_A_relay under policy A")
        elif expected_route_policy == "B" and route != "route_B_hero":
            errors.append(f"{sid}: route must be route_B_hero under policy B")
        elif route not in ROUTE_RESOLUTIONS:
            errors.append(f"{sid}: invalid route '{route}'")

        if s.get("previs_mode") not in VALID_PREVIS_MODES:
            errors.append(f"{sid}: invalid previs_mode '{s.get('previs_mode')}'")

        if isinstance(s.get("lens_mm"), (int, float)) and s["lens_mm"] > 0:
            exp_fov = calc_diag_fov(s["lens_mm"])
            if s.get("fov_deg") != exp_fov:
                errors.append(f"{sid}: fov_deg {s.get('fov_deg')} != {exp_fov} for {s['lens_mm']}mm")

        if s.get("location_id") not in loc_ids:
            errors.append(f"{sid}: unknown location_id '{s.get('location_id')}'")

        cids = s.get("character_ids", [])
        cstates = s.get("character_states", {})
        if set(cstates.keys()) != set(cids):
            errors.append(f"{sid}: character_states keys {sorted(cstates.keys())} != character_ids {sorted(cids)}")
        for cid in cids:
            if cid not in char_map:
                errors.append(f"{sid}: unknown character_id '{cid}'")
            else:
                st = cstates.get(cid, "clean")
                known_states = set(char_map[cid].get("wind_test_states", [])) | set((char_map[cid].get("state_prompts") or {}).keys())
                if st != "clean" and st not in known_states:
                    errors.append(f"{sid}: state '{st}' for {cid} missing from wind_test_states / state_prompts")
        for pid in s.get("prop_ids", []):
            if pid not in prop_ids:
                errors.append(f"{sid}: unknown prop_id '{pid}'")

        if s.get("has_crowd") or s.get("trigger_extra_role") is not None:
            needs_crowd = True

        eff = s.get("effective_duration_sec", 0.0)
        for d in s.get("dialogue", []):
            if d.get("speaker") not in char_map or d.get("speaker") not in voice_ids:
                errors.append(f"{sid}: dialogue speaker '{d.get('speaker')}' missing from characters/voice_map")
            d_txt = str(d.get("text", ""))
            if not d_txt.endswith("."):
                errors.append(f"{sid}: spoken line must end with '.' -> {d.get('text')!r}")
            for btag in re.findall(r"\[([^\]]+)\]", d_txt):
                if btag.strip().lower() not in VALID_CHATTERBOX_TURBO_TAGS:
                    errors.append(
                        f"{sid}: unsupported bracket tag '[{btag}]' in dialogue text "
                        f"(allowed Chatterbox-Turbo tags: {sorted(VALID_CHATTERBOX_TURBO_TAGS)})"
                    )
                elif genre == "drama":
                    errors.append(
                        f"{sid}: Chatterbox-Turbo tag '[{btag}]' is only supported on romcom/action (drama uses Qwen3-TTS bf16)"
                    )
            st_t, en_t = d.get("start_sec", -1), d.get("end_sec", -1)
            if not (0.0 <= st_t < en_t <= eff):
                errors.append(f"{sid}: dialogue timing [{st_t}, {en_t}] outside [0.0, {eff}]")
            elif prev_shot_dissolve_dur > 0.0 and float(st_t) < prev_shot_dissolve_dur - 1e-3:
                errors.append(f"{sid}: dialogue starts at {st_t}s inside incoming {prev_shot_dissolve_dur}s dissolve overlap head")

        for ev in s.get("audio_events", []):
            if ev.get("type") not in VALID_AUDIO_EVENTS:
                errors.append(f"{sid}: invalid audio_event type '{ev.get('type')}'")
            t0, dur = ev.get("time_sec", -1), ev.get("duration_sec", -1)
            if t0 < 0.0 or dur <= 0.0 or round(t0 + dur, 4) > eff:
                errors.append(f"{sid}: audio_event [{t0}, +{dur}] outside [0.0, {eff}]")

        sfunc = s.get("shot_function")
        if sfunc is not None:
            if sfunc not in VALID_SHOT_FUNCTIONS:
                errors.append(f"{sid}: invalid shot_function '{sfunc}' (allowed: {sorted(VALID_SHOT_FUNCTIONS)})")
            elif sfunc == "pillow_shot" and (cids or s.get("dialogue")):
                errors.append(f"{sid}: pillow_shot must have character_ids=[] and dialogue=[]")

        prev_shot_dissolve_dur = 0.0
        tr_out = s.get("transition_out")
        if tr_out is not None:
            tr_type = tr_out.get("type")
            tr_dur = float(tr_out.get("duration_sec", 0.0))
            if tr_type not in VALID_TRANSITION_TYPES:
                errors.append(f"{sid}: invalid transition_out.type '{tr_type}'")
            elif tr_type == "hard_cut" and tr_dur != 0.0:
                errors.append(f"{sid}: hard_cut transition_out.duration_sec must be 0.0")
            elif tr_type in ("amber_flash", "dip_black") and not (0.15 <= tr_dur <= 0.80):
                errors.append(f"{sid}: {tr_type} transition_out.duration_sec {tr_dur} outside 0.15..0.80s")
            elif tr_type == "dissolve":
                if s_idx == len(shots_list) - 1:
                    errors.append(f"{sid}: final shot cannot use transition_out.type='dissolve'")
                elif not (0.25 <= tr_dur <= 0.60):
                    errors.append(f"{sid}: dissolve transition_out.duration_sec {tr_dur} outside 0.25..0.60s")
                else:
                    dissolve_overlap_sum += tr_dur
                    prev_shot_dissolve_dur = tr_dur
                    for d in s.get("dialogue", []):
                        if float(d.get("end_sec", 0.0)) > eff - tr_dur + 1e-3:
                            errors.append(f"{sid}: dialogue ends inside final {tr_dur}s dissolve overlap tail")

        exp_takes = 3 if s.get("major_fx_or_stunt") else 2
        if s.get("takes_count") != exp_takes:
            errors.append(f"{sid}: takes_count {s.get('takes_count')} != {exp_takes}")

        sg = s.get("shorts_group")
        if bool(s.get("shorts_candidate")) != (sg is not None):
            errors.append(f"{sid}: shorts_group must be null iff shorts_candidate is false")
        else:
            if prev_sg is not None and sg != prev_sg:
                shorts_closed.add(prev_sg)
            if sg is not None:
                sg_str = str(sg)
                if sg_str in shorts_closed:
                    errors.append(f"{sid}: shorts_group '{sg_str}' is non-contiguous (must span consecutive shots)")
                prev_dis = 0.0
                if prev_sg == sg_str and s_idx > 0:
                    ptr = shots_list[s_idx - 1].get("transition_out") or {}
                    if ptr.get("type") == "dissolve":
                        prev_dis = float(ptr.get("duration_sec", 0.0))
                shorts_durs[sg_str] = round(shorts_durs.get(sg_str, 0.0) + eff - prev_dis, 2)
                prev_sg = sg_str
            else:
                prev_sg = None

    total_acts = sm.get("total_acts")
    if not isinstance(total_acts, int) or acts_seen != set(range(1, total_acts + 1)):
        errors.append(f"shot_manifest.total_acts ({total_acts}) does not match contiguous acts seen ({sorted(acts_seen)})")

    if needs_crowd and not am.get("crowd_sheet"):
        errors.append("asset_manifest.crowd_sheet is null but at least one shot uses crowd/trigger_extra")

    bgm_ts = sm.get("bgm_spec", {}).get("timesignature")
    if bgm_ts is not None and str(bgm_ts) not in VALID_ACESTEP_TIMESIGS:
        errors.append(f"bgm_spec.timesignature '{bgm_ts}' must be one of {sorted(VALID_ACESTEP_TIMESIGS)}")
    bgm_tot = sm.get("bgm_spec", {}).get("total_duration_sec")
    exp_bgm_tot = round(tot_eff - dissolve_overlap_sum, 2)
    if bgm_tot != exp_bgm_tot:
        errors.append(f"bgm_spec.total_duration_sec {bgm_tot} != expected {exp_bgm_tot} (effective sum {round(tot_eff, 2)} - dissolve overlaps {round(dissolve_overlap_sum, 2)})")

    if exp_bgm_tot >= 20.0:
        for sg_str, sdur in shorts_durs.items():
            if not (20.0 <= sdur <= 55.0):
                errors.append(f"shorts_group '{sg_str}' spans {sdur}s (must be 20–55s per yt-shorts)")

    return errors


def validate_scene_json(sc: dict[str, Any], shot: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    sid = sc.get("shot_id", "?")
    if sc.get("frames") != shot["frames"] or sc.get("fps") != 24:
        errors.append(f"{sid}: frames/fps mismatch with shot_manifest")
    exp_w, exp_h = ROUTE_RESOLUTIONS[shot["route"]]
    if (sc.get("width"), sc.get("height")) != (exp_w, exp_h):
        errors.append(f"{sid}: resolution {sc.get('width')}x{sc.get('height')} != {exp_w}x{exp_h}")

    cam = sc.get("camera", {})
    if cam.get("primitive") not in VALID_CAMERA_PRIMITIVES:
        errors.append(f"{sid}: invalid camera primitive '{cam.get('primitive')}'")
    for req_cam in ("end_fov_deg", "orbit_deg"):
        if req_cam not in cam:
            errors.append(f"{sid}: camera missing '{req_cam}'")
    if isinstance(cam.get("lens_mm"), (int, float)) and cam["lens_mm"] > 0:
        exp_fov = float(calc_diag_fov(cam["lens_mm"]))
        if float(cam.get("fov_deg", -1)) != exp_fov:
            errors.append(f"{sid}: camera.fov_deg {cam.get('fov_deg')} != {exp_fov}")
    if cam.get("primitive") == "custom_keyframes":
        ckfs = cam.get("keyframes", [])
        if not ckfs or ckfs[0].get("frame") != 0 or ckfs[-1].get("frame") != sc["frames"] - 1:
            errors.append(f"{sid}: custom_keyframes camera must start at 0 and end at {sc['frames'] - 1}")

    standins = sc.get("standins", [])
    actor_count = sum(1 for st in standins if st.get("role") != "prop")
    emit_pm = bool(sc.get("emit_placement_map"))
    if emit_pm != (actor_count >= 3):
        errors.append(f"{sid}: emit_placement_map={emit_pm} inconsistent with actor_count={actor_count}")
    pm_out = sc.get("outputs", {}).get("placement_map_png")
    if emit_pm and not pm_out:
        errors.append(f"{sid}: emit_placement_map=true requires placement_map_png filename")
    if not emit_pm and pm_out is not None:
        errors.append(f"{sid}: emit_placement_map=false requires placement_map_png=null")

    for st in standins:
        if st.get("role") not in VALID_STANDIN_ROLES:
            errors.append(f"{sid}: invalid role '{st.get('role')}' on {st.get('id')}")
        kfs = st.get("keyframes", [])
        if not kfs or kfs[0].get("frame") != 0 or kfs[-1].get("frame") != sc["frames"] - 1:
            errors.append(f"{sid}: standin {st.get('id')} keyframes must start at 0 and end at {sc['frames'] - 1}")
        for kf in kfs:
            if kf["pos"][1] < kf["size"][1] / 2.0 - 1e-3:
                errors.append(f"{sid}: standin {st.get('id')} sinks below floor y=0 at frame {kf.get('frame')}")

    for kf_idx, label in ((0, "start"), (-1, "end")):
        boxes = [(b["id"], b["center"], b["size"]) for b in sc.get("environment_boxes", [])]
        for st in standins:
            if st.get("keyframes"):
                kf = st["keyframes"][kf_idx]
                boxes.append((st["id"], kf["pos"], kf["size"]))
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                id1, c1, s1 = boxes[i]
                id2, c2, s2 = boxes[j]
                gaps = [abs(c1[k] - c2[k]) - 0.5 * (s1[k] + s2[k]) for k in range(3)]
                if all(g < 0 for g in gaps):
                    errors.append(f"{sid} ({label}): AABB overlap between {id1} and {id2}")
                elif max(gaps) < 0.15:
                    errors.append(f"{sid} ({label}): clearance < 0.15m between {id1} and {id2} ({max(gaps):.3f}m)")
    return errors


def validate_previs_qc(qc_res: dict[str, Any], expected_round: int, valid_cpp_ids: set[str]) -> list[str]:
    errors: list[str] = []
    rnd = qc_res.get("round")
    if rnd not in (1, 2) or rnd != expected_round:
        errors.append(f"previs_qc.round={rnd} != expected {expected_round}")
    fixes = qc_res.get("fixes", [])
    if bool(qc_res.get("passed")) != (len(fixes) == 0):
        errors.append("previs_qc.passed must equal (len(fixes) == 0)")
    if rnd == 2 and fixes:
        errors.append("Hard max-2-retry cap violated: previs_qc round 2 must have fixes == []")
    for fx in fixes:
        if fx.get("shot_id") not in valid_cpp_ids:
            errors.append(f"previs_qc fix references non-C++ or out-of-Act shot '{fx.get('shot_id')}'")
    return errors


def validate_prompts_act(prompts_data: dict[str, Any], shot_map: dict[str, dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    seen_ids: set[str] = set()
    for s in prompts_data.get("shots", []):
        sid = s.get("shot_id", "?")
        if sid in seen_ids:
            errors.append(f"{sid}: duplicate shot in prompts_act")
        seen_ids.add(sid)
        ms = shot_map.get(sid)
        if not ms:
            errors.append(f"{sid}: not found in shot_manifest.json for this Act")
            continue
        if (
            s.get("frames") != ms["frames"]
            or s.get("fps") != 24
            or s.get("duration_sec") != ms["duration_sec"]
            or s.get("effective_duration_sec") != ms["effective_duration_sec"]
            or s.get("route") != ms["route"]
            or s.get("takes_count") != ms["takes_count"]
            or s.get("context_chain_from") != ms.get("context_chain_from")
        ):
            errors.append(f"{sid}: metadata mismatch with shot_manifest (frames/fps/durations/route/takes/chain)")
        exp_w, exp_h = ROUTE_RESOLUTIONS[ms["route"]]
        if (s.get("width"), s.get("height")) != (exp_w, exp_h):
            errors.append(f"{sid}: resolution {s.get('width')}x{s.get('height')} != {exp_w}x{exp_h}")

        sock = s.get("sockets", {})
        h3 = s.get("h3_prompt", {})
        fin = s.get("finishing_overrides", {})

        if sock.get("ref_image_size") != "match":
            errors.append(f"{sid}: sockets.ref_image_size must be 'match'")
        if float(sock.get("controlnet_guidance_scale", 1.0)) != 1.0:
            errors.append(f"{sid}: sockets.controlnet_guidance_scale must be 1.0")
        sfunc = ms.get("shot_function") or s.get("shot_function") or "standard"
        has_dialogue = bool(ms.get("dialogue"))
        needs_oncamera_lipsync = has_dialogue and sfunc != "insert_hands_feet"
        if needs_oncamera_lipsync and not sock.get("lipsync_dialogue_wav"):
            errors.append(f"{sid}: shot has dialogue but sockets.lipsync_dialogue_wav is null")
        if not needs_oncamera_lipsync and sock.get("lipsync_dialogue_wav") is not None:
            reason = "faceless insert_hands_feet shot" if sfunc == "insert_hands_feet" else "silent shot"
            errors.append(f"{sid}: {reason} must set sockets.lipsync_dialogue_wav=null")

        if h3.get("non_diegetic_music") != "N/A":
            errors.append(f"{sid}: h3_prompt.non_diegetic_music must be 'N/A'")
        if not str(s.get("foley_prompt", "")).strip():
            errors.append(f"{sid}: foley_prompt must be non-empty")
        if fin.get("anime_cadence") is not False:
            errors.append(f"{sid}: finishing_overrides.anime_cadence must be false")
        if fin.get("fastderope_match_exposure") is not True:
            errors.append(f"{sid}: finishing_overrides.fastderope_match_exposure must be true")

        if ms.get("context_chain_from"):
            if sock.get("frame0_guide") is not None or s.get("frame0_prompt") is not None:
                errors.append(f"{sid}: chained shot must set frame0_guide=null and frame0_prompt=null")
        else:
            if not s.get("frame0_prompt") or not sock.get("frame0_guide"):
                errors.append(f"{sid}: non-chained shot must populate frame0_prompt and frame0_guide")

        # Reject forbidden legacy tag syntax, raw #HEX color codes, & banned negative phrases
        blob = json.dumps({"frame0_prompt": s.get("frame0_prompt"), "h3_prompt": h3})
        if "@Image" in blob or "@Video" in blob or "@Audio" in blob:
            errors.append(f"{sid}: contains forbidden @Image/@Video/@Audio tag syntax")
        if re.search(r"#[0-9A-Fa-f]{6}\b", blob):
            errors.append(f"{sid}: raw #HEX code inside frame0_prompt/h3_prompt (translate to plain color words per 07/08)")
        _check_no_banned_negatives(blob, f"{sid}.prompts", errors)

        # Contiguous 0-based active sockets & bidirectional 1-to-1 tag coverage
        img_keys = sorted((k for k in sock if re.fullmatch(r"ref_image_\d+", k)), key=lambda x: int(x.rsplit("_", 1)[1]))
        vid_keys = sorted((k for k in sock if re.fullmatch(r"ref_video_\d+", k)), key=lambda x: int(x.rsplit("_", 1)[1]))
        aud_keys = sorted((k for k in sock if re.fullmatch(r"ref_audio_\d+", k)), key=lambda x: int(x.rsplit("_", 1)[1]))
        if img_keys != [f"ref_image_{i}" for i in range(len(img_keys))] or len(img_keys) > 9:
            errors.append(f"{sid}: non-contiguous or >9 ref_image_* sockets: {img_keys}")
        if vid_keys != [f"ref_video_{i}" for i in range(len(vid_keys))] or len(vid_keys) > 3:
            errors.append(f"{sid}: non-contiguous or >3 ref_video_* sockets: {vid_keys}")
        if aud_keys != [f"ref_audio_{i}" for i in range(len(aud_keys))] or len(aud_keys) > 3:
            errors.append(f"{sid}: non-contiguous or >3 ref_audio_* sockets: {aud_keys}")
        if len(img_keys) + len(vid_keys) > 12:
            errors.append(f"{sid}: total visual refs ({len(img_keys) + len(vid_keys)}) exceeds 12")
        for i in range(len(vid_keys)):
            if f"ref_video_audio_{i}" not in sock:
                errors.append(f"{sid}: missing paired ref_video_audio_{i}")

        h3_text = json.dumps(h3)
        for i in range(len(img_keys)):
            if f"<Picture {i + 1}>" not in h3_text:
                errors.append(f"{sid}: orphan socket ref_image_{i} (missing <Picture {i + 1}>)")
        for i in range(len(vid_keys)):
            if f"<Video {i + 1}>" not in h3_text:
                errors.append(f"{sid}: orphan socket ref_video_{i} (missing <Video {i + 1}>)")
        for i in range(len(aud_keys)):
            if f"<Audio {i + 1}>" not in h3_text:
                errors.append(f"{sid}: orphan socket ref_audio_{i} (missing <Audio {i + 1}>)")
        for n in {int(x) for x in re.findall(r"<Picture (\d+)>", h3_text)}:
            if f"ref_image_{n - 1}" not in sock:
                errors.append(f"{sid}: dangling tag <Picture {n}> without ref_image_{n - 1}")
        for n in {int(x) for x in re.findall(r"<Video (\d+)>", h3_text)}:
            if f"ref_video_{n - 1}" not in sock:
                errors.append(f"{sid}: dangling tag <Video {n}> without ref_video_{n - 1}")
        for n in {int(x) for x in re.findall(r"<Audio (\d+)>", h3_text)}:
            if f"ref_audio_{n - 1}" not in sock:
                errors.append(f"{sid}: dangling tag <Audio {n}> without ref_audio_{n - 1}")

        # Zero Proxy-Box Bleed: `layout_frame0_*` is for Node A FLUX.2 Frame-0 grounding ONLY (never MiniMax H3 ref_image_*)
        for ik in img_keys:
            if "layout_frame0_" in Path(str(sock.get(ik, ""))).name.lower():
                errors.append(f"{sid}: {ik} must NOT bind C++ layout snapshot '{sock[ik]}' (use optional sockets.frame0_layout_ref for Node A only)")
        fl_ref = sock.get("frame0_layout_ref")
        if fl_ref is not None:
            if ms.get("context_chain_from"):
                errors.append(f"{sid}: chained shot must set sockets.frame0_layout_ref=null")
            elif "layout_frame0_" not in Path(str(fl_ref)).name.lower():
                errors.append(f"{sid}: sockets.frame0_layout_ref '{fl_ref}' must point to 03_previs/layout_frame0_{{shot_id}}.png")

        # Face-Ref-Free Insert & Pillow-Shot Lock (`cinematic-scene-craft.md` §3)
        if sfunc == "insert_hands_feet":
            for ik in img_keys:
                i_str = str(sock.get(ik, ""))
                if "_secondary" in Path(i_str).name.lower():
                    errors.append(f"{sid}: insert_hands_feet must NOT bind face-bearing expression sheet '{i_str}' (prevents face-ref poisoning)")
            for vk in vid_keys:
                v_str = str(sock.get(vk, ""))
                if "_sheet_clip1" in v_str or v_str.endswith("_sheet.mp4"):
                    errors.append(f"{sid}: insert_hands_feet must NOT bind face-bearing clip '{v_str}' (prevents face-ref poisoning)")
        elif sfunc == "pillow_shot":
            for rk in img_keys + vid_keys:
                if "CHAR_" in Path(str(sock.get(rk, ""))).name.upper():
                    errors.append(f"{sid}: pillow_shot must NOT bind character reference '{sock[rk]}'")

        # ControlNet / proxy-box bleed rules per previs_mode
        pmode = ms["previs_mode"]
        if pmode == "closeup_acting":
            if sock.get("controlnet_video") is not None or sock.get("use_external_refmod") is not False:
                errors.append(f"{sid}: closeup_acting must set controlnet_video=null and use_external_refmod=false")
        elif pmode == "cpp_layout":
            cn_vid = sock.get("controlnet_video")
            if not cn_vid or sock.get("controlnet_mode") not in VALID_CONTROLNET_MODES:
                errors.append(f"{sid}: cpp_layout requires controlnet_video and controlnet_mode in {sorted(VALID_CONTROLNET_MODES)}")
            if cn_vid and cn_vid in [sock[k] for k in vid_keys] and not sock.get("use_external_refmod"):
                errors.append(f"{sid}: cpp_layout duplicates controlnet_video into ref_video_* without use_external_refmod")
        elif pmode == "cpp_choreo_dump":
            if (
                sock.get("use_external_refmod") is not True
                or not sock.get("controlnet_video")
                or sock.get("controlnet_mode") not in VALID_CONTROLNET_MODES
                or sock.get("ref_video_0") != sock.get("controlnet_video")
            ):
                errors.append(f"{sid}: cpp_choreo_dump must wire C++ blockout into controlnet_video & ref_video_0 with use_external_refmod=true")

        # Native H3 checks (summary prefix, retention markers, zero (Sx), bare [Shot 1], 6 HARD LOCKS, <d> periods)
        if not re.match(r"^\[reference generation(?:\s*\+\s*audio (?:reference|reuse))?\]", str(h3.get("summary", ""))):
            errors.append(f"{sid}: h3_prompt.summary must start with '[reference generation]' (or '[reference generation + audio reference]')")
        ret_txt = str(h3.get("retention_analysis", ""))
        if re.search(r"\(S\d+\)", ret_txt):
            errors.append(f"{sid}: retention_analysis must not contain (Sx) markers")
        if not any(m in ret_txt for m in NATIVE_RETENTION_MARKERS):
            errors.append(f"{sid}: retention_analysis must use native H3 retention markers ({NATIVE_RETENTION_MARKERS})")
        dd = str(h3.get("detailed_description", ""))
        wc = len(dd.split())
        if not (250 <= wc <= 600):
            errors.append(f"{sid}: detailed_description word count {wc} outside hard bounds 250–600")
        elif not (350 <= wc <= 500):
            print(f"[WARN] {sid}: detailed_description word count is {wc} (target sweet spot: 350–500 words).")
        if "[Shot 1] (" in dd or "[Shot 1]" not in dd:
            errors.append(f"{sid}: detailed_description must use bare '[Shot 1]' header")
        elif dd.index("[Shot 1]") < 40:
            errors.append(f"{sid}: missing Painted-CGI style opener before '[Shot 1]'")
        for lock in REQUIRED_HARD_LOCKS:
            if lock not in dd:
                errors.append(f"{sid}: detailed_description missing '{lock}'")
        d_lines = re.findall(r"<d>(.*?)</d>", dd, re.S)
        if sfunc == "insert_hands_feet" and d_lines:
            errors.append(f"{sid}: faceless insert_hands_feet must omit <d>...</d> tags (off-screen voice mixes in post without H3 lip-sync)")
        elif needs_oncamera_lipsync and not d_lines:
            print(f"[WARN] {sid}: shot has dialogue in manifest but no `<d>...</d>` tag found in detailed_description.")
        for d_line in d_lines:
            if not d_line.strip().endswith("."):
                errors.append(f"{sid}: <d> dialogue line must end with '.' -> {d_line!r}")
            for btag in re.findall(r"\[([^\]]+)\]", d_line):
                if btag.strip().lower() in VALID_CHATTERBOX_TURBO_TAGS:
                    errors.append(f"{sid}: strip TTS markup '[{btag}]' from <d> tag inside detailed_description (describe breath visually instead)")

    missing_ids = sorted(set(shot_map.keys()) - seen_ids)
    if missing_ids:
        errors.append(f"prompts_act is missing Act shots: {missing_ids}")
    return errors


def validate_qc_verdict(
    verdict: dict[str, Any],
    expected_shot_ids: list[str],
    *,
    expected_pilot: bool | None = None,
    shot_eff_durs: dict[str, float] | None = None,
) -> list[str]:
    errors: list[str] = []
    rnd = verdict.get("round")
    if rnd not in (1, 2):
        errors.append(f"qc_verdict.round must be 1 or 2, got {rnd}")
    if expected_pilot is not None and bool(verdict.get("pilot_gate_check")) != expected_pilot:
        errors.append(f"qc_verdict.pilot_gate_check={verdict.get('pilot_gate_check')} != expected {expected_pilot}")
    sel_list = verdict.get("selected", [])
    sel_ids = [x["shot_id"] for x in sel_list]
    ret_ids = [x["shot_id"] for x in verdict.get("retry_shots", [])]
    if set(sel_ids) & set(ret_ids):
        errors.append(f"Shots appear in both selected and retry_shots: {set(sel_ids) & set(ret_ids)}")
    if set(sel_ids) | set(ret_ids) != set(expected_shot_ids):
        errors.append("Selected + retry_shots do not match exact in-scope shot IDs")
    expected_sel_order = [sid for sid in expected_shot_ids if sid in set(sel_ids)]
    if sel_ids != expected_sel_order:
        errors.append(f"selected order {sel_ids} does not follow shot_manifest order {expected_sel_order}")
    if verdict.get("all_passed") != (len(ret_ids) == 0):
        errors.append("all_passed must equal (len(retry_shots) == 0)")
    if rnd == 2 and ret_ids:
        errors.append("Hard max-2-retry cap violated: round == 2 must have retry_shots == []")
    for item in sel_list:
        sid = item["shot_id"]
        segs = item.get("segments", [])
        if not segs:
            errors.append(f"{sid}: selected entry has empty segments")
            continue
        seg_sum = 0.0
        for seg in segs:
            if not (0.0 <= seg["in_sec"] < seg["out_sec"]):
                errors.append(f"{sid}: invalid segment bounds [{seg['in_sec']}, {seg['out_sec']}]")
            seg_sum += seg["out_sec"] - seg["in_sec"]
        if shot_eff_durs and sid in shot_eff_durs:
            if abs(seg_sum - shot_eff_durs[sid]) > 0.35:
                errors.append(f"{sid}: segment sum {seg_sum:.2f}s differs >0.35s from effective_duration_sec {shot_eff_durs[sid]}")
    return errors


def validate_edit_plan_and_package(
    ep: dict[str, Any],
    ytp: dict[str, Any],
    expected_shot_order: list[str] | None = None,
    pdir: Path | None = None,
) -> list[str]:
    errors: list[str] = []
    am = ep.get("audio_mastering", {})
    if am.get("discard_video_audio") is not True:
        errors.append("edit_plan.audio_mastering.discard_video_audio must be true")
    if am.get("sample_rate_hz") != 48000 or am.get("channels") != 2:
        errors.append("edit_plan.audio_mastering must be 48000 Hz stereo (2 ch)")
    if am.get("dialogue_hpf_hz") != 80 or am.get("dialogue_target_lufs") != -16.0:
        errors.append("edit_plan dialogue stem must use 80 Hz HPF and -16.0 LUFS")
    foley_db = am.get("foley_gain_db")
    if not isinstance(foley_db, (int, float)) or not (-10.0 <= float(foley_db) <= -6.0):
        errors.append(f"edit_plan.audio_mastering.foley_gain_db ({foley_db}) must be in -10.0..-6.0 dB")
    if am.get("final_target_lufs") != -14.0 or am.get("true_peak_dbtp") != -1.0:
        errors.append("edit_plan master must target -14.0 LUFS and -1.0 dBTP")
    if pdir is not None and am.get("bgm_wav"):
        if not (pdir / am["bgm_wav"]).exists() and not (STUDIO_ROOT / am["bgm_wav"]).exists():
            errors.append(f"edit_plan.audio_mastering.bgm_wav missing on disk: {am['bgm_wav']}")

    amb_db = am.get("ambience_gain_db")
    if amb_db is not None and (not isinstance(amb_db, (int, float)) or not (-30.0 <= float(amb_db) <= -20.0)):
        errors.append(f"edit_plan.audio_mastering.ambience_gain_db ({amb_db}) must be in -30.0..-20.0 dB")
    if pdir is not None:
        for loc_k, amb_rel in (am.get("ambience_map") or {}).items():
            if amb_rel and not (pdir / amb_rel).exists() and not (STUDIO_ROOT / amb_rel).exists():
                errors.append(f"edit_plan.audio_mastering.ambience_map[{loc_k}] missing on disk: {amb_rel}")

    cur = 0.0
    prev_dissolve_overlap = 0.0
    tl_list = ep.get("timeline", [])
    tl_ids: list[str] = []
    for idx_t, item in enumerate(tl_list):
        sid = item.get("shot_id", "?")
        tl_ids.append(sid)
        exp_start = round(max(0.0, cur - prev_dissolve_overlap), 3)
        if round(item.get("global_start_sec", -1), 3) != exp_start:
            errors.append(f"{sid}: non-contiguous global_start_sec {item.get('global_start_sec')} != {exp_start}")
        if item.get("room_acoustic") is not None and item.get("room_acoustic") not in VALID_ROOM_ACOUSTICS:
            errors.append(f"{sid}: invalid room_acoustic '{item.get('room_acoustic')}'")
        segs = item.get("video_segments", [])
        if not segs:
            errors.append(f"{sid}: empty video_segments")
            continue
        if item.get("audio_trim_in_sec") != segs[0].get("in_sec"):
            errors.append(f"{sid}: audio_trim_in_sec must match video_segments[0].in_sec")
        seg_len = round(sum(seg["out_sec"] - seg["in_sec"] for seg in segs), 3)
        if round(item.get("global_end_sec", 0) - item.get("global_start_sec", 0), 3) != seg_len:
            errors.append(f"{sid}: global span does not equal sum of video_segments ({seg_len})")
        if pdir is not None:
            for seg in segs:
                if not (pdir / seg["file"]).exists():
                    errors.append(f"{sid}: missing video segment on disk: {seg['file']}")
            for key in ("dialogue_wav", "foley_wav"):
                if item.get(key) and not (pdir / item[key]).exists():
                    errors.append(f"{sid}: missing {key} on disk: {item[key]}")
        tr_out = item.get("transition_out")
        prev_dissolve_overlap = 0.0
        if tr_out is not None:
            tr_t = tr_out.get("type")
            tr_d = float(tr_out.get("duration_sec", 0.0))
            if tr_t not in VALID_TRANSITION_TYPES:
                errors.append(f"{sid}: invalid transition_out.type '{tr_t}'")
            elif tr_t == "hard_cut" and tr_d != 0.0:
                errors.append(f"{sid}: hard_cut transition_out.duration_sec must be 0.0")
            elif tr_t in ("amber_flash", "dip_black") and not (0.15 <= tr_d <= 0.80):
                errors.append(f"{sid}: {tr_t} transition_out.duration_sec {tr_d} outside 0.15..0.80s")
            elif tr_t == "dissolve":
                if idx_t == len(tl_list) - 1:
                    errors.append(f"{sid}: final timeline item cannot dissolve out")
                elif not (0.25 <= tr_d <= 0.60):
                    errors.append(f"{sid}: dissolve duration_sec {tr_d} outside 0.25..0.60s")
                else:
                    prev_dissolve_overlap = tr_d
        cur = item["global_end_sec"]
    if expected_shot_order is not None and tl_ids != expected_shot_order:
        errors.append(f"edit_plan.timeline shot order {tl_ids} != shot_manifest order {expected_shot_order}")

    tot = ep.get("total_duration_sec", -1)
    if round(cur, 2) != round(tot, 2):
        errors.append(f"edit_plan.total_duration_sec {tot} != timeline sum {round(cur, 2)}")

    for pd in ep.get("punchline_drops", []):
        if not (0.0 <= pd["start_sec"] < pd["end_sec"] <= tot):
            errors.append(f"punchline_drop out of range: {pd}")
    for imp in ep.get("impact_frames", []):
        if imp.get("duration_sec", 0) <= 0 or not (0.0 <= imp["time_sec"] and imp["time_sec"] + imp["duration_sec"] <= tot):
            errors.append(f"impact_frame out of range: {imp}")
    for mf in ep.get("muffle_events", []):
        if not (0.0 <= mf["start_sec"] < mf["end_sec"] <= tot):
            errors.append(f"muffle_event out of range: {mf}")
        lp = mf.get("lowpass_hz", 420)
        if not isinstance(lp, (int, float)) or not (200 <= float(lp) <= 1200):
            errors.append(f"muffle_event lowpass_hz {lp} outside 200..1200 Hz")

    ff = ep.get("film_finish")
    if isinstance(ff, dict):
        ht = ff.get("halation_threshold", 0.75)
        hs = ff.get("halation_strength", 0.65)
        gs = ff.get("grain_strength", 4)
        if not isinstance(ht, (int, float)) or not (0.50 <= float(ht) <= 0.95):
            errors.append(f"edit_plan.film_finish.halation_threshold ({ht}) must be in 0.50..0.95 (protects shadow depth)")
        if not isinstance(hs, (int, float)) or not (0.0 <= float(hs) <= 1.5):
            errors.append(f"edit_plan.film_finish.halation_strength ({hs}) must be in 0.0..1.5")
        if not isinstance(gs, (int, float)) or not (0.0 <= float(gs) <= 12.0):
            errors.append(f"edit_plan.film_finish.grain_strength ({gs}) must be in 0..12")

    for sh in ytp.get("shorts", []):
        dur = sh["end_sec"] - sh["start_sec"]
        if not (20.0 <= dur <= 55.0):
            errors.append(f"{sh.get('short_id')}: duration {dur:.2f}s outside 20–55s window")
        if not (sh["start_sec"] < sh["loop_point_sec"] <= sh["end_sec"]):
            errors.append(f"{sh.get('short_id')}: loop_point_sec outside (start_sec, end_sec]")
        if sh.get("crop_focus") not in VALID_CROP_FOCUS:
            errors.append(f"{sh.get('short_id')}: crop_focus '{sh.get('crop_focus')}' not in {sorted(VALID_CROP_FOCUS)}")
        if tot >= 20.0 and (sh["start_sec"] < 0.0 or sh["end_sec"] > tot):
            errors.append(f"{sh.get('short_id')}: timecodes [{sh['start_sec']}, {sh['end_sec']}] exceed total_duration_sec {tot}")
    thumb_p = ytp.get("thumbnail", {}).get("frame0_prompt", "")
    if thumb_p:
        _check_no_banned_negatives(thumb_p, "youtube_package.thumbnail.frame0_prompt", errors)
    return errors


# ==============================================================================
# 8. CLI Command Handlers
# ==============================================================================
def cmd_init(args: argparse.Namespace) -> None:
    pdir = project_dir(args.slug)
    if (pdir / "state.json").exists() and not args.force:
        raise FileExistsError(
            f"Project '{args.slug}' already exists ({pdir / 'state.json'}). Pass `--force` to re-initialize."
        )
    for sub in ("01_bible", "02_assets", "03_previs", "04_renders/audio", "05_final_cut"):
        (pdir / sub).mkdir(parents=True, exist_ok=True)

    state = {
        "project_slug": args.slug,
        "genre": args.genre,
        "route_policy": args.route,
        "idea": args.idea,
        "target_duration_min": args.duration_min,
        "pilot_approved": False,
        "stage": "initialized",
        "acts_completed": [],
        "created_at": utc_now(),
        "updated_at": utc_now(),
    }
    save_state(pdir, state)
    log_decision(pdir, "project_init", {"genre": args.genre, "route_policy": args.route, "force": bool(args.force)})

    if args.ref_video:
        ref_path = Path(args.ref_video).expanduser().resolve()
        if not ref_path.exists():
            raise FileNotFoundError(f"Reference video not found: {ref_path}")
        if not VENV_REA_VIDEO.exists() and not args.dry_run:
            raise FileNotFoundError(f"rea-video not installed at {VENV_REA_VIDEO}")
        out_ref = pdir / "01_bible" / "ref_analysis"
        out_ref.mkdir(parents=True, exist_ok=True)
        # Strictly read-only `decompose --lang en` per AGENTS.md
        run_cmd([str(VENV_REA_VIDEO), "decompose", str(ref_path), "-o", str(out_ref), "--lang", "en"], dry_run=args.dry_run)

    pack_path = build_neon_prompt_1_bible(pdir, state)
    print(f"\n[OK] Project '{args.slug}' initialized.")
    print(f"[NEXT] 1. Open Web Gemini 4 Neon (high) and paste: {pack_path.relative_to(STUDIO_ROOT)}")
    print(f"[NEXT] 2. Save Web Neon's reply to: projects/{args.slug}/01_bible/master_bible.md")
    print(f"[NEXT] 3. Run: .venv/bin/python3 run_studio.py manifest {args.slug}")


def cmd_manifest(args: argparse.Namespace) -> None:
    pdir = project_dir(args.slug)
    state = load_state(pdir)
    bible_path = pdir / "01_bible" / "master_bible.md"
    if not bible_path.exists():
        raise FileNotFoundError(f"Missing {bible_path}. Paste Web Neon's reply there first.")

    print("[STEP 1/4] Running 0-token local YouTube hook & title gates...")
    yt_report = run_local_youtube_gates(pdir)
    print(f"          Scored {len(yt_report['hooks'])} hook(s), linted {len(yt_report['titles'])} title(s).")

    if not args.skip_agy:
        print("[STEP 2/4] Running Subagent 01 (`01-manifest-builder.md`, gemini-helium-high)...")
        run_agy_subagent(
            "01-manifest-builder.md",
            f"Build `projects/{args.slug}/01_bible/shot_manifest.json` and "
            f"`projects/{args.slug}/02_assets/asset_manifest.json` from `projects/{args.slug}/01_bible/master_bible.md` "
            f"and `projects/{args.slug}/state.json`.",
            pdir,
            dry_run=args.dry_run,
        )
    if args.dry_run:
        return

    print("[STEP 3/4] Validating shot_manifest.json & asset_manifest.json...")
    sm = read_json(pdir / "01_bible" / "shot_manifest.json")
    am = read_json(pdir / "02_assets" / "asset_manifest.json")
    errs = validate_manifests(sm, am, state["route_policy"])
    if errs:
        print("[FAIL] Manifest validation errors:")
        for e in errs:
            print("  -", e)
        raise SystemExit(1)
    print("[OK] Manifests passed all deterministic invariants.")

    for act in range(1, int(sm["total_acts"]) + 1):
        (pdir / "04_renders" / f"act_{act:02d}" / "nodeA_out").mkdir(parents=True, exist_ok=True)
        (pdir / "04_renders" / f"act_{act:02d}" / "nodeB_out").mkdir(parents=True, exist_ok=True)

    print("[STEP 4/4] Scaffolding `.story/` mirror & running canonical `story check --strict --json`...")
    story_dir = scaffold_story_mirror(pdir, sm, am)
    story_res = run_story_check(pdir, story_dir)
    yt_report["story_check"] = story_res
    write_json(pdir / "01_bible" / "local_gates_report.json", yt_report)

    act1_pack = build_neon_prompt_2_act(pdir, 1)
    state["stage"] = "manifest_ready"
    state["total_acts"] = int(sm["total_acts"])
    save_state(pdir, state)
    print(f"\n[OK] Manifest stage complete ({len(sm['shots'])} shots across {sm['total_acts']} Acts).")
    print(f"[NEXT] 1. Generate Stage-1 assets (`assets {args.slug} --node A`) or drop Google Flow PNGs in `02_assets/`.")
    print(f"[NEXT] 2. Paste `{act1_pack.relative_to(STUDIO_ROOT)}` into Web Neon -> save `01_bible/act_01_notes.md`.")


def cmd_neon_act(args: argparse.Namespace) -> None:
    pdir = project_dir(args.slug)
    out = build_neon_prompt_2_act(pdir, args.act)
    print(f"[OK] Exported Act {args.act:02d} Web Neon pack: {out.relative_to(STUDIO_ROOT)}")


def cmd_assets(args: argparse.Namespace) -> None:
    pdir = project_dir(args.slug)
    am = read_json(pdir / "02_assets" / "asset_manifest.json")
    node_req = args.node.upper()
    is_failover = bool(node_req == "B" and args.failover_to_a)
    node_exec = "A" if (node_req == "A" or is_failover) else "B"
    if is_failover:
        log_decision(pdir, "kaggle_failover", {"stage": "assets_nodeB", "routed_to": "nodeA"})

    skipped_user_supplied: list[str] = []
    for bucket in ("characters", "locations", "props", "scale_refs"):
        for item in (am.get(bucket) or []):
            if isinstance(item, dict) and item.get("user_supplied_file") and item.get("id"):
                skipped_user_supplied.append(item["id"])
    if am.get("crowd_sheet") and am["crowd_sheet"].get("user_supplied_file"):
        skipped_user_supplied.append(am["crowd_sheet"]["id"])

    job_path = pdir / "02_assets" / f"job_assets_node{node_req}.json"
    write_json(
        job_path,
        {
            "project_slug": args.slug,
            "stage": f"assets_node{node_req}",
            "skip_user_supplied_ids": skipped_user_supplied,
            "asset_manifest": am,
        },
    )
    kernel_dir = KAGGLE_TEMPLATES_DIR / ("nodeA_prep" if node_req == "A" else "nodeB_video")
    for flag, action in ((args.push, "push"), (args.poll, "poll"), (args.pull, "pull")):
        if flag:
            if action == "push" and not getattr(args, "no_stage_dataset", False):
                stage_and_push_kaggle_job_dataset(
                    node_exec, pdir, stage_kind=f"assets_node{node_req}", job_path=job_path, dry_run=args.dry_run
                )
            dispatch_kaggle_kernel(
                node_exec, kernel_dir, action=action, out_dir=pdir / "02_assets",
                failover_to_a=is_failover, dry_run=args.dry_run,
            )
    if not (args.push or args.poll or args.pull):
        print(f"[OK] Wrote Stage-1 asset job manifest: {job_path.relative_to(STUDIO_ROOT)} (pass --push/--poll/--pull to dispatch).")


def compile_cpp_rasterizer(dry_run: bool = False) -> Path:
    src = CPP_DIR / "rasterizer.cpp"
    hdr = CPP_DIR / "camera_presets.h"
    exe = CPP_DIR / "rasterizer"
    if not src.exists() and not dry_run:
        raise FileNotFoundError(f"Missing C++20 rasterizer source: {src} (arrives in Drop 2A)")
    src_mtime = src.stat().st_mtime if src.exists() else 0.0
    hdr_mtime = hdr.stat().st_mtime if hdr.exists() else 0.0
    needs_build = dry_run or (not exe.exists()) or (max(src_mtime, hdr_mtime) > exe.stat().st_mtime)
    if needs_build:
        run_cmd(["g++", "-std=c++20", "-O3", "-fopenmp", str(src), "-o", str(exe)], dry_run=dry_run)
    return exe


def cmd_previs(args: argparse.Namespace) -> None:
    pdir = project_dir(args.slug)
    sm = read_json(pdir / "01_bible" / "shot_manifest.json")
    cpp_shots = [s for s in sm["shots"] if s["act"] == args.act and s["previs_mode"] in ("cpp_layout", "cpp_choreo_dump")]
    if not cpp_shots:
        print(f"[OK] Act {args.act:02d} has 0 C++-tagged shots (`closeup_acting` only). Previs skipped.")
        return

    exe = compile_cpp_rasterizer(dry_run=args.dry_run)
    shot_map = {s["shot_id"]: s for s in cpp_shots}
    qc_path = pdir / "03_previs" / f"previs_qc_act_{args.act:02d}.json"

    for rnd in (1, 2):
        target_ids = list(shot_map.keys())
        if rnd == 2 and qc_path.exists():
            target_ids = [f["shot_id"] for f in read_json(qc_path).get("fixes", []) if f["shot_id"] in shot_map]
            if not target_ids:
                print(f"[OK] No remaining previs fixes for Act {args.act:02d}.")
                return

        print(f"[PREVIS Act {args.act:02d} — Round {rnd}/2] Running 02-cpp-previs-lead.md on {target_ids}...")
        extra = f"RETRY ROUND 2: patch ONLY flagged shots using `{qc_path.relative_to(STUDIO_ROOT)}`." if rnd == 2 else ""
        run_agy_subagent(
            "02-cpp-previs-lead.md",
            f"Generate `projects/{args.slug}/03_previs/scene_{{shot_id}}.json` for Act {args.act} shots: {target_ids}. {extra}",
            pdir,
            dry_run=args.dry_run,
        )
        if not args.dry_run:
            for sid in target_ids:
                sc_path = pdir / "03_previs" / f"scene_{sid}.json"
                if not sc_path.exists():
                    raise FileNotFoundError(f"Subagent 02 did not write expected scene file: {sc_path}")
                errs = validate_scene_json(read_json(sc_path), shot_map[sid])
                if errs:
                    raise RuntimeError(f"Scene JSON validation failed for {sid}: {errs}")
                run_cmd([str(exe), str(sc_path), str(pdir / "03_previs")], dry_run=args.dry_run)

        print(f"[PREVIS Act {args.act:02d} — Round {rnd}/2] Running 04-qc-and-editor.md (--qc-mode previs)...")
        run_agy_subagent(
            "04-qc-and-editor.md",
            f"Run Mode A (`--qc-mode previs`, round {rnd}) for project `{args.slug}`, Act {args.act}. "
            f"Write `projects/{args.slug}/03_previs/previs_qc_act_{args.act:02d}.json`.",
            pdir,
            dry_run=args.dry_run,
        )
        if args.dry_run:
            return
        qc_res = read_json(qc_path)
        qc_errs = validate_previs_qc(qc_res, rnd, set(shot_map.keys()))
        if qc_errs:
            raise RuntimeError(f"previs_qc_act_{args.act:02d}.json validation errors: {qc_errs}")
        if qc_res.get("passed"):
            print(f"[OK] Act {args.act:02d} C++20 previs passed QC on Round {rnd}.")
            return
        if rnd == 2:
            print(f"[WARN] Act {args.act:02d} previs reached max-2-retry cap; continuing with manual_review_notes.")
            return


def cmd_compile(args: argparse.Namespace) -> None:
    pdir = project_dir(args.slug)
    notes_path = pdir / "01_bible" / f"act_{args.act:02d}_notes.md"
    if not notes_path.exists():
        raise FileNotFoundError(f"Missing {notes_path}. Run Web Neon Prompt 2 for Act {args.act:02d} first.")

    if args.patch:
        vp = pdir / "04_renders" / f"act_{args.act:02d}" / "qc_verdict.json"
        if not vp.exists():
            raise FileNotFoundError(f"Cannot run --patch: missing {vp}")
        if not read_json(vp).get("retry_shots"):
            print(f"[OK] No retry_shots in {vp.name}; skipping xhigh patch compile.")
            return

    sm = read_json(pdir / "01_bible" / "shot_manifest.json")
    shot_map = {s["shot_id"]: s for s in sm["shots"] if s["act"] == args.act}
    missing_previs = [
        sid for sid, s in shot_map.items()
        if s["previs_mode"] in ("cpp_layout", "cpp_choreo_dump")
        and not (pdir / "03_previs" / f"contact_sheet_{sid}.png").exists()
    ]
    if missing_previs:
        print(f"[WARN] C++20 previs contact sheets missing for {missing_previs}. Run `previs --act {args.act}` first for best screen-coordinate accuracy.")

    mode_msg = (
        f"PATCH MODE: update ONLY `retry_shots` listed in `projects/{args.slug}/04_renders/act_{args.act:02d}/qc_verdict.json`."
        if args.patch
        else f"Compile all Act {args.act} shots into `projects/{args.slug}/01_bible/prompts_act_{args.act:02d}.json`."
    )
    run_agy_subagent("03-h3-prompt-compiler.md", f"Project `{args.slug}`, Act {args.act}. {mode_msg}", pdir, dry_run=args.dry_run)
    if args.dry_run:
        return

    prompts_data = read_json(pdir / "01_bible" / f"prompts_act_{args.act:02d}.json")
    errs = validate_prompts_act(prompts_data, shot_map)
    if errs:
        print("[FAIL] Compiled prompts validation errors:")
        for e in errs:
            print("  -", e)
        raise SystemExit(1)
    print(f"[OK] Act {args.act:02d} prompts compiled and passed all H3/socket checks.")


def cmd_render(args: argparse.Namespace) -> None:
    pdir = project_dir(args.slug)
    state = load_state(pdir)
    sm = read_json(pdir / "01_bible" / "shot_manifest.json")

    if args.stage == "audio":
        foley_prompts: dict[str, str] = {}
        approved_videos: dict[str, list[dict[str, Any]]] = {}
        for act in range(1, int(sm["total_acts"]) + 1):
            pp = pdir / "01_bible" / f"prompts_act_{act:02d}.json"
            if pp.exists():
                for ps in read_json(pp).get("shots", []):
                    foley_prompts[ps["shot_id"]] = ps.get("foley_prompt", "")
            vp = pdir / "04_renders" / f"act_{act:02d}" / "qc_verdict.json"
            if vp.exists():
                v = read_json(vp)
                if v.get("all_passed") and not v.get("pilot_gate_check"):
                    for sel in v.get("selected", []):
                        approved_videos[sel["shot_id"]] = sel.get("segments", [])
        if args.push and len(approved_videos) < len(sm["shots"]) and not args.dry_run:
            print(f"[WARN] Only {len(approved_videos)}/{len(sm['shots'])} shots have finalized QC renders for HunyuanVideo-Foley.")

        am_path = pdir / "02_assets" / "asset_manifest.json"
        ambience_specs: dict[str, str] = {}
        if am_path.exists():
            am_data = read_json(am_path)
            used_locs = {s["location_id"] for s in sm.get("shots", [])}
            for loc in am_data.get("locations", []):
                lid = loc["id"]
                if lid in used_locs and str(loc.get("ambience_prompt", "")).strip():
                    ambience_specs[lid] = str(loc["ambience_prompt"]).strip()

        bgm_norm = dict(sm["bgm_spec"])
        if not bgm_norm.get("prompt") and bgm_norm.get("mood"):
            bgm_norm["prompt"] = bgm_norm["mood"]
        if not bgm_norm.get("keyscale") and bgm_norm.get("key"):
            bgm_norm["keyscale"] = bgm_norm["key"]

        job_payload = {
            "project_slug": args.slug,
            "stage": "audio",
            "bgm_spec": bgm_norm,
            "shot_ids": [s["shot_id"] for s in sm["shots"]],
            "foley_prompts": foley_prompts,
            "approved_videos": approved_videos,
            "ambience_specs": ambience_specs,
        }
        job_path = pdir / "04_renders" / "audio" / "job_audio.json"
        write_json(job_path, job_payload)
        kernel_dir = KAGGLE_TEMPLATES_DIR / "nodeA_audio"
        out_dir = pdir / "04_renders" / "audio"
        for flag, action in ((args.push, "push"), (args.poll, "poll"), (args.pull, "pull")):
            if flag:
                if action == "push" and not getattr(args, "no_stage_dataset", False):
                    stage_and_push_kaggle_job_dataset(
                        "A", pdir, stage_kind="audio", job_path=job_path, dry_run=args.dry_run
                    )
                dispatch_kaggle_kernel("A", kernel_dir, action=action, out_dir=out_dir, dry_run=args.dry_run)
        if not (args.push or args.poll or args.pull):
            print(f"[OK] Wrote full-film Phase-4 audio job manifest: {job_path.relative_to(STUDIO_ROOT)}")
        return

    if args.act is None:
        raise ValueError(f"--act is required for --stage {args.stage}")

    act_dir = pdir / "04_renders" / f"act_{args.act:02d}"
    act_dir.mkdir(parents=True, exist_ok=True)

    # Enforce Act-1 2-Shot Pilot Gate before full Act-1 Node B render
    if args.stage == "nodeB" and args.act == 1 and not state.get("pilot_approved") and not args.pilot:
        raise RuntimeError(
            "Act-1 10-Second (2-Shot) Pilot Gate is active! Run with `--pilot` first, inspect the 2 shots via `qc --act 1 --pilot`, "
            f"and run `approve-pilot {args.slug}` before full Act-1 Node B rendering."
        )

    prompts_path = pdir / "01_bible" / f"prompts_act_{args.act:02d}.json"
    if not prompts_path.exists():
        raise FileNotFoundError(f"Missing compiled prompts: {prompts_path}. Run `compile {args.slug} --act {args.act}` first.")
    shots = read_json(prompts_path).get("shots", [])
    if args.pilot:
        shots = shots[:2]
    if args.retry_only:
        verdict = read_json(act_dir / "qc_verdict.json")
        retry_ids = {r["shot_id"] for r in verdict.get("retry_shots", [])}
        shots = [s for s in shots if s["shot_id"] in retry_ids]
    if not shots:
        raise ValueError(f"No shots selected for Act {args.act:02d} {args.stage} job (check prompts or retry_shots).")

    if args.stage == "nodeB" and args.push and not args.dry_run:
        node_a_out = act_dir / "nodeA_out"
        if not node_a_out.exists() or not any(node_a_out.iterdir()):
            print(f"[WARN] {node_a_out.relative_to(STUDIO_ROOT)} is empty — run `--stage nodeA --push/--pull` before Node B.")

    is_failover = bool(args.stage == "nodeB" and args.failover_to_a)
    node = "A" if (args.stage == "nodeA" or is_failover) else "B"
    if is_failover:
        log_decision(pdir, "kaggle_failover", {"act": args.act, "stage": "nodeB", "routed_to": "nodeA"})

    job_payload = {
        "project_slug": args.slug,
        "act": args.act,
        "route_policy": state["route_policy"],
        "stage": args.stage,
        "pilot": bool(args.pilot),
        "retry_only": bool(args.retry_only),
        "shot_ids": [s["shot_id"] for s in shots],
    }
    job_path = act_dir / f"job_{args.stage}.json"
    write_json(job_path, job_payload)

    kernel_dir = KAGGLE_TEMPLATES_DIR / ("nodeA_prep" if args.stage == "nodeA" else "nodeB_video")
    out_dir = act_dir / ("nodeA_out" if args.stage == "nodeA" else "nodeB_out")
    for flag, action in ((args.push, "push"), (args.poll, "poll"), (args.pull, "pull")):
        if flag:
            if action == "push" and not getattr(args, "no_stage_dataset", False):
                stage_and_push_kaggle_job_dataset(
                    node, pdir, stage_kind=args.stage, job_path=job_path, act=args.act, dry_run=args.dry_run
                )
            dispatch_kaggle_kernel(
                node, kernel_dir, action=action, out_dir=out_dir,
                failover_to_a=is_failover, dry_run=args.dry_run,
            )
    if not (args.push or args.poll or args.pull):
        print(f"[OK] Wrote Kaggle job manifest: {job_path.relative_to(STUDIO_ROOT)} (pass --push/--poll/--pull to dispatch).")


def cmd_qc(args: argparse.Namespace) -> None:
    pdir = project_dir(args.slug)
    state = load_state(pdir)
    sm = read_json(pdir / "01_bible" / "shot_manifest.json")
    act_shot_objs = [s for s in sm["shots"] if s["act"] == args.act]
    act_shots = [s["shot_id"] for s in act_shot_objs]
    shot_eff_durs = {s["shot_id"]: float(s["effective_duration_sec"]) for s in act_shot_objs}
    pilot_mode = bool(args.pilot or (args.act == 1 and not state.get("pilot_approved")))
    expected_ids = act_shots[:2] if pilot_mode else act_shots

    verdict_path = pdir / "04_renders" / f"act_{args.act:02d}" / "qc_verdict.json"
    rnd = 1
    if verdict_path.exists():
        prev = read_json(verdict_path)
        if bool(prev.get("pilot_gate_check")) == pilot_mode and not prev.get("all_passed"):
            rnd = 2

    run_agy_subagent(
        "04-qc-and-editor.md",
        f"Run Mode B (`--qc-mode renders`, round {rnd}, pilot_gate_check={str(pilot_mode).lower()}) for project `{args.slug}`, "
        f"Act {args.act}. Write `projects/{args.slug}/04_renders/act_{args.act:02d}/qc_verdict.json`.",
        pdir,
        dry_run=args.dry_run,
    )
    if args.dry_run:
        return
    verdict = read_json(verdict_path)
    errs = validate_qc_verdict(verdict, expected_ids, expected_pilot=pilot_mode, shot_eff_durs=shot_eff_durs)
    if errs:
        raise RuntimeError(f"qc_verdict.json validation errors: {errs}")

    if verdict["all_passed"]:
        if pilot_mode:
            print(f"[OK] Pilot Gate QC passed! Review the 2 renders and run: run_studio.py approve-pilot {args.slug}")
        else:
            if args.act not in state.get("acts_completed", []):
                state.setdefault("acts_completed", []).append(args.act)
                state["acts_completed"].sort()
                save_state(pdir, state)
            print(f"[OK] Act {args.act:02d} QC approved! ({len(verdict['selected'])} shots locked).")
    else:
        escalate = any(r.get("escalate_xhigh") for r in verdict["retry_shots"])
        log_decision(
            pdir,
            "qc_retry_scheduled",
            {"act": args.act, "round": rnd, "escalate_xhigh": escalate, "shots": [r["shot_id"] for r in verdict["retry_shots"]]},
        )
        pilot_flag = " --pilot" if pilot_mode else ""
        if escalate:
            print("[ESCALATE] Prompt issue detected — running 03-h3-prompt-compiler.md (`xhigh`) in patch mode...")
            prompts_path = pdir / "01_bible" / f"prompts_act_{args.act:02d}.json"
            before_f0 = {s["shot_id"]: s.get("frame0_prompt") for s in read_json(prompts_path).get("shots", [])} if prompts_path.exists() else {}
            run_agy_subagent(
                "03-h3-prompt-compiler.md",
                f"PATCH MODE for `{args.slug}`, Act {args.act}. Fix ONLY `retry_shots` in `qc_verdict.json`.",
                pdir,
                dry_run=args.dry_run,
            )
            prompts_data = read_json(prompts_path)
            p_errs = validate_prompts_act(prompts_data, {s["shot_id"]: s for s in act_shot_objs})
            if p_errs:
                raise RuntimeError(f"Escalated xhigh prompt patch validation failed: {p_errs}")
            after_f0 = {s["shot_id"]: s.get("frame0_prompt") for s in prompts_data.get("shots", [])}
            f0_changed = [sid for sid, val in after_f0.items() if before_f0.get(sid) != val]
            print("[OK] Escalated xhigh prompt patch validated cleanly.")
            if f0_changed:
                print(
                    f"[NEXT] Frame-0 prompt updated for {f0_changed} — re-run Node A FIRST: "
                    f"run_studio.py render {args.slug} --act {args.act} --stage nodeA{pilot_flag} --retry-only --push"
                )
        print(f"[NEXT] Re-render failed shots on Node B: run_studio.py render {args.slug} --act {args.act} --stage nodeB{pilot_flag} --retry-only --push")


def cmd_approve_pilot(args: argparse.Namespace) -> None:
    pdir = project_dir(args.slug)
    state = load_state(pdir)
    state["pilot_approved"] = True
    save_state(pdir, state)
    log_decision(pdir, "pilot_approved", {"act": 1})
    print(f"[OK] Act-1 2-Shot Pilot Gate approved for '{args.slug}'. Full Act-1 Node B rendering unlocked.")


def cmd_finalize(args: argparse.Namespace) -> None:
    pdir = project_dir(args.slug)
    state = load_state(pdir)
    sm = read_json(pdir / "01_bible" / "shot_manifest.json")
    total_acts = int(sm["total_acts"])
    expected_shot_order = [s["shot_id"] for s in sm["shots"]]

    for act in range(1, total_acts + 1):
        vp = pdir / "04_renders" / f"act_{act:02d}" / "qc_verdict.json"
        if not vp.exists():
            raise RuntimeError(f"Cannot finalize: missing {vp}")
        v = read_json(vp)
        if not v.get("all_passed") or v.get("pilot_gate_check"):
            raise RuntimeError(
                f"Cannot finalize: Act {act:02d} qc_verdict.json is not finalized "
                f"(all_passed={v.get('all_passed')}, pilot_gate_check={v.get('pilot_gate_check')})"
            )

    if not args.skip_agy:
        run_agy_subagent(
            "05-schema-glue.md",
            f"Assemble `projects/{args.slug}/05_final_cut/edit_plan.json` and "
            f"`projects/{args.slug}/05_final_cut/youtube_package.json` for project `{args.slug}`.",
            pdir,
            dry_run=args.dry_run,
        )
    if args.dry_run:
        return

    ep_path = pdir / "05_final_cut" / "edit_plan.json"
    ytp_path = pdir / "05_final_cut" / "youtube_package.json"
    errs = validate_edit_plan_and_package(
        read_json(ep_path),
        read_json(ytp_path),
        expected_shot_order=expected_shot_order,
        pdir=None if args.skip_media_check else pdir,
    )
    if errs:
        raise RuntimeError(f"Finalize schema validation failed: {errs}")

    assembler = AUDIO_DIR / "assemble_3stem.py"
    if not assembler.exists():
        raise FileNotFoundError(f"Missing 3-stem audio assembler: {assembler} (arrives in Drop 2B)")
    master_mp4 = pdir / "05_final_cut" / f"{args.slug}_master.mp4"
    run_cmd([python_bin(), str(assembler), "--plan", str(ep_path), "--shorts", str(ytp_path), "--out", str(master_mp4)], dry_run=args.dry_run)

    state["stage"] = "finalized"
    save_state(pdir, state)
    log_decision(pdir, "project_finalized", {"master_mp4": str(master_mp4.relative_to(pdir))})
    print(f"\n[OK] Final cinema master ready: {master_mp4.relative_to(STUDIO_ROOT)}")
    print(f"[TIP] After your first approved '{state['genre']}' episode, run `/learn` in `agy` to store winning patterns.")


def cmd_status(args: argparse.Namespace) -> None:
    pdir = project_dir(args.slug)
    state = load_state(pdir)
    print(f"=== Studio Status: {args.slug} ===")
    print(f"Genre: {state['genre']} | Route: {state['route_policy']} | Stage: {state['stage']} | Pilot Approved: {state.get('pilot_approved')}")
    print(f"Completed Acts: {state.get('acts_completed', [])} / {state.get('total_acts', '?')}")
    for rel in (
        "01_bible/NEON_PROMPT_1_BIBLE.txt",
        "01_bible/master_bible.md",
        "01_bible/shot_manifest.json",
        "02_assets/asset_manifest.json",
        "05_final_cut/edit_plan.json",
        "05_final_cut/youtube_package.json",
    ):
        mark = "OK" if (pdir / rel).exists() else "--"
        print(f"  [{mark}] {rel}")


def _dir_size_mb(path: Path) -> float:
    if not path.exists():
        return 0.0
    total = sum(f.stat().st_size for f in path.rglob("*") if f.is_file())
    return total / (1024 * 1024)


def cmd_doctor(_args: argparse.Namespace) -> None:
    """Zero-token workspace health check (verifies all 14 skills; never reads or prints Kaggle tokens)."""
    print("=== AI Animation Studio Doctor ===")
    skills_ok = all((SKILLS_DIR / s / "SKILL.md").exists() for s in INSTALLED_SKILLS)
    ffmpeg_mb = _dir_size_mb(SKILLS_DIR / "ffmpeg-skill")
    checks = [
        ("AGENTS.md", (STUDIO_ROOT / "AGENTS.md").exists()),
        ("All 7 rules in .agents/rules/ (incl. Drop 4A cinematic-scene-craft)", all((RULES_DIR / f).exists() for f in REQUIRED_RULE_FILES)),
        ("Complete 10-file Web Gemini Skill (SKILL.md + 01..09)", all((WEB_SKILL_DIR / f).exists() for f in REQUIRED_WEB_SKILL_FILES)),
        ("All 5 agents in .agents/agents/", all((AGENTS_DIR / f).exists() for f in AGENT_MODELS)),
        ("All 14 installed skills (SKILL.md)", skills_ok),
        (f"ffmpeg-skill pruned (<15 MB, now {ffmpeg_mb:.1f} MB)", ffmpeg_mb < 15.0),
        ("Python venv (.venv/bin/python3)", VENV_PYTHON.exists()),
        ("yt-script/hookscore.py & hooks.json", HOOKSCORE_PY.exists() and HOOKS_JSON.exists()),
        ("yt-package/title.py & SKILL.md", TITLE_PY.exists() and YT_PACKAGE_SKILL_MD.exists()),
        ("yt-shorts/SKILL.md", YT_SHORTS_SKILL_MD.exists()),
        ("ffmpeg-skill/scripts/probe.py", PROBE_PY.exists()),
        ("story CLI (.tools/story-cli/...)", STORY_CLI.exists()),
        ("rea-video (.venv/bin/rea-video)", VENV_REA_VIDEO.exists()),
        ("kaggle CLI (.venv/bin/kaggle)", VENV_KAGGLE.exists() or bool(shutil.which("kaggle"))),
        ("g++ (C++20 compiler)", bool(shutil.which("g++"))),
        ("ffmpeg binary", bool(shutil.which("ffmpeg"))),
        ("agy CLI", bool(shutil.which(AGY_BIN))),
        ("Node A config dir (~/.kaggle-nodeA)", (Path.home() / ".kaggle-nodeA").exists()),
        ("Node B config dir (~/.kaggle-nodeB)", (Path.home() / ".kaggle-nodeB").exists()),
        ("cpp_engine/rasterizer.cpp (Drop 2A)", (CPP_DIR / "rasterizer.cpp").exists()),
        ("audio_engine/assemble_3stem.py (Drop 2B)", (AUDIO_DIR / "assemble_3stem.py").exists()),
        ("kaggle_templates/nodeA_prep/nodeA_prep.ipynb (Drop 3A)", (KAGGLE_TEMPLATES_DIR / "nodeA_prep" / "nodeA_prep.ipynb").exists()),
        ("kaggle_templates/nodeA_audio/nodeA_audio.ipynb (Drop 3B)", (KAGGLE_TEMPLATES_DIR / "nodeA_audio" / "nodeA_audio.ipynb").exists()),
        ("kaggle_templates/nodeB_video/nodeB_video.ipynb (Drop 3C)", (KAGGLE_TEMPLATES_DIR / "nodeB_video" / "nodeB_video.ipynb").exists()),
    ]
    for label, ok in checks:
        print(f"  [{'OK' if ok else 'MISS':4s}] {label}")
    if FFMPEG_CONTRACT_PY.exists():
        res = subprocess.run([python_bin(), str(FFMPEG_CONTRACT_PY), "doctor"], text=True, capture_output=True)
        print(f"  [{'OK' if res.returncode == 0 else 'WARN':4s}] ffmpeg-skill/_contract.py doctor (exit {res.returncode})")


def cmd_export_web_skill(args: argparse.Namespace) -> None:
    """Verify & package the locked 10-file Web Gemini Skill folder without clobbering curated verbatim modules (`05`–`09`)."""
    import zipfile

    WEB_SKILL_DIR.mkdir(parents=True, exist_ok=True)
    # Protect curated verbatim skill modules (SKILL.md + 01..09): only refresh 01..04 from .agents/rules/ when --sync-rules is passed.
    force_sync = bool(getattr(args, "sync_rules", False))
    if force_sync:
        def _clean_web_rule(raw: str) -> str:
            t = strip_frontmatter(raw)
            t = t.replace("web_gemini_skill/studio-showrunner-director/", "")
            t = t.replace(
                "Infrastructure and finishing locks live in `AGENTS.md`; prompt serialization lives in `h3-prompt-writing` + `minimax-h3-prompt-enhancer`.",
                "Model-specific image and video prompt recipes live in `07-image-prompt-craft.md` and `08-minimax-h3-video-prompt-craft.md`.",
            )
            t = t.replace(
                "Follow `AGENTS.md` for global locks (`17k+5` frame grid, `non_diegetic_music: N/A`, `<Picture N>`/`<Subject N>`/`<Video N>`/`<Audio N>` tags, and 3-way prompt precedence). Delegate camera moves and lens rationale to `.agents/skills/shot-director`, 6-section IR syntax to `h3-prompt-writing` + `minimax-h3-prompt-enhancer`, asset templates to `ai-film-backbone`, and QC/editing to `watch` + `ffmpeg-skill`.",
                "Follow global studio locks (`17k+5` frame grid `{124, 158, 175, 209}`, `non_diegetic_music: N/A`, positive-only prompting, stable Asset IDs). Delegate camera grammar to `05-camera-and-shot-directing.md`, image prompt craft to `07-image-prompt-craft.md`, MiniMax H3 6-section IR to `08-minimax-h3-video-prompt-craft.md`, and audio/TTS prompting to `09-audio-and-tts-prompt-craft.md`.",
            )
            t = t.replace("trimmed locally via `ffmpeg-skill`.", "trimmed cleanly in post-production.")
            t = t.replace("`.agents/skills/shot-director`", "`05-camera-and-shot-directing.md`")
            t = t.replace(".agents/skills/shot-director", "05-camera-and-shot-directing.md")
            t = t.replace("`cinematic-scene-craft.md`", "`02-cinematic-scene-craft.md`")
            return t + "\n"
        for r_name, w_name in (
            ("visual-style-painted-cgi.md", "01-painted-cgi-visual-lock.md"),
            ("cinematic-scene-craft.md", "02-cinematic-scene-craft.md"),
            ("production-continuity.md", "03-continuity-and-13-blocks.md"),
        ):
            raw = read_text_safe(RULES_DIR / r_name)
            if raw.strip():
                (WEB_SKILL_DIR / w_name).write_text(_clean_web_rule(raw), encoding="utf-8")
        genre_parts = [_clean_web_rule(read_text_safe(RULES_DIR / f"genre-{g}.md")).strip() for g in VALID_GENRES]
        genre_parts = [g for g in genre_parts if g]
        if genre_parts:
            (WEB_SKILL_DIR / "04-genre-profiles.md").write_text("\n\n---\n\n".join(genre_parts) + "\n", encoding="utf-8")
        print("[OK] Refreshed 01–04 from .agents/rules/ (protected SKILL.md and verbatim modules 05–09 untouched).")

    for junk in list(WEB_SKILL_DIR.rglob(".DS_Store")) + list(WEB_SKILL_DIR.rglob("*.pyc")):
        junk.unlink(missing_ok=True)

    missing = [f for f in REQUIRED_WEB_SKILL_FILES if not (WEB_SKILL_DIR / f).exists()]
    if missing:
        print(f"[WARN] Missing Web Gemini Skill module(s): {missing}")

    files = sorted(f for f in WEB_SKILL_DIR.iterdir() if f.is_file() and not f.name.startswith("."))
    total_kb = sum(f.stat().st_size for f in files) / 1024.0
    print(f"[OK] Verified Web Gemini Skill folder: {WEB_SKILL_DIR.relative_to(STUDIO_ROOT)} ({len(files)} files, {total_kb:.1f} KB)")

    if args.zip:
        if not (WEB_SKILL_DIR / "SKILL.md").exists():
            raise FileNotFoundError(f"Cannot build Web Gemini Skill ZIP: missing {WEB_SKILL_DIR / 'SKILL.md'}")
        zpath = WEB_SKILL_DIR.parent / f"{WEB_SKILL_DIR.name}.zip"
        with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as zf:
            for f in files:
                zf.write(f, f"{WEB_SKILL_DIR.name}/{f.name}")
        zip_kb = zpath.stat().st_size / 1024.0
        print(f"[OK] Exported uploadable Web Gemini Skill ZIP: {zpath.relative_to(STUDIO_ROOT)} ({zip_kb:.1f} KB)")
        print("     Upload via gemini.google.com -> Customize -> Skills -> Create -> Upload.")


def cmd_quota(_args: argparse.Namespace) -> None:
    rem = check_agy_quota(None, dry_run=False)
    if rem is None:
        print("[INFO] Quota check unavailable (ensure `agy` CLI is installed and logged in).")


# ==============================================================================
# 9. CLI Parser
# ==============================================================================
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="run_studio.py", description="AI Animation Studio Master Orchestrator")
    sub = p.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Initialize project workspace & export Web Neon Prompt 1")
    p_init.add_argument("slug")
    p_init.add_argument("--genre", required=True, choices=VALID_GENRES)
    p_init.add_argument("--route", default="hybrid", choices=VALID_ROUTES)
    p_init.add_argument("--idea", required=True)
    p_init.add_argument("--duration-min", type=int, default=3)
    p_init.add_argument("--ref-video", default=None)
    p_init.add_argument("--force", action="store_true", help="Allow overwriting an existing project state.json")
    p_init.add_argument("--dry-run", action="store_true")
    p_init.set_defaults(func=cmd_init)

    p_man = sub.add_parser("manifest", help="Run YouTube gates, Subagent 01, `.story/` mirror & story check")
    p_man.add_argument("slug")
    p_man.add_argument("--skip-agy", action="store_true")
    p_man.add_argument("--dry-run", action="store_true")
    p_man.set_defaults(func=cmd_manifest)

    p_na = sub.add_parser("neon-act", help="Export self-contained Web Neon Prompt 2 pack for Act N")
    p_na.add_argument("slug")
    p_na.add_argument("--act", type=int, required=True)
    p_na.set_defaults(func=cmd_neon_act)

    p_as = sub.add_parser("assets", help="Build/dispatch Stage-1 recurring assets on Kaggle Node A or B")
    p_as.add_argument("slug")
    p_as.add_argument("--node", required=True, choices=["A", "B", "a", "b"])
    p_as.add_argument("--failover-to-a", action="store_true")
    p_as.add_argument("--push", action="store_true")
    p_as.add_argument("--poll", action="store_true")
    p_as.add_argument("--pull", action="store_true")
    p_as.add_argument("--no-stage-dataset", action="store_true", help="Skip uploading studio-active-job dataset before push")
    p_as.add_argument("--dry-run", action="store_true")
    p_as.set_defaults(func=cmd_assets)

    p_pr = sub.add_parser("previs", help="Run Subagent 02, C++20 rasterizer & Mode-A contact-sheet QC (max 2 rounds)")
    p_pr.add_argument("slug")
    p_pr.add_argument("--act", type=int, required=True)
    p_pr.add_argument("--dry-run", action="store_true")
    p_pr.set_defaults(func=cmd_previs)

    p_cp = sub.add_parser("compile", help="Compile Act N prompts via Subagent 03 (gemini-helium-xhigh)")
    p_cp.add_argument("slug")
    p_cp.add_argument("--act", type=int, required=True)
    p_cp.add_argument("--patch", action="store_true")
    p_cp.add_argument("--dry-run", action="store_true")
    p_cp.set_defaults(func=cmd_compile)

    p_rn = sub.add_parser("render", help="Dispatch/poll/pull Act N or full-film audio jobs on Dual-Kaggle")
    p_rn.add_argument("slug")
    p_rn.add_argument("--act", type=int, default=None, help="Required for nodeA/nodeB; omitted for full-film audio")
    p_rn.add_argument("--stage", required=True, choices=["nodeA", "nodeB", "audio"])
    p_rn.add_argument("--pilot", action="store_true")
    p_rn.add_argument("--retry-only", action="store_true")
    p_rn.add_argument("--failover-to-a", action="store_true")
    p_rn.add_argument("--push", action="store_true")
    p_rn.add_argument("--poll", action="store_true")
    p_rn.add_argument("--pull", action="store_true")
    p_rn.add_argument("--no-stage-dataset", action="store_true", help="Skip uploading studio-active-job dataset before push")
    p_rn.add_argument("--dry-run", action="store_true")
    p_rn.set_defaults(func=cmd_render)

    p_qc = sub.add_parser("qc", help="Run Subagent 04 offline multi-take QC & smart xhigh escalation")
    p_qc.add_argument("slug")
    p_qc.add_argument("--act", type=int, required=True)
    p_qc.add_argument("--pilot", action="store_true")
    p_qc.add_argument("--dry-run", action="store_true")
    p_qc.set_defaults(func=cmd_qc)

    p_ap = sub.add_parser("approve-pilot", help="Approve Act-1 2-Shot Pilot Gate to unlock full rendering")
    p_ap.add_argument("slug")
    p_ap.set_defaults(func=cmd_approve_pilot)

    p_fin = sub.add_parser("finalize", help="Run Subagent 05 & local 4-stem cinema FFmpeg master + Shorts export")
    p_fin.add_argument("slug")
    p_fin.add_argument("--skip-agy", action="store_true")
    p_fin.add_argument("--skip-media-check", action="store_true")
    p_fin.add_argument("--dry-run", action="store_true")
    p_fin.set_defaults(func=cmd_finalize)

    p_st = sub.add_parser("status", help="Show project checkpoint status")
    p_st.add_argument("slug")
    p_st.set_defaults(func=cmd_status)

    p_doc = sub.add_parser("doctor", help="Check local studio tools, rules, all 14 skills & subagents (0 tokens)")
    p_doc.set_defaults(func=cmd_doctor)

    p_qt = sub.add_parser("quota", help="Check `agy usage --json` remaining quota")
    p_qt.set_defaults(func=cmd_quota)

    p_ws = sub.add_parser("export-web-skill", help="Verify & package locked 10-file web_gemini_skill/studio-showrunner-director/")
    p_ws.add_argument("--zip", action="store_true", help="Also write uploadable studio-showrunner-director.zip")
    p_ws.add_argument("--sync-rules", action="store_true", help="Refresh 01–04 from .agents/rules/ (never overwrites SKILL.md or verbatim 05–09)")
    p_ws.set_defaults(func=cmd_export_web_skill)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
