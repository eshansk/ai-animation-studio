# Part A — Studio Animated Story Retention & Local Gate Rubrics

# YouTube 2–5 Minute Animated Story Retention Plan

> **How This Module Is Built:** Part A defines our animated short-film retention arc, short-drama craft, and exact local `hookscore.py` / `title.py` scoring rubrics. Part B preserves the complete original MIT `Jakeschincariol/youtube-agent-skill` (`yt-script`, all 21 `hooks.json` formulas with `shape`/`example`/`fails_when`, `yt-package`, and `yt-shorts`) **verbatim with surgical patches only**. Adapt all upstream YouTube-creator examples cleanly to your 2–5 minute animated short film (never copy talking-head or calendar-year phrasing into film scripts).

## 1. Mandatory 2–5 Minute Narrative Retention Arc
- **0:00–0:15 — In-Media-Res Hook:** Open mid-action on Frame 1 confirming the Title + Thumbnail visual promise within 2 seconds and opening one urgent unanswered question before second 8. Zero studio logos, title cards, empty sky pans, or exposition dumps.
- **0:15–0:35 — Beat the 0:30 Drop-Off Cliff:** Lock the protagonist's concrete goal, personal stakes, and primary obstacle in one visual turn before second 30.
- **Every 30–45 Seconds — Pattern Interrupt & Escalation:** Shift at least two variables every 6–8 shots: emotional polarity, lighting/color accent, camera energy, or stakes escalation.
- **Information Asymmetry:** Plant at least one visual clue the audience sees before the protagonist notices it.
- **Foreshadowing & Prop Payoff Ledger:** Every planted prop (`PROP_1`, `PROP_2`, ...) or setup line in Act 1 MUST pay off visibly before or during the climax. Zero orphaned setups.
- **Final 15 Seconds — Peak Payoff + Twist Button:** Resolve the central question cleanly, land one sharp 2–4 second comedic or dramatic twist freeze-beat, and hard-cut straight to end screen (zero rambling outros).

## 2. Post-Export Local Scoring Rubrics (`hookscore.py` & `title.py`)
- **5-Hook Draft Gate (`## HOOKS`):** Write **5 opening hooks** using **5 distinct formulas** from Part B (`hooks.json`), formatted with plain unescaped brackets `- [Formula Name] Hook text...` (NEVER `\[Formula Name\]`). Local `hookscore.py` computes `verdict = 0.60 * mean + 0.40 * min(all 5 properties)` (target **`STRONG >= 72`**):
  - **BREVITY (`9–24` words = 100):** Spoken cleanly inside 10 seconds.
  - **SPECIFICITY:** Include a concrete number, percentage, time limit, or proper noun; skip vague hype (`amazing`, `insane`, `crazy`, `huge`, `secret`, `ultimate`, `best`) and filler (`basically`, `actually`, `literally`, `just`, `really`, `very`, `so`).
  - **ADDRESS (Weakest-Link Trap):** `hookscore.py` scores `ADDRESS = 26` without `you`/`your`, capping pure third-person hooks near `45 (WEAK)`. Include `you` or `your` inside the first 6 words whenever targeting `STRONG >= 72`.
  - **STAKES:** Name a tangible loss, cost, risk, or deadline (`lose`, `lost`, `fail`, `cost`, `risk`, `before`, `stop`, `never`).
  - **CURIOSITY:** Open an unresolved gap (`why`, `how`, `what`, `until`, `before`, `but`, `nobody`, `almost`, `except`, `?`) and never resolve it inside the hook with `because` / `so that` / `which means`.
- **Title + Thumbnail Gate (`## PACKAGING`):** Provide 3 pairs formatted as `- TITLE: ...` and `- THUMB: ...` (Clean Scenic Painted CGI close-up or tight two-shot, max 1–2 focal subjects, crisp eye emotion, `<= 40` chars mobile-safe title, `0–3` words max on thumbnail, zero title/thumb word duplication, `<= 2` ALL-CAPS words, include a concrete number/name).
- **Vertical Shorts Gate (`yt-shorts`):** Flag **2–3 strictly non-overlapping, self-contained 20–55 second shot ranges** (`SHORT_01`, `SHORT_02`, `SHORT_03`) — each shot belongs to at most one `shorts_group`.

---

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

# Part B — Official `Jakeschincariol/youtube-agent-skill` (Complete Verbatim, Surgically Patched)

# yt-script

One idea into a script somebody finishes.

