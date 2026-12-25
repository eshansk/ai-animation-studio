#!/usr/bin/env python3
"""
AI Animation Studio — Automated Local Web Control Panel (`studio_ui.py`)
========================================================================
Zero-dependency local web studio wrapping `run_studio.py` with:
- Complete point-and-click automation (including Paste Bible -> Save & Auto-Build
  Manifests, Auto-Run Stage-1 A->B, Paste Act Notes -> Save & Auto-Compile ->
  Node A Prep, Auto-Run Pilot -> Pilot QC, Auto-Run Act Video -> QC, and
  Auto-Finish Audio -> Final Master MP4 & Shorts).
- Real-time Live Progress Dock (overall film %, step pills, live elapsed timer,
  heartbeat, newly-created file counter, streaming terminal via SSE, and
  one-click `Push -> Live Poll -> Auto-Pull` cloud watcher with direct Kaggle
  notebook logs link).
- Full Built-In Asset & Render Previews (HTTP Range `206` streaming `<video>`
  and `<audio>` players + fullscreen Lightbox gallery for Voice Refs, Stage-1
  PNGs + Google Flow PNG upload + Living Asset MP4s, C++20 Contact Sheets /
  Placement Maps / Layout MP4s, Frame-0 PNGs + TTS WAVs, Node B Take MP4s,
  Phase-4 BGM / Ambience / Foley WAVs, and Final Master MP4 + Vertical Shorts).
- Strictly localhost (`127.0.0.1:8765`), Python stdlib only, `shell=False`.
- Never reads, lists, copies, or touches `~/.kaggle-nodeA/*`, `~/.kaggle-nodeB/*`,
  or any `KGAT_` token.

Launch:
  .venv/bin/python3 studio_ui.py
  .venv/bin/python3 studio_ui.py --port 8765 --no-browser
"""
from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
import re
import subprocess
import sys
import threading
import time
import shutil
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

STUDIO_ROOT = Path(__file__).resolve().parent
RUN_STUDIO_PY = STUDIO_ROOT / "run_studio.py"
PROJECTS_DIR = STUDIO_ROOT / "projects"
VOICES_DIR = STUDIO_ROOT / "assets" / "voices"
KAGGLE_TEMPLATES_DIR = STUDIO_ROOT / "kaggle_templates"
VENV_PYTHON = STUDIO_ROOT / ".venv" / "bin" / "python3"

VALID_GENRES = {"romcom", "action", "drama"}
VALID_ROUTES = {"A", "B", "hybrid"}
SLUG_RX = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
SAFE_FILENAME_RX = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
SAFE_REL_TEXT_TARGETS = {"01_bible/master_bible.md"}
ACT_NOTES_RX = re.compile(r"^01_bible/act_(\d{2})_notes\.md$")
ACT_PROMPT_RX = re.compile(r"^01_bible/NEON_PROMPT_2_ACT_(\d{2})\.txt$")

CLOUD_ESTIMATED_SEC: dict[str, int] = {
    "assets_A": 16 * 60,       # ~13-19 min (22-26 multi-angle PNGs: 2x T4 FLUX.2 + Qwen props/states)
    "assets_B": 42 * 60,       # ~39-43 min (2x T4 parallel 4 clips w/ image states; ~52-56m w/ 2 Wind-Tests)
    "nodeA": 9 * 60,           # ~7.5-11 min (Dual-LoRA Frame-0 + TTS + GPU-1 work-stealing)
    "nodeB_pilot": 55 * 60,    # ~45-65 min (2x T4 parallel, 2 shots x 2 takes + ~8m boot + finish)
    "nodeB_retry": 40 * 60,    # ~30-50 min (2x T4 parallel retries)
    "nodeB_full": 225 * 60,    # ~3.0-4.5 hrs (2x T4 parallel full Act)
    "audio": 12 * 60,          # ~9-15 min (1 continuous ACE-Step 1.5 BGM + 28-36 Foley/Ambience stems)
}

TRYCLOUDFLARE_HOST_RX = re.compile(r"^[a-z0-9][a-z0-9-]{1,80}\.trycloudflare\.com$")
LIVE_BRIDGE_UI_LOG_RX = re.compile(r"\[LIVE-BRIDGE-UI\]\s+(https?://[^\s]+)")
_SHUTDOWN_EVENT = threading.Event()


def studio_python() -> str:
    return str(VENV_PYTHON) if VENV_PYTHON.exists() else sys.executable


def validate_slug(slug: str) -> str:
    s = str(slug or "").strip()
    if not SLUG_RX.match(s):
        raise ValueError("Project slug must be lowercase letters, numbers, hyphens, or underscores (e.g. 'umbrella-rivals').")
    return s


def _strip_outer_markdown_fence(text: str) -> str:
    """If the entire content is wrapped in one outer ```markdown/```md/``` fence, strip only that outer fence."""
    stripped = text.strip()
    m = re.match(r"^```(?:markdown|md)?[ \t]*\r?\n(.*?)\r?\n```[ \t]*$", stripped, re.S | re.I)
    if not m:
        return text
    inner = m.group(1)
    if re.search(r"(?m)^```", inner):
        return text
    return inner


def read_json_safe(path: Path) -> Any:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def resolve_public_kaggle_url(command: str, payload: dict[str, Any]) -> str | None:
    """Read ONLY the public `username/kernel-slug` id from repo kernel-metadata JSON (never touches ~/.kaggle-*)."""
    kdir: Path | None = None
    failover = bool(payload.get("failover_to_a"))
    if command == "assets":
        node = str(payload.get("node", "A")).upper()
        kdir = KAGGLE_TEMPLATES_DIR / ("nodeA_prep" if node == "A" else "nodeB_video")
    elif command == "render":
        st = str(payload.get("stage", ""))
        if st == "nodeA":
            kdir = KAGGLE_TEMPLATES_DIR / "nodeA_prep"
        elif st == "nodeB":
            kdir = KAGGLE_TEMPLATES_DIR / "nodeB_video"
        elif st == "audio":
            kdir = KAGGLE_TEMPLATES_DIR / "nodeA_audio"
    if not kdir:
        return None
    meta_p = (kdir / "kernel-metadata-nodeA.json") if (failover and (kdir / "kernel-metadata-nodeA.json").exists()) else (kdir / "kernel-metadata.json")
    meta = read_json_safe(meta_p)
    if isinstance(meta, dict):
        kid = str(meta.get("id", "")).strip()
        if kid and "/" in kid and not kid.startswith("REPLACE_"):
            return f"https://www.kaggle.com/code/{kid}"
    return None


def list_voice_files() -> list[dict[str, Any]]:
    if not VOICES_DIR.exists():
        return []
    out: list[dict[str, Any]] = []
    for wav in sorted(VOICES_DIR.glob("*.wav")):
        txt = wav.with_suffix(".txt")
        out.append({
            "filename": wav.name,
            "rel_path": f"assets/voices/{wav.name}",
            "url": f"/api/voices/{urllib.parse.quote(wav.name)}",
            "size_kb": round(wav.stat().st_size / 1024.0, 1),
            "has_transcript": txt.exists(),
            "transcript": txt.read_text(encoding="utf-8", errors="ignore").strip()[:220] if txt.exists() else "",
        })
    return out


def compute_overall_progress(detail: dict[str, Any]) -> dict[str, Any]:
    """Compute realistic 0-100% overall film completion across all 6 phases."""
    has_bible = bool(detail.get("has_master_bible"))
    has_man = bool(detail.get("has_shot_manifest") and detail.get("has_asset_manifest"))
    has_s1_a = len(detail.get("asset_images", [])) > 0
    has_s1_b = len(detail.get("asset_videos", [])) > 0
    acts = detail.get("acts", [])
    total_acts = max(1, len(acts))

    act_scores: list[float] = []
    acts_done = 0
    for a in acts:
        pts = 0
        tot = 6
        if has_man and (a["cpp_shot_count"] == 0 or len(a["contact_sheets"]) > 0):
            pts += 1
        if a["has_act_notes"]:
            pts += 1
        if a["has_compiled_prompts"]:
            pts += 1
        if len(a["nodea_images"]) > 0 or len(a["nodea_audio"]) > 0:
            pts += 1
        if len(a["nodeb_videos"]) > 0:
            pts += 1
        qc = a.get("qc_verdict")
        if qc and qc.get("all_passed") and not qc.get("pilot_gate_check"):
            pts += 1
            acts_done += 1
        act_scores.append(pts / tot)

    acts_frac = sum(act_scores) / total_acts
    audio_files = detail.get("audio_files", [])
    has_audio = any(f["name"] == "bgm_master.wav" for f in audio_files) or len(audio_files) >= 2
    has_master = len(detail.get("master_mp4s", [])) > 0

    pct = 0.0
    if has_bible:
        pct += 5.0
    if has_man:
        pct += 10.0
    if has_s1_a:
        pct += 7.5
    if has_s1_b:
        pct += 7.5
    pct += 50.0 * acts_frac
    if has_audio:
        pct += 10.0
    if has_master:
        pct += 10.0

    milestones = [
        {"label": "1. Bible", "done": has_bible},
        {"label": "2. Manifests", "done": has_man},
        {"label": "3. Stage-1 Assets", "done": has_s1_a and has_s1_b, "partial": has_s1_a and not has_s1_b},
        {"label": f"4. Acts ({acts_done}/{total_acts})", "done": acts_done == total_acts, "partial": acts_frac > 0 and acts_done < total_acts},
        {"label": "5. Audio Stems", "done": has_audio},
        {"label": "6. Master MP4", "done": has_master},
    ]
    return {"percent": int(round(min(100.0, pct))), "milestones": milestones, "act_percents": [int(round(x * 100)) for x in act_scores]}


def list_projects() -> list[dict[str, Any]]:
    if not PROJECTS_DIR.exists():
        return []
    items: list[dict[str, Any]] = []
    for pdir in sorted(PROJECTS_DIR.iterdir()):
        if not pdir.is_dir():
            continue
        state = read_json_safe(pdir / "state.json")
        if not isinstance(state, dict):
            continue
        sm = read_json_safe(pdir / "01_bible" / "shot_manifest.json")
        total_acts = int(sm.get("total_acts", state.get("total_acts", 0))) if isinstance(sm, dict) else int(state.get("total_acts", 0) or 0)
        items.append({
            "slug": pdir.name,
            "genre": state.get("genre", "romcom"),
            "route_policy": state.get("route_policy", "hybrid"),
            "stage": state.get("stage", "initialized"),
            "target_duration_min": state.get("target_duration_min", 3),
            "pilot_approved": bool(state.get("pilot_approved", False)),
            "total_acts": total_acts,
            "acts_completed": state.get("acts_completed", []),
            "updated_at": state.get("updated_at", ""),
            "idea": state.get("idea", ""),
        })
    items.sort(key=lambda x: x.get("updated_at", ""), reverse=True)
    return items


def _media_entry(pdir: Path, path: Path) -> dict[str, Any]:
    rel = str(path.relative_to(pdir)).replace("\\", "/")
    st = path.stat()
    return {
        "name": path.name,
        "rel": rel,
        "size_kb": round(st.st_size / 1024.0, 1),
        "size_mb": round(st.st_size / (1024.0 * 1024.0), 2),
        "mtime": int(st.st_mtime),
    }


def build_project_detail(slug: str) -> dict[str, Any]:
    slug = validate_slug(slug)
    pdir = PROJECTS_DIR / slug
    state = read_json_safe(pdir / "state.json")
    if not isinstance(state, dict):
        raise FileNotFoundError(f"Project '{slug}' not found.")

    sm = read_json_safe(pdir / "01_bible" / "shot_manifest.json")
    am = read_json_safe(pdir / "02_assets" / "asset_manifest.json")
    ep = read_json_safe(pdir / "05_final_cut" / "edit_plan.json")
    yt = read_json_safe(pdir / "05_final_cut" / "youtube_package.json")
    mrep = read_json_safe(pdir / "05_final_cut" / "mastering_report.json")
    lgr = read_json_safe(pdir / "01_bible" / "local_gates_report.json")

    total_acts = 3
    if isinstance(sm, dict) and sm.get("total_acts"):
        total_acts = max(1, int(sm["total_acts"]))
    elif state.get("total_acts"):
        total_acts = max(1, int(state["total_acts"]))
    else:
        dur = int(state.get("target_duration_min", 3) or 3)
        total_acts = max(1, min(5, dur))

    assets_dir = pdir / "02_assets"
    asset_images: list[dict[str, Any]] = []
    asset_videos: list[dict[str, Any]] = []
    if assets_dir.exists():
        for ext in ("*.png", "*.jpg", "*.jpeg", "*.webp"):
            for f in sorted(assets_dir.rglob(ext)):
                if f.is_file() and "_history" not in f.parts:
                    asset_images.append(_media_entry(pdir, f))
        for f in sorted(assets_dir.rglob("*.mp4")):
            if f.is_file() and "_history" not in f.parts:
                asset_videos.append(_media_entry(pdir, f))

    acts_info: list[dict[str, Any]] = []
    for act in range(1, total_acts + 1):
        act_str = f"{act:02d}"
        act_shots = [s for s in (sm.get("shots", []) if isinstance(sm, dict) else []) if int(s.get("act", 0)) == act]
        act_shot_ids = {s["shot_id"] for s in act_shots}
        previs_dir = pdir / "03_previs"
        contact_sheets: list[dict[str, Any]] = []
        layout_frame0s: list[dict[str, Any]] = []
        placement_maps: list[dict[str, Any]] = []
        previs_videos: list[dict[str, Any]] = []
        if previs_dir.exists():
            for png in sorted(previs_dir.glob("contact_sheet_*.png")):
                sid = png.stem.replace("contact_sheet_", "")
                if not act_shot_ids or sid in act_shot_ids:
                    contact_sheets.append(_media_entry(pdir, png))
            for png in sorted(previs_dir.glob("layout_frame0_*.png")):
                sid = png.stem.replace("layout_frame0_", "")
                if not act_shot_ids or sid in act_shot_ids:
                    layout_frame0s.append(_media_entry(pdir, png))
            for png in sorted(previs_dir.glob("placement_map_*.png")):
                sid = png.stem.replace("placement_map_", "")
                if not act_shot_ids or sid in act_shot_ids:
                    placement_maps.append(_media_entry(pdir, png))
            for mp4 in sorted(previs_dir.glob("*.mp4")):
                sid = re.sub(r"^(layout|env_depth|env_wire|choreo)_", "", mp4.stem)
                if not act_shot_ids or sid in act_shot_ids:
                    previs_videos.append(_media_entry(pdir, mp4))

        p2_path = pdir / "01_bible" / f"NEON_PROMPT_2_ACT_{act_str}.txt"
        notes_path = pdir / "01_bible" / f"act_{act_str}_notes.md"
        prompts_path = pdir / "01_bible" / f"prompts_act_{act_str}.json"
        nodea_out = pdir / "04_renders" / f"act_{act_str}" / "nodeA_out"
        nodeb_out = pdir / "04_renders" / f"act_{act_str}" / "nodeB_out"
        qc_path = pdir / "04_renders" / f"act_{act_str}" / "qc_verdict.json"
        qc_data = read_json_safe(qc_path)

        nodea_images = [_media_entry(pdir, f) for f in sorted(nodea_out.rglob("*.png")) if f.is_file() and "_history" not in f.parts] if nodea_out.exists() else []
        nodea_audio = [_media_entry(pdir, f) for f in sorted(nodea_out.rglob("*.wav")) if f.is_file() and "_history" not in f.parts] if nodea_out.exists() else []
        nodeb_videos = [_media_entry(pdir, f) for f in sorted(nodeb_out.rglob("*.mp4")) if f.is_file() and "_history" not in f.parts] if nodeb_out.exists() else []

        acts_info.append({
            "act": act,
            "shot_count": len(act_shots),
            "cpp_shot_count": sum(1 for s in act_shots if s.get("previs_mode") in ("cpp_layout", "cpp_choreo_dump")),
            "has_neon_prompt_2": p2_path.exists(),
            "has_act_notes": notes_path.exists(),
            "act_notes_bytes": notes_path.stat().st_size if notes_path.exists() else 0,
            "has_compiled_prompts": prompts_path.exists(),
            "nodea_images": nodea_images,
            "nodea_audio": nodea_audio,
            "nodeb_videos": nodeb_videos,
            "contact_sheets": contact_sheets,
            "layout_frame0s": layout_frame0s,
            "placement_maps": placement_maps,
            "previs_videos": previs_videos,
            "qc_verdict": {
                "round": qc_data.get("round"),
                "pilot_gate_check": qc_data.get("pilot_gate_check"),
                "all_passed": qc_data.get("all_passed"),
                "selected_count": len(qc_data.get("selected", [])),
                "retry_shots": [r.get("shot_id") for r in qc_data.get("retry_shots", [])],
            } if isinstance(qc_data, dict) else None,
        })

    audio_dir = pdir / "04_renders" / "audio"
    audio_files = [_media_entry(pdir, f) for f in sorted(audio_dir.rglob("*.wav")) if f.is_file()] if audio_dir.exists() else []
    fin_dir = pdir / "05_final_cut"
    master_mp4s = [_media_entry(pdir, f) for f in sorted(fin_dir.glob("*.mp4")) if f.is_file()] if fin_dir.exists() else []
    shorts_dir = fin_dir / "shorts"
    short_mp4s = [_media_entry(pdir, f) for f in sorted(shorts_dir.rglob("*.mp4")) if f.is_file()] if shorts_dir.exists() else []

    # Optional rea-video reference analysis (`01_bible/ref_analysis/`)
    ref_dir = pdir / "01_bible" / "ref_analysis"
    ref_images: list[dict[str, Any]] = []
    ref_docs: list[dict[str, Any]] = []
    if ref_dir.exists():
        for ext in ("*.png", "*.jpg", "*.jpeg", "*.webp"):
            for f in sorted(ref_dir.rglob(ext)):
                if f.is_file():
                    ref_images.append(_media_entry(pdir, f))
        for ext in ("*.md", "*.json", "*.txt"):
            for f in sorted(ref_dir.rglob(ext)):
                if f.is_file():
                    ref_docs.append(_media_entry(pdir, f))

    # Complete "Everything Generated" file explorer across the entire project directory
    all_files: list[dict[str, Any]] = []
    img_exts = {".png", ".jpg", ".jpeg", ".webp"}
    vid_exts = {".mp4"}
    aud_exts = {".wav"}
    txt_exts = {".txt", ".md", ".json", ".log"}
    for f in sorted(pdir.rglob("*")):
        if not f.is_file():
            continue
        rel_p = f.relative_to(pdir)
        if any(part.startswith(".") for part in rel_p.parts):
            continue
        suf = f.suffix.lower()
        kind = "image" if suf in img_exts else ("video" if suf in vid_exts else ("audio" if suf in aud_exts else ("text" if suf in txt_exts else "other")))
        entry = _media_entry(pdir, f)
        entry["kind"] = kind
        entry["group"] = rel_p.parts[0] if len(rel_p.parts) > 1 else "root"
        all_files.append(entry)

    characters = []
    if isinstance(am, dict):
        vmap = am.get("voice_map", {}) or {}
        for ch in am.get("characters", []):
            cid = ch.get("id", "")
            characters.append({"id": cid, "name": ch.get("name", cid), "role": ch.get("role", ""), "voice_path": vmap.get(cid, "")})
        known_ids = {c["id"] for c in characters}
        for cid, vp in vmap.items():
            if cid not in known_ids:
                characters.append({"id": cid, "name": cid, "role": "speaker", "voice_path": vp})

    p1_path = pdir / "01_bible" / "NEON_PROMPT_1_BIBLE.txt"
    bible_path = pdir / "01_bible" / "master_bible.md"

    detail: dict[str, Any] = {
        "slug": slug,
        "state": state,
        "total_acts": total_acts,
        "shot_count": len(sm.get("shots", [])) if isinstance(sm, dict) else 0,
        "has_neon_prompt_1": p1_path.exists(),
        "has_master_bible": bible_path.exists(),
        "master_bible_bytes": bible_path.stat().st_size if bible_path.exists() else 0,
        "has_shot_manifest": isinstance(sm, dict),
        "has_asset_manifest": isinstance(am, dict),
        "local_gates_report": lgr if isinstance(lgr, dict) else None,
        "characters": characters,
        "asset_images": asset_images,
        "asset_videos": asset_videos,
        "acts": acts_info,
        "audio_files": audio_files,
        "has_edit_plan": isinstance(ep, dict),
        "youtube_package": yt if isinstance(yt, dict) else None,
        "mastering_report": mrep if isinstance(mrep, dict) else None,
        "master_mp4s": master_mp4s,
        "short_mp4s": short_mp4s,
        "ref_images": ref_images,
        "ref_docs": ref_docs,
        "all_files": all_files,
    }
    detail["overall_progress"] = compute_overall_progress(detail)
    return detail


def build_cli_argv(payload: dict[str, Any]) -> tuple[list[str], str]:
    """Strictly whitelist & build safe argv for `run_studio.py` (never shell=True)."""
    cmd = str(payload.get("command", "")).strip()
    py = studio_python()
    argv: list[str] = [py, str(RUN_STUDIO_PY)]

    if cmd == "doctor":
        argv.append("doctor")
    elif cmd == "quota":
        argv.append("quota")
    elif cmd == "export-web-skill":
        argv.append("export-web-skill")
        if payload.get("zip", True):
            argv.append("--zip")
        if payload.get("sync_rules"):
            argv.append("--sync-rules")
    elif cmd == "init":
        slug = validate_slug(payload.get("slug", ""))
        genre = str(payload.get("genre", "romcom")).strip()
        route = str(payload.get("route", "hybrid")).strip()
        idea = str(payload.get("idea", "")).strip()
        dur = int(payload.get("duration_min", 2))
        if genre not in VALID_GENRES:
            raise ValueError(f"Invalid genre: {genre}")
        if route not in VALID_ROUTES:
            raise ValueError(f"Invalid route: {route}")
        if not idea:
            raise ValueError("Please enter a short story idea before proceeding.")
        if not (1 <= dur <= 10):
            raise ValueError("Duration must be between 1 and 10 minutes.")
        argv.extend(["init", slug, "--genre", genre, "--route", route, "--duration-min", str(dur), "--idea", idea])
        ref_vid = str(payload.get("ref_video", "") or "").strip()
        if ref_vid:
            argv.extend(["--ref-video", ref_vid])
        if payload.get("force"):
            argv.append("--force")
        if payload.get("dry_run"):
            argv.append("--dry-run")
    elif cmd == "manifest":
        slug = validate_slug(payload.get("slug", ""))
        argv.extend(["manifest", slug])
        if payload.get("skip_agy"):
            argv.append("--skip-agy")
        if payload.get("dry_run"):
            argv.append("--dry-run")
    elif cmd == "neon-act":
        slug = validate_slug(payload.get("slug", ""))
        act = max(1, int(payload.get("act", 1)))
        argv.extend(["neon-act", slug, "--act", str(act)])
    elif cmd == "assets":
        slug = validate_slug(payload.get("slug", ""))
        node = str(payload.get("node", "A")).upper()
        if node not in {"A", "B"}:
            raise ValueError("Node must be A or B.")
        argv.extend(["assets", slug, "--node", node])
        if payload.get("failover_to_a"):
            argv.append("--failover-to-a")
        for flag in ("push", "poll", "pull", "no_stage_dataset", "dry_run"):
            if payload.get(flag):
                argv.append("--" + flag.replace("_", "-"))
    elif cmd == "previs":
        slug = validate_slug(payload.get("slug", ""))
        act = max(1, int(payload.get("act", 1)))
        argv.extend(["previs", slug, "--act", str(act)])
        if payload.get("dry_run"):
            argv.append("--dry-run")
    elif cmd == "compile":
        slug = validate_slug(payload.get("slug", ""))
        act = max(1, int(payload.get("act", 1)))
        argv.extend(["compile", slug, "--act", str(act)])
        if payload.get("patch"):
            argv.append("--patch")
        if payload.get("dry_run"):
            argv.append("--dry-run")
    elif cmd == "render":
        slug = validate_slug(payload.get("slug", ""))
        stage = str(payload.get("stage", "")).strip()
        if stage not in {"nodeA", "nodeB", "audio"}:
            raise ValueError(f"Invalid render stage: {stage}")
        argv.extend(["render", slug, "--stage", stage])
        if stage in {"nodeA", "nodeB"}:
            act = max(1, int(payload.get("act", 1)))
            argv.extend(["--act", str(act)])
        for flag in ("pilot", "retry_only", "failover_to_a", "push", "poll", "pull", "no_stage_dataset", "dry_run"):
            if payload.get(flag):
                argv.append("--" + flag.replace("_", "-"))
    elif cmd == "qc":
        slug = validate_slug(payload.get("slug", ""))
        act = max(1, int(payload.get("act", 1)))
        argv.extend(["qc", slug, "--act", str(act)])
        if payload.get("pilot"):
            argv.append("--pilot")
        if payload.get("dry_run"):
            argv.append("--dry-run")
    elif cmd == "approve-pilot":
        slug = validate_slug(payload.get("slug", ""))
        argv.extend(["approve-pilot", slug])
    elif cmd == "finalize":
        slug = validate_slug(payload.get("slug", ""))
        argv.extend(["finalize", slug])
        if payload.get("skip_agy"):
            argv.append("--skip-agy")
        if payload.get("skip_media_check"):
            argv.append("--skip-media-check")
        if payload.get("dry_run"):
            argv.append("--dry-run")
    elif cmd == "status":
        slug = validate_slug(payload.get("slug", ""))
        argv.extend(["status", slug])
    else:
        raise ValueError(f"Unsupported command: {cmd}")

    disp_parts = [".venv/bin/python3" if VENV_PYTHON.exists() else "python3", "run_studio.py"] + [
        (f'"{a}"' if (" " in a or not a) else a) for a in argv[2:]
    ]
    return argv, " ".join(disp_parts)


