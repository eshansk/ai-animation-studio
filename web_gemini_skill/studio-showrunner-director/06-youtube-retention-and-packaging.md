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
- **5-Hook Draft Gate (`yt-script`):** In `master_bible.md` (`## HOOKS`), draft **5 distinct opening hooks** using **5 different formulas from `yt-script/hooks.json`** (summarized inside `NEON_PROMPT_1_BIBLE.txt` for Web Neon), then score all 5 locally with `hookscore.py` to reject passive or weak openings.
- **Title + Thumbnail Gate (`yt-package`):** Draft candidates following `yt-package`'s curiosity-gap, non-redundancy, and mobile truncation rules (Painted CGI chiaroscuro thumbnail: max 1–2 focal subjects, crisp eye emotion, 0–3 words max), then lint locally via `title.py`.
- **Continuity Mirror Gate (`story-maintenance`):** During `run_studio.py manifest`, scaffold a lightweight `schema-version: 2` `.story/` mirror (`story.md`, `characters/`, `worldbuilding/locations/`, `chapters/`, `scenes/`, `continuity/`, `plot/timeline.md`) from `master_bible.md` + `shot_manifest.json`, then run `.tools/story-cli/node_modules/.bin/story reindex` immediately before `.tools/story-cli/node_modules/.bin/story check projects/{slug}/.story --strict --json` to catch cast, prop, or timeline contradictions across Acts.
- **Vertical Shorts Extraction (`yt-shorts`):** Flag **2–3 self-contained 20–55 second sequences** (`"shorts_candidate": true`) in `shot_manifest.json`, delegating final clip boundaries, new hook line, loop-point check, and `hookscore.py` gating to `yt-shorts` during `05-schema-glue`.

---

# Short-Drama Craft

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

---

# Authoritative Hook Formulas (yt-script/hooks.json)

   1. The Statistic:  (e.g. 97% of the people who start a channel quit before video 30. Here is what the other 3% do differently.)
   2. Someone Else's Result:  (e.g. This channel went from 400 subscribers to 200,000 in seven months on one format. I mapped it.)
   3. The Mistake:  (e.g. Your first 30 seconds are why nobody finishes your videos. It is not the topic.)
   4. Contrarian Flip:  (e.g. Everyone says post daily. I posted once a week for a year and tripled the channel.)
   5. The Reveal:  (e.g. I am going to show you the exact prompt, on screen, that wrote this video.)
   6. The Superlative:  (e.g. This is the fastest way to turn one long video into thirty Shorts.)
   7. The Clock:  (e.g. In the next six minutes you will have a working title, thumbnail and script for your next video.)
   8. I Tried It:  (e.g. I let an AI run my channel for 30 days. I did not touch the uploads.)
   9. The Question:  (e.g. Why do your videos die at 30 seconds when the topic is fine?)
  10. Before and After:  (e.g. This was my thumbnail. This is my thumbnail now. Same video, four times the click-through.)
  11. The Teardown:  (e.g. I pulled the nine most-viewed AI videos of the month and broke down what the titles share.)
  12. The Stack:  (e.g. Claude plus your YouTube Studio export gives you next week's upload schedule in one prompt.)
  13. The Warning:  (e.g. Do not upload another video until you check this one setting.)
  14. The List:  (e.g. Seven things I would do differently if I started a channel in 2026.)
  15. The Receipt:  (e.g. This is the analytics page. This video did 40% of the channel's watch time. Here is why.)
  16. The Insider:  (e.g. YouTube tells you which videos are underperforming. Almost nobody opens the report.)
  17. The Impossible Claim:  (e.g. You can write, title, thumbnail and schedule a week of videos without opening a single editor.)
  18. The Comparison:  (e.g. I wrote the same video three ways. One of them held 62% and the other two did not.)
  19. The Origin:  (e.g. Every video on this channel starts in the same 12-line file. Here it is.)
  20. The Deadline:  (e.g. The old description format stops mattering this month. Here is what replaces it.)
  21. The Direct Address:  (e.g. If you have under a thousand subscribers, this is the only video you need this week.)

---

# YouTube Packaging (yt-package)

# yt-package

The title and the thumbnail are ONE unit. Writing them separately is why most packaging fails: the
thumbnail repeats the title, and half the click surface says the same thing twice.

```bash
python3 title.py --title "..." --thumb "AI RAN IT"
python3 title.py titles.txt            # one per line, ranked
```

## Before you write

1. Read `~/.claude/youtube/voice.md` if it exists. That is the user's voice profile: how they talk
   on camera, the words they never use, who they are talking to, what they will not claim. If it
   does not exist, ask for **three of their own videos**, read or transcribe them, infer the voice,
   and write the file. A script in the wrong voice is worse than no script, because they have to
   read it out loud.
2. Never invent a number, a result or a source. If a figure would strengthen it and you do not have
   one, ask for it or write the line without it.

## Rules the tool enforces, and why

- **60 characters** is where desktop search truncates, **40** is a mobile home feed. Both are
  reported because they fail differently: a desktop cut loses the tail, a mobile cut can lose the
  subject.
- **The thumbnail must not repeat the title.** Different words, same promise.
- **Three words maximum on the thumbnail.** At feed size a fourth word is a grey smear.
- **A number, a name or a date** beats every adjective available to you.
- **Two all-caps words is the ceiling** before a title reads as spam.

## Write ten, keep two

Generate ten titles, run them all through `title.py`, show the user the top three with their scores
and the specific issue on each. For the winner, write the thumbnail brief: the expression, the
framing, the three words, and what the background has to do to hold contrast at feed size.

## The gate

Nothing here publishes. This skill writes and you publish. Every output ends in a block the user
copies, and the last line of every run is the question: **ship it, or change it?**

---

# YouTube Shorts (yt-shorts)

# yt-shorts

A Short cut out of a long video is not a clip of the best moment. It is a moment that **survives
without the video around it**, which is a much smaller set.

## Picking

Read the transcript and find spans of 20-55 seconds where all three are true:

1. It opens on a complete thought. If the first sentence needs the previous minute, it is not a Short.
2. There is a turn in it - a claim, then something that complicates or proves it.
3. It ends on a line, not a trail-off.

Rank the candidates and show the user the top five with their timecodes and first line, so they can
reject one without reading the whole transcript.

## Writing each one

- **A NEW first line.** The long video's line assumes context this viewer does not have. Write the
  replacement and run it through `../yt-script/hookscore.py`.
- **On-screen text for the first two seconds**, different words from the spoken line.
- **A loop point**: what the last line sets up so the first line answers it.
- Vertical framing note - what gets cropped out of a 16:9 frame and whether that matters.

## The gate

Nothing here publishes. This skill writes and you publish. Every output ends in a block the user
copies, and the last line of every run is the question: **ship it, or change it?**