## The shape

**The first 15 seconds is the whole job.** It does three things or the video leaks: confirm the
click the title promised, open a question the viewer cannot close, and prove the payoff exists.

1. **Hook.** Write FIVE against the 21 formulas (`hooks.json`) below and output all FIVE under `## HOOKS` (scored post-export by `hookscore.py`). Never hand over one hook.
2. **The turn** (0:15-0:45). Say what the video is going to do, in one sentence, and start doing it.
   No channel intro, no "before we get started", no subscribe pitch. Those are the single most
   common cause of the 0:30 cliff.
3. **The body.** One idea per beat. Mark each beat with what is ON SCREEN, not just what is said -
   a talking head with nothing to look at is a podcast.
4. **The payoff.** Deliver the thing the hook promised, explicitly, and say that you are delivering
   it: "that is the prompt, it is in the description".
5. **The close.** One ask. Not three.

---

# Authoritative 21 Hook Formulas (`yt-script/hooks.json` — Verbatim Upstream Reference)

> 21 hook formulas for YouTube. A YouTube hook is the first 15 seconds and it does three jobs: confirm the click the title promised, raise a question the viewer cannot close, and prove the payoff exists. A hook that only does the third is a summary and it leaks. Every formula here carries the shape, a worked example, the failure mode, and the patterns hookscore.py classifies transcribed speech against.

## Core Hook Rules
- Confirm the title in the first sentence. A hook that ignores its own title is why people leave at 0:08.
- One idea. A hook carrying two promises keeps neither.
- Specific beats big. '400 to 200,000 in seven months' outperforms 'massive growth'.
- Show the artifact inside 20 seconds if you promised one.
- Never open with who you are. The subscribe pitch has not been earned yet.

## The 21 Formulas
 1. **The Statistic** — *Shape:* A number the viewer did not know, stated flat, then the consequence. | *Upstream example:* "97% of the people who start a channel quit before video 30. Here is what the other 3% do differently." | *Fails when:* Dies if the number is vague or unverifiable. Say the source out loud.
 2. **Someone Else's Result** — *Shape:* A named person's outcome, then the mechanism. | *Upstream example:* "This channel went from 400 subscribers to 200,000 in seven months on one format. I mapped it." | *Fails when:* Do not invent the number. If you cannot name the channel, use a different formula.
 3. **The Mistake** — *Shape:* Name the error the viewer is probably making right now. | *Upstream example:* "Your first 30 seconds are why nobody finishes your videos. It is not the topic." | *Fails when:* Only works if the mistake is common and the viewer can check it in one second.
 4. **Contrarian Flip** — *Shape:* State the accepted advice, then reject it. | *Upstream example:* "Everyone says post daily. I posted once a week for a year and tripled the channel." | *Fails when:* Needs evidence in the next 15 seconds or it reads as contrarian for its own sake.
 5. **The Reveal** — *Shape:* Promise a specific thing will be shown, then show it. | *Upstream example:* "I am going to show you the exact prompt, on screen, that wrote this video." | *Fails when:* You have to actually show it, early. A reveal at 8:00 is a retention cliff at 1:00.
 6. **The Superlative** — *Shape:* The single best/worst/fastest of a category. | *Upstream example:* "This is the fastest way to turn one long video into thirty Shorts." | *Fails when:* Superlatives are cheap. Earn it by naming what it beat.
 7. **The Clock** — *Shape:* Bound the payoff in time. | *Upstream example:* "In the next six minutes you will have a working title, thumbnail and script for your next video." | *Fails when:* The clock has to be true. Overrun it and the next video's hook is not believed.
 8. **I Tried It** — *Shape:* First-person experiment with a stated cost. | *Upstream example:* "I let an AI run my channel for 30 days. I did not touch the uploads." | *Fails when:* Needs a real cost - time, money, risk - or there is no stake.
 9. **The Question** — *Shape:* Ask the exact question the viewer typed into search. | *Upstream example:* "Why do your videos die at 30 seconds when the topic is fine?" | *Fails when:* Must be the viewer's question, not yours. Pull it from your own comments.