def resolve_watch_dir(payload: dict[str, Any]) -> Path | None:
    slug = payload.get("slug")
    if not slug or not SLUG_RX.match(str(slug)):
        return None
    pdir = PROJECTS_DIR / str(slug)
    cmd = str(payload.get("command", ""))
    act = int(payload.get("act", 1) or 1)
    act_str = f"{act:02d}"
    if cmd in ("init", "manifest", "neon-act", "compile"):
        return pdir / "01_bible"
    if cmd == "assets":
        return pdir / "02_assets"
    if cmd == "previs":
        return pdir / "03_previs"
    if cmd == "render":
        st = str(payload.get("stage", ""))
        if st == "nodeA":
            return pdir / "04_renders" / f"act_{act_str}" / "nodeA_out"
        if st == "nodeB":
            return pdir / "04_renders" / f"act_{act_str}" / "nodeB_out"
        if st == "audio":
            return pdir / "04_renders" / "audio"
    if cmd == "qc":
        return pdir / "04_renders" / f"act_{act_str}"
    if cmd == "finalize":
        return pdir / "05_final_cut"
    return None


def make_step_plan(payload: dict[str, Any], *, cloud_mode: str | None = None) -> tuple[str, list[str]]:
    cmd = str(payload.get("command", ""))
    act = payload.get("act")
    if cloud_mode == "push_watch_pull":
        label = (
            f"Stage-1 Assets (Node {str(payload.get('node', 'A')).upper()})"
            if cmd == "assets"
            else (
                "Phase-4 Audio (Node A)"
                if payload.get("stage") == "audio"
                else f"Act {act} {'Pilot ' if payload.get('pilot') else ''}{payload.get('stage', '')}"
            )
        )
        return f"Cloud Auto-Run: {label}", ["Stage & Index", "Push Kernel", "Kaggle Cloud Run", "Auto-Pull Outputs"]
    if cloud_mode == "watch_pull":
        return "Live Cloud Watch & Auto-Pull", ["Attach Status", "Kaggle Cloud Run", "Auto-Pull Outputs"]

    if cmd == "init":
        return f"Initialize '{payload.get('slug')}'", ["Create Workspace", "Export Prompt 1"]
    if cmd == "manifest":
        return f"Build Manifests ({payload.get('slug')})", ["YT Hook/Title Gates", "Subagent 01 (high)", "Validate Schemas", ".story/ Continuity"]
    if cmd == "previs":
        return f"C++20 Previs — Act {act}", ["Subagent 02 Blocking", "C++20 Render", "Contact-Sheet QC"]
    if cmd == "neon-act":
        return f"Export Web Neon Act {act} Pack", ["Build Prompt 2"]
    if cmd == "compile":
        return f"Compile H3 Prompts — Act {act}", ["Quota Check", "Subagent 03 (xhigh)", "Validate Sockets"]
    if cmd == "assets":
        return f"Stage-1 Assets (Node {str(payload.get('node','A')).upper()})", ["Stage Dataset", "Kaggle Dispatch"]
    if cmd == "render":
        st = payload.get("stage", "")
        return f"Render {st}" + (f" — Act {act}" if act else ""), ["Stage Dataset", "Kaggle Dispatch"]
    if cmd == "qc":
        return f"Offline Visual QC — Act {act}", ["Quota Check", "Subagent 04 Watch", "Validate Verdict"]
    if cmd == "approve-pilot":
        return "Approve Act-1 Pilot Gate", ["Unlock Full Render"]
    if cmd == "finalize":
        return f"Finalize Master MP4 & Shorts ({payload.get('slug')})", ["Subagent 05 Plan", "Splice Video", "4-Stem Audio", "Mux Master", "Vertical Shorts"]
    if cmd == "doctor":
        return "Studio Health Doctor", ["Inspect Tools & 14 Skills"]
    if cmd == "quota":
        return "Check Antigravity Quota", ["Query agy usage"]
    if cmd == "export-web-skill":
        return "Export Web Gemini Skill ZIP", ["Verify 10-File Skill & Zip"]
    return f"Running {cmd}", ["Executing"]


def parse_kaggle_status(text: str) -> str:
    # Prefer exact Kaggle CLI v2 enum tokens (`KernelWorkerStatus.<STATE>`) first
    m_enum = re.search(r"KernelWorkerStatus\.([A-Z_]+)", text)
    if m_enum:
        tok = m_enum.group(1)
        if tok == "COMPLETE":
            return "COMPLETE"
        if tok == "ERROR":
            return "ERROR"
        if tok in ("CANCEL_REQUESTED", "CANCEL_ACKNOWLEDGED", "CANCELLED"):
            return "CANCELLED"
        if tok == "RUNNING":
            return "RUNNING"
        if tok in ("QUEUED", "NEW_SCRIPT"):
            return "QUEUED"
    # Fallback for Kaggle CLI v1 (`has status "complete"` / `"running"` / `"queued"` / `"error"`)
    m_v1 = re.search(r'has status\s+"?([a-zA-Z_]+)"?', text, re.IGNORECASE)
    if m_v1:
        tok = m_v1.group(1).lower()
        if "complete" in tok:
            return "COMPLETE"
        if "error" in tok or "fail" in tok:
            return "ERROR"
        if "cancel" in tok:
            return "CANCELLED"
        if "running" in tok:
            return "RUNNING"
        if "queued" in tok or "pending" in tok:
            return "QUEUED"
    low = text.lower()
    if "complete" in low:
        return "COMPLETE"
    if "error" in low or "failed" in low:
        return "ERROR"
    if "cancel" in low:
        return "CANCELLED"
    if "running" in low:
        return "RUNNING"
    if "queued" in low or "pending" in low:
        return "QUEUED"
    return "UNKNOWN"


def _validate_live_bridge_base_url(raw_url: str) -> tuple[str, str | None]:
    """Strictly validate & normalize a Kaggle Live Review Bridge URL (prevents SSRF!).
    Accepts either `https://<slug>.trycloudflare.com[/?token=...]` or localhost `http://127.0.0.1:<port>[/?token=...]`.
    Returns `(clean_base_url, embedded_token_or_none)`."""
    u = str(raw_url or "").strip()
    if not u:
        raise ValueError("Live Bridge URL is empty.")
    # Allow user to paste an entire `[LIVE-BRIDGE-UI] https://...` log line cleanly!
    m_emb = re.search(r'''(https?://[^\s\)\]"']+)''', u)
    if m_emb:
        u = m_emb.group(1).strip()
    parsed = urllib.parse.urlsplit(u)
    scheme = (parsed.scheme or "").lower()
    host = (parsed.hostname or "").lower()
    if parsed.username or parsed.password:
        raise ValueError("Live Bridge URL must not contain credentials in authority.")
    if scheme == "https" and TRYCLOUDFLARE_HOST_RX.match(host):
        if parsed.port not in (None, 443):
            raise ValueError("Cloudflare Quick Tunnel must use standard HTTPS port 443.")
        base = f"https://{host}"
    elif scheme == "http" and host in ("127.0.0.1", "localhost"):
        if parsed.port is None or not (1024 <= int(parsed.port) <= 65535):
            raise ValueError("Local Live Bridge URL must include a valid unprivileged port (1024-65535).")
        base = f"http://{host}:{int(parsed.port)}"
    else:
        raise ValueError(
            "Untrusted Live Bridge URL blocked for security. Paste the https://<random>.trycloudflare.com/?token=... link from Kaggle logs."
        )
    qp = urllib.parse.parse_qs(parsed.query)
    emb_tok = (qp.get("token") or [""])[0].strip() or None
    return base, emb_tok


