---
trigger: model_decision
description: YouTube 2–5 minute animated story retention planning rule. Injected into NEON_PROMPT_1_BIBLE.txt and paired locally with yt-script (hooks.json, hookscore.py), yt-package (title.py), yt-shorts, and story-maintenance.
---
# YouTube 2–5 Minute Animated Story Retention Plan

> **Skill Delegation:** Do NOT duplicate hook libraries, title character checklists, or Shorts formulas here. Delegate hook formula selection & scoring to `.agents/skills/yt-script` (`hooks.json` + `.venv/bin/python3 .agents/skills/yt-script/hookscore.py`), title + thumbnail linting to `.agents/skills/yt-package` (`.venv/bin/python3 .agents/skills/yt-package/title.py`), vertical Shorts selection/rewrites/loop points to `.agents/skills/yt-shorts`, and serialized continuity checks to `.agents/skills/story-maintenance` (via `.tools/story-cli/node_modules/.bin/story check`).

## 1. Mandatory 2–5 Minute Narrative Retention Arc
- **0:00–0:15 — In-Media-Res Hook:** Open mid-action on Frame 1 confirming the Title + Thumbnail visual promise within 2 seconds and opening one urgent unanswered question before second 8. Zero studio logos, title cards, empty sky pans, or exposition dumps.
- **0:15–0:35 — Beat the 0:30 Drop-Off Cliff:** Lock the protagonist's concrete goal, personal stakes, and primary obstacle in one visual turn before second 30.
- **Every 30–45 Seconds — Pattern Interrupt & Escalation:** Shift at least two variables every 6–8 shots: emotional polarity, lighting/color accent, camera energy, or stakes escalation.
- **Information Asymmetry:** Plant at least one visual clue the audience sees before the protagonist notices it.
- **Foreshadowing & Prop Payoff Ledger:** Every planted prop (`PROP_1`, `PROP_2`, ...) or setup line in Act 1 MUST pay off visibly before or during the climax. Zero orphaned setups.
- **Final 15 Seconds — Peak Payoff + Twist Button:** Resolve the central question cleanly, land one sharp 2–4 second comedic or dramatic twist freeze-beat, and hard-cut straight to end screen (zero rambling outros).

## 2. Automated Local Skill Gates (0 `agy` Tokens)
- **5-Hook Draft Gate (`yt-script`):** In `master_bible.md` (`## HOOKS`), draft **5 distinct opening hooks** using **5 different formulas from `yt-script/hooks.json`** formatted as `- [Formula Name] Hook text...` (plain unescaped brackets), then score all 5 locally with `hookscore.py` to reject passive or weak openings.
- **Title + Thumbnail Gate (`yt-package`):** Draft candidates following `yt-package`'s curiosity-gap, non-redundancy, and mobile truncation rules (Clean Scenic Painted CGI thumbnail: max 1–2 focal subjects, crisp eye emotion, 0–3 words max), then lint locally via `title.py`.
- **Continuity Mirror Gate (`story-maintenance`):** During `run_studio.py manifest`, scaffold a lightweight `schema-version: 2` `.story/` mirror (`story.md`, `characters/`, `worldbuilding/locations/`, `chapters/`, `scenes/`, `continuity/`, `plot/timeline.md`) from `master_bible.md` + `shot_manifest.json`, then run `.tools/story-cli/node_modules/.bin/story reindex` immediately before `.tools/story-cli/node_modules/.bin/story check projects/{slug}/.story --strict --json` to catch cast, prop, or timeline contradictions across Acts.
- **Vertical Shorts Extraction (`yt-shorts`):** Flag **2–3 strictly non-overlapping, self-contained 20–55 second sequences** (`"shorts_candidate": true`, unique `shorts_group` per shot) in `shot_manifest.json`, delegating final clip boundaries, new hook line, loop-point check, and `hookscore.py` gating to `yt-shorts` during `05-schema-glue`.