10. **Before and After** — *Shape:* Two states, one cut between them. | *Upstream example:* "This was my thumbnail. This is my thumbnail now. Same video, four times the click-through." | *Fails when:* Only works with a visual. Do not use it on a talking-head-only video.
11. **The Teardown** — *Shape:* Take a real thing apart in public. | *Upstream example:* "I pulled the nine most-viewed AI videos of the month and broke down what the titles share." | *Fails when:* Name what you pulled and how many. A teardown of one example is an anecdote.
12. **The Stack** — *Shape:* Two named tools combined into one outcome. | *Upstream example:* "Claude plus your YouTube Studio export gives you next week's upload schedule in one prompt." | *Fails when:* Both tools must be nameable and the outcome must need both.
13. **The Warning** — *Shape:* A cost the viewer is about to pay. | *Upstream example:* "Do not upload another video until you check this one setting." | *Fails when:* If the cost is small the hook is a lie. Reserve it.
14. **The List** — *Shape:* A counted set, with the count in the first line. | *Upstream example:* "Seven things I would do differently if I started a channel in 2026." | *Fails when:* The count must be exact and every item must be different in kind.
15. **The Receipt** — *Shape:* Show the artifact first, explain second. | *Upstream example:* "This is the analytics page. This video did 40% of the channel's watch time. Here is why." | *Fails when:* Requires a real screenshot. A described receipt is not a receipt.
16. **The Insider** — *Shape:* Information from inside a system. | *Upstream example:* "YouTube tells you which videos are underperforming. Almost nobody opens the report." | *Fails when:* Do not claim insider access you do not have.
17. **The Impossible Claim** — *Shape:* State something that sounds untrue, then prove it. | *Upstream example:* "You can write, title, thumbnail and schedule a week of videos without opening a single editor." | *Fails when:* The proof has to start within 20 seconds or it reads as clickbait.
18. **The Comparison** — *Shape:* Two named options, one winner. | *Upstream example:* "I wrote the same video three ways. One of them held 62% and the other two did not." | *Fails when:* Say the losing option out loud. A comparison with no loser is an advert.
19. **The Origin** — *Shape:* Where a result actually came from. | *Upstream example:* "Every video on this channel starts in the same 12-line file. Here it is." | *Fails when:* Works once per channel. It is a reveal about you, and you only have one.
20. **The Deadline** — *Shape:* Something is changing on a date. | *Upstream example:* "The old description format stops mattering this month. Here is what replaces it." | *Fails when:* Only use with a real, checkable date. This is the fastest formula to lose trust with.
21. **The Direct Address** — *Shape:* Name the exact viewer in the first six words. | *Upstream example:* "If you have under a thousand subscribers, this is the only video you need this week." | *Fails when:* Narrow beats broad. 'If you make videos' addresses nobody.

---

# yt-package

The title and the thumbnail are ONE unit. Writing them separately is why most packaging fails: the
thumbnail repeats the title, and half the click surface says the same thing twice.

## Rules the tool enforces, and why

- **60 characters** is where desktop search truncates, **40** is a mobile home feed. Both are
  reported because they fail differently: a desktop cut loses the tail, a mobile cut can lose the
  subject.
- **The thumbnail must not repeat the title.** Different words, same promise.
- **Three words maximum on the thumbnail.** At feed size a fourth word is a grey smear.
- **A number, a name or a date** beats every adjective available to you.
- **Two all-caps words is the ceiling** before a title reads as spam.

## Write ten, keep the top three

Generate ten internal candidates, evaluate them against the rules above, and output the top three (`- TITLE:` / `- THUMB:`) with their reasoning
and the specific issue on each. For the winner, write the thumbnail brief: the expression, the
framing, the three words, and what the background has to do to hold contrast at feed size.

---

# yt-shorts

A Short cut out of a long video is not a clip of the best moment. It is a moment that **survives
without the video around it**, which is a much smaller set.

## Picking

Pick **2–3 strictly non-overlapping** contiguous shot spans of **20–55 seconds** (each shot belongs to at most one `shorts_group`) where all three are true:

1. It opens on a complete thought. If the first sentence needs the previous minute, it is not a Short.
2. There is a turn in it - a claim, then something that complicates or proves it.
3. It ends on a line, not a trail-off.

List the 2–3 non-overlapping candidates with their shot ranges, timecodes, and opening line so each
can be approved cleanly without overlapping any shot across groups.

## Writing each one

- **A NEW first line.** The long video's line assumes context this viewer does not have. Write the
  replacement formatted to score `STRONG` under the `hookscore.py` rubric in Part A.
- **On-screen text for the first two seconds**, different words from the spoken line.
- **A loop point**: what the last line sets up so the first line answers it.
- Vertical framing note - what gets cropped out of a 16:9 frame and whether that matters.