class LiveBridgeProxy:
    """Server-side token-holding proxy + real-time atomic local auto-syncer for Node A v4 & Node B v9 LiveReviewBridge."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.connected = False
        self.base_url: str | None = None
        self._token: str = ""
        self.slug: str | None = None
        self.act: int = 1
        self.auto_sync: bool = True
        self.last_status: dict[str, Any] | None = None
        self.last_error: str | None = None
        self._synced_versions: dict[str, int] = {}
        self._syncing_keys: set[tuple[str, int]] = set()
        self._synced_files: list[str] = []

    def connect(
        self,
        raw_url: str,
        *,
        token: str | None = None,
        slug: str | None = None,
        act: int = 1,
        auto_sync: bool = True,
    ) -> dict[str, Any]:
        base, emb_tok = _validate_live_bridge_base_url(raw_url)
        final_tok = (str(token or "").strip() or emb_tok or "").strip()
        if not final_tok:
            raise ValueError("Missing session token — paste the full [LIVE-BRIDGE-UI] URL containing ?token=...")
        clean_slug = validate_slug(slug) if (slug and str(slug).strip()) else None
        # Verify live connection & auth immediately against upstream `/api/status`
        status_data = self._upstream_json(base, final_tok, "GET", "/api/status", timeout=12)
        inferred_slug = clean_slug
        if not inferred_slug:
            up_slug = str(status_data.get("project_slug") or "").strip()
            if up_slug and SLUG_RX.match(up_slug) and (PROJECTS_DIR / up_slug).is_dir():
                inferred_slug = up_slug
        with self._lock:
            self.connected = True
            self.base_url = base
            self._token = final_tok
            self.slug = inferred_slug
            self.act = max(1, int(act or 1))
            self.auto_sync = bool(auto_sync)
            self.last_status = status_data
            self.last_error = None
            self._synced_versions = {}
            self._syncing_keys = set()
            self._synced_files = []
        if auto_sync:
            self._schedule_auto_sync(status_data)
        return self._decorate_status(status_data)

    def disconnect(self) -> None:
        with self._lock:
            self.connected = False
            self.base_url = None
            self._token = ""
            self.last_status = None
            self.last_error = None
            self._synced_versions.clear()
            self._syncing_keys.clear()
            self._synced_files.clear()

    def set_context(self, *, slug: str | None = None, act: int | None = None, auto_sync: bool | None = None) -> None:
        with self._lock:
            if slug and SLUG_RX.match(str(slug).strip()):
                self.slug = str(slug).strip()
            if act is not None:
                self.act = max(1, int(act))
            if auto_sync is not None:
                self.auto_sync = bool(auto_sync)

    def public_summary(self) -> dict[str, Any]:
        with self._lock:
            return {
                "connected": self.connected,
                "base_url": self.base_url,
                "slug": self.slug,
                "act": self.act,
                "auto_sync": self.auto_sync,
                "synced_count": len(self._synced_files),
                "last_error": self.last_error,
            }

    def _get_conn(self) -> tuple[str, str]:
        with self._lock:
            if not self.connected or not self.base_url or not self._token:
                raise RuntimeError("No live Kaggle review bridge connected.")
            return self.base_url, self._token

    def _upstream_json(
        self,
        base: str,
        token: str,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
        *,
        timeout: int = 20,
    ) -> dict[str, Any]:
        headers = {
            "Authorization": f"Bearer {token}",
            "User-Agent": "studio-ui-proxy/1.0",
        }
        data: bytes | None = None
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(f"{base}{path}", data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                return json.loads(raw) if raw.strip() else {"ok": True}
        except urllib.error.HTTPError as exc:
            err_raw = exc.read().decode("utf-8", errors="replace")
            try:
                err_obj = json.loads(err_raw)
                msg = str(err_obj.get("error") or err_raw)
            except Exception:
                msg = err_raw or f"HTTP {exc.code}"
            err = RuntimeError(msg)
            setattr(err, "http_status", int(exc.code))
            raise err from exc

    def _resolve_local_target_dir(self, slug: str, mode: str, act: int) -> Path:
        pdir = (PROJECTS_DIR / validate_slug(slug)).resolve()
        act_str = f"{max(1, int(act)):02d}"
        if mode in ("assets", "assets_nodeB"):
            return pdir / "02_assets"
        if mode == "act_prep":
            return pdir / "04_renders" / f"act_{act_str}" / "nodeA_out"
        if mode == "act_video":
            return pdir / "04_renders" / f"act_{act_str}" / "nodeB_out"
        return pdir / "02_assets"

    def sync_single_asset_to_local(self, fname: str, version: int, *, mode: str | None = None) -> Path | None:
        if not SAFE_FILENAME_RX.match(fname):
            raise ValueError(f"Unsafe asset filename: {fname}")
        base, tok = self._get_conn()
        with self._lock:
            slug = self.slug
            act = self.act
            m_use = mode or (self.last_status or {}).get("mode") or "assets"
        if not slug or not (PROJECTS_DIR / slug).is_dir():
            return None
        dst_dir = self._resolve_local_target_dir(slug, str(m_use), act)
        dst_dir.mkdir(parents=True, exist_ok=True)
        dst = (dst_dir / fname).resolve()
        if dst_dir.resolve() not in dst.parents:
            raise PermissionError("Refusing to write synced file outside project folder.")

        req = urllib.request.Request(
            f"{base}/api/asset/{urllib.parse.quote(fname)}?v={int(version)}",
            headers={"Authorization": f"Bearer {tok}", "User-Agent": "studio-ui-proxy/1.0"},
            method="GET",
        )
        tmp_dst = dst.parent / f".{dst.stem}.sync.{os.getpid()}.{threading.get_ident()}{dst.suffix}"
        try:
            with urllib.request.urlopen(req, timeout=180) as resp, tmp_dst.open("wb") as out_fh:
                shutil.copyfileobj(resp, out_fh, length=262_144)
            if dst.exists() and dst.stat().st_size > 0 and version > 1:
                hist_dir = dst_dir / "_history"
                hist_dir.mkdir(parents=True, exist_ok=True)
                shutil.copy2(dst, hist_dir / f"{dst.stem}_v{version - 1}{dst.suffix}")
            os.replace(tmp_dst, dst)
        finally:
            if tmp_dst.exists():
                tmp_dst.unlink(missing_ok=True)
        with self._lock:
            self._synced_versions[fname] = int(version)
            if fname not in self._synced_files:
                self._synced_files.append(fname)
        return dst

    def _schedule_auto_sync(self, status_data: dict[str, Any]) -> None:
        with self._lock:
            if not (self.connected and self.auto_sync and self.slug):
                return
            mode = str(status_data.get("mode") or "assets")
            to_fetch: list[tuple[str, int]] = []
            for it in (status_data.get("assets") or []):
                ver = int(it.get("version") or 1)
                aid = str(it.get("asset_id") or "")
                if it.get("ready") and aid and SAFE_FILENAME_RX.match(aid):
                    if self._synced_versions.get(aid, 0) < ver and (aid, ver) not in self._syncing_keys:
                        self._syncing_keys.add((aid, ver))
                        to_fetch.append((aid, ver))
                png_n = str(it.get("png_name") or "")
                if it.get("png_ready") and png_n and SAFE_FILENAME_RX.match(png_n):
                    if self._synced_versions.get(png_n, 0) < ver and (png_n, ver) not in self._syncing_keys:
                        self._syncing_keys.add((png_n, ver))
                        to_fetch.append((png_n, ver))
        if not to_fetch:
            return

        def _bg() -> None:
            for fn, v in to_fetch:
                try:
                    self.sync_single_asset_to_local(fn, v, mode=mode)
                except Exception as exc:
                    print(f"[LIVE-SYNC-WARN] Failed auto-syncing {fn} v{v}: {exc}", flush=True)
                finally:
                    with self._lock:
                        self._syncing_keys.discard((fn, v))

        threading.Thread(target=_bg, daemon=True).start()

    def _decorate_status(self, status_data: dict[str, Any]) -> dict[str, Any]:
        out = dict(status_data)
        with self._lock:
            out["connected"] = self.connected
            out["base_url"] = self.base_url
            out["local_slug"] = self.slug
            out["local_act"] = self.act
            out["auto_sync"] = self.auto_sync
            out["synced_versions"] = dict(self._synced_versions)
            out["synced_count"] = len(self._synced_files)
        return out

    def fetch_status(self) -> dict[str, Any]:
        with self._lock:
            if not self.connected or not self.base_url or not self._token:
                return {"connected": False, "ok": True}
            base, tok = self.base_url, self._token
        try:
            st = self._upstream_json(base, tok, "GET", "/api/status", timeout=10)
            with self._lock:
                self.last_status = st
                self.last_error = None
            self._schedule_auto_sync(st)
            return self._decorate_status(st)
        except Exception as exc:
            with self._lock:
                self.last_error = str(exc)
            raise

    def forward_post(self, path: str, payload: dict[str, Any], *, timeout: int = 30) -> dict[str, Any]:
        base, tok = self._get_conn()
        res = self._upstream_json(base, tok, "POST", path, payload, timeout=timeout)
        if path == "/api/replace" and res.get("ok"):
            # Mirror replaced PNG locally too if auto_sync is ON!
            aid = str(payload.get("asset_id") or "")
            ver = int(res.get("version") or 2)
            with self._lock:
                do_sync = self.auto_sync and bool(self.slug)
                mode = str((self.last_status or {}).get("mode") or "assets")
            if do_sync and aid and SAFE_FILENAME_RX.match(aid):
                threading.Thread(
                    target=lambda: self._safe_bg_sync(aid, ver, mode),
                    daemon=True,
                ).start()
        return res

    def _safe_bg_sync(self, aid: str, ver: int, mode: str) -> None:
        try:
            self.sync_single_asset_to_local(aid, ver, mode=mode)
        except Exception:
            pass

    def stream_asset_to_handler(self, handler: BaseHTTPRequestHandler, fname: str, query_v: str = "") -> None:
        if not SAFE_FILENAME_RX.match(fname):
            raise PermissionError("Invalid live asset filename.")
        base, tok = self._get_conn()
        q = f"?v={urllib.parse.quote(query_v)}" if query_v else ""
        headers = {"Authorization": f"Bearer {tok}", "User-Agent": "studio-ui-proxy/1.0"}
        rng = handler.headers.get("Range")
        if rng:
            headers["Range"] = rng
        req = urllib.request.Request(f"{base}/api/asset/{urllib.parse.quote(fname)}{q}", headers=headers, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                handler.send_response(resp.status)
                for h_name in ("Content-Type", "Content-Length", "Content-Range", "Accept-Ranges"):
                    val = resp.headers.get(h_name)
                    if val is not None:
                        handler.send_header(h_name, val)
                handler.send_header("Cache-Control", "no-store")
                handler.end_headers()
                while True:
                    chunk = resp.read(262_144)
                    if not chunk:
                        break
                    handler.wfile.write(chunk)
        except urllib.error.HTTPError as exc:
            err_body = exc.read()
            handler.send_response(exc.code)
            handler.send_header("Content-Type", exc.headers.get("Content-Type", "application/json; charset=utf-8"))
            if exc.headers.get("Content-Range"):
                handler.send_header("Content-Range", exc.headers.get("Content-Range"))
            handler.send_header("Content-Length", str(len(err_body)))
            handler.end_headers()
            if err_body:
                handler.wfile.write(err_body)


LIVE_BRIDGE = LiveBridgeProxy()


def _try_auto_connect_live_bridge(raw_url: str) -> None:
    try:
        if not LIVE_BRIDGE.connected:
            LIVE_BRIDGE.connect(raw_url, slug=LIVE_BRIDGE.slug, act=LIVE_BRIDGE.act, auto_sync=LIVE_BRIDGE.auto_sync)
            print(f"[UI-LIVE] Auto-connected Live Review Bridge: {LIVE_BRIDGE.base_url}", flush=True)
    except Exception as exc:
        print(f"[UI-LIVE-WARN] Auto-connect skipped ({exc})", flush=True)


class ProgressTracker:
    """Structured live progress state updated from stdout, file watcher, and Kaggle poller."""

    def __init__(self) -> None:
        self.title = "Idle"
        self.command = ""
        self.steps: list[dict[str, str]] = []
        self.percent = 0
        self.indeterminate = False
        self.status_text = "Ready."
        self.last_output_ts = 0.0
        self.kaggle_url: str | None = None
        self.cloud_state: str | None = None
        self.cloud_started_ts: float = 0.0
        self.cloud_next_poll_ts: float = 0.0
        self.cloud_est_sec: int = 0
        self.files_created: list[str] = []
        self.cpp_total = 0
        self.cpp_done = 0
        self.pct_floor = 0
        self.pct_ceil = 100

    def reset(
        self,
        title: str,
        command: str,
        step_labels: list[str],
        *,
        kaggle_url: str | None = None,
        cloud_est_sec: int = 0,
        cpp_total: int = 0,
    ) -> None:
        now = time.time()
        self.title = title
        self.command = command
        self.steps = [{"label": lbl, "state": ("active" if i == 0 else "pending")} for i, lbl in enumerate(step_labels)]
        self.percent = 4
        self.indeterminate = True
        self.status_text = f"Starting {title}..."
        self.last_output_ts = now
        self.kaggle_url = kaggle_url
        self.cloud_state = None
        self.cloud_started_ts = 0.0
        self.cloud_next_poll_ts = 0.0
        self.cloud_est_sec = cloud_est_sec
        self.files_created = []
        self.cpp_total = cpp_total
        self.cpp_done = 0
        self.pct_floor = 0
        self.pct_ceil = 100

    def _map_pct(self, local_pct: int) -> int:
        span = max(1, self.pct_ceil - self.pct_floor)
        return self.pct_floor + int(span * max(0, min(100, local_pct)) / 100)

    def set_step(self, active_idx: int, local_percent: int, status_text: str, *, indeterminate: bool = False, update_pills: bool = True) -> None:
        if update_pills:
            for i, st in enumerate(self.steps):
                if i < active_idx:
                    st["state"] = "done"
                elif i == active_idx:
                    st["state"] = "active"
                else:
                    st["state"] = "pending"
        mapped = self._map_pct(local_percent)
        self.percent = max(self.percent, min(99, int(mapped)))
        self.status_text = status_text
        self.indeterminate = indeterminate

    def finish(self, rc: int) -> None:
        self.indeterminate = False
        self.cloud_next_poll_ts = 0.0
        if rc == 0:
            for st in self.steps:
                st["state"] = "done"
            self.percent = 100
            self.status_text = f"Completed successfully ({self.title})."
        else:
            marked = False
            for st in self.steps:
                if st["state"] == "active":
                    st["state"] = "error"
                    marked = True
            if not marked and self.steps:
                self.steps[-1]["state"] = "error"
            self.status_text = f"Stopped with exit code {rc} — inspect log below."

    def ingest_line(self, raw_line: str, *, is_chain: bool = False) -> None:
        self.last_output_ts = time.time()
        line = raw_line.strip()
        if not line:
            return
        cmd = self.command
        up = not is_chain

        m_lb = LIVE_BRIDGE_UI_LOG_RX.search(line)
        if m_lb:
            _u = m_lb.group(1)
            threading.Thread(
                target=lambda u=_u: _try_auto_connect_live_bridge(u),
                daemon=True,
            ).start()
        if "Staging private dataset" in line:
            self.set_step(0, 12, line, indeterminate=False, update_pills=up)
            return
        if "Dataset " in line and "indexed and ready" in line:
            self.set_step(1 if len(self.steps) > 1 else 0, 22, "Dataset indexed on Kaggle — pushing kernel...", indeterminate=False, update_pills=up)
            return
        if "action=push" in line:
            self.set_step(1 if len(self.steps) > 1 else 0, 26, line, indeterminate=False, update_pills=up)
            return
        if "action=pull" in line:
            self.set_step(max(0, len(self.steps) - 1), 90, "Downloading rendered outputs from Kaggle...", indeterminate=True, update_pills=up)
            return

        if cmd == "manifest":
            if "[STEP 1/4]" in line:
                self.set_step(0, 15, "Scoring YouTube hooks & linting title (0 tokens)...", indeterminate=False, update_pills=up)
            elif "[STEP 2/4]" in line:
                self.set_step(1, 35, "Subagent 01 (gemini-helium-high) building shot & asset manifests...", indeterminate=True, update_pills=up)
            elif "[STEP 3/4]" in line:
                self.set_step(2, 75, "Validating shot_manifest.json & asset_manifest.json...", indeterminate=False, update_pills=up)
            elif "[STEP 4/4]" in line:
                self.set_step(3, 88, "Scaffolding .story/ mirror & running story check...", indeterminate=False, update_pills=up)
        elif cmd == "previs":
            if "Running 02-cpp-previs-lead.md" in line:
                self.set_step(0, 20, line, indeterminate=True, update_pills=up)
            elif "g++" in line and "rasterizer.cpp" in line:
                self.set_step(1, 42, "Compiling local C++20 OpenMP rasterizer...", indeterminate=True, update_pills=up)
            elif "[OK] Rendered " in line:
                self.cpp_done += 1
                frac = min(1.0, self.cpp_done / max(1, self.cpp_total or self.cpp_done))
                self.set_step(1, int(45 + 30 * frac), f"Rendered C++20 previs ({self.cpp_done}/{max(self.cpp_done, self.cpp_total)}): {line}", indeterminate=False, update_pills=up)
            elif "Running 04-qc-and-editor.md" in line:
                self.set_step(2, 82, "Subagent 04 auditing C++20 contact sheets...", indeterminate=True, update_pills=up)
        elif cmd == "compile":
            if "[QUOTA]" in line:
                self.set_step(0, 18, line, indeterminate=False, update_pills=up)
            elif "03-h3-prompt-compiler.md" in line:
                self.set_step(1, 35, "Subagent 03 (gemini-helium-xhigh) compiling H3-Context-IR prompts...", indeterminate=True, update_pills=up)
            elif "prompts compiled and passed" in line:
                self.set_step(2, 95, line, indeterminate=False, update_pills=up)
        elif cmd == "qc":
            if "[QUOTA]" in line:
                self.set_step(0, 15, line, indeterminate=False, update_pills=up)
            elif "04-qc-and-editor.md" in line:
                self.set_step(1, 35, "Subagent 04 running offline visual QC (watch + probe.py)...", indeterminate=True, update_pills=up)
            elif "[ESCALATE]" in line:
                self.set_step(2, 78, "Escalating prompt fix to Subagent 03 (xhigh)...", indeterminate=True, update_pills=up)
        elif cmd == "finalize":
            if "05-schema-glue.md" in line:
                self.set_step(0, 12, "Subagent 05 building edit_plan.json & youtube_package.json...", indeterminate=True, update_pills=up)
            elif "[STEP 1/4]" in line:
                self.set_step(1, 32, "FFmpeg 1/4: Splicing takes, transitions & optical film finish...", indeterminate=True, update_pills=up)
            elif "[STEP 2/4]" in line:
                self.set_step(2, 56, "FFmpeg 2/4: Mastering 4-stem cinema audio (reverb, ambience, -14 LUFS)...", indeterminate=True, update_pills=up)
            elif "[STEP 3/4]" in line:
                self.set_step(3, 76, "FFmpeg 3/4: Muxing final 1920x1088 master MP4...", indeterminate=True, update_pills=up)
            elif "[STEP 4/4]" in line:
                self.set_step(4, 88, "FFmpeg 4/4: Exporting 1080x1920 vertical YouTube Shorts...", indeterminate=True, update_pills=up)
        elif cmd == "init":
            if "rea-video" in line:
                self.set_step(0, 45, "Running read-only rea-video reference analysis...", indeterminate=True, update_pills=up)
            elif "[OK] Project " in line:
                self.set_step(1, 95, line, indeterminate=False, update_pills=up)

    def to_dict(self) -> dict[str, Any]:
        now = time.time()
        pct = self.percent
        if self.cloud_state == "RUNNING" and self.cloud_started_ts > 0 and self.cloud_est_sec > 0:
            cloud_elapsed = max(0.0, now - self.cloud_started_ts)
            local_est = 30 + int(56 * min(0.96, cloud_elapsed / self.cloud_est_sec))
            pct = max(pct, self._map_pct(local_est))
        return {
            "title": self.title,
            "steps": self.steps,
            "percent": pct,
            "indeterminate": self.indeterminate,
            "status_text": self.status_text,
            "seconds_since_output": round(max(0.0, now - self.last_output_ts), 1) if self.last_output_ts else 0.0,
            "kaggle_url": self.kaggle_url,
            "cloud_state": self.cloud_state,
            "cloud_elapsed_sec": round(max(0.0, now - self.cloud_started_ts), 1) if self.cloud_started_ts else 0.0,
            "cloud_est_sec": self.cloud_est_sec,
            "cloud_next_poll_in": max(0, int(round(self.cloud_next_poll_ts - now))) if self.cloud_next_poll_ts > now else 0,
            "files_created": self.files_created[-8:],
            "files_created_count": len(self.files_created),
        }


class JobRunner:
    """Single active foreground job / multi-step automation chain with live progress + SSE."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._cond = threading.Condition(self._lock)
        self.job_id = 0
        self.running = False
        self.display_cmd = ""
        self.exit_code: int | None = None
        self.started_at = 0.0
        self.lines: list[tuple[int, str]] = []
        self._seq = 0
        self._proc: subprocess.Popen[str] | None = None
        self._stop_event = threading.Event()
        self.progress = ProgressTracker()
        self._is_chain = False

    def _append(self, text: str, *, parse_progress: bool = True) -> None:
        with self._cond:
            self._seq += 1
            self.lines.append((self._seq, text))
            if len(self.lines) > 4000:
                self.lines = self.lines[-3000:]
            if parse_progress:
                self.progress.ingest_line(text, is_chain=self._is_chain)
            self._cond.notify_all()

    def _run_subprocess(self, argv: list[str], *, capture_text: bool = False) -> tuple[int, str]:
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        captured: list[str] = []
        proc = subprocess.Popen(
            argv,
            cwd=str(STUDIO_ROOT),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        with self._lock:
            self._proc = proc
        try:
            assert proc.stdout is not None
            for line in proc.stdout:
                if capture_text:
                    captured.append(line)
                self._append(line)
            rc = proc.wait()
        finally:
            with self._lock:
                self._proc = None
        return rc, "".join(captured)

    def _start_file_watcher(self, watch_dirs: list[Path]) -> tuple[threading.Event, threading.Thread | None]:
        stop_ev = threading.Event()
        dirs = [d for d in watch_dirs if d is not None]
        if not dirs:
            return stop_ev, None
        initial: set[str] = set()
        for wd in dirs:
            if wd.exists():
                for p in wd.rglob("*"):
                    if p.is_file():
                        initial.add(str(p))

        def _watch() -> None:
            seen = set(initial)
            while not stop_ev.wait(1.2):
                new_items: list[str] = []
                for wd in dirs:
                    if not wd.exists():
                        continue
                    for p in sorted(wd.rglob("*")):
                        if not p.is_file():
                            continue
                        sp = str(p)
                        if sp not in seen:
                            seen.add(sp)
                            new_items.append(p.name)
                if new_items:
                    with self._cond:
                        self.progress.files_created.extend(new_items)
                        self._seq += 1
                        self._cond.notify_all()

        th = threading.Thread(target=_watch, daemon=True)
        th.start()
        return stop_ev, th

    def _estimate_cpp_shots(self, payload: dict[str, Any]) -> int:
        if payload.get("command") != "previs" or not payload.get("slug"):
            return 0
        sm = read_json_safe(PROJECTS_DIR / str(payload["slug"]) / "01_bible" / "shot_manifest.json")
        if not isinstance(sm, dict):
            return 0
        act = int(payload.get("act", 1) or 1)
        return sum(1 for s in sm.get("shots", []) if int(s.get("act", 0)) == act and s.get("previs_mode") in ("cpp_layout", "cpp_choreo_dump"))

    def _estimate_cloud_sec(self, payload: dict[str, Any]) -> int:
        cmd = str(payload.get("command", ""))
        if cmd == "assets":
            return CLOUD_ESTIMATED_SEC["assets_A" if str(payload.get("node", "A")).upper() == "A" else "assets_B"]
        st = str(payload.get("stage", ""))
        if st == "nodeA":
            return CLOUD_ESTIMATED_SEC["nodeA"]
        if st == "audio":
            return CLOUD_ESTIMATED_SEC["audio"]
        if payload.get("pilot"):
            return CLOUD_ESTIMATED_SEC["nodeB_pilot"]
        if payload.get("retry_only"):
            return CLOUD_ESTIMATED_SEC["nodeB_retry"]
        return CLOUD_ESTIMATED_SEC["nodeB_full"]

    def _execute_one_step(self, payload: dict[str, Any], *, is_chain: bool = False) -> int:
        """Execute a single step (local command OR full cloud push->watch->pull)."""
        cloud_mode = str(payload.get("cloud_mode", "") or "").strip()
        cmd = str(payload.get("command", ""))

        if payload.get("slug"):
            LIVE_BRIDGE.set_context(slug=str(payload.get("slug")), act=int(payload.get("act") or 1))
        with self._cond:
            self.progress.command = cmd
            self.progress.kaggle_url = resolve_public_kaggle_url(cmd, payload)
            self.progress.cpp_total = self._estimate_cpp_shots(payload)
            self.progress.cpp_done = 0
            self.progress.cloud_state = None
            self.progress.cloud_started_ts = 0.0
            self.progress.cloud_next_poll_ts = 0.0
            self.progress.cloud_est_sec = self._estimate_cloud_sec(payload) if cloud_mode else 0
            self._seq += 1
            self._cond.notify_all()

        if cloud_mode not in ("push_watch_pull", "watch_pull"):
            argv, disp = build_cli_argv(payload)
            self._append(f"\n$ {disp}\n", parse_progress=False)
            rc, _ = self._run_subprocess(argv)
            return rc

        if cmd not in ("assets", "render"):
            raise ValueError("Cloud auto-watch is only valid for `assets` and `render` commands.")
        poll_interval = max(1, min(120, int(payload.get("poll_interval_sec", 15))))
        base_p = {k: v for k, v in payload.items() if k not in ("push", "poll", "pull", "cloud_mode", "poll_interval_sec")}
        push_argv, push_disp = build_cli_argv({**base_p, "push": True})
        poll_argv, _ = build_cli_argv({**base_p, "poll": True})
        pull_argv, _ = build_cli_argv({**base_p, "pull": True})

        watch_step_idx = 2 if cloud_mode == "push_watch_pull" else 1
        pull_step_idx = len(self.progress.steps) - 1
        est_sec = self._estimate_cloud_sec(payload)

        if cloud_mode == "push_watch_pull":
            self._append(f"\n[CLOUD 1/3] Staging inputs & pushing job to Kaggle...\n$ {push_disp}\n", parse_progress=False)
            rc_push, _ = self._run_subprocess(push_argv)
            if rc_push != 0 or self._stop_event.is_set():
                return rc_push if rc_push != 0 else 130

        with self._cond:
            self.progress.set_step(watch_step_idx, 28, "Waiting for Kaggle GPU allocation (QUEUED)...", indeterminate=True, update_pills=not is_chain)
            self.progress.cloud_state = "QUEUED"
            self.progress.cloud_started_ts = time.time()
            self._seq += 1
            self._cond.notify_all()

        if payload.get("dry_run"):
            self._append("\n[DRY-RUN] Skipping live Kaggle poll loop.\n", parse_progress=False)
            rc_pull, _ = self._run_subprocess(pull_argv)
            return rc_pull

        self._append(f"\n[CLOUD 2/3] Live-watching Kaggle status every {poll_interval}s (click Stop anytime)...\n", parse_progress=False)
        poll_num = 0
        while not self._stop_event.is_set():
            poll_num += 1
            rc_poll, poll_out = self._run_subprocess(poll_argv, capture_text=True)
            k_state = parse_kaggle_status(poll_out)
            now = time.time()
            with self._cond:
                self.progress.cloud_state = k_state
                if k_state == "RUNNING":
                    elapsed_m = int((now - self.progress.cloud_started_ts) // 60)
                    elapsed_s = int((now - self.progress.cloud_started_ts) % 60)
                    est_m = max(1, int(round(est_sec / 60)))
                    self.progress.set_step(
                        watch_step_idx,
                        32,
                        f"Kaggle GPU is RUNNING ({elapsed_m:02d}m {elapsed_s:02d}s elapsed · est ~{est_m}m · poll #{poll_num})",
                        indeterminate=False,
                        update_pills=not is_chain,
                    )
                elif k_state == "QUEUED":
                    self.progress.set_step(
                        watch_step_idx,
                        28,
                        (f"Kaggle T4 x2 QUEUED > 5m ({int((now - self.progress.cloud_started_ts)//60)}m · poll #{poll_num}) — check Open Live Kaggle Logs ↗"
                         if (now - self.progress.cloud_started_ts) > 300
                         else f"Kaggle job is QUEUED waiting for 2x T4 GPU (poll #{poll_num})..."),
                        indeterminate=True,
                        update_pills=not is_chain,
                    )
                elif k_state == "COMPLETE":
                    self.progress.set_step(pull_step_idx, 90, "Kaggle job COMPLETE! Auto-pulling rendered files...", indeterminate=True, update_pills=not is_chain)
                elif k_state in ("ERROR", "CANCELLED"):
                    self.progress.status_text = f"Kaggle job returned {k_state}!"
                self._seq += 1
                self._cond.notify_all()

            if k_state == "COMPLETE":
                break
            if k_state in ("ERROR", "CANCELLED"):
                self._append(f"\n[CLOUD ERROR] Kaggle kernel ended with state: {k_state}. Pulling logs/partial outputs...\n", parse_progress=False)
                self._run_subprocess(pull_argv)
                return 1
            if rc_poll != 0:
                self._append(f"[WARN] Poll #{poll_num} returned exit {rc_poll}; retrying in {poll_interval}s...\n", parse_progress=False)

            next_ts = time.time() + poll_interval
            with self._cond:
                self.progress.cloud_next_poll_ts = next_ts
                self._seq += 1
                self._cond.notify_all()
            while time.time() < next_ts and not self._stop_event.is_set():
                time.sleep(0.25)

        if self._stop_event.is_set():
            return 130

        with self._cond:
            self.progress.cloud_next_poll_ts = 0.0
            self.progress.set_step(pull_step_idx, 92, "Downloading completed outputs from Kaggle...", indeterminate=True, update_pills=not is_chain)
            self._seq += 1
            self._cond.notify_all()
        self._append("\n[CLOUD 3/3] Kaggle COMPLETE — auto-pulling outputs to laptop...\n", parse_progress=False)
        rc_pull, _ = self._run_subprocess(pull_argv)
        return rc_pull

    def start(self, payload: dict[str, Any]) -> tuple[int, str]:
        if isinstance(payload.get("chain"), list):
            return self.start_chain(payload)

        # Validate argv upfront before starting worker thread
        cloud_mode = str(payload.get("cloud_mode", "") or "").strip()
        if cloud_mode in ("push_watch_pull", "watch_pull"):
            base_p = {k: v for k, v in payload.items() if k not in ("push", "poll", "pull", "cloud_mode", "poll_interval_sec")}
            _, disp = build_cli_argv({**base_p, "push": True})
            display_cmd = f"{disp} -> [live poll] -> --pull" if cloud_mode == "push_watch_pull" else f"[live poll] -> --pull ({payload.get('command')})"
        else:
            _, display_cmd = build_cli_argv(payload)

        title, step_labels = make_step_plan(payload, cloud_mode=cloud_mode or None)
        watch_dir = resolve_watch_dir(payload)
        kaggle_url = resolve_public_kaggle_url(str(payload.get("command", "")), payload)
        est_sec = self._estimate_cloud_sec(payload) if cloud_mode else 0
        cpp_total = self._estimate_cpp_shots(payload)

        with self._cond:
            if self.running:
                raise RuntimeError("A studio command is already running. Wait for it to finish or click Stop.")
            self.job_id += 1
            jid = self.job_id
            self.running = True
            self._is_chain = False
            self.display_cmd = display_cmd
            self.exit_code = None
            self.started_at = time.time()
            self._stop_event.clear()
            self.lines = []
            self.progress.reset(title, str(payload.get("command", "")), step_labels, kaggle_url=kaggle_url, cloud_est_sec=est_sec, cpp_total=cpp_total)
            self._seq += 1
            self.lines.append((self._seq, f"=== {title} ===\n"))
            self._cond.notify_all()

        def _worker() -> None:
            fw_stop, _ = self._start_file_watcher([watch_dir] if watch_dir else [])
            rc = 1
            try:
                rc = self._execute_one_step(payload, is_chain=False)
            except Exception as exc:
                self._append(f"\n[UI ERROR] {type(exc).__name__}: {exc}\n", parse_progress=False)
                rc = 1
            finally:
                fw_stop.set()
                with self._cond:
                    self.running = False
                    self.exit_code = rc
                    self.progress.finish(rc)
                    self._seq += 1
                    self.lines.append((self._seq, f"\n[FINISHED] exit_code={rc}\n"))
                    self._cond.notify_all()

        threading.Thread(target=_worker, daemon=True).start()
        return jid, display_cmd

    def start_chain(self, payload: dict[str, Any]) -> tuple[int, str]:
        """Run a validated multi-step automation chain cleanly in sequence."""
        raw_steps = payload.get("chain", [])
        if not raw_steps or len(raw_steps) > 6:
            raise ValueError("Automation chain must contain between 1 and 6 steps.")
        title = str(payload.get("title") or "Automated Studio Pipeline").strip()
        step_labels: list[str] = []
        watch_dirs: list[Path] = []
        for st in raw_steps:
            if not isinstance(st, dict):
                raise ValueError("Each chain step must be an object.")
            cm = str(st.get("cloud_mode", "") or "").strip()
            if cm in ("push_watch_pull", "watch_pull"):
                base_p = {k: v for k, v in st.items() if k not in ("push", "poll", "pull", "cloud_mode", "poll_interval_sec", "label")}
                build_cli_argv({**base_p, "push": True})
            else:
                build_cli_argv(st)
            st_title, _ = make_step_plan(st, cloud_mode=cm or None)
            step_labels.append(str(st.get("label") or st_title))
            wd = resolve_watch_dir(st)
            if wd and wd not in watch_dirs:
                watch_dirs.append(wd)

        display_cmd = "  ->  ".join(step_labels)
        with self._cond:
            if self.running:
                raise RuntimeError("A studio command is already running. Wait for it to finish or click Stop.")
            self.job_id += 1
            jid = self.job_id
            self.running = True
            self._is_chain = True
            self.display_cmd = display_cmd
            self.exit_code = None
            self.started_at = time.time()
            self._stop_event.clear()
            self.lines = []
            self.progress.reset(title, str(raw_steps[0].get("command", "")), step_labels)
            self._seq += 1
            self.lines.append((self._seq, f"=== AUTO-PIPELINE: {title} ({len(raw_steps)} steps) ===\n"))
            self._cond.notify_all()

        def _worker() -> None:
            fw_stop, _ = self._start_file_watcher(watch_dirs)
            rc = 0
            try:
                n = len(raw_steps)
                for idx, st in enumerate(raw_steps):
                    if self._stop_event.is_set():
                        rc = 130
                        break
                    lbl = step_labels[idx]
                    with self._cond:
                        self.progress.pct_floor = int(idx * 100 / n)
                        self.progress.pct_ceil = int((idx + 1) * 100 / n)
                        self.progress.set_step(idx, 5, f"Step {idx + 1}/{n}: {lbl}...", indeterminate=True, update_pills=True)
                        self._seq += 1
                        self._cond.notify_all()
                    self._append(f"\n==================== [{idx + 1}/{n}] {lbl} ====================\n", parse_progress=False)
                    rc = self._execute_one_step(st, is_chain=True)
                    if rc != 0:
                        break
            except Exception as exc:
                self._append(f"\n[UI ERROR] {type(exc).__name__}: {exc}\n", parse_progress=False)
                rc = 1
            finally:
                fw_stop.set()
                with self._cond:
                    self.running = False
                    self._is_chain = False
                    self.exit_code = rc
                    self.progress.finish(rc)
                    self._seq += 1
                    self.lines.append((self._seq, f"\n[FINISHED] exit_code={rc}\n"))
                    self._cond.notify_all()

        threading.Thread(target=_worker, daemon=True).start()
        return jid, display_cmd

    def stop(self) -> bool:
        self._stop_event.set()
        with self._lock:
            proc = self._proc
        if proc is not None:
            try:
                proc.terminate()
                self._append("\n[UI] Sent terminate signal to active job...\n", parse_progress=False)
                return True
            except Exception:
                return False
        if self.running:
            self._append("\n[UI] Cancelled active pipeline / cloud watch.\n", parse_progress=False)
            return True
        return False

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "job_id": self.job_id,
                "running": self.running,
                "display_cmd": self.display_cmd,
                "exit_code": self.exit_code,
                "seq": self._seq,
                "started_at": self.started_at,
                "elapsed_sec": round(time.time() - self.started_at, 1) if (self.running and self.started_at) else 0.0,
                "progress": self.progress.to_dict(),
                "live_bridge": LIVE_BRIDGE.public_summary(),
            }

    def wake_waiters(self) -> None:
        with self._cond:
            self._cond.notify_all()

    def wait_for_updates(self, last_seq: int, timeout: float = 1.0) -> tuple[list[tuple[int, str]], dict[str, Any]]:
        with self._cond:
            if self._seq <= last_seq:
                self._cond.wait(timeout=timeout)
            new_lines = [(s, t) for (s, t) in self.lines if s > last_seq]
            snap = {
                "job_id": self.job_id,
                "running": self.running,
                "display_cmd": self.display_cmd,
                "exit_code": self.exit_code,
                "seq": self._seq,
                "started_at": self.started_at,
                "elapsed_sec": round(time.time() - self.started_at, 1) if (self.running and self.started_at) else 0.0,
                "progress": self.progress.to_dict(),
                "live_bridge": LIVE_BRIDGE.public_summary(),
            }
            return new_lines, snap


JOB_RUNNER = JobRunner()


HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>AI Animation Studio — Automated Live Control Panel</title>
<style>
:root {
  --bg: #0f141c;
  --panel: #161d28;
  --panel-2: #1c2533;
  --border: #2a364a;
  --text: #e6edf7;
  --muted: #93a3ba;
  --accent: #e8a847;
  --accent-2: #5ea8b8;
  --ok: #38b87c;
  --warn: #e8a847;
  --err: #e05a6d;
  --radius: 10px;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: Inter, ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
  background: var(--bg);
  color: var(--text);
  display: grid;
  grid-template-columns: 286px 1fr;
  min-height: 100vh;
}
aside {
  background: #121822;
  border-right: 1px solid var(--border);
  padding: 16px 13px;
  display: flex;
  flex-direction: column;
  gap: 14px;
  height: 100vh;
  overflow-y: auto;
}
.brand { padding-bottom: 11px; border-bottom: 1px solid var(--border); }
.brand h1 { font-size: 16px; margin: 0 0 3px; color: var(--accent); letter-spacing: .3px; }
.brand span { font-size: 12px; color: var(--muted); }
.section-label { font-size: 11px; text-transform: uppercase; letter-spacing: .8px; color: var(--muted); margin: 4px 0 6px; }
.btn {
  border: 1px solid var(--border); background: var(--panel-2); color: var(--text);
  padding: 8px 12px; border-radius: 8px; font-size: 13px; font-weight: 500;
  cursor: pointer; transition: .15s; display: inline-flex; align-items: center; justify-content: center; gap: 6px;
  text-decoration: none;
}
.btn:hover:not(:disabled) { border-color: var(--accent-2); background: #232f42; }
.btn:disabled { opacity: .45; cursor: not-allowed; }
.btn.primary { background: var(--accent); color: #141414; border-color: var(--accent); font-weight: 700; }
.btn.primary:hover:not(:disabled) { background: #f3b85b; border-color: #f3b85b; }
.btn.ok { background: #1c3b2f; border-color: var(--ok); color: #9ff0c8; }
.btn.ok:hover:not(:disabled) { background: #234d3d; }
.btn.cyan { background: #16323d; border-color: var(--accent-2); color: #a7e4f2; }
.btn.danger { background: #3b1d24; border-color: var(--err); color: #ffb3be; }
.btn.sm { padding: 5px 10px; font-size: 12px; }
.proj-list { display: flex; flex-direction: column; gap: 6px; max-height: 28vh; overflow-y: auto; }
.proj-item {
  text-align: left; width: 100%; padding: 9px 10px; border-radius: 8px;
  border: 1px solid var(--border); background: var(--panel); color: var(--text); cursor: pointer;
}
.proj-item.active { border-color: var(--accent); background: #1e2736; }
.proj-item .p-title { font-size: 13px; font-weight: 600; display: flex; justify-content: space-between; }
.proj-item .p-meta { font-size: 11px; color: var(--muted); margin-top: 3px; }
.voice-box { background: var(--panel); border: 1px solid var(--border); border-radius: 8px; padding: 8px; font-size: 12px; max-height: 28vh; overflow-y: auto; display: flex; flex-direction: column; gap: 8px; }
.voice-card { padding-bottom: 7px; border-bottom: 1px dashed #222c3c; }
.voice-card:last-child { border-bottom: none; padding-bottom: 0; }
.voice-card audio { width: 100%; height: 28px; margin-top: 4px; }
.pill {
  font-size: 11px; padding: 2px 8px; border-radius: 999px;
  border: 1px solid var(--border); background: var(--panel-2); color: var(--muted);
  display: inline-flex; align-items: center; gap: 5px;
}
.pill.ok { border-color: var(--ok); color: #8de6ba; background: #143225; }
.pill.warn { border-color: var(--warn); color: #f6ca7c; background: #312512; }
.pill.err { border-color: var(--err); color: #f8a4b0; background: #34171e; }
.pill.active { border-color: var(--accent-2); color: #b2ecfa; background: #142c36; }

main {
  display: grid;
  grid-template-rows: 1fr 312px;
  height: 100vh;
  overflow: hidden;
}
.workspace { padding: 18px 24px; overflow-y: auto; }
.card { background: var(--panel); border: 1px solid var(--border); border-radius: var(--radius); padding: 16px 18px; margin-bottom: 15px; }
.card h2 { margin: 0 0 8px; font-size: 17px; display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.card h3 { margin: 0 0 8px; font-size: 14px; color: var(--accent); display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.subtext { font-size: 12.5px; color: var(--muted); margin: 0 0 12px; line-height: 1.45; }
.grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
label.field { display: flex; flex-direction: column; gap: 5px; font-size: 12.5px; color: var(--muted); margin-bottom: 12px; }
input[type="text"], input[type="number"], select, textarea {
  background: #0d1219; border: 1px solid var(--border); border-radius: 8px;
  color: var(--text); padding: 9px 11px; font-size: 13.5px; font-family: inherit;
}
textarea { min-height: 105px; resize: vertical; line-height: 1.45; }
textarea.mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 12px; min-height: 260px; resize: vertical; }
textarea.expanded { min-height: 620px; }
.ta-meta { font-size: 11.5px; color: var(--muted); margin-top: 4px; display: flex; justify-content: space-between; align-items: center; }
.choice-group { display: flex; gap: 8px; flex-wrap: wrap; }
.choice-btn {
  flex: 1; min-width: 100px; padding: 10px 12px; border-radius: 8px;
  border: 1px solid var(--border); background: #101620; color: var(--text); cursor: pointer; text-align: left;
}
.choice-btn.selected { border-color: var(--accent); background: #241f14; }
.choice-btn strong { display: block; font-size: 13px; }
.choice-btn small { font-size: 11px; color: var(--muted); }
.cmd-preview {
  background: #0b0f15; border: 1px solid #222d3f; border-radius: 8px;
  padding: 9px 12px; font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 12px; color: #9ec5e6; overflow-x: auto; margin: 10px 0 14px;
}
.row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.tabs { display: flex; gap: 6px; margin-bottom: 12px; flex-wrap: wrap; }
.tab-btn {
  padding: 6px 13px; border-radius: 7px; border: 1px solid var(--border);
  background: #101620; color: var(--muted); cursor: pointer; font-size: 13px; font-weight: 600;
}
.tab-btn.active { background: var(--accent); color: #141414; border-color: var(--accent); }
.step-row { padding: 12px 0; border-top: 1px solid #222c3c; display: flex; flex-direction: column; gap: 8px; }
.step-row:first-of-type { border-top: none; padding-top: 4px; }

/* Rich Asset & Media Preview Galleries */
.media-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(168px, 1fr)); gap: 10px; margin-top: 10px; }
.media-card {
  background: #0d121a; border: 1px solid var(--border); border-radius: 8px;
  overflow: hidden; display: flex; flex-direction: column;
}
.media-card img {
  width: 100%; height: 118px; object-fit: cover; cursor: zoom-in; background: #080b10; display: block;
}
.media-card video { width: 100%; height: 124px; background: #000; display: block; }
.media-card .m-cap {
  padding: 6px 8px; font-size: 11.5px; color: var(--text);
  display: flex; justify-content: space-between; gap: 6px; align-items: center;
}
.media-card .m-cap span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.video-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(250px, 1fr)); gap: 10px; margin-top: 10px; }
.video-grid .media-card video { height: 152px; }
.audio-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 8px; margin-top: 8px; }
.audio-card {
  background: #0d121a; border: 1px solid var(--border); border-radius: 8px; padding: 8px 10px;
}
.audio-card .a-title { font-size: 12px; margin-bottom: 5px; display: flex; justify-content: space-between; color: var(--text); }
.audio-card audio { width: 100%; height: 30px; }

/* Fullscreen Image Lightbox */
.lightbox {
  position: fixed; inset: 0; background: rgba(7, 10, 15, .92); z-index: 200;
  display: none; flex-direction: column; align-items: center; justify-content: center; padding: 20px;
}
.lightbox.open { display: flex; }
.lightbox img { max-width: 92vw; max-height: 82vh; border-radius: 8px; border: 1px solid var(--border); box-shadow: 0 18px 60px rgba(0,0,0,.6); }
.lightbox-bar { margin-top: 12px; display: flex; gap: 12px; align-items: center; font-size: 13px; }
.doc-modal-box {
  width: min(980px, 94vw); max-height: 86vh; background: #101620; border: 1px solid var(--border);
  border-radius: 10px; display: flex; flex-direction: column; overflow: hidden; box-shadow: 0 20px 60px rgba(0,0,0,.7);
}
.doc-modal-head {
  padding: 10px 14px; background: #161f2e; border-bottom: 1px solid var(--border);
  display: flex; justify-content: space-between; align-items: center; gap: 10px;
}
.doc-modal-body {
  margin: 0; padding: 14px 16px; overflow: auto; flex: 1;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 12px; line-height: 1.48; color: #dbe6f5; white-space: pre-wrap; word-break: break-word;
}
.file-row {
  display: flex; align-items: center; justify-content: space-between; gap: 8px;
  padding: 5px 8px; border-bottom: 1px dashed #222c3c; font-size: 12px;
}
.file-row:last-child { border-bottom: none; }

/* Progress Bars & Live Dock */
.pbar-track {
  width: 100%; height: 9px; border-radius: 999px; background: #0c1118;
  border: 1px solid #243145; overflow: hidden; position: relative;
}
.pbar-fill {
  height: 100%; border-radius: 999px;
  background: linear-gradient(90deg, var(--accent-2), var(--accent));
  transition: width .35s ease;
}
.pbar-fill.done { background: linear-gradient(90deg, #2b9a66, var(--ok)); }
.pbar-fill.err { background: var(--err); }
.pbar-fill.pulse {
  background: linear-gradient(90deg, var(--accent-2) 0%, var(--accent) 50%, var(--accent-2) 100%);
  background-size: 200% 100%;
  animation: shimmer 1.6s linear infinite;
}
@keyframes shimmer { 0% { background-position: 200% 0; } 100% { background-position: -200% 0; } }
.dot { width: 8px; height: 8px; border-radius: 50%; background: var(--muted); display: inline-block; }
.dot.live { background: var(--accent); box-shadow: 0 0 8px var(--accent); animation: blink 1s infinite; }
.dot.ok { background: var(--ok); }
.dot.err { background: var(--err); }
@keyframes blink { 0%,100% { opacity: 1; } 50% { opacity: .35; } }

.live-dock {
  background: #0a0e14; border-top: 2px solid var(--border);
  display: flex; flex-direction: column; overflow: hidden;
}
.progress-strip {
  padding: 10px 14px 9px; background: #111824; border-bottom: 1px solid var(--border);
  display: flex; flex-direction: column; gap: 7px;
}
.step-pills { display: flex; gap: 6px; flex-wrap: wrap; align-items: center; }
.console-pre {
  margin: 0; padding: 9px 14px; overflow-y: auto; flex: 1;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 12px; line-height: 1.42; color: #d4e0ef; white-space: pre-wrap; word-break: break-word;
}
.toast {
  position: fixed; right: 20px; top: 18px; background: #1b2f26;
  border: 1px solid var(--ok); color: #b8f5d6; padding: 9px 14px;
  border-radius: 8px; font-size: 13px; display: none; z-index: 250;
}
details summary { cursor: pointer; font-size: 12.5px; color: var(--accent-2); user-select: none; margin-top: 6px; }

/* Persistent Live One-by-One Kaggle Review & Warm Remake Panel (outside #workspace so playback NEVER resets!) */
.main-scroll { overflow-y: auto; display: flex; flex-direction: column; }
.workspace { padding: 16px 24px 24px; overflow: visible; }
.live-panel {
  margin: 14px 24px 0; background: #121a27; border: 1px solid #35507a;
  border-radius: var(--radius); padding: 14px 16px; display: none;
}
.live-panel.open { display: block; }
.live-head { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; justify-content: space-between; margin-bottom: 10px; }
.live-connect-bar { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-bottom: 10px; background: #0d131d; border: 1px solid var(--border); border-radius: 8px; padding: 8px 10px; }
.live-connect-bar input[type="text"] { flex: 1; min-width: 280px; padding: 6px 10px; font-size: 12.5px; }
.live-hold { background: #1b2844; border: 1px solid #4469bd; border-radius: 8px; padding: 9px 12px; margin-bottom: 10px; display: none; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; font-size: 12.5px; }
.live-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(310px, 1fr)); gap: 12px; margin-top: 8px; }
.live-card { background: var(--panel); border: 1px solid var(--border); border-radius: 10px; overflow: hidden; display: flex; flex-direction: column; }
.live-card.pending_review { border-color: var(--warn); box-shadow: 0 0 0 1px rgba(232,168,71,.25); }
.live-card.approved { border-color: #267349; }
.live-card.rendering, .live-card.remake_queued { border-color: var(--accent-2); }
.live-card-hd { display: flex; justify-content: space-between; align-items: center; padding: 8px 10px; border-bottom: 1px solid var(--border); gap: 6px; font-size: 12.5px; font-weight: 700; }
.live-card-media { background: #080b10; min-height: 175px; display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 4px; }
.live-card-media.rgba { background: repeating-conic-gradient(#1f2633 0% 25%, #141923 0% 50%) 50%/18px 18px; }
.live-card-media img { max-width: 100%; max-height: 240px; object-fit: contain; cursor: zoom-in; display: block; border-radius: 4px; }
.live-card-media video { width: 100%; max-height: 240px; background: #000; display: block; }
.live-card-media .wt-frame { width: 100%; max-height: 120px; object-fit: contain; border-top: 1px solid var(--border); background: #fff; margin-top: 4px; }
.live-card-media audio { width: 100%; }
.live-script { width: 100%; font-size: 11.5px; color: #cdd8ea; background: #101520; border: 1px solid var(--border); border-radius: 6px; padding: 7px 9px; max-height: 92px; overflow: auto; white-space: pre-wrap; margin-top: 6px; }
.live-card-meta { padding: 6px 10px; font-size: 11.5px; color: var(--muted); display: flex; flex-wrap: wrap; gap: 8px; }
.live-card-act { padding: 8px 10px; border-top: 1px solid var(--border); display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
</style>
</head>
<body>
<aside>
  <div class="brand">
    <h1>AI Animation Studio</h1>
    <span>Painted CGI × A Silent Voice</span>
  </div>
  <button class="btn primary" onclick="showNewFilm()">+ New Film Project</button>
  <div>
    <div class="section-label">Projects</div>
    <div id="projList" class="proj-list"></div>
  </div>
  <div>
    <div class="section-label">Voice Library (Play & Preview)</div>
    <div id="voiceBox" class="voice-box"></div>
  </div>
  <div style="margin-top:auto;">
    <div class="section-label">Studio Utilities</div>
    <div class="row">
      <button class="btn sm" onclick="runCmd({command:'doctor'})">Doctor</button>
      <button class="btn sm" onclick="runCmd({command:'quota'})">Quota</button>
      <button class="btn sm" title="Verify & zip all 10 locked Web Gemini Skill files (SKILL.md + 01..09) without overwriting verbatim modules" onclick="runCmd({command:'export-web-skill', zip:true})">Web Skill ZIP</button>
    </div>
  </div>
</aside>

<main>
  <div class="main-scroll">
    <section id="liveReviewPanel" class="live-panel">
      <div class="live-head">
        <div class="row">
          <span id="liveBridgeDot" class="dot"></span>
          <strong style="font-size:14px;color:var(--accent);">Live One-by-One Kaggle Review &amp; Warm Remake</strong>
          <span id="liveBridgeBadge" class="pill">Disconnected</span>
        </div>
        <div class="row">
          <select id="liveModeSel" onchange="liveSetMode(this.value)" style="padding:5px 8px;font-size:12px;">
            <option value="continuous">Continuous Stream + Warm Remake</option>
            <option value="pause_each">Strict Pause After Every Asset</option>
          </select>
          <label style="font-size:11.5px;color:var(--muted);display:flex;align-items:center;gap:4px;">
            <input id="liveAutoSyncCb" type="checkbox" checked onchange="liveSetAutoSync(this.checked)" /> Auto-Sync to Project
          </label>
          <button class="btn sm ok" onclick="liveApprove('*')">Approve All Ready</button>
          <button class="btn sm" onclick="liveExtend()">+5m Hold</button>
          <button class="btn sm danger" onclick="liveFinish()">Lock All &amp; Stop Kaggle</button>
          <button class="btn sm" onclick="toggleLivePanel(false)">Hide</button>
        </div>
      </div>
      <div class="live-connect-bar">
        <input id="liveBridgeInput" type="text" placeholder="Paste [LIVE-BRIDGE-UI] URL from Kaggle logs: https://....trycloudflare.com/?token=..." />
        <button class="btn sm primary" onclick="connectLiveBridge()">Connect Live Bridge</button>
        <button id="liveDiscBtn" class="btn sm danger" onclick="disconnectLiveBridge()" style="display:none;">Disconnect</button>
      </div>
      <div id="liveHoldBar" class="live-hold">
        <span id="liveHoldText"></span>
        <div class="row">
          <button class="btn sm" onclick="liveExtend()">+5 min</button>
          <button class="btn sm danger" onclick="liveFinish()">Lock All &amp; Stop Kaggle</button>
        </div>
      </div>
      <div id="liveStatsLine" style="font-size:12px;color:var(--muted);margin-bottom:6px;">Paste your Kaggle [LIVE-BRIDGE-UI] link above to preview every PNG, WAV &amp; MP4 one-by-one as it completes and send instant warm remakes!</div>
      <div id="liveGrid" class="live-grid"></div>
      <input id="liveReplaceFile" type="file" accept="image/png,image/jpeg,image/webp" style="display:none;" onchange="handleLiveReplaceFile(this)" />
    </section>
    <div id="workspace" class="workspace"></div>
  </div>

  <section class="live-dock">
    <div class="progress-strip">
      <div class="row" style="justify-content:space-between;">
        <div class="row">
          <span id="liveDot" class="dot"></span>
          <strong id="progTitle" style="font-size:13px;color:var(--text);">Idle</strong>
          <span id="jobStatus" class="pill">Ready</span>
          <span id="progPct" style="font-size:12.5px;font-weight:700;color:var(--accent);">0%</span>
          <span id="progTimer" class="pill" style="font-family:monospace;">00:00</span>
          <span id="progHeartbeat" style="font-size:11.5px;color:var(--muted);"></span>
          <span id="progFiles" class="pill ok" style="display:none;"></span>
        </div>
        <div class="row">
          <button id="liveBridgeToggleBtn" class="btn sm ok" onclick="toggleLivePanel()">⚡ Live Review Bridge</button>
          <a id="kaggleLink" class="btn sm cyan" href="#" target="_blank" style="display:none;">Open Live Kaggle Logs ↗</a>
          <button id="stopBtn" class="btn sm danger" onclick="stopJob()" disabled>Stop</button>
          <button class="btn sm" onclick="clearLog()">Clear</button>
        </div>
      </div>
      <div class="pbar-track"><div id="progBar" class="pbar-fill" style="width:0%;"></div></div>
      <div class="row" style="justify-content:space-between;">
        <div id="stepPills" class="step-pills"></div>
        <div id="progStatusText" style="font-size:12px;color:var(--accent-2);">Ready — select an action above.</div>
      </div>
    </div>
    <pre id="consoleLog" class="console-pre">Ready. Live stdout, Kaggle cloud status, FFmpeg steps, and new asset previews stream here automatically.</pre>
  </section>
</main>

<!-- FULLSCREEN IMAGE LIGHTBOX -->
<div id="lightbox" class="lightbox" onclick="if(event.target===this) closeLightbox()">
  <img id="lbImg" src="" alt="Preview" />
  <div class="lightbox-bar">
    <button class="btn sm" onclick="stepLightbox(-1)">← Prev</button>
    <span id="lbCaption" style="color:var(--text);"></span>
    <a id="lbRaw" class="btn sm cyan" href="#" target="_blank">Open Original ↗</a>
    <button class="btn sm" onclick="stepLightbox(1)">Next →</button>
    <button class="btn sm danger" onclick="closeLightbox()">Close (Esc)</button>
  </div>
</div>

<!-- DOCUMENT / JSON / MEDIA PREVIEW MODAL -->
<div id="docModal" class="lightbox" onclick="if(event.target===this) closeDocModal()">
  <div class="doc-modal-box">
    <div class="doc-modal-head">
      <strong id="docModalTitle" style="color:var(--accent);font-size:13px;"></strong>
      <div class="row">
        <button id="docCopyBtn" class="btn sm cyan" onclick="copyDocModal()">Copy All</button>
        <button class="btn sm danger" onclick="closeDocModal()">Close (Esc)</button>
      </div>
    </div>
    <div id="docModalMedia" style="display:none;padding:14px;background:#0a0e14;text-align:center;"></div>
    <pre id="docModalBody" class="doc-modal-body"></pre>
  </div>
</div>

<!-- LIVE WARM REMAKE MODAL (NODE A IMAGES / TTS + NODE B VIDEOS) -->
<div id="liveRemakeModal" class="lightbox" onclick="if(event.target===this) closeLiveRemakeModal()">
  <div class="doc-modal-box" style="max-width:720px;padding:16px;gap:10px;">
    <div class="doc-modal-head" style="margin:-16px -16px 6px;">
      <strong id="lrTitle" style="color:var(--accent);font-size:13.5px;">Warm Remake</strong>
      <button class="btn sm danger" onclick="closeLiveRemakeModal()">Close (Esc)</button>
    </div>
    <div id="lrPromptWrap">
      <label class="field" style="margin-bottom:8px;">
        <span>Quick tweak to append (optional)</span>
        <input id="lrNote" type="text" placeholder="e.g. everyday contemporary olive jacket, crisp jawline, warmer rim light" />
      </label>
      <label class="field" style="margin-bottom:6px;">
        <span>Full Prompt (edit directly if desired)</span>
        <textarea id="lrPrompt" class="mono" style="min-height:175px;"></textarea>
      </label>
      <label id="lrCascadeWrap" style="font-size:12px;color:var(--muted);display:none;align-items:center;gap:6px;margin-top:4px;">
        <input id="lrCascade" type="checkbox" checked /> Automatically remake dependent views (<code>_turnaround</code>, <code>_secondary</code>, <code>_reverse</code>, <code>_detail</code>, states)
      </label>
    </div>
    <div id="lrTtsWrap" style="display:none;">
      <label class="field" style="margin-bottom:8px;">
        <span>Dialogue Lines JSON (edit text, emotion, start_sec)</span>
        <textarea id="lrLines" class="mono" style="min-height:170px;"></textarea>
      </label>
      <label class="field" style="margin-bottom:6px;">
        <span>Chatterbox Exaggeration (blank = genre default, 0.1–1.2)</span>
        <input id="lrExag" type="number" step="0.05" min="0.1" max="1.2" style="max-width:160px;" />
      </label>
    </div>
    <div class="row" style="justify-content:space-between;margin-top:6px;">
      <label style="font-size:12.5px;color:var(--muted);display:flex;align-items:center;gap:6px;">
        Seed (blank = auto-roll): <input id="lrSeed" type="number" style="width:130px;padding:6px 8px;" />
      </label>
      <button class="btn primary" onclick="submitLiveRemake()">▶ Send to Warm Kaggle GPU</button>
    </div>
  </div>
</div>

<div id="toast" class="toast"></div>

<script>
const STATE = {
  view: 'new',
  slug: null,
  activeAct: 1,
  overview: { projects: [], voices: [] },
  project: null,
  running: false,
  startedAt: 0,
  currentJobId: 0,
  lastHandledJobId: 0,
  lastFilesCount: 0,
  drafts: {},          // Preserves pasted Bible / Act Notes across live refreshes!
  loadedSaved: {},     // Tracks which saved files were auto-loaded into drafts
  expanded: {},        // Tracks Expand / Collapse state per textarea ID
  opts: { s1Fail: false, nbFail: false, nbRetry: false },
  lb: { items: [], idx: 0 },
  live: { panelOpen: false, connected: false, autoSync: true, cache: {}, sigs: {}, curRemakeId: null, curReplaceId: null, pollTimer: null, lastDone: 0 },
  newForm: {
    slug: 'my-first-film',
    genre: 'romcom',
    route: 'hybrid',
    duration_min: 2,
    idea: '',
    ref_video: '',
    force: false,
    dry_run: false,
  }
};

function toast(msg) {
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.style.display = 'block';
  clearTimeout(window._toastT);
  window._toastT = setTimeout(() => el.style.display = 'none', 3000);
}

function esc(s) {
  return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}

function slugify(s) {
  return String(s || '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 64);
}

function fmtTime(sec) {
  sec = Math.max(0, Math.floor(sec || 0));
  const h = Math.floor(sec / 3600);
  const m = Math.floor((sec % 3600) / 60);
  const s = sec % 60;
  return h > 0
    ? `${String(h).padStart(2,'0')}:${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')}`
    : `${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')}`;
}

function mediaUrl(slug, item) {
  return `/api/project/${encodeURIComponent(slug)}/media?rel=${encodeURIComponent(item.rel)}&v=${item.mtime || 0}`;
}

async function api(url, opts) {
  const res = await fetch(url, opts);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
  return data;
}

// Lightbox controls
function openLightbox(items, idx) {
  STATE.lb = { items, idx };
  renderLightbox();
  document.getElementById('lightbox').classList.add('open');
}
function closeLightbox() {
  document.getElementById('lightbox').classList.remove('open');
}
function stepLightbox(delta) {
  if (!STATE.lb.items.length) return;
  STATE.lb.idx = (STATE.lb.idx + delta + STATE.lb.items.length) % STATE.lb.items.length;
  renderLightbox();
}
function renderLightbox() {
  const it = STATE.lb.items[STATE.lb.idx];
  if (!it) return;
  const u = mediaUrl(STATE.slug, it);
  document.getElementById('lbImg').src = u;
  document.getElementById('lbRaw').href = u;
  document.getElementById('lbCaption').textContent = `${it.name} (${it.size_kb} KB) — ${STATE.lb.idx + 1}/${STATE.lb.items.length}`;
}
async function openTextPreview(rel) {
  try {
    const data = await api(`/api/project/${encodeURIComponent(STATE.slug)}/file?rel=${encodeURIComponent(rel)}`);
    let text = data.content || '';
    if (rel.endsWith('.json')) {
      try { text = JSON.stringify(JSON.parse(text), null, 2); } catch (_) {}
    }
    window._docModalRaw = text;
    document.getElementById('docModalTitle').textContent = `${STATE.slug}/${rel}`;
    document.getElementById('docModalMedia').style.display = 'none';
    document.getElementById('docModalMedia').innerHTML = '';
    const body = document.getElementById('docModalBody');
    body.style.display = 'block';
    body.textContent = text;
    document.getElementById('docCopyBtn').style.display = 'inline-flex';
    document.getElementById('docModal').classList.add('open');
  } catch (e) { toast('Preview failed: ' + e.message); }
}
function openMediaPreview(item) {
  const u = mediaUrl(STATE.slug, item);
  document.getElementById('docModalTitle').textContent = `${STATE.slug}/${item.rel} (${item.size_mb > 0.5 ? item.size_mb + ' MB' : item.size_kb + ' KB'})`;
  document.getElementById('docCopyBtn').style.display = 'none';
  document.getElementById('docModalBody').style.display = 'none';
  const box = document.getElementById('docModalMedia');
  box.style.display = 'block';
  if (item.kind === 'video') {
    box.innerHTML = `<video controls autoplay style="max-width:100%;max-height:72vh;border-radius:6px;background:#000;" src="${esc(u)}"></video>`;
  } else if (item.kind === 'audio') {
    box.innerHTML = `<audio controls autoplay style="width:100%;" src="${esc(u)}"></audio>`;
  }
  document.getElementById('docModal').classList.add('open');
}
function closeDocModal() {
  document.getElementById('docModal').classList.remove('open');
  document.getElementById('docModalMedia').innerHTML = '';
}
async function copyDocModal() {
  await copyRawText(window._docModalRaw || '', document.getElementById('docModalTitle').textContent);
}
document.addEventListener('keydown', e => {
  if (document.getElementById('liveRemakeModal').classList.contains('open') && e.key === 'Escape') {
    closeLiveRemakeModal();
    return;
  }
  if (document.getElementById('docModal').classList.contains('open') && e.key === 'Escape') {
    closeDocModal();
    return;
  }
  if (!document.getElementById('lightbox').classList.contains('open')) return;
  if (e.key === 'Escape') closeLightbox();
  if (e.key === 'ArrowRight') stepLightbox(1);
  if (e.key === 'ArrowLeft') stepLightbox(-1);
});

async function loadOverview() {
  STATE.overview = await api('/api/overview');
  renderSidebar();
  if (STATE.view === 'project' && STATE.slug) {
    await loadProject(STATE.slug, true);
  } else {
    renderWorkspace();
  }
}

async function autoLoadSavedDraft(slug, rel) {
  const key = `${slug}:${rel}`;
  if (STATE.drafts[key] !== undefined || STATE.loadedSaved[key]) return;
  STATE.loadedSaved[key] = true;
  try {
    const data = await api(`/api/project/${encodeURIComponent(slug)}/file?rel=${encodeURIComponent(rel)}`);
    if (STATE.drafts[key] === undefined) STATE.drafts[key] = data.content;
  } catch (_) {}
}

async function loadProject(slug, keepAct = false, isBg = false) {
  STATE.view = 'project';
  STATE.slug = slug;
  STATE.project = await api(`/api/project/${encodeURIComponent(slug)}`);
  if (!keepAct || STATE.activeAct > STATE.project.total_acts) STATE.activeAct = 1;
  // Auto-load saved master_bible.md & active act notes into draft cache once so user sees them immediately!
  if (STATE.project.has_master_bible) await autoLoadSavedDraft(slug, '01_bible/master_bible.md');
  const actObj = STATE.project.acts.find(a => a.act === STATE.activeAct) || STATE.project.acts[0];
  if (actObj && actObj.has_act_notes) {
    await autoLoadSavedDraft(slug, `01_bible/act_${String(actObj.act).padStart(2,'0')}_notes.md`);
  }
  renderSidebar();
  renderWorkspace(isBg);
}

async function switchAct(actNum) {
  STATE.activeAct = actNum;
  if (STATE.project) {
    const actObj = STATE.project.acts.find(a => a.act === actNum);
    if (actObj && actObj.has_act_notes) {
      await autoLoadSavedDraft(STATE.slug, `01_bible/act_${String(actNum).padStart(2,'0')}_notes.md`);
    }
  }
  renderWorkspace();
}

function showNewFilm() {
  STATE.view = 'new';
  STATE.slug = null;
  renderSidebar();
  renderWorkspace();
}

function renderSidebar() {
  const pl = document.getElementById('projList');
  if (!STATE.overview.projects.length) {
    pl.innerHTML = '<div style="font-size:12px;color:var(--muted);padding:6px;">No projects yet. Create one above!</div>';
  } else {
    pl.innerHTML = STATE.overview.projects.map(p => `
      <button class="proj-item ${STATE.view==='project' && STATE.slug===p.slug ? 'active' : ''}" onclick="loadProject('${esc(p.slug)}')">
        <div class="p-title">
          <span>${esc(p.slug)}</span>
          <span class="pill ${p.pilot_approved ? 'ok' : ''}">${esc(p.genre)}</span>
        </div>
        <div class="p-meta">${esc(p.route_policy)} · ${p.target_duration_min}m · ${esc(p.stage)}</div>
      </button>
    `).join('');
  }

  const vb = document.getElementById('voiceBox');
  if (!STATE.overview.voices.length) {
    vb.innerHTML = '<span style="color:var(--warn);">No .wav files in assets/voices/ yet.</span>';
  } else {
    vb.innerHTML = STATE.overview.voices.map(v => `
      <div class="voice-card">
        <div class="row" style="justify-content:space-between;">
          <span style="font-weight:600;">${esc(v.filename)}</span>
          <span class="pill ${v.has_transcript ? 'ok' : 'warn'}">${v.has_transcript ? '.txt OK' : 'no .txt'}</span>
        </div>
        <audio controls preload="none" src="${esc(v.url)}"></audio>
        ${v.transcript ? `<div style="font-size:11px;color:var(--muted);margin-top:3px;line-height:1.3;">“${esc(v.transcript)}”</div>` : ''}
      </div>
    `).join('');
  }
}

function buildInitCmdPreview() {
  const f = STATE.newForm;
  const parts = [
    '.venv/bin/python3 run_studio.py init',
    f.slug || '<slug>',
    `--genre ${f.genre}`,
    `--route ${f.route}`,
    `--duration-min ${f.duration_min}`,
    `--idea "${(f.idea || 'YOUR STORY IDEA HERE').replace(/"/g, '\\"')}"`,
  ];
  if (f.ref_video.trim()) parts.push(`--ref-video "${f.ref_video.trim()}"`);
  if (f.force) parts.push('--force');
  if (f.dry_run) parts.push('--dry-run');
  return parts.join(' ');
}

function updateNewForm(key, val) {
  STATE.newForm[key] = val;
  if (key === 'slug') STATE.newForm.slug = slugify(val);
  const prev = document.getElementById('initCmdPreview');
  if (prev) prev.textContent = buildInitCmdPreview();
  if (key === 'genre' || key === 'route' || key === 'duration_min') renderWorkspace();
}

async function submitInit() {
  const f = STATE.newForm;
  if (!f.slug) return toast('Please enter a project name (slug).');
  if (!f.idea.trim()) return toast('Please enter your 1–2 sentence story idea.');
  window._afterJobSuccess = async () => {
    if (!f.dry_run) {
      await loadOverview();
      await loadProject(f.slug);
      // Auto-copy NEON_PROMPT_1_BIBLE.txt to clipboard if allowed!
      try {
        const d = await api(`/api/project/${encodeURIComponent(f.slug)}/file?rel=01_bible/NEON_PROMPT_1_BIBLE.txt`);
        await navigator.clipboard.writeText(d.content);
        toast('Project ready & NEON_PROMPT_1_BIBLE.txt copied to clipboard!');
      } catch (_) {}
    }
  };
  await runCmd({
    command: 'init',
    slug: f.slug,
    genre: f.genre,
    route: f.route,
    duration_min: Number(f.duration_min),
    idea: f.idea.trim(),
    ref_video: f.ref_video.trim(),
    force: !!f.force,
    dry_run: !!f.dry_run,
  });
}

function renderNewFilmView() {
  const f = STATE.newForm;
  const voiceHint = STATE.overview.voices.length
    ? `Detected voices in assets/voices/: ${STATE.overview.voices.map(v => v.filename).join(', ')} (preview them on the left!).`
    : 'Tip: Put 24 kHz mono .wav + .txt clips in assets/voices/ before Stage-1 Node A prep.';

  return `
  <div class="card">
    <h2>Create New Film Project</h2>
    <p class="subtext">Choose your genre, route, target duration, and write your story idea — then click <strong>Proceed</strong>. It initializes the project and auto-copies Prompt 1 for Web Gemini 4 Neon.</p>

    <label class="field">
      <span>Project Name / Slug (lowercase, hyphens)</span>
      <input type="text" value="${esc(f.slug)}" placeholder="umbrella-rivals"
             oninput="STATE.newForm.slug=slugify(this.value);document.getElementById('initCmdPreview').textContent=buildInitCmdPreview();" />
    </label>

    <div class="field" style="margin-bottom:14px;">
      <span style="font-size:12.5px;color:var(--muted);display:block;margin-bottom:6px;">Genre</span>
      <div class="choice-group">
        ${[
          ['romcom', 'Rom-Com', 'Banter, heartfelt pauses, felt piano & 6-panel expressions'],
          ['drama', 'Drama / Thriller', 'Quiet tension, 158f/175f holds, Qwen3-TTS primary'],
          ['action', 'Action', 'Dynamic C++ choreography, 2D sparks & impact frames'],
        ].map(([k, title, desc]) => `
          <button type="button" class="choice-btn ${f.genre===k ? 'selected' : ''}" onclick="updateNewForm('genre','${k}')">
            <strong>${title}</strong><small>${desc}</small>
          </button>
        `).join('')}
      </div>
    </div>

    <div class="grid-2">
      <div class="field">
        <span style="font-size:12.5px;color:var(--muted);display:block;margin-bottom:6px;">Render Route</span>
        <div class="choice-group">
          ${[
            ['hybrid', 'Hybrid (Recommended)', '~45% Hero + ~55% Relay'],
            ['A', 'Route A (Fastest)', '864×480 → 1920×1088'],
            ['B', 'Route B (Max Hero)', '1344×768 → 1920×1088'],
          ].map(([k, title, desc]) => `
            <button type="button" class="choice-btn ${f.route===k ? 'selected' : ''}" onclick="updateNewForm('route','${k}')">
              <strong>${title}</strong><small>${desc}</small>
            </button>
          `).join('')}
        </div>
      </div>

      <div class="field">
        <span style="font-size:12.5px;color:var(--muted);display:block;margin-bottom:6px;">Target Film Duration</span>
        <div class="choice-group">
          ${[2, 3, 4, 5].map(m => `
            <button type="button" class="choice-btn ${Number(f.duration_min)===m ? 'selected' : ''}" onclick="updateNewForm('duration_min',${m})">
              <strong>${m} min</strong><small>${m===2 ? 'Fastest first film' : (m===3 ? 'Standard YT sweet spot' : 'Multi-act epic')}</small>
            </button>
          `).join('')}
        </div>
      </div>
    </div>

    <label class="field">
      <span>Story Idea (1–3 sentences — mention your characters & vibe)</span>
      <textarea id="ideaTa" placeholder="Example: Two stubborn rival engineers (1 girl, 1 boy) get trapped under one broken umbrella in a midnight downpour..."
                oninput="STATE.newForm.idea=this.value;document.getElementById('initCmdPreview').textContent=buildInitCmdPreview();updateTaMeta('ideaTa','ideaMeta');"
                onpaste="setTimeout(()=>{const el=document.getElementById('ideaTa');if(!el)return;STATE.newForm.idea=el.value;document.getElementById('initCmdPreview').textContent=buildInitCmdPreview();updateTaMeta('ideaTa','ideaMeta');},0);">${esc(f.idea)}</textarea>
      <div class="ta-meta"><span id="ideaMeta">${esc(formatTaMeta(f.idea))}</span><span style="color:var(--accent-2);">${esc(voiceHint)}</span></div>
    </label>

    <div class="grid-2">
      <label class="field">
        <span>Optional Reference Video Path (for read-only rea-video analysis)</span>
        <input type="text" value="${esc(f.ref_video)}" placeholder="Leave blank if none"
               oninput="STATE.newForm.ref_video=this.value;document.getElementById('initCmdPreview').textContent=buildInitCmdPreview();" />
      </label>
      <div class="row" style="align-items:center;padding-top:10px;">
        <label style="font-size:12.5px;display:flex;align-items:center;gap:6px;cursor:pointer;">
          <input type="checkbox" ${f.force?'checked':''} onchange="updateNewForm('force', this.checked)" /> Overwrite if slug exists (--force)
        </label>
        <label style="font-size:12.5px;display:flex;align-items:center;gap:6px;cursor:pointer;">
          <input type="checkbox" ${f.dry_run?'checked':''} onchange="updateNewForm('dry_run', this.checked)" /> Dry-Run preview
        </label>
      </div>
    </div>

    <div id="initCmdPreview" class="cmd-preview">${esc(buildInitCmdPreview())}</div>

    <div class="row">
      <button class="btn primary" onclick="submitInit()" ${STATE.running ? 'disabled' : ''}>Proceed — Initialize Project →</button>
    </div>
  </div>`;
}

async function copyProjectFile(rel, openGemini = false) {
  try {
    const data = await api(`/api/project/${encodeURIComponent(STATE.slug)}/file?rel=${encodeURIComponent(rel)}`);
    await navigator.clipboard.writeText(data.content);
    toast(`Copied ${rel} (${data.content.length.toLocaleString()} chars)!`);
    if (openGemini) window.open('https://gemini.google.com/app', '_blank');
  } catch (e) { toast('Copy failed: ' + e.message); }
}

async function copyRawText(text, label) {
  try {
    await navigator.clipboard.writeText(text);
    toast(`Copied ${label} to clipboard!`);
  } catch (e) { toast('Copy failed: ' + e.message); }
}

function countWords(text) {
  const s = String(text || '').trim();
  return s ? s.split(/\s+/).length : 0;
}

function formatTaMeta(text) {
  const s = String(text || '');
  return `${countWords(s).toLocaleString()} words · ${s.length.toLocaleString()} chars`;
}

function updateTaMeta(taId, metaId) {
  const ta = document.getElementById(taId);
  const meta = document.getElementById(metaId);
  if (ta && meta) meta.textContent = formatTaMeta(ta.value);
}

function syncDraftAndMeta(key, taId, metaId) {
  const ta = document.getElementById(taId);
  if (!ta) return;
  STATE.drafts[key] = ta.value;
  updateTaMeta(taId, metaId);
}

function toggleTaExpand(taId, btn) {
  const ta = document.getElementById(taId);
  if (!ta) return;
  const next = !STATE.expanded[taId];
  STATE.expanded[taId] = next;
  ta.classList.toggle('expanded', next);
  if (btn) btn.textContent = next ? 'Collapse' : 'Expand';
}

async function pasteFromClipboard(taId, key, metaId) {
  try {
    const text = await navigator.clipboard.readText();
    const ta = document.getElementById(taId);
    if (!ta) return;
    ta.value = text;
    STATE.drafts[key] = text;
    updateTaMeta(taId, metaId);
    toast(`Pasted ${formatTaMeta(text)}!`);
  } catch (e) {
    toast('Clipboard paste blocked by browser — use Ctrl+V or Load .md/.txt File.');
  }
}

function loadFileIntoTa(taId, key, metaId) {
  const inp = document.createElement('input');
  inp.type = 'file';
  inp.accept = '.md,.txt,text/plain,text/markdown';
  inp.onchange = async () => {
    const file = inp.files && inp.files[0];
    if (!file) return;
    try {
      const text = await file.text();
      const ta = document.getElementById(taId);
      if (ta) ta.value = text;
      STATE.drafts[key] = text;
      updateTaMeta(taId, metaId);
      toast(`Loaded ${file.name} (${formatTaMeta(text)})!`);
    } catch (e) {
      toast('File load failed: ' + e.message);
    }
  };
  inp.click();
}

async function saveTextAndMaybeRun(rel, taId, autoChainPayload = null) {
  const ta = document.getElementById(taId);
  const content = ta ? ta.value : (STATE.drafts[`${STATE.slug}:${rel}`] || '');
  if (!content.trim()) return toast('Text box is empty — paste Web Gemini 4 Neon output first.');
  try {
    await api(`/api/project/${encodeURIComponent(STATE.slug)}/save-text`, {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ rel, content }),
    });
    STATE.drafts[`${STATE.slug}:${rel}`] = content;
    toast(`Saved ${rel}!`);
    if (autoChainPayload) {
      await runCmd(autoChainPayload);
    } else {
      await loadProject(STATE.slug, true);
    }
  } catch (e) { toast('Save error: ' + e.message); }
}

async function saveVoiceMap() {
  const selects = document.querySelectorAll('select[data-voice-char]');
  const voice_map = {};
  selects.forEach(sel => { voice_map[sel.dataset.voiceChar] = sel.value; });
  try {
    await api(`/api/project/${encodeURIComponent(STATE.slug)}/voice-map`, {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ voice_map }),
    });
    toast('Saved voice casting to asset_manifest.json!');
    await loadProject(STATE.slug, true);
  } catch (e) { toast('Voice save error: ' + e.message); }
}

async function uploadGoogleFlowAsset(inputEl) {
  const file = inputEl.files && inputEl.files[0];
  if (!file) return;
  try {
    const buf = await file.arrayBuffer();
    const bytes = new Uint8Array(buf);
    let bin = '';
    for (let i = 0; i < bytes.length; i += 8192) {
      bin += String.fromCharCode.apply(null, bytes.subarray(i, i + 8192));
    }
    const upRes = await api(`/api/project/${encodeURIComponent(STATE.slug)}/upload-asset`, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ filename: file.name, data_b64: btoa(bin) }),
    });
    toast(upRes.linked_asset_id ? `Uploaded ${file.name} & auto-linked to ${upRes.linked_asset_id} in asset_manifest.json!` : `Uploaded ${file.name} to 02_assets/!`);
    inputEl.value = '';
    await loadProject(STATE.slug, true);
  } catch (e) {
    toast('Upload error: ' + e.message);
  }
}

function renderImageGallery(slug, items, galleryKey) {
  if (!items || !items.length) return '';
  window._galleries = window._galleries || {};
  window._galleries[galleryKey] = items;
  return `<div class="media-grid">
    ${items.map((img, i) => `
      <div class="media-card">
        <img src="${esc(mediaUrl(slug, img))}" loading="lazy" onclick="openLightbox(window._galleries['${esc(galleryKey)}'], ${i})" title="Click to zoom fullscreen" />
        <div class="m-cap">
          <span title="${esc(img.name)}">${esc(img.name)}</span>
          <span style="color:var(--muted);flex-shrink:0;">${img.size_kb} KB</span>
        </div>
      </div>
    `).join('')}
  </div>`;
}

function renderStage1AssetGallery(slug, items) {
  if (!items || !items.length) return '';
  const chars = [], locs = [], props = [];
  for (const img of items) {
    const up = (img.name || '').toUpperCase();
    if (up.startsWith('CHAR_') || up.startsWith('CROWD_SHEET')) chars.push(img);
    else if (up.startsWith('PROP_') || up.startsWith('SCALE_REF')) props.push(img);
    else if (up.startsWith('LOC_') || up.includes('_PLATE') || up.includes('_REVERSE') || up.includes('_DETAIL')) locs.push(img);
    else props.push(img);
  }
  const groups = [
    { key: 's1_chars', title: 'Characters, Turnarounds, Expressions & States', list: chars },
    { key: 's1_locs', title: 'Locations (Establishing / Reverse / Detail)', list: locs },
    { key: 's1_props', title: 'Hero Props, Variants & Scale Refs', list: props },
  ].filter(g => g.list.length > 0);
  if (groups.length <= 1) return renderImageGallery(slug, items, 's1_images');
  return groups.map(g => `
    <div style="margin-top:10px;">
      <div class="section-label" style="margin-bottom:6px;">${esc(g.title)} <span class="pill">${g.list.length}</span></div>
      ${renderImageGallery(slug, g.list, g.key)}
    </div>
  `).join('');
}

function renderVideoGallery(slug, items) {
  if (!items || !items.length) return '';
  return `<div class="video-grid">
    ${items.map(v => `
      <div class="media-card">
        <video controls preload="metadata" src="${esc(mediaUrl(slug, v))}"></video>
        <div class="m-cap">
          <span title="${esc(v.name)}">${esc(v.name)}</span>
          <span style="color:var(--muted);flex-shrink:0;">${v.size_mb} MB</span>
        </div>
      </div>
    `).join('')}
  </div>`;
}

function renderAudioGallery(slug, items) {
  if (!items || !items.length) return '';
  return `<div class="audio-grid">
    ${items.map(a => `
      <div class="audio-card">
        <div class="a-title"><span>${esc(a.name)}</span><span style="color:var(--muted);">${a.size_kb} KB</span></div>
        <audio controls preload="none" src="${esc(mediaUrl(slug, a))}"></audio>
      </div>
    `).join('')}
  </div>`;
}

function renderProjectView() {
  const p = STATE.project;
  if (!p) return '';
  const st = p.state;
  const ovp = p.overall_progress || { percent: 0, milestones: [], act_percents: [] };
  const act = p.acts.find(a => a.act === STATE.activeAct) || p.acts[0];
  const actStr = String(act.act).padStart(2, '0');
  const voices = STATE.overview.voices;
  const dis = STATE.running ? 'disabled' : '';
  const bibleRel = '01_bible/master_bible.md';
  const notesRel = `01_bible/act_${actStr}_notes.md`;
  const bibleDraft = STATE.drafts[`${p.slug}:${bibleRel}`] ?? '';
  const notesDraft = STATE.drafts[`${p.slug}:${notesRel}`] ?? '';

  return `
  <!-- OVERALL FILM LIVE COMPLETION BANNER -->
  <div class="card" style="border-color:#344662;">
    <div class="row" style="justify-content:space-between;margin-bottom:8px;">
      <div>
        <h2 style="margin-bottom:3px;">${esc(p.slug)}
          <span class="pill">${esc(st.genre)}</span>
          <span class="pill">${esc(st.route_policy)}</span>
          <span class="pill ${st.pilot_approved ? 'ok' : 'warn'}">${st.pilot_approved ? 'Pilot Approved' : 'Pilot Pending'}</span>
        </h2>
        <p class="subtext" style="margin:0;">${esc(st.idea)}</p>
      </div>
      <div class="row">
        <strong style="font-size:18px;color:var(--accent);">${ovp.percent}%</strong>
        <button class="btn sm" onclick="runCmd({command:'status', slug:'${esc(p.slug)}'})" ${dis}>Status</button>
        <button class="btn sm" onclick="loadProject('${esc(p.slug)}', true)">Refresh</button>
      </div>
    </div>
    <div class="pbar-track" style="height:10px;margin-bottom:10px;">
      <div class="pbar-fill ${ovp.percent===100?'done':''}" style="width:${ovp.percent}%;"></div>
    </div>
    <div class="step-pills">
      ${ovp.milestones.map(m => `
        <span class="pill ${m.done ? 'ok' : (m.partial ? 'warn' : '')}">${m.done ? '✓ ' : (m.partial ? '◐ ' : '○ ')}${esc(m.label)}</span>
      `).join('')}
    </div>
  </div>

  <!-- STEP 1: MASTER BIBLE (FULLY AUTOMATED PASTE -> SAVE -> MANIFEST!) -->
  <div class="card">
    <h3>Step 1 — Master Story Bible (Web Gemini 4 Neon)
      <span class="pill ${p.has_master_bible ? 'ok' : 'warn'}">${p.has_master_bible ? `master_bible.md (${p.master_bible_bytes} B)` : 'Waiting for paste'}</span>
    </h3>
    <p class="subtext">Click <strong>Copy Prompt 1 & Open Gemini</strong>, paste into Web Gemini 4 Neon (high), then paste Neon's Markdown reply below and click <strong>Save Bible & Auto-Build Manifests →</strong>.</p>
    <div class="row" style="margin-bottom:10px;">
      <button class="btn primary sm" onclick="copyProjectFile('01_bible/NEON_PROMPT_1_BIBLE.txt', true)" ${!p.has_neon_prompt_1 ? 'disabled' : ''}>Copy Prompt 1 & Open Gemini ↗</button>
      <button class="btn sm" onclick="copyProjectFile('01_bible/NEON_PROMPT_1_BIBLE.txt', false)" ${!p.has_neon_prompt_1 ? 'disabled' : ''}>Copy Prompt 1</button>
      <button class="btn sm" onclick="openTextPreview('01_bible/NEON_PROMPT_1_BIBLE.txt')" ${!p.has_neon_prompt_1 ? 'disabled' : ''}>Preview Prompt 1</button>
    </div>
    <div class="row" style="margin-bottom:8px;justify-content:space-between;align-items:center;">
      <div class="row">
        <button class="btn sm" onclick="pasteFromClipboard('bibleTa', '${esc(p.slug)}:${bibleRel}', 'bibleMeta')">Paste from Clipboard</button>
        <button class="btn sm" onclick="loadFileIntoTa('bibleTa', '${esc(p.slug)}:${bibleRel}', 'bibleMeta')">Load .md/.txt File</button>
      </div>
      <button class="btn sm" onclick="toggleTaExpand('bibleTa', this)">${STATE.expanded.bibleTa ? 'Collapse' : 'Expand'}</button>
    </div>
    <textarea id="bibleTa" class="mono ${STATE.expanded.bibleTa ? 'expanded' : ''}" spellcheck="false" placeholder="Paste Web Gemini 4 Neon's complete master_bible.md response here..."
              oninput="syncDraftAndMeta('${esc(p.slug)}:${bibleRel}', 'bibleTa', 'bibleMeta');"
              onpaste="setTimeout(()=>syncDraftAndMeta('${esc(p.slug)}:${bibleRel}', 'bibleTa', 'bibleMeta'), 0);">${esc(bibleDraft)}</textarea>
    <div class="ta-meta"><span id="bibleMeta">${esc(formatTaMeta(bibleDraft))}</span><span>No length limit · spellcheck off for fast large pastes</span></div>
    <div class="row" style="margin-top:8px;">
      <button class="btn primary sm" ${dis} onclick="saveTextAndMaybeRun('${bibleRel}', 'bibleTa', {command:'manifest', slug:'${esc(p.slug)}'})">▶ Save Bible & Auto-Build Manifests →</button>
      <button class="btn ok sm" onclick="saveTextAndMaybeRun('${bibleRel}', 'bibleTa', null)">Save Bible Only</button>
    </div>
  </div>

  <!-- STEP 2: MANIFESTS, HOOK/TITLE LINT & VOICE CASTING -->
  <div class="card">
    <h3>Step 2 — Manifests, YouTube Gates & Voice Casting
      <span class="pill ${p.has_shot_manifest ? 'ok' : 'warn'}">${p.has_shot_manifest ? `${p.shot_count} shots / ${p.total_acts} acts` : 'Auto-runs from Step 1'}</span>
    </h3>
    <div class="row" style="margin-bottom:10px;">
      <button class="btn sm" onclick="runCmd({command:'manifest', slug:'${esc(p.slug)}'})" ${dis || !p.has_master_bible ? 'disabled' : ''}>Re-Run Manifest Builder</button>
      <button class="btn sm" onclick="runCmd({command:'manifest', slug:'${esc(p.slug)}', skip_agy:true})" ${dis || !p.has_master_bible ? 'disabled' : ''}>Re-Validate Only (--skip-agy)</button>
      ${p.has_shot_manifest ? `<button class="btn sm cyan" onclick="openTextPreview('01_bible/shot_manifest.json')">Preview shot_manifest.json</button>` : ''}
      ${p.has_asset_manifest ? `<button class="btn sm cyan" onclick="openTextPreview('02_assets/asset_manifest.json')">Preview asset_manifest.json</button>` : ''}
      ${p.local_gates_report ? `<button class="btn sm" onclick="openTextPreview('01_bible/local_gates_report.json')">Preview YT/Story Report</button>` : ''}
    </div>
    ${p.local_gates_report ? `
      <div class="row" style="margin-bottom:10px;">
        <span class="pill ok">YT Hooks Scored: ${(p.local_gates_report.hooks || []).length}</span>
        <span class="pill ok">YT Titles Linted: ${(p.local_gates_report.titles || []).length}</span>
        ${p.local_gates_report.story_check ? `<span class="pill ${p.local_gates_report.story_check.exit_code===0 ? 'ok' : 'warn'}">Story Continuity: exit ${p.local_gates_report.story_check.exit_code}</span>` : ''}
      </div>
    ` : ''}
    ${p.characters.length ? `
      <div style="border-top:1px solid #222c3c;padding-top:10px;">
        <div class="section-label">Voice Casting (Preview voices on left, assign per character, click Save)</div>
        <div class="grid-2">
          ${p.characters.map(c => `
            <label class="field" style="margin-bottom:6px;">
              <span><strong>${esc(c.id)}</strong> — ${esc(c.name)} ${c.role ? `(${esc(c.role)})` : ''}</span>
              <select data-voice-char="${esc(c.id)}">
                ${voices.map(v => `<option value="${esc(v.rel_path)}" ${c.voice_path===v.rel_path ? 'selected' : ''}>${esc(v.filename)} ${v.has_transcript ? '(.txt OK)' : '(no .txt)'}</option>`).join('')}
                ${c.voice_path && !voices.some(v => v.rel_path === c.voice_path) ? `<option value="${esc(c.voice_path)}" selected>${esc(c.voice_path)} (missing on disk!)</option>` : ''}
              </select>
            </label>
          `).join('')}
        </div>
        <button class="btn ok sm" style="margin-top:6px;" onclick="saveVoiceMap()">Save Voice Casting</button>
      </div>
    ` : ''}
  </div>

  <!-- STEP 3: STAGE-1 ASSETS + FULL PREVIEW GALLERY (IMAGES + LIVING VIDEOS + UPLOAD) -->
  <div class="card">
    <h3>Step 3 — Stage-1 Recurring Assets & Preview Gallery
      <span class="pill ${p.asset_images.length ? 'ok' : ''}">${p.asset_images.length} Images</span>
      <span class="pill ${p.asset_videos.length ? 'ok' : ''}">${p.asset_videos.length} Living Videos</span>
    </h3>
    <div class="row" style="margin-bottom:12px;">
      <button class="btn primary" ${dis || !p.has_asset_manifest ? 'disabled' : ''} onclick="runCmd({
        title: 'Full Stage-1 Assets (Node A → Node B)',
        chain: [
          {label:'Stage-1 Node A (PNGs)', command:'assets', slug:'${esc(p.slug)}', node:'A', cloud_mode:'push_watch_pull'},
          {label:'Stage-1 Node B (Living MP4s)', command:'assets', slug:'${esc(p.slug)}', node:'B', cloud_mode:'push_watch_pull', failover_to_a:STATE.opts.s1Fail}
        ]
      })">▶ Auto-Run Full Stage-1 (Node A → Node B)</button>
      <label class="btn sm cyan" style="cursor:pointer;">
        + Upload Google Flow PNG to 02_assets/
        <input type="file" accept=".png,.jpg,.jpeg,.webp" style="display:none;" onchange="uploadGoogleFlowAsset(this)" />
      </label>
      <label style="font-size:12px;color:var(--muted);display:flex;align-items:center;gap:4px;">
        <input type="checkbox" ${STATE.opts.s1Fail?'checked':''} onchange="STATE.opts.s1Fail=this.checked" /> Node B Failover → Node A
      </label>
    </div>

    <details>
      <summary>Manual Node A / Node B Stage-1 Controls</summary>
      <div class="grid-2" style="margin-top:8px;">
        <div>
          <div class="section-label">Node A — Multi-Angle Sheets, Plates, Props & States (~13–19m on 2× T4)</div>
          <div class="row">
            <button class="btn sm" onclick="runCmd({command:'assets', slug:'${esc(p.slug)}', node:'A', cloud_mode:'push_watch_pull'})" ${dis}>Run & Watch</button>
            <button class="btn sm cyan" onclick="runCmd({command:'assets', slug:'${esc(p.slug)}', node:'A', cloud_mode:'watch_pull'})" ${dis}>Watch Only</button>
            <button class="btn sm" onclick="runCmd({command:'assets', slug:'${esc(p.slug)}', node:'A', push:true})" ${dis}>Push</button>
            <button class="btn sm" onclick="runCmd({command:'assets', slug:'${esc(p.slug)}', node:'A', pull:true})" ${dis}>Pull</button>
          </div>
        </div>
        <div>
          <div class="section-label">Node B — Video Character Sheets & Optional 3:4 Wind-Tests (~39–43m for 4 clips; ~52–56m w/ Wind-Tests)</div>
          <div class="row">
            <button class="btn sm" onclick="runCmd({command:'assets', slug:'${esc(p.slug)}', node:'B', cloud_mode:'push_watch_pull', failover_to_a:STATE.opts.s1Fail})" ${dis}>Run & Watch</button>
            <button class="btn sm cyan" onclick="runCmd({command:'assets', slug:'${esc(p.slug)}', node:'B', cloud_mode:'watch_pull', failover_to_a:STATE.opts.s1Fail})" ${dis}>Watch Only</button>
            <button class="btn sm" onclick="runCmd({command:'assets', slug:'${esc(p.slug)}', node:'B', push:true, failover_to_a:STATE.opts.s1Fail})" ${dis}>Push</button>
            <button class="btn sm" onclick="runCmd({command:'assets', slug:'${esc(p.slug)}', node:'B', pull:true, failover_to_a:STATE.opts.s1Fail})" ${dis}>Pull</button>
          </div>
        </div>
      </div>
    </details>

    ${p.asset_images.length ? `
      <div class="section-label" style="margin-top:12px;">Stage-1 Visual Assets (Click any image to zoom fullscreen)</div>
      ${renderStage1AssetGallery(p.slug, p.asset_images)}
    ` : ''}
    ${p.asset_videos.length ? `
      <div class="section-label" style="margin-top:14px;">Stage-1 Living Character Sheets & Wind-Test Clips (Playable)</div>
      ${renderVideoGallery(p.slug, p.asset_videos)}
    ` : ''}
  </div>

  <!-- STEP 4: ACT-BY-ACT LOOP WITH AUTO-CHAINS & FULL ASSET PREVIEWS -->
  <div class="card">
    <h3>Step 4 — Act-by-Act Production & Preview</h3>
    <div class="tabs">
      ${p.acts.map((a, idx) => `
        <button class="tab-btn ${a.act===act.act ? 'active' : ''}" onclick="switchAct(${a.act})">
          Act ${a.act} (${ovp.act_percents[idx] ?? 0}%) ${a.qc_verdict && a.qc_verdict.all_passed && !a.qc_verdict.pilot_gate_check ? '✓' : ''}
        </button>
      `).join('')}
    </div>

    <!-- 4.1 PREVIS + PROMPT 2 AUTO-CHAIN -->
    <div class="step-row">
      <div class="row" style="justify-content:space-between;">
        <strong>4.1 Local C++20 3D Previs & Prompt 2 (${act.cpp_shot_count} C++ shots in Act ${act.act})</strong>
        <div class="row">
          <button class="btn primary sm" ${dis} onclick="runCmd({
            title: 'Act ${act.act}: C++20 Previs → Export Prompt 2',
            chain: [
              {label:'C++20 Previs & QC', command:'previs', slug:'${esc(p.slug)}', act:${act.act}},
              {label:'Export NEON Prompt 2', command:'neon-act', slug:'${esc(p.slug)}', act:${act.act}}
            ]
          })">▶ Run Previs & Generate Prompt 2</button>
          <button class="btn sm" onclick="runCmd({command:'previs', slug:'${esc(p.slug)}', act:${act.act}})" ${dis}>Previs Only</button>
        </div>
      </div>
      ${act.contact_sheets.length || (act.layout_frame0s && act.layout_frame0s.length) || act.placement_maps.length ? renderImageGallery(p.slug, [...act.contact_sheets, ...(act.layout_frame0s || []), ...act.placement_maps], `previs_img_${act.act}`) : ''}
      ${act.previs_videos.length ? `<details><summary>Preview ${act.previs_videos.length} C++20 Layout / Depth MP4(s)</summary>${renderVideoGallery(p.slug, act.previs_videos)}</details>` : ''}
    </div>

    <!-- 4.2 ACT NOTES -> AUTO COMPILE -> AUTO NODE A PREP -->
    <div class="step-row">
      <div class="row" style="justify-content:space-between;">
        <strong>4.2 13-Block Act ${act.act} Brief (Web Gemini 4 Neon)
          <span class="pill ${act.has_act_notes ? 'ok' : 'warn'}">${act.has_act_notes ? `act_${actStr}_notes.md saved` : 'Waiting for paste'}</span>
          ${act.has_compiled_prompts ? '<span class="pill ok">Compiled</span>' : ''}
        </strong>
        <div class="row">
          <button class="btn cyan sm" onclick="copyProjectFile('01_bible/NEON_PROMPT_2_ACT_${actStr}.txt', true)" ${!act.has_neon_prompt_2 ? 'disabled' : ''}>Copy Prompt 2 & Open Gemini ↗</button>
          <button class="btn sm" onclick="openTextPreview('01_bible/NEON_PROMPT_2_ACT_${actStr}.txt')" ${!act.has_neon_prompt_2 ? 'disabled' : ''}>Preview Prompt 2</button>
          ${act.has_compiled_prompts ? `<button class="btn sm cyan" onclick="openTextPreview('01_bible/prompts_act_${actStr}.json')">Preview Compiled Prompts</button>` : ''}
          <button class="btn sm" onclick="runCmd({command:'neon-act', slug:'${esc(p.slug)}', act:${act.act}})" ${dis}>Regenerate Prompt 2</button>
        </div>
      </div>
      <div class="row" style="margin-bottom:8px;justify-content:space-between;align-items:center;">
        <div class="row">
          <button class="btn sm" onclick="pasteFromClipboard('actNotesTa', '${esc(p.slug)}:${notesRel}', 'actNotesMeta')">Paste from Clipboard</button>
          <button class="btn sm" onclick="loadFileIntoTa('actNotesTa', '${esc(p.slug)}:${notesRel}', 'actNotesMeta')">Load .md/.txt File</button>
        </div>
        <button class="btn sm" onclick="toggleTaExpand('actNotesTa', this)">${STATE.expanded.actNotesTa ? 'Collapse' : 'Expand'}</button>
      </div>
      <textarea id="actNotesTa" class="mono ${STATE.expanded.actNotesTa ? 'expanded' : ''}" spellcheck="false" placeholder="Paste Web Gemini 4 Neon's 13-Block Act ${act.act} directing notes here..."
                oninput="syncDraftAndMeta('${esc(p.slug)}:${notesRel}', 'actNotesTa', 'actNotesMeta');"
                onpaste="setTimeout(()=>syncDraftAndMeta('${esc(p.slug)}:${notesRel}', 'actNotesTa', 'actNotesMeta'), 0);">${esc(notesDraft)}</textarea>
      <div class="ta-meta"><span id="actNotesMeta">${esc(formatTaMeta(notesDraft))}</span><span>No length limit · spellcheck off for fast large pastes</span></div>
      <div class="row">
        <button class="btn primary sm" ${dis} onclick="saveTextAndMaybeRun('${notesRel}', 'actNotesTa', {
          title: 'Act ${act.act}: Compile Prompts → Node A Prep (Frame-0 + TTS)',
          chain: [
            {label:'Compile H3 Prompts (xhigh)', command:'compile', slug:'${esc(p.slug)}', act:${act.act}},
            {label:'Node A Prep (Frame-0 + TTS)', command:'render', slug:'${esc(p.slug)}', act:${act.act}, stage:'nodeA', cloud_mode:'push_watch_pull'}
          ]
        })">▶ Save Notes → Compile → Node A Prep (Auto)</button>
        <button class="btn ok sm" ${dis} onclick="saveTextAndMaybeRun('${notesRel}', 'actNotesTa', {command:'compile', slug:'${esc(p.slug)}', act:${act.act}})">Save & Compile Only</button>
        <button class="btn sm" onclick="saveTextAndMaybeRun('${notesRel}', 'actNotesTa', null)">Save Notes Only</button>
        <button class="btn sm" onclick="runCmd({command:'compile', slug:'${esc(p.slug)}', act:${act.act}, patch:true})" ${dis}>Patch Retries (--patch)</button>
      </div>
    </div>

    <!-- 4.4 NODE A PREP PREVIEWS (FRAME-0 STILLS + TTS VOICE TRACKS) -->
    <div class="step-row">
      <div class="row" style="justify-content:space-between;">
        <strong>4.3 Node A Prep — Frame-0 Stills & Voice-First TTS
          <span class="pill ${act.nodea_images.length ? 'ok' : ''}">${act.nodea_images.length} Frame-0 PNGs</span>
          <span class="pill ${act.nodea_audio.length ? 'ok' : ''}">${act.nodea_audio.length} TTS WAVs</span>
        </strong>
        <div class="row">
          <button class="btn sm" onclick="runCmd({command:'render', slug:'${esc(p.slug)}', act:${act.act}, stage:'nodeA', cloud_mode:'push_watch_pull'})" ${dis}>Run & Watch</button>
          <button class="btn sm cyan" onclick="runCmd({command:'render', slug:'${esc(p.slug)}', act:${act.act}, stage:'nodeA', cloud_mode:'watch_pull'})" ${dis}>Watch Only</button>
          <button class="btn sm" onclick="runCmd({command:'render', slug:'${esc(p.slug)}', act:${act.act}, stage:'nodeA', pull:true})" ${dis}>Pull</button>
        </div>
      </div>
      ${act.nodea_images.length ? renderImageGallery(p.slug, act.nodea_images, `f0_${act.act}`) : ''}
      ${act.nodea_audio.length ? `<details open><summary>Listen to ${act.nodea_audio.length} Synthesized Dialogue Track(s)</summary>${renderAudioGallery(p.slug, act.nodea_audio)}</details>` : ''}
    </div>

    <!-- 4.5 ACT-1 MANDATORY 2-SHOT PILOT GATE -->
    ${act.act === 1 && !st.pilot_approved ? `
    <div class="step-row" style="background:#211c11;padding:12px;border-radius:8px;border:1px solid var(--warn);">
      <div class="row" style="justify-content:space-between;">
        <strong style="color:var(--warn);">4.4 Act-1 Mandatory 2-Shot Pilot Gate (Watch Renders Below Before Approving!)</strong>
        <div class="row">
          <button class="btn primary sm" ${dis} onclick="runCmd({
            title: 'Act-1 2-Shot Pilot (Node B Render → Pilot QC)',
            chain: [
              {label:'Pilot Node B Render', command:'render', slug:'${esc(p.slug)}', act:1, stage:'nodeB', pilot:true, cloud_mode:'push_watch_pull', failover_to_a:STATE.opts.nbFail},
              {label:'Pilot Offline QC', command:'qc', slug:'${esc(p.slug)}', act:1, pilot:true}
            ]
          })">▶ Auto-Run Pilot (Render → QC)</button>
          <button class="btn cyan sm" onclick="runCmd({command:'render', slug:'${esc(p.slug)}', act:1, stage:'nodeB', pilot:true, cloud_mode:'watch_pull', failover_to_a:STATE.opts.nbFail})" ${dis}>Watch Pilot</button>
          <button class="btn ok sm" onclick="runCmd({command:'approve-pilot', slug:'${esc(p.slug)}'})" ${dis}>Approve Pilot ✓</button>
        </div>
      </div>
    </div>` : ''}

    <!-- 4.6 NODE B VIDEO RENDER + QC AUTO-CHAIN + PLAYABLE TAKE GALLERY -->
    <div class="step-row">
      <div class="row" style="justify-content:space-between;">
        <strong>4.5 Node B Video Render & Offline QC (1920×1088)
          <span class="pill ${act.nodeb_videos.length ? 'ok' : ''}">${act.nodeb_videos.length} MP4 takes</span>
          ${act.qc_verdict ? `<span class="pill ${act.qc_verdict.all_passed ? 'ok' : 'warn'}">QC R${act.qc_verdict.round}: ${act.qc_verdict.all_passed ? 'PASSED' : `Retries: ${act.qc_verdict.retry_shots.join(', ')}`}</span>` : ''}
        </strong>
        <div class="row">
          <button class="btn primary sm" ${dis} onclick="runCmd({
            title: 'Act ${act.act}: Node B Video Render → Offline Visual QC',
            chain: [
              {label:'Node B Video Render', command:'render', slug:'${esc(p.slug)}', act:${act.act}, stage:'nodeB', cloud_mode:'push_watch_pull', retry_only:STATE.opts.nbRetry, failover_to_a:STATE.opts.nbFail},
              {label:'Act ${act.act} Offline QC', command:'qc', slug:'${esc(p.slug)}', act:${act.act}}
            ]
          })">▶ Auto-Run Video → QC</button>
          <button class="btn cyan sm" onclick="runCmd({command:'render', slug:'${esc(p.slug)}', act:${act.act}, stage:'nodeB', cloud_mode:'watch_pull', retry_only:STATE.opts.nbRetry, failover_to_a:STATE.opts.nbFail})" ${dis}>Watch Only</button>
          <button class="btn sm" onclick="runCmd({command:'qc', slug:'${esc(p.slug)}', act:${act.act}})" ${dis}>Run QC Only</button>
          ${act.qc_verdict ? `<button class="btn sm" onclick="openTextPreview('04_renders/act_${actStr}/qc_verdict.json')">Preview QC Verdict</button>` : ''}
          ${act.qc_verdict && act.qc_verdict.retry_shots && act.qc_verdict.retry_shots.length ? `<button class="btn sm danger" ${dis} onclick="runCmd({
            title: 'Act ${act.act} Retry: Re-Render Flagged Shots → Re-QC',
            chain: [
              {label:'Node B Retry-Only', command:'render', slug:'${esc(p.slug)}', act:${act.act}, stage:'nodeB', retry_only:true, cloud_mode:'push_watch_pull', failover_to_a:STATE.opts.nbFail},
              {label:'Act ${act.act} Round-2 QC', command:'qc', slug:'${esc(p.slug)}', act:${act.act}}
            ]
          })">↻ Auto-Retry Flagged (${act.qc_verdict.retry_shots.length})</button>` : ''}
          <label style="font-size:11.5px;color:var(--muted);display:flex;align-items:center;gap:4px;"><input type="checkbox" ${STATE.opts.nbRetry?'checked':''} onchange="STATE.opts.nbRetry=this.checked" /> Retry Only</label>
          <label style="font-size:11.5px;color:var(--muted);display:flex;align-items:center;gap:4px;"><input type="checkbox" ${STATE.opts.nbFail?'checked':''} onchange="STATE.opts.nbFail=this.checked" /> Failover → Node A</label>
        </div>
      </div>
      ${act.nodeb_videos.length ? renderVideoGallery(p.slug, act.nodeb_videos) : ''}
    </div>
  </div>

  <!-- STEP 5 & 6: ONE-CLICK FINISH FILM (AUDIO -> MASTER MP4 & SHORTS) + PREVIEWS -->
  <div class="card">
    <h3>Step 5 & 6 — Phase-4 Audio Stems & Final 4-Stem Cinema Master
      <span class="pill ${p.audio_files.length ? 'ok' : ''}">${p.audio_files.length} Audio Stems</span>
      <span class="pill ${p.master_mp4s.length ? 'ok' : ''}">${p.master_mp4s.length ? 'Master Ready!' : 'Pending'}</span>
    </h3>
    <p class="subtext">Once all Acts pass QC, click <strong>Auto-Finish Film</strong> to generate 24 fps Foley + continuous pure-instrumental ACE-Step 1.5 score + Stem-4 ambience loops on Node A, then automatically master your <code>1920×1088</code> cinema MP4 (-14 LUFS) and <code>1080×1920</code> vertical Shorts locally.</p>
    <div class="row" style="margin-bottom:10px;">
      <button class="btn primary" ${dis} onclick="runCmd({
        title: 'Auto-Finish Film (Phase-4 Audio → Final Master MP4 & Shorts)',
        chain: [
          {label:'Phase-4 Audio (Node A)', command:'render', slug:'${esc(p.slug)}', stage:'audio', cloud_mode:'push_watch_pull'},
          {label:'Local 4-Stem Master & Shorts', command:'finalize', slug:'${esc(p.slug)}'}
        ]
      })">▶ Auto-Finish Film (Audio → Final Master & Shorts)</button>
      <button class="btn sm cyan" onclick="runCmd({command:'render', slug:'${esc(p.slug)}', stage:'audio', cloud_mode:'push_watch_pull'})" ${dis}>Audio Only</button>
      <button class="btn sm ok" onclick="runCmd({command:'finalize', slug:'${esc(p.slug)}'})" ${dis}>Finalize Only</button>
      <button class="btn sm" onclick="runCmd({command:'finalize', slug:'${esc(p.slug)}', skip_agy:true})" ${dis}>Re-Mix FFmpeg Only</button>
    </div>

    ${p.audio_files.length ? `<details><summary>Preview ${p.audio_files.length} Phase-4 Audio Stem(s) (BGM, Ambience, Foley)</summary>${renderAudioGallery(p.slug, p.audio_files)}</details>` : ''}
  </div>

  ${p.master_mp4s.length || p.short_mp4s.length || p.youtube_package ? `
  <div class="card" style="border-color:var(--ok);">
    <h3>Final Deliverables & YouTube Package (05_final_cut/)</h3>
    ${p.mastering_report && p.mastering_report.master_loudness ? `
      <div class="row" style="margin-bottom:10px;">
        <span class="pill ok">Master LUFS: ${esc(p.mastering_report.master_loudness.input_i ?? p.mastering_report.master_loudness.output_i ?? '-14.0')}</span>
        <span class="pill ok">True Peak: ${esc(p.mastering_report.master_loudness.input_tp ?? p.mastering_report.master_loudness.output_tp ?? '-1.0')} dBTP</span>
      </div>
    ` : ''}
    ${p.master_mp4s.length ? `<div class="section-label">1920×1088 Master Film</div>${renderVideoGallery(p.slug, p.master_mp4s)}` : ''}
    ${p.short_mp4s.length ? `<div class="section-label" style="margin-top:12px;">1080×1920 Vertical YouTube Shorts</div>${renderVideoGallery(p.slug, p.short_mp4s)}` : ''}
    ${p.youtube_package ? `
      <div style="margin-top:12px;border-top:1px solid #222c3c;padding-top:10px;font-size:12.5px;">
        <div class="row" style="justify-content:space-between;margin-bottom:6px;">
          <strong>Winning Title: ${esc(p.youtube_package.winning_title || '')}</strong>
          <button class="btn sm" onclick="copyRawText(STATE.project.youtube_package.winning_title || '', 'Winning Title')">Copy Title</button>
        </div>
        ${p.youtube_package.thumbnail && p.youtube_package.thumbnail.frame0_prompt ? `
          <div class="row" style="justify-content:space-between;margin-bottom:6px;">
            <span style="color:var(--muted);">Thumbnail Prompt ready (${p.youtube_package.thumbnail.frame0_prompt.length} chars)</span>
            <button class="btn sm" onclick="copyRawText(STATE.project.youtube_package.thumbnail.frame0_prompt, 'Thumbnail Prompt')">Copy Thumbnail Prompt</button>
          </div>` : ''}
        ${p.youtube_package.description ? `
          <div class="row" style="justify-content:space-between;">
            <span style="color:var(--muted);">YouTube Description & ${(p.youtube_package.chapters || []).length} Chapter(s)</span>
            <button class="btn sm" onclick="copyRawText(STATE.project.youtube_package.description, 'Description')">Copy Description</button>
          </div>` : ''}
      </div>
    ` : ''}
    <div class="row" style="margin-top:10px;">
      ${p.has_edit_plan ? `<button class="btn sm" onclick="openTextPreview('05_final_cut/edit_plan.json')">Preview edit_plan.json</button>` : ''}
      ${p.youtube_package ? `<button class="btn sm" onclick="openTextPreview('05_final_cut/youtube_package.json')">Preview youtube_package.json</button>` : ''}
      ${p.mastering_report ? `<button class="btn sm" onclick="openTextPreview('05_final_cut/mastering_report.json')">Preview mastering_report.json</button>` : ''}
    </div>
  </div>` : ''}

  ${p.ref_images.length || p.ref_docs.length ? `
  <div class="card">
    <h3>Reference Video Analysis (01_bible/ref_analysis/)
      <span class="pill ok">${p.ref_images.length} Frames · ${p.ref_docs.length} Docs</span>
    </h3>
    ${p.ref_docs.length ? `<div class="row" style="margin-bottom:8px;">${p.ref_docs.map(d => `<button class="btn sm cyan" onclick="openTextPreview('${esc(d.rel)}')">Preview ${esc(d.name)}</button>`).join('')}</div>` : ''}
    ${p.ref_images.length ? renderImageGallery(p.slug, p.ref_images, 'ref_analysis_imgs') : ''}
  </div>` : ''}

  <!-- COMPLETE "PREVIEW EVERYTHING GENERATED" PROJECT FILE EXPLORER -->
  ${p.all_files && p.all_files.length ? `
  <div class="card">
    <h3>All Generated Project Files Explorer
      <span class="pill ok">${p.all_files.length} total files</span>
    </h3>
    <details>
      <summary>Browse & Preview Every Generated File (Images, Videos, Audio, Prompts, Manifests, Reports)</summary>
      <div style="margin-top:10px;background:#0d121a;border:1px solid var(--border);border-radius:8px;max-height:360px;overflow-y:auto;">
        ${(() => {
          window._allFileItems = p.all_files;
          return p.all_files.map((f, idx) => `
            <div class="file-row">
              <div class="row" style="gap:6px;min-width:0;">
                <span class="pill">${esc(f.kind)}</span>
                <span style="font-family:monospace;font-size:11.5px;overflow:hidden;text-overflow:ellipsis;">${esc(f.rel)}</span>
              </div>
              <div class="row" style="flex-shrink:0;">
                <span style="color:var(--muted);font-size:11px;">${f.size_mb >= 1 ? f.size_mb + ' MB' : f.size_kb + ' KB'}</span>
                ${f.kind === 'image' ? `<button class="btn sm cyan" onclick="openLightbox([window._allFileItems[${idx}]], 0)">View</button>` : ''}
                ${(f.kind === 'video' || f.kind === 'audio') ? `<button class="btn sm ok" onclick="openMediaPreview(window._allFileItems[${idx}])">▶ Play</button>` : ''}
                ${f.kind === 'text' ? `<button class="btn sm" onclick="openTextPreview('${esc(f.rel)}')">Preview</button>` : ''}
              </div>
            </div>
          `).join('');
        })()}
      </div>
    </details>
  </div>` : ''}
  `;
}

function renderWorkspace(isBackgroundRefresh = false) {
  if (isBackgroundRefresh) {
    const ae = document.activeElement;
    if (ae && (ae.tagName === 'TEXTAREA' || ae.tagName === 'INPUT' || ae.tagName === 'SELECT')) {
      return; // Never interrupt active typing/pasting during background file-watcher refresh!
    }
    const ws = document.getElementById('workspace');
    if (ws && Array.from(ws.querySelectorAll('video, audio')).some(m => !m.paused && !m.ended)) {
      return; // Never wipe DOM while a user is watching/listening to a clip!
    }
  }
  document.getElementById('workspace').innerHTML = STATE.view === 'project' ? renderProjectView() : renderNewFilmView();
}

async function runCmd(payload) {
  try {
    await api('/api/run', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(payload),
    });
    STATE.running = true;
    renderWorkspace();
  } catch (e) {
    toast(e.message);
  }
}

async function stopJob() {
  try { await api('/api/stop', { method: 'POST' }); } catch (e) { toast(e.message); }
}

function clearLog() {
  document.getElementById('consoleLog').textContent = '';
}

function renderProgressDock(msg) {
  const prog = msg.progress || {};
  const running = !!msg.running;
  const rc = msg.exit_code;

  document.getElementById('stopBtn').disabled = !running;
  document.getElementById('progTitle').textContent = prog.title || 'Idle';
  document.getElementById('progPct').textContent = `${prog.percent ?? 0}%`;

  const dot = document.getElementById('liveDot');
  const st = document.getElementById('jobStatus');
  const bar = document.getElementById('progBar');
  bar.style.width = `${prog.percent ?? 0}%`;
  bar.className = 'pbar-fill' + (running ? (prog.indeterminate ? ' pulse' : '') : (rc === 0 ? ' done' : (rc !== null && rc !== undefined ? ' err' : '')));

  if (running) {
    dot.className = 'dot live';
    st.className = 'pill warn';
    st.textContent = prog.cloud_state ? `Cloud: ${prog.cloud_state}` : 'Running';
  } else if (rc === 0) {
    dot.className = 'dot ok';
    st.className = 'pill ok';
    st.textContent = 'DONE (EXIT 0)';
  } else if (rc !== null && rc !== undefined) {
    dot.className = 'dot err';
    st.className = 'pill err';
    st.textContent = `ERROR (EXIT ${rc})`;
  } else {
    dot.className = 'dot';
    st.className = 'pill';
    st.textContent = 'Ready';
  }

  const hb = document.getElementById('progHeartbeat');
  if (running) {
    const parts = [];
    if (prog.seconds_since_output !== undefined) parts.push(`last log ${Math.floor(prog.seconds_since_output)}s ago`);
    if (prog.cloud_next_poll_in > 0) parts.push(`next Kaggle check in ${prog.cloud_next_poll_in}s`);
    hb.textContent = parts.join(' · ');
  } else {
    hb.textContent = '';
  }

  const pf = document.getElementById('progFiles');
  if (prog.files_created_count > 0) {
    const latest = prog.files_created[prog.files_created.length - 1];
    pf.style.display = 'inline-flex';
    pf.textContent = `+${prog.files_created_count} new (${latest})`;
  } else {
    pf.style.display = 'none';
  }

  const kl = document.getElementById('kaggleLink');
  if (prog.kaggle_url) {
    kl.href = prog.kaggle_url;
    kl.style.display = 'inline-flex';
  } else {
    kl.style.display = 'none';
  }

  const sp = document.getElementById('stepPills');
  sp.innerHTML = (prog.steps || []).map(s => {
    const cls = s.state === 'done' ? 'ok' : (s.state === 'active' ? 'active' : (s.state === 'error' ? 'err' : ''));
    const ico = s.state === 'done' ? '✓ ' : (s.state === 'active' ? '▸ ' : (s.state === 'error' ? '✗ ' : '○ '));
    return `<span class="pill ${cls}">${ico}${esc(s.label)}</span>`;
  }).join('');

  document.getElementById('progStatusText').textContent = prog.status_text || 'Ready.';
}

setInterval(() => {
  if (STATE.running && STATE.startedAt) {
    const secs = (Date.now() / 1000) - STATE.startedAt;
    document.getElementById('progTimer').textContent = fmtTime(secs);
  }
}, 1000);

function connectSSE() {
  const es = new EventSource('/api/stream');
  es.onmessage = async (ev) => {
    const msg = JSON.parse(ev.data);
    const log = document.getElementById('consoleLog');
    if (msg.job_id && msg.job_id !== STATE.currentJobId) {
      STATE.currentJobId = msg.job_id;
      STATE.lastFilesCount = 0;
      log.textContent = '';
    }
    if (msg.lines && msg.lines.length) {
      log.textContent += msg.lines.join('');
      log.scrollTop = log.scrollHeight;
    }
    STATE.running = !!msg.running;
    if (msg.started_at) STATE.startedAt = msg.started_at;
    if (msg.elapsed_sec !== undefined && STATE.running) {
      document.getElementById('progTimer').textContent = fmtTime(msg.elapsed_sec);
    }
    renderProgressDock(msg);

    if (msg.live_bridge && msg.live_bridge.connected && !STATE.live.connected) {
      STATE.live.connected = true;
      toggleLivePanel(true);
      startLivePolling();
      pollLiveBridge();
    }
    const fc = (msg.progress && msg.progress.files_created_count) || 0;
    if (STATE.running && fc > STATE.lastFilesCount && STATE.view === 'project' && STATE.slug) {
      STATE.lastFilesCount = fc;
      loadProject(STATE.slug, true, true).catch(() => {});
    }

    if (!STATE.running && msg.job_id && msg.job_id > STATE.lastHandledJobId && msg.exit_code !== null && msg.exit_code !== undefined) {
      STATE.lastHandledJobId = msg.job_id;
      if (msg.exit_code === 0) toast(`Completed: ${(msg.progress && msg.progress.title) || 'Job'}`);
      if (msg.exit_code === 0 && typeof window._afterJobSuccess === 'function') {
        const cb = window._afterJobSuccess;
        window._afterJobSuccess = null;
        await cb();
      } else {
        window._afterJobSuccess = null;
        await loadOverview();
      }
    }
  };
  es.onerror = () => {
    setTimeout(() => { if (es.readyState === EventSource.CLOSED) connectSSE(); }, 2000);
  };
}

// ==================== LIVE ONE-BY-ONE REVIEW & WARM REMAKE CLIENT ====================
function toggleLivePanel(forceState) {
  const next = typeof forceState === 'boolean' ? forceState : !STATE.live.panelOpen;
  STATE.live.panelOpen = next;
  const el = document.getElementById('liveReviewPanel');
  if (el) el.classList.toggle('open', next);
  if (next && STATE.live.connected) pollLiveBridge();
}

function liveAssetUrl(fname, ver) {
  return `/api/live/asset/${encodeURIComponent(fname)}?v=${encodeURIComponent(ver || 1)}`;
}

async function connectLiveBridge() {
  const inp = document.getElementById('liveBridgeInput');
  const raw = inp ? inp.value.trim() : '';
  if (!raw) return toast('Paste the [LIVE-BRIDGE-UI] URL from your Kaggle logs first.');
  try {
    const res = await api('/api/live/connect', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({
        url: raw,
        slug: STATE.slug || '',
        act: STATE.activeAct || 1,
        auto_sync: !!STATE.live.autoSync,
      }),
    });
    STATE.live.connected = true;
    STATE.live.sigs = {};
    STATE.live.cache = {};
    STATE.live.lastDone = 0;
    document.getElementById('liveGrid').innerHTML = '';
    if (inp) inp.value = '';
    toggleLivePanel(true);
    applyLiveStatus(res);
    startLivePolling();
    toast('Connected to Live Kaggle Review Bridge!');
  } catch (e) {
    toast('Live Bridge connect failed: ' + e.message);
  }
}

async function disconnectLiveBridge() {
  try { await api('/api/live/disconnect', { method: 'POST' }); } catch (_) {}
  STATE.live.connected = false;
  STATE.live.sigs = {};
  STATE.live.cache = {};
  stopLivePolling();
  document.getElementById('liveBridgeDot').className = 'dot';
  document.getElementById('liveBridgeBadge').className = 'pill';
  document.getElementById('liveBridgeBadge').textContent = 'Disconnected';
  document.getElementById('liveDiscBtn').style.display = 'none';
  document.getElementById('liveHoldBar').style.display = 'none';
  document.getElementById('liveStatsLine').textContent = 'Disconnected from Live Review Bridge.';
  toast('Disconnected Live Review Bridge.');
}

function startLivePolling() {
  stopLivePolling();
  STATE.live.pollTimer = setInterval(() => {
    if (STATE.live.connected) pollLiveBridge();
  }, 3000);
}

function stopLivePolling() {
  if (STATE.live.pollTimer) {
    clearInterval(STATE.live.pollTimer);
    STATE.live.pollTimer = null;
  }
}

async function pollLiveBridge() {
  try {
    const st = await api('/api/live/status');
    if (!st.connected) {
      STATE.live.connected = false;
      stopLivePolling();
      return;
    }
    STATE.live.connected = true;
    applyLiveStatus(st);
  } catch (e) {
    const badge = document.getElementById('liveBridgeBadge');
    if (badge) { badge.className = 'pill warn'; badge.textContent = 'Reconnecting...'; }
  }
}

function applyLiveStatus(st) {
  const dot = document.getElementById('liveBridgeDot');
  const badge = document.getElementById('liveBridgeBadge');
  const disc = document.getElementById('liveDiscBtn');
  const btn = document.getElementById('liveBridgeToggleBtn');
  dot.className = 'dot live';
  badge.className = 'pill ok';
  badge.textContent = `${st.mode || 'live'} · ${st.done_count || 0}/${st.total_count || 0} ready`;
  disc.style.display = 'inline-flex';
  if (btn) btn.textContent = `⚡ Live Review (${st.done_count || 0}/${st.total_count || 0})`;

  const sel = document.getElementById('liveModeSel');
  if (sel && st.review_mode) sel.value = st.review_mode;
  const asCb = document.getElementById('liveAutoSyncCb');
  if (asCb && typeof st.auto_sync === 'boolean') { asCb.checked = st.auto_sync; STATE.live.autoSync = st.auto_sync; }

  const syncedCnt = st.synced_count || 0;
  document.getElementById('liveStatsLine').textContent =
    `${st.project_slug || st.local_slug || 'studio'} | ${st.strategy || ''} | Active GPUs: ${st.active_count ?? 0} | ` +
    `GPU: ${st.gpu_util ?? '?'}% | VRAM: ${st.vram_mb ?? '?'} MB | RAM free: ${st.ram_avail_gb ?? '?'} GB | ` +
    `Remakes queued: ${st.remakes_queued ?? 0} | Local synced: ${syncedCnt}` +
    (st.paused_for_review ? ' | ⏸ PAUSED waiting for Approve / Remake' : '');

  const hb = document.getElementById('liveHoldBar');
  if (st.in_review_hold && !st.finish_requested) {
    hb.style.display = 'flex';
    const rem = Math.max(0, Math.floor(st.hold_remaining_sec || 0));
    const m = Math.floor(rem / 60), s = rem % 60;
    document.getElementById('liveHoldText').textContent =
      `All assets ready! Warm Kaggle GPUs holding for ${m}:${String(s).padStart(2,'0')} — Remake/Replace any asset or Lock All & Stop Kaggle.`;
  } else {
    hb.style.display = 'none';
  }

  const syncedMap = st.synced_versions || {};
  const assets = st.assets || [];
  for (const it of assets) {
    STATE.live.cache[it.asset_id] = it;
    renderLiveCard(it, syncedMap);
  }

  if ((st.done_count || 0) > STATE.live.lastDone) {
    const prev = STATE.live.lastDone;
    STATE.live.lastDone = st.done_count || 0;
    if (prev > 0) toast(`Live asset ready (${st.done_count}/${st.total_count})!`);
    if (STATE.view === 'project' && STATE.slug && syncedCnt > 0) {
      loadProject(STATE.slug, true, true).catch(() => {});
    }
  }
}

function renderLiveCard(it, syncedMap) {
  const grid = document.getElementById('liveGrid');
  let el = document.getElementById('live-card-' + it.asset_id);
  if (!el) {
    el = document.createElement('div');
    el.id = 'live-card-' + it.asset_id;
    grid.appendChild(el);
  }
  const syncedVer = syncedMap[it.asset_id] || 0;
  const sig = JSON.stringify([it.status, it.version, it.seed, it.wall_sec, it.port, it.ready, it.png_ready, it.error, it.replaced, syncedVer >= (it.version || 1)]);
  if (STATE.live.sigs[it.asset_id] === sig) return;
  STATE.live.sigs[it.asset_id] = sig;

  el.className = 'live-card ' + (it.status || 'queued');
  const isAudio = it.media_type === 'audio' || /\.wav$/i.test(it.asset_id);
  const isVideo = it.media_type === 'video' || /\.(mp4|webm|mov)$/i.test(it.asset_id);
  const isImage = !isAudio && !isVideo;

  let media = '';
  if (it.ready) {
    const u = liveAssetUrl(it.asset_id, it.version);
    if (isAudio) {
      const linesTxt = (it.dialogue_lines || []).map(l => `[${l.start_sec ?? 0}s] ${l.speaker} (${l.emotion || 'neutral'}): ${l.text}`).join('\n');
      media = `<div style="width:100%;padding:8px;"><audio controls preload="metadata" src="${esc(u)}"></audio><div class="live-script">${esc(linesTxt || '(dialogue audio)')}</div></div>`;
    } else if (isVideo) {
      media = `<video controls playsinline preload="metadata" src="${esc(u)}"></video>` +
              (it.png_ready && it.png_name ? `<img class="wt-frame" src="${esc(liveAssetUrl(it.png_name, it.version))}" alt="Settled frame" onclick="openLiveZoom(this.src, '${esc(it.png_name)}')" />` : '');
    } else {
      media = `<img src="${esc(u)}" alt="${esc(it.asset_id)}" onclick="openLiveZoom(this.src, '${esc(it.asset_id)}')" />`;
    }
  } else {
    const txt = it.status === 'rendering'
      ? `Generating on ${isAudio ? 'GPU 1 TTS' : ('GPU :' + (it.port || 8188))}...`
      : (it.status === 'remake_queued' ? 'Warm remake queued (priority front)...' : 'Waiting in queue...');
    media = `<div style="color:var(--muted);font-size:12px;padding:24px;text-align:center;">${esc(txt)}</div>`;
  }

  const stCls = it.status === 'approved' ? 'ok' : (it.status === 'pending_review' ? 'warn' : (it.status === 'error' ? 'err' : 'active'));
  const canAct = it.ready && it.status !== 'rendering' && it.status !== 'remake_queued';
  const repBtn = isImage ? `<button class="btn sm cyan" data-id="${esc(it.asset_id)}" onclick="triggerLiveReplace(this.dataset.id)">Replace PNG</button>` : '';
  const syncBadge = syncedVer >= (it.version || 1) ? `<span class="pill ok">Synced</span>` : '';

  el.innerHTML =
    `<div class="live-card-hd"><span style="overflow:hidden;text-overflow:ellipsis;" title="${esc(it.asset_id)}">${esc(it.asset_id)}</span><span class="pill ${stCls}">${esc((it.status || 'queued').replace('_', ' '))}</span></div>` +
    `<div class="live-card-media${it.is_rgba ? ' rgba' : ''}">${media}</div>` +
    `<div class="live-card-meta"><span>v${it.version || 1}</span><span>seed ${it.seed ?? '-'}</span>${it.model_family ? `<span>${esc(it.model_family)}</span>` : ''}${it.port ? `<span>GPU :${it.port}</span>` : ''}${it.wall_sec ? `<span>${it.wall_sec}s</span>` : ''}${syncBadge}</div>` +
    `<div class="live-card-act">${canAct ? `<button class="btn sm ok" data-id="${esc(it.asset_id)}" onclick="liveApprove(this.dataset.id)">✓ Approve</button><button class="btn sm primary" data-id="${esc(it.asset_id)}" onclick="openLiveRemakeModal(this.dataset.id)">↻ Remake</button>${repBtn}<a class="btn sm" href="${esc(liveAssetUrl(it.asset_id, it.version))}" download="${esc(it.asset_id)}">↓</a>` : `<span style="font-size:11.5px;color:var(--muted);">Controls unlock when asset finishes</span>`}</div>`;
}

function openLiveZoom(srcUrl, caption) {
  document.getElementById('lbImg').src = srcUrl;
  document.getElementById('lbRaw').href = srcUrl;
  document.getElementById('lbCaption').textContent = caption;
  STATE.lb = { items: [], idx: 0 };
  document.getElementById('lightbox').classList.add('open');
}

function openLiveRemakeModal(assetId) {
  const it = STATE.live.cache[assetId];
  if (!it) return;
  STATE.live.curRemakeId = assetId;
  const isAudio = it.media_type === 'audio' || /\.wav$/i.test(assetId);
  document.getElementById('lrTitle').textContent = `Warm Remake: ${assetId} (current v${it.version || 1}, seed ${it.seed})`;
  document.getElementById('lrPromptWrap').style.display = isAudio ? 'none' : 'block';
  document.getElementById('lrTtsWrap').style.display = isAudio ? 'block' : 'none';
  if (isAudio) {
    document.getElementById('lrLines').value = JSON.stringify(it.dialogue_lines || [], null, 2);
    document.getElementById('lrExag').value = '';
  } else {
    document.getElementById('lrNote').value = '';
    document.getElementById('lrPrompt').value = it.prompt || '';
    const hasDependents = /(_clean|_plate)\.png$|^PROP_\d+\.png$/i.test(assetId);
    document.getElementById('lrCascadeWrap').style.display = hasDependents ? 'flex' : 'none';
    document.getElementById('lrCascade').checked = true;
  }
  document.getElementById('lrSeed').value = '';
  document.getElementById('liveRemakeModal').classList.add('open');
}

function closeLiveRemakeModal() {
  document.getElementById('liveRemakeModal').classList.remove('open');
  STATE.live.curRemakeId = null;
}

async function submitLiveRemake() {
  const id = STATE.live.curRemakeId;
  if (!id) return;
  const it = STATE.live.cache[id];
  const isAudio = it && (it.media_type === 'audio' || /\.wav$/i.test(id));
  const body = { asset_id: id };
  const sv = document.getElementById('lrSeed').value.trim();
  if (sv !== '') body.seed = parseInt(sv, 10);
  if (isAudio) {
    try { body.dialogue_lines = JSON.parse(document.getElementById('lrLines').value); }
    catch (e) { return toast('Invalid Dialogue Lines JSON: ' + e.message); }
    const ev = document.getElementById('lrExag').value.trim();
    if (ev !== '') body.exaggeration = parseFloat(ev);
  } else {
    body.prompt = document.getElementById('lrPrompt').value;
    body.prompt_append = document.getElementById('lrNote').value;
    body.cascade_secondary = document.getElementById('lrCascade').checked;
  }
  try {
    const res = await api('/api/live/remake', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(body),
    });
    closeLiveRemakeModal();
    toast(`Queued warm remake ${id} -> v${res.version} (seed ${res.seed})`);
    pollLiveBridge();
  } catch (e) {
    toast('Remake error: ' + e.message);
  }
}

function triggerLiveReplace(assetId) {
  STATE.live.curReplaceId = assetId;
  const inp = document.getElementById('liveReplaceFile');
  inp.value = '';
  inp.click();
}

async function handleLiveReplaceFile(inp) {
  const f = inp.files && inp.files[0];
  const id = STATE.live.curReplaceId;
  STATE.live.curReplaceId = null;
  if (!f || !id) return;
  try {
    const buf = await f.arrayBuffer();
    const bytes = new Uint8Array(buf);
    let bin = '';
    for (let i = 0; i < bytes.length; i += 8192) {
      bin += String.fromCharCode.apply(null, bytes.subarray(i, i + 8192));
    }
    const res = await api('/api/live/replace', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ asset_id: id, image_b64: btoa(bin), cascade_secondary: true }),
    });
    toast(`Replaced ${id} (v${res.version})${res.cascaded_secondary ? ' + auto-remaking dependent views!' : ''}`);
    pollLiveBridge();
  } catch (e) {
    toast('Replace PNG error: ' + e.message);
  }
}

async function liveApprove(assetId) {
  try {
    await api('/api/live/approve', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ asset_id: assetId }),
    });
    toast(assetId === '*' ? 'Approved all ready live assets!' : `Approved ${assetId}`);
    pollLiveBridge();
  } catch (e) { toast(e.message); }
}

async function liveSetAutoSync(enabled) {
  STATE.live.autoSync = !!enabled;
  if (!STATE.live.connected) return;
  try {
    await api('/api/live/context', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ auto_sync: !!enabled, slug: STATE.slug || '', act: STATE.activeAct || 1 }),
    });
    toast(enabled ? 'Auto-Sync to project folder ON' : 'Auto-Sync paused');
  } catch (e) { toast(e.message); }
}

async function liveSetMode(mode) {
  try {
    await api('/api/live/mode', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ review_mode: mode }),
    });
    toast(`Live review pacing: ${mode}`);
    pollLiveBridge();
  } catch (e) { toast(e.message); }
}

async function liveExtend() {
  try {
    await api('/api/live/extend', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ seconds: 300 }),
    });
    toast('Extended warm Kaggle review hold by +5 min!');
    pollLiveBridge();
  } catch (e) { toast(e.message); }
}

async function liveFinish() {
  if (!confirm('Lock all current live assets and stop the Kaggle GPU session cleanly?')) return;
  try {
    await api('/api/live/finish', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: '{}',
    });
    toast('Sent Lock All & Stop Kaggle!');
    pollLiveBridge();
  } catch (e) { toast(e.message); }
}

connectSSE();
loadOverview().then(() => {
  if (STATE.overview && STATE.overview.live_bridge && STATE.overview.live_bridge.connected) {
    STATE.live.connected = true;
    toggleLivePanel(true);
    startLivePolling();
    pollLiveBridge();
  }
});
</script>
</body>
</html>
"""


class StudioUIHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _send_json(self, data: Any, status: int = 200) -> None:
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _serve_media_with_ranges(self, target: Path) -> None:
        """Stream PNG/MP4/WAV cleanly with HTTP `206 Partial Content` so browser video/audio seeking works."""
        size = target.stat().st_size
        ctype, _ = mimetypes.guess_type(str(target))
        ctype = ctype or "application/octet-stream"
        range_hdr = self.headers.get("Range")

        start = 0
        end = size - 1
        status = HTTPStatus.OK

        if range_hdr and size > 0:
            first_rng = range_hdr.strip().split(",", 1)[0].strip()
            m = re.fullmatch(r"bytes=(\d*)-(\d*)", first_rng)
            if m and (m.group(1) or m.group(2)):
                s_str, e_str = m.group(1), m.group(2)
                if s_str and e_str:
                    start, end = int(s_str), min(size - 1, int(e_str))
                elif s_str:
                    start = int(s_str)
                else:
                    start = max(0, size - int(e_str))
                if start > end or start >= size:
                    self.send_response(HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                status = HTTPStatus.PARTIAL_CONTENT

        length = max(0, (end - start + 1) if size > 0 else 0)
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(length))
        if status == HTTPStatus.PARTIAL_CONTENT:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()

        if length == 0:
            return
        with target.open("rb") as fh:
            fh.seek(start)
            remaining = length
            while remaining > 0:
                chunk = fh.read(min(65536, remaining))
                if not chunk:
                    break
                self.wfile.write(chunk)
                remaining -= len(chunk)

    def _read_json_body(self, max_bytes: int = 50_000_000) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length <= 0 or length > max_bytes:
            raise ValueError("Invalid request body size.")
        chunks: list[bytes] = []
        remaining = length
        while remaining > 0:
            chunk = self.rfile.read(min(remaining, 1_048_576))
            if not chunk:
                raise ValueError(f"Incomplete request body: expected {length} bytes, received {length - remaining}.")
            chunks.append(chunk)
            remaining -= len(chunk)
        raw = b"".join(chunks)
        data = json.loads(raw.decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("JSON body must be an object.")
        return data

    def _safe_project_file(self, slug: str, rel: str, *, allow_read_prompts: bool = True) -> Path:
        slug = validate_slug(slug)
        rel = str(rel or "").strip().lstrip("/")
        pdir = (PROJECTS_DIR / slug).resolve()
        target = (pdir / rel).resolve()
        if pdir not in target.parents:
            raise PermissionError("Path outside project directory is blocked.")
        if allow_read_prompts:
            return target
        if rel in SAFE_REL_TEXT_TARGETS or ACT_NOTES_RX.match(rel):
            return target
        raise PermissionError(f"Writing to '{rel}' is not allowed from UI.")

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)

        try:
            if path == "/":
                raw = HTML_PAGE.encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return

            if path == "/api/overview":
                self._send_json({
                    "studio_root": str(STUDIO_ROOT),
                    "projects": list_projects(),
                    "voices": list_voice_files(),
                    "job": JOB_RUNNER.snapshot(),
                    "live_bridge": LIVE_BRIDGE.public_summary(),
                })
                return

            if path == "/api/stream":
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Connection", "keep-alive")
                self.send_header("X-Accel-Buffering", "no")
                self.end_headers()
                last_seq = 0
                init_lines, snap = JOB_RUNNER.wait_for_updates(0, timeout=0.05)
                if init_lines:
                    last_seq = init_lines[-1][0]
                self.wfile.write(f"data: {json.dumps({**snap, 'lines': [t for _, t in init_lines]})}\n\n".encode("utf-8"))
                self.wfile.flush()
                while not _SHUTDOWN_EVENT.is_set():
                    timeout = 1.0 if JOB_RUNNER.running else 2.0
                    new_lines, snap = JOB_RUNNER.wait_for_updates(last_seq, timeout=timeout)
                    if _SHUTDOWN_EVENT.is_set():
                        break
                    if new_lines:
                        last_seq = new_lines[-1][0]
                        self.wfile.write(f"data: {json.dumps({**snap, 'lines': [t for _, t in new_lines]})}\n\n".encode("utf-8"))
                    elif snap["running"]:
                        self.wfile.write(f"data: {json.dumps({**snap, 'lines': []})}\n\n".encode("utf-8"))
                    else:
                        self.wfile.write(b": keep-alive\n\n")
                    self.wfile.flush()
                self.close_connection = True
                return

            m_voice = re.match(r"^/api/voices/([^/]+)$", path)
            if m_voice:
                fname = urllib.parse.unquote(m_voice.group(1))
                if not SAFE_FILENAME_RX.match(fname) or not fname.lower().endswith(".wav"):
                    raise PermissionError("Invalid voice filename.")
                vroot = VOICES_DIR.resolve()
                target = (vroot / fname).resolve()
                if vroot not in target.parents or not target.exists():
                    raise FileNotFoundError("Voice file not found.")
                self._serve_media_with_ranges(target)
                return

            m_proj = re.match(r"^/api/project/([^/]+)$", path)
            if m_proj:
                slug = urllib.parse.unquote(m_proj.group(1))
                self._send_json(build_project_detail(slug))
                return

            m_file = re.match(r"^/api/project/([^/]+)/file$", path)
            if m_file:
                slug = urllib.parse.unquote(m_file.group(1))
                rel = (qs.get("rel") or [""])[0]
                target = self._safe_project_file(slug, rel, allow_read_prompts=True)
                rel_parts = target.relative_to((PROJECTS_DIR / validate_slug(slug)).resolve()).parts
                if any(part.startswith(".") for part in rel_parts):
                    raise PermissionError("Hidden files cannot be read via /file.")
                if target.suffix.lower() not in {".txt", ".md", ".json", ".log"}:
                    raise PermissionError(f"Reading '{rel}' is not permitted via /file.")
                if not target.exists():
                    raise FileNotFoundError(f"Missing file: {rel}")
                raw_txt = target.read_text(encoding="utf-8", errors="replace")
                rel_posix = "/".join(rel_parts)
                is_editable = bool(re.fullmatch(r"01_bible/(master_bible|act_\d+_notes)\.md", rel_posix))
                truncated = False
                if not is_editable and len(raw_txt) > 500_000:
                    raw_txt = raw_txt[:500_000] + "\n\n... [TRUNCATED AT 500 KB] ..."
                    truncated = True
                self._send_json({"rel": rel, "content": raw_txt, "truncated": truncated})
                return

            m_media = re.match(r"^/api/project/([^/]+)/media$", path)
            if m_media:
                slug = urllib.parse.unquote(m_media.group(1))
                rel = (qs.get("rel") or [""])[0]
                target = self._safe_project_file(slug, rel, allow_read_prompts=True)
                if not target.exists() or target.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp", ".mp4", ".wav"}:
                    self._send_json({"error": "Media file not found."}, status=404)
                    return
                self._serve_media_with_ranges(target)
                return

            if path == "/api/live/status":
                self._send_json(LIVE_BRIDGE.fetch_status())
                return

            m_la = re.match(r"^/api/live/asset/([^/]+)$", path)
            if m_la:
                fname = urllib.parse.unquote(m_la.group(1))
                LIVE_BRIDGE.stream_asset_to_handler(self, fname, query_v=(qs.get("v") or [""])[0])
                return

            self._send_json({"error": "Not found"}, status=404)
        except (BrokenPipeError, ConnectionResetError):
            return
        except FileNotFoundError as exc:
            self._send_json({"error": str(exc)}, status=404)
        except PermissionError as exc:
            self._send_json({"error": str(exc)}, status=403)
        except Exception as exc:
            self._send_json({"error": str(exc)}, status=int(getattr(exc, "http_status", 400)))

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        try:
            if path == "/api/run":
                body = self._read_json_body(max_bytes=2_000_000)
                jid, display_cmd = JOB_RUNNER.start(body)
                self._send_json({"ok": True, "job_id": jid, "display_cmd": display_cmd})
                return

            if path == "/api/stop":
                stopped = JOB_RUNNER.stop()
                self._send_json({"ok": True, "stopped": stopped})
                return

            if path == "/api/live/connect":
                body = self._read_json_body(max_bytes=200_000)
                st = LIVE_BRIDGE.connect(
                    str(body.get("url") or ""),
                    token=body.get("token"),
                    slug=body.get("slug"),
                    act=int(body.get("act") or 1),
                    auto_sync=bool(body.get("auto_sync", True)),
                )
                self._send_json(st)
                return

            if path == "/api/live/disconnect":
                LIVE_BRIDGE.disconnect()
                self._send_json({"ok": True, "connected": False})
                return

            if path == "/api/live/context":
                body = self._read_json_body(max_bytes=64_000)
                LIVE_BRIDGE.set_context(
                    slug=(str(body.get("slug")).strip() if body.get("slug") else None),
                    act=(int(body["act"]) if body.get("act") is not None else None),
                    auto_sync=(bool(body["auto_sync"]) if "auto_sync" in body else None),
                )
                self._send_json({"ok": True, **LIVE_BRIDGE.public_summary()})
                return

            if path in ("/api/live/approve", "/api/live/remake", "/api/live/mode", "/api/live/extend", "/api/live/finish"):
                body = self._read_json_body(max_bytes=512_000)
                up_path = "/api/" + path.rsplit("/", 1)[1]
                self._send_json(LIVE_BRIDGE.forward_post(up_path, body, timeout=25))
                return

            if path == "/api/live/replace":
                body = self._read_json_body(max_bytes=36_000_000)
                self._send_json(LIVE_BRIDGE.forward_post("/api/replace", body, timeout=45))
                return

            if path == "/api/live/sync-local":
                body = self._read_json_body(max_bytes=200_000)
                aid = str(body.get("asset_id") or "").strip()
                ver = int(body.get("version") or 1)
                if not aid:
                    raise ValueError("Missing asset_id.")
                saved = LIVE_BRIDGE.sync_single_asset_to_local(aid, ver)
                self._send_json({"ok": True, "saved": str(saved) if saved else None})
                return

            m_save = re.match(r"^/api/project/([^/]+)/save-text$", path)
            if m_save:
                slug = urllib.parse.unquote(m_save.group(1))
                body = self._read_json_body(max_bytes=50_000_000)
                rel = str(body.get("rel", ""))
                content = str(body.get("content", ""))
                target = self._safe_project_file(slug, rel, allow_read_prompts=False)
                rel_posix = target.relative_to((PROJECTS_DIR / validate_slug(slug)).resolve()).as_posix()
                if re.fullmatch(r"01_bible/(master_bible|act_\d+_notes)\.md", rel_posix):
                    content = _strip_outer_markdown_fence(content)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8")
                self._send_json({"ok": True, "rel": rel, "bytes": target.stat().st_size})
                return

            m_vm = re.match(r"^/api/project/([^/]+)/voice-map$", path)
            if m_vm:
                slug = urllib.parse.unquote(m_vm.group(1))
                body = self._read_json_body(max_bytes=1_000_000)
                vmap = body.get("voice_map")
                if not isinstance(vmap, dict):
                    raise ValueError("voice_map must be an object.")
                am_path = (PROJECTS_DIR / validate_slug(slug) / "02_assets" / "asset_manifest.json").resolve()
                am = read_json_safe(am_path)
                if not isinstance(am, dict):
                    raise FileNotFoundError("asset_manifest.json not found.")
                cleaned: dict[str, str] = {}
                for cid, vpath in vmap.items():
                    vp = str(vpath).strip()
                    if not (vp.startswith("assets/voices/") and vp.endswith(".wav") and ".." not in vp):
                        raise ValueError(f"Invalid voice path for {cid}: {vp}")
                    cleaned[str(cid)] = vp
                am["voice_map"] = cleaned
                am_path.write_text(json.dumps(am, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
                self._send_json({"ok": True, "voice_map": cleaned})
                return

            m_up = re.match(r"^/api/project/([^/]+)/upload-asset$", path)
            if m_up:
                slug = validate_slug(urllib.parse.unquote(m_up.group(1)))
                body = self._read_json_body(max_bytes=25_000_000)
                fname = Path(str(body.get("filename", ""))).name
                if not SAFE_FILENAME_RX.match(fname) or Path(fname).suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
                    raise ValueError("Only PNG/JPG/WEBP filenames without special characters are allowed.")
                raw_b64 = str(body.get("data_b64", ""))
                data = base64.b64decode(raw_b64, validate=True)
                if not data or len(data) > 20_000_000:
                    raise ValueError("Asset image must be non-empty and <= 20 MB.")
                dst_dir = (PROJECTS_DIR / slug / "02_assets").resolve()
                dst_dir.mkdir(parents=True, exist_ok=True)
                dst = (dst_dir / fname).resolve()
                if dst_dir not in dst.parents:
                    raise PermissionError("Invalid upload path.")
                dst.write_bytes(data)
                linked_id = None
                am_path = dst_dir / "asset_manifest.json"
                am = read_json_safe(am_path)
                if isinstance(am, dict):
                    stem = Path(fname).stem
                    rel_val = f"02_assets/{fname}"
                    for bucket, suffixes in (("characters", ("_clean", "")), ("locations", ("_plate", "")), ("props", ("",)), ("scale_refs", ("",))):
                        for item in (am.get(bucket) or []):
                            if not isinstance(item, dict):
                                continue
                            aid = str(item.get("id", ""))
                            if aid and any(stem == f"{aid}{sf}" for sf in suffixes):
                                item["user_supplied_file"] = rel_val
                                linked_id = aid
                                break
                        if linked_id:
                            break
                    if not linked_id and isinstance(am.get("crowd_sheet"), dict):
                        cid = str(am["crowd_sheet"].get("id", "CROWD_SHEET"))
                        if stem == cid or stem == "CROWD_SHEET":
                            am["crowd_sheet"]["user_supplied_file"] = rel_val
                            linked_id = cid
                    if linked_id:
                        am_path.write_text(json.dumps(am, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
                self._send_json({"ok": True, "rel": f"02_assets/{fname}", "bytes": len(data), "linked_asset_id": linked_id})
                return

            self._send_json({"error": "Not found"}, status=404)
        except PermissionError as exc:
            self._send_json({"error": str(exc)}, status=403)
        except FileNotFoundError as exc:
            self._send_json({"error": str(exc)}, status=404)
        except Exception as exc:
            self._send_json({"error": str(exc)}, status=int(getattr(exc, "http_status", 400)))


class _StudioHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


def main() -> int:
    parser = argparse.ArgumentParser(description="AI Animation Studio Automated Live Control Panel")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (keep 127.0.0.1 for local safety)")
    parser.add_argument("--port", type=int, default=8765, help="Local port (default: 8765)")
    parser.add_argument("--no-browser", action="store_true", help="Do not auto-open browser tab")
    args = parser.parse_args()

    if not RUN_STUDIO_PY.exists():
        print(f"[ERROR] run_studio.py not found next to {Path(__file__).name}. Place studio_ui.py inside ai-animation-studio/.")
        return 1

    _SHUTDOWN_EVENT.clear()
    server = _StudioHTTPServer((args.host, args.port), StudioUIHandler)
    url = f"http://{args.host}:{args.port}/"
    print("=== AI Animation Studio Automated Live Control Panel ===")
    print(f"  URL:  {url}")
    print(f"  Root: {STUDIO_ROOT}")
    print("  Press Ctrl+C to stop.\n", flush=True)

    if not args.no_browser:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[UI] Shutting down...")
    finally:
        _SHUTDOWN_EVENT.set()
        JOB_RUNNER.wake_waiters()
        LIVE_BRIDGE.disconnect()
        JOB_RUNNER.stop()
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
