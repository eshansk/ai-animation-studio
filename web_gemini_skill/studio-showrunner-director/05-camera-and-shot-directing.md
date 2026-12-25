# Camera & Shot Directing (`AustinZ21/cinematic-skills` `shot-director` — Complete Verbatim Skill + Studio Overrides)

> **How This Module Is Built:** Preserves the complete original MIT `shot-director` skill (`SKILL.md` + all 7 applicable reference manuals: `foundations.md`, `moves.md` [all 22 moves], `instructions.md`, `templates.md`, `cheat-sheets.md`, `time-and-space.md`, and `review.md`) **verbatim with surgical patches only** (excluding only the still-image parallax renderer appendix). Apply the 3 hard Studio Overrides below whenever an upstream example mentions `HOME` or negative camera phrasing.

## Part A — Studio Overrides (Clean Scenic Painted CGI × MiniMax H3)

1. **Positive-Only Camera Locks:** Both `FLUX.2 Klein 9B` and `MiniMax H3` are guidance-distilled (`CFG = 1.0`). Inside final `FRAME0_PROMPT` and `H3_VIDEO_PROMPT`, always write camera holds positively (`focal length holds fixed`, `single continuous unbroken shot`, `framing holds steady`, `straight-axis camera travel`) rather than negative exclusions.
2. **Dialogue & Tactile Foley Driven (Overrides `HOME`'s Music-Led Defaults):** Every shot runs on the studio `17k+5` frame grid (`124f` / `158f` / `175f` / `209f` at 24 fps) with `non_diegetic_music: N/A` inside video prompts and concrete physical micro-Foley in every shot (`02-cinematic-scene-craft.md` & `09-audio-and-tts-prompt-craft.md`).
3. **Continuous Film Feel & Grounded Physical Weight:** Real parallax and weighted motion; heavy objects stay solid and still unless motivated by story action.

---

# Part B — Official `AustinZ21/cinematic-skills` `shot-director` (Complete Verbatim, Surgically Patched)

# Shot Director

An adjective makes the model guess. A camera instruction tells it what to do.

This skill turns "make it cinematic" into shots a model, a renderer or a crew can execute: where the viewer stands, how the camera moves, where it stops, what never changes, and why the shot exists at all. It is tool-agnostic. Use it to write MiniMax H3 video prompts, to plan local C++20 previs camera moves, or to give precise notes on a cut.

## Workflow

Work through these in order. Skip a step only when the brief already answers it.

1. **Brief and clocks.** Pin down the story in one sentence, the feeling the viewer should leave with, the duration, and the music or tempo if there is one. Decide the three clocks: *story time* (how long events take in the world), *screen time* (how long we watch), *rhythm* (how often things change; lock it to the beat grid when there is music: one beat = 60/BPM s, one 4/4 bar = 240/BPM s; if the duration isn't a whole number of bars, land the last cut or the title on a downbeat and let the tail ring out). Note the delivery aspect ratio. Read **Directing time and space** below for anything longer than a single shot.
2. **Structure.** List the beats. Decide whether a second timeline should cross-cut and converge, which screen direction each sequence keeps, where the geography is established, and where the one held moment of stillness goes.
3. **Shot list.** Write every shot in the six layers (see **Foundations** below): subject and action, shot size, angle and height, lens and focus, camera move, pace and limits. Every shot gets one main move (two at most, joined by a trigger), a start frame, an end frame and its holds. Every wide shot gets a scale reference.
4. **Choose the moves.** Pick each move from what the viewer should feel or what the scene must do, never from what looks impressive (see **Cheat sheets** below). Check look-alike pairs (pan vs truck, zoom vs dolly, POV vs FPV...) in **The pairs that look alike** (top of **The 22 camera moves** below) before writing them down.
5. **Write the instructions.** Use **Prompt templates** and the six-item move spec in **Turning a move into an executable instruction** below.
6. **Review.** Before generating, and again on every result, check **Review: failures to expect** below, both the shot-level list and the sequence checks (direction, geography, scale, rhythm, held moment). Give notes in the same language as the shot list: shot, timestamp, move, direction, start → end, speed, what stays still.

## Shot list format

Use this table (or the same fields as a list) for every plan:

| # | In (tc) | Beat / purpose | Size · angle · lens | Subject action | Move (type, direction, speed) | Start → end frame | Holds | Sound / cut cue | Dur |
|---|---|---|---|---|---|---|---|---|---|

- **Purpose** answers: what does the audience learn or feel here that they didn't before? If nothing, cut the shot.
- **Holds** include the scale reference and screen direction where they matter.
- **Sound / cut cue** is the beat, sound or action the cut lands on.

## Rules that matter most

- **One main move per shot.** Two at most, joined by a trigger ("when she passes the second pillar…"). Everything else is a cut.
- **Every move is sealed:** a start, an end, a speed, and what must not change. "Pan right" alone pans until the clip ends.
- **Never mix zoom and dolly by accident.** Push for walking in, zoom for optical enlargement, both in opposite directions only for a dolly zoom.
- **Describe the subject's blocking, not just the camera,** or both drift.
- **Static first when unsure.** If the action and composition don't work still, no move will save them. Then add one move and compare.
- **Frame for the delivery ratio.** In vertical 9:16, tilts, pedestals, cranes and depth carry the frame while trucks and pans read narrow; keep caption and UI safe zones clear. In wide formats, lateral moves and landscape scale gain.
- **Frame 0 is the poster.** Most platforms use the first frame as the thumbnail: open on a composed frame, never on black.
- **Time and space are materials.** Scale needs a ruler; geography before action; hold the line; stage in depth; shrink shot length toward the climax; hold a beat longer than comfortable before a reveal.

## House defaults (Overridden by Part A — Studio Overrides Above)

- Continuous film feel: real parallax and motion inside the frame, never a plain zoom on a still.
- Motivated practical light transitions only (zero unmotivated strobes).
- Physically plausible: heavy things stay heavy and still unless the story moves them.
- Dialogue-and-Foley driven pacing on the `17k+5` frame grid with `non_diegetic_music: N/A` in video prompts (Part A).

## Credits

The move vocabulary, templates and cheat sheets are adapted (rewritten in English with new examples) from Adrian Punk's two-part Chinese guide on AI video camera movement, [@AdrianPunk115](https://x.com/AdrianPunk115). The time-and-space chapter and review format are original to this skill.

---

# Foundations: where the viewer stands

Read before writing any shot. The three questions, blocking, the six layers of a shot and the order to write them in.

### Decide where the viewer stands

Watching a film, you feel like you're standing in the room. You're not. The director decided, second by second, what you look at, from where, and whether you get closer. In AI video you are the director, the camera operator and the person writing it all down for the model.

Answer three questions before writing any camera move:

- **What do we look at?** Who the subject is, what's happening, which piece of information should land first.
- **Where are we standing?** How big the subject is in frame, how high the camera is, from which angle.
- **How do we approach?** Stay still, turn in place, travel through the space, or shift focus.

Then add **blocking**: where the subject stands, when they move, when they turn, and how that relates to the camera. Describe only the camera and the model tends to move the subject and the camera together, and both drift.

Four questions to check a shot:

- Why does the subject move?
- Why does the camera move?
- What does the camera's movement reveal?
- Would this be better if the camera didn't move at all?

A move with a story job pulls the viewer along. A move added to "look expensive" becomes the endless forward float that gives AI video away.

### A shot has six layers

| Layer | Answers | Typical words |
|---|---|---|
| 1. Subject and action | Who does what | turns, runs, stops, looks into the lens |
| 2. Shot size | How much fits in frame | extreme wide, wide, medium, close-up, extreme close-up |
| 3. Angle and height | Where we look from | eye level, low angle, high angle, overhead, ground level |
| 4. Lens and focus | How the space looks | wide lens, long lens, shallow depth of field, deep focus, rack focus |
| 5. Camera move | How the camera travels | pan, tilt, push in, truck, tracking |
| 6. Pace and limits | How it starts and ends | slow, fast, smooth, handheld, start and end frames |

Plain-language versions of the words:

- **Shot size:** how much of the person fills the frame. A close-up is nearly all face; a wide shot shows the person and their surroundings.
- **Camera position:** where the camera is, how far from the subject, how high.
- **Eye level:** roughly at the subject's eye height, not from the floor or the ceiling.
- **Wide lens:** shows more space; near things look closer and bulge.
- **Long lens:** looks pulled closer; the background flattens and crowds in.
- **Shallow depth of field:** subject sharp, background soft.
- **Parallax:** when the camera really moves, near things move faster than far things.

Write the prompt in this order:

> [shot size] + [angle / height] + [lens / focus]
> + [subject action] + [move name]
> + [direction, speed, what it follows]
> + [start frame, end frame]
> + [stabilisation, and what stays fixed]
> + [light source and colour]
> + [aspect ratio, clip duration]

Filled in:

> Wide shot, eye level, 35mm. Dawn: a maintenance worker pushes a cart across an empty transit hall. The camera trucks right alongside him at a constant distance, starting at the hall entrance and stopping after he passes through the first shaft of sunlight. Stable frame, his size and focal length hold constant.

Names for the same move vary, in any language. Spelling out the direction, the start and the end does more than any impressive-sounding term.

---

# The 22 camera moves

Look-alike pairs first, then 12 basic moves (camera stays put / camera travels) and 10 advanced moves (texture, route, point of view, horizon, time). Each move: what happens on screen, variants, when to use it, what it gets confused with, and an example prompt to adapt.

## The pairs that look alike

Most camera mistakes come from two moves that look similar on screen but do something physically different.

- **Pan vs truck.** A pan turns left or right from one spot, like turning your head. A truck slides the whole camera sideways, like stepping to the side while facing forward. A pan sweeps the scene; a truck makes near things race past the frame edge while far things barely move.
- **Tilt vs pedestal.** A tilt turns up or down from one spot, like looking up at a tower. A pedestal raises or lowers the whole camera with the lens level, like standing on a box. Shoes to face: tilt. Over a desk to see the person behind it, eyes still level: pedestal.
- **Zoom vs dolly.** A zoom changes focal length; nothing moves, the image scales evenly. A dolly moves the camera, so foreground, subject and background shift against each other. Test: near things sliding past the edges means dolly; everything enlarging together means zoom.
- **Handheld vs gimbal.** Same path, different texture. Handheld keeps breathing and footsteps; a gimbal smooths them and keeps natural inertia. Either way, still say where it follows from and how far.
- **Crane vs pedestal.** A crane swings on an arm: height, distance and downward angle change together along an arc. A pedestal only goes straight up or down. Open up a big space: crane. Clear an obstacle: pedestal.
- **POV vs FPV.** POV is about whose eyes we borrow; it can be completely still. FPV is about how it flies: route, speed, height, turns.
- **Barrel roll vs Dutch angle.** A roll keeps rotating, so the horizon turns in frame. A Dutch angle tilts once and holds. Write a roll's direction, angle and end state.
- **Dolly zoom vs zoom.** In a dolly zoom the camera moves one way and the lens zooms the other, so the subject keeps its size while the background stretches or crushes. A plain zoom moves nothing; a plain dolly zooms nothing.
- **Long take vs slow motion.** A long take is about not cutting. Slow motion is about playback speed and can be cut many times. For guidance-distilled AI video, write "single continuous unbroken shot".

---

## Twelve basic moves

Each move: what happens on screen, when to use it, what it gets confused with, and an example prompt to adapt.

### The camera stays in place

**1. Static shot.** Position, direction and framing hold for the whole shot. The actors, vehicles, light and weather can all move. The world moves, not the camera, so the performance carries the story.
- Variants: *static* (no movement), *locked off* (stresses that framing never changes), *tripod shot* (usually stable, but may still pan or tilt).
- Use for: dialogue, symmetry, performance, product shots, time-lapse change, and making a sudden action land harder.
- Don't confuse: a tripod isn't automatically static. If the head is turning, it's a pan.
- Example: *Eye-level medium shot, static. The navigator studies a star chart under a desk lamp. Position, framing, focal length and focus hold for the whole shot; only her hands and the flickering console light change.*

**2. Pan.** The camera turns horizontally in place. It can follow someone walking across, or sweep from one thing to another and reveal what's off-frame bit by bit.
- Variants: *reveal pan* (from the known to the hidden), *follow pan* (turning to track lateral movement), *survey pan* (sweeping a space to establish it), *360° pan*.
- Use for: showing a space, connecting two people, following lateral action, the "what's next to us?" wait.
- Always write: left or right, who it starts on, who it stops on.
- Example: *Wide shot, camera fixed in place. It starts on the empty docking bay doors and pans slowly left across the parked shuttles until it stops on a lone pilot sitting on a crate. Rotation only; the camera doesn't move forward.*

**3. Whip pan.** A pan so fast it smears into horizontal motion blur; only the start and end read. Used to snap to a reaction, or to hide a cut inside the blur.
- Variants: speaker to listener's reaction; following a thrown object or a sudden exit; hiding an edit at peak blur; repeated whips for comedy, music-video or action rhythm.
- Use for: sudden reactions, fast transitions, action and comedy timing.
- Don't confuse: "the camera moves quickly" gets you aimless shake. Write who it whips from and to.
- Example: *Two-shot, medium. The captain finishes his order and the camera whips left to the engineer's stunned face, with a brief, strong horizontal blur, then settles sharply on her.*

**4. Tilt.** The camera turns vertically in place, moving the eye along the height of a person, a building or an object, or from a detail out to the whole.
- Variants: *tilt up* (boots to face, street to rooftop), *tilt down* (face to the object in their hands), *reveal tilt* (hand over key information late), *follow tilt* (something rising, falling, someone standing up).
- Use for: height, scale, above/below relationships, reveals.
- Don't confuse: a tilt changes direction. If you want the camera to rise while staying level, that's a pedestal.
- Example: *Low-angle close-up starting on mud-caked boots. The camera tilts up slowly past a soaked flight jacket and a clenched fist, and stops on a calm close-up of her face. The camera stays in place; only its direction changes.*

**5. Zoom.** Changing the focal length makes the subject bigger or smaller. The camera doesn't approach, so the space between subject and background doesn't change the way it would in a push. It isn't camera movement, but it does make the frame move.
- Variants: *slow zoom in* (send attention into a detail), *slow zoom out* (add the surroundings), *crash zoom* (a sudden punch), *digital zoom* (a crop in post; costs quality and depth).
- Use for: suspense details, retro documentary feel, comedy emphasis, quick reactions, a deliberately "unnatural" look.
- Don't confuse: for the feeling of walking in, use a push, not a zoom.
- Example: *Static camera on a cockpit warning light. A slow, continuous zoom in until the blinking light fills a third of the frame. The camera position never changes; all the motion comes from the lens.*

**6. Rack focus.** Focus moves from one depth plane to another: the foreground blurs as the background sharpens, and attention is carried with it. It connects two spaces in one shot.
- Variants: *near to far*, *far to near*, *face to object* (to the clue in their hand or on the table), *object to reaction*.
- Use for: revealing information, linking two characters, replacing a cut, controlling viewing order in shallow focus.
- Don't confuse: the two things must be at different distances, or nothing visibly changes. Write the start and end focus.
- Example: *Shallow-focus medium shot. Focus starts on a spent power cell on the table in the foreground, then racks slowly to the witness's face behind it; the cell softens as her face sharpens. Camera and framing hold still.*

### The camera travels through space

These change the camera's real position, so foreground, subject and background produce parallax. Space feels deeper than with a zoom.

**7. Push in.** The camera really moves toward the subject, on a dolly, gimbal or steady handheld. The closer it gets, the more we notice expression and inner change: intimacy, tension, a realisation.
- Variants: *slight push* (dialogue, emotional shifts), *slow push* (smooth, noticeable), *fast push* (the moment something dawns), *wide to close-up* (state the start and end sizes).
- Use for: a decision, a discovery, tightening emotion, approaching danger.
- Don't confuse: a push moves the camera; a zoom changes the lens.
- Example: *Eye-level medium shot. The pilot reads a message on her wrist display. The camera pushes in slowly from waist-up to a close-up of her eyes, with natural background parallax and locked focal length, and stops when she looks up.*

**8. Pull out.** The camera moves back from the subject and the visible space grows. It reveals the setting, or lets a person who filled the frame grow small: distance, loneliness, loss of control.
- Variants: close-up to medium (adds their action), medium to wide (others are here too), from a person indoors to outside the door (ends a sequence), out until the space swallows them.
- Use for: revealing the truth, establishing location, ending a scene, isolation and loss.
- Don't confuse: say how close to how far. "Pull out" alone gives no stopping point.
- Example: *Starting on a close-up of the survivor's face, the camera pulls back slowly, revealing rows of empty cryo-pods around her, and stops on a symmetrical wide shot of the whole bay. She stays centred; focal length doesn't change.*

**9. Truck (lateral track).** The whole camera slides left or right with its direction roughly unchanged. The foreground races past, the background moves slowly: strong parallax.
- Variants: *follow truck* (match a walking subject's speed), *side reveal* (slide past a wall, pillar or door frame to reveal what's behind), *parallel track*, *foreground wipe* (let foreground objects layer the space).
- Use for: walking, product profiles, exploring a space, building depth.
- Don't confuse: a pan stays and turns; a truck changes position.
- Example: *Wide shot. The camera trucks right, parallel to a courier on a hoverbike. She stays centred; support pylons in the foreground flick past while the distant towers drift slowly, giving clear parallax.*

**10. Pedestal.** The whole camera rises or sinks while the lens stays roughly level, as if on a lift. Not the same as tilting up or down in place.
- Variants: *rise* (up from behind something to reveal), *descend* (from high down to eye level), *vertical reveal* (use a table, wall or crowd as the foreground screen), *match eye line* (follow someone standing up or sitting down at the same eye height).
- Use for: clearing an obstacle, following someone standing, showing an object's vertical structure.
- Don't confuse: to see a building from base to top, a tilt is usually more natural. To stay level and get higher, pedestal.
- Example: *Starting low behind the galley counter, the camera rises slowly, clears the countertop and reveals the cook standing alone in the middle of the mess hall. The lens stays level throughout and settles on an eye-level medium shot.*

**11. Tracking.** The camera travels through space over time, usually following a moving subject: from behind, alongside, or backing away in front.
- Variants: *follow from behind*, *lead* (camera backs away in front as they advance), *side track*, *through-space track* (across several areas).
- Use for: walk-and-talks, chases, entering a new space, presence and continuity.
- Don't confuse: "tracking" only says the camera follows. Add front, back or side, whether distance changes, and where they sit in frame.
- Example: *Over-the-shoulder medium shot. The camera follows the cadet from behind through a narrow corridor of server racks, two metres back, keeping him lower-centre in frame; it follows him round the corner in one unbroken move, holding steadily behind his shoulder.*

**12. Orbit.** The camera circles the subject on a full or partial arc. The subject stays centred while the background keeps changing: great for relationships, pressure, or showing an object's shape.
- Variants: *quarter orbit* (front to side), *half orbit* (the background and relationship change noticeably), *full orbit*, *orbit around two people* (strengthens the centre they form).
- Use for: standoffs, embraces, dances, product shots, hero entrances.
- Don't confuse: the bigger the arc, the harder it is to generate. Start with a quarter or half circle; identity holds better.
- Example: *Two-shot, medium. Two officers face each other in silence in the rain. The camera orbits them clockwise through half a circle at constant distance and height, keeping both centred, as the background shifts from the landing pad to neon-lit hangar doors.*

---

## Ten advanced moves

### Know which layer you're controlling

Advanced terms control different things. Separate them before writing:

- **Stabilisation:** how much shake the image keeps. *Handheld, shoulder rig, gimbal, smooth tracking.* Decides presence, breath, footsteps, smoothness. Write it like: "light handheld, restrained footstep bob". Limit: no random shake; the subject stays readable.
- **Route:** how exactly the camera travels. *Crane, drone, FPV, combined move.* Decides height, direction, turns, waypoints and the end. Write it like: "start half a metre up, through the door, then bank right". Limit: don't pass through objects; slow down and stop at the end.
- **Point of view:** whose eyes we borrow. *Objective, over-the-shoulder, POV, first person.* Decides body edges, eye line, whose view it is. Write it like: "first person, both hands at the bottom of frame". Limit: no full view of the hero's own face, except in a mirror.
- **Time structure:** does it happen in one go. *Long take, one-shot, staged move.* Decides cuts, triggers, handovers, continuity. Write it like: "after the second pillar, arc round to the front". Limit: single unbroken shot, smooth continuity, direction stays consistent.

The layers stack. "Handheld POV long take" sets the shake, the point of view and the no-cut rule, but still says nothing about where the camera goes. Add the route, speed, start and end.

Skeleton for advanced shots:

> [point of view] + [shot size and position] + [stabilisation]
> + [camera path] + [speed and rhythm]
> + [start frame] + [end frame]
> + [time structure] + [what holds steady]

Example:

> Over-the-shoulder medium shot, light handheld. The camera follows the technician as he hurries down a crowded maintenance corridor, staying at his right shoulder about one and a half metres back. Passing crew briefly block the lens; he turns into the locker room and the camera stops on a stranger reflected in the mirror. Single continuous unbroken shot, holding steadily behind his right shoulder with locked axis.

### Texture: handheld and gimbal

**13. Handheld.** Held or shoulder-mounted by an operator, the image keeps slight drift, footstep bob and reaction lag. It feels like standing next to the event.
- Strength: *restrained* (slight breathing drift; the subject stays easy to read), *documentary* (the operator reframes on the fly), *violent* (obvious shake and chasing; short bursts only), *shoulder rig* (weightier, steadier than a phone).
- Use for: documentary, news, backstage, arguments, chases, someone losing control, pulling the viewer close.
- Don't confuse: "handheld" is a texture, not a direction. Add who it follows, the distance and how strong the shake is.
- Example: *Over-the-shoulder medium shot, restrained handheld. The medic hurries down a chaotic sickbay corridor; the camera follows from her left, about a metre back, with slight footstep bob and breathing drift. She stays clearly visible with controlled framing holding steadily behind her left shoulder.*

**14. Gimbal follow.** A stabiliser removes footstep and body shake so the camera glides through space. It suits continuous follows and can turn and arc slightly even in tight spaces.
- Variants: *follow from behind* (into a new space with them), *lead* (backing away as they approach), *side track* (their size steady, the route visible), *swing round to the face* (from behind to the front to see their expression).
- Use for: entrances, corridors, walk-and-talks, tours, ceremonies, dances: immersive but calm.
- Don't confuse: a gimbal still has inertia. Writing "perfectly still, zero movement" kills the sense of walking. For a specific weight, add "slight grounded inertia".
- Example: *Eye-level medium shot, continuous gimbal follow. The quartermaster enters the hangar through a side hatch; the camera backs away in front of him at two metres. After the hatch it drifts slightly right so he settles on the left of frame, revealing the crew waiting for him. Smooth, grounded natural inertia in one continuous unbroken shot.*

### Route: crane and drone

**15. Crane / jib.** The camera rides on the end of a long arm and swings around a pivot, rising from near a person to high above, or descending from high to their face, usually along a visible arc. Small rigs are jibs, big ones cranes; to the model the route matters more than the name.
- Variants: *low-to-high reveal* (rise from the subject to the whole scene), *high-to-low landing* (from the wide view down to the main character), *over the foreground* (clear a wall, crowd or set piece), *ending rise* (they stay put while the camera lifts and widens).
- Use for: openings, endings, stages, ceremonies, plazas, architecture, crowds; anywhere you go from a person to the scale of the place.
- Don't confuse: a crane changes distance too. To rise straight up, use a pedestal.
- Example: *Starting at a medium shot one metre up at the edge of the launch platform, the camera rises along a gentle arc up and back, clears the front row of ground crew, and gradually reveals the whole launch complex and the lit gantry, stopping on a high wide shot. Heavy, continuous mechanical arc; she stays lower-centre.*

**16. Drone / aerial.** The camera goes where ground rigs can't: overhead, side-on, rising, descending, circling, or swooping down from altitude to the subject.
- Variants: *top-down* (lens straight down; patterns, formations), *high forward flight* (along a road, river or ridge), *rising reveal* (up from behind cover to a city or landscape), *descending approach* (from the wide view down to a person), *wide orbit* (around a building, vehicle or landmark).
- Use for: geography, scale, journeys, architecture, landscapes, events, establishing shots.
- Don't confuse: "drone shot" carries no route. Add altitude, direction, speed, lens angle and target. Low and high drone shots feel completely different.
- Example: *Dawn over a coastal maglev line. The drone flies forward at a steady speed twenty metres above the track, lens tilted down about thirty degrees, following a silver train as it curves along the shore. The train stays in the lower third; altitude and distance hold. Smooth, steady altitude throughout.*

### Point of view: POV and FPV

**17. POV.** The camera sits at the character's eye line. Hands, feet, sleeves or the object they're holding can enter the bottom of frame and confirm the body. It's about whose eyes these are, not just a close camera.
- Variants: *walking POV* (eye line bobs with each step), *looking at the hands* (the object becomes the focus), *head-turn discovery* (from ahead to someone or something at the side), *waking POV* (blur to focus; consciousness returns).
- Use for: game feel, thrillers, experiential ads, a character finding a clue, operating gear.
- Don't confuse: over-the-shoulder is still outside the character (we see their shoulder). POV is their eyes.
- Example: *First-person POV at about 1.7 m eye height. The character slowly pushes open a dark storage locker; a gloved right hand and dark sleeve enter the bottom of frame. The view turns naturally left to a faded photo on the wall, then looks down to the access key in their palm. Restrained, slight breathing only, keeping strictly inside the character's eye-line view.*

**18. FPV.** First-person high-speed flight. We ride inside the camera, skimming the ground, buildings or terrain, banking into turns, feeling every change of speed. It succeeds or fails on the route: turn "fly somewhere cool" into a path you could draw.
- Variants: *ground-skimming sprint*, *through doors and windows* (space after space), *chase* (behind a vehicle, animal or person), *dive and pull up* (drop from height, level out just above the ground), *one-take traverse* (outside, through a building, out the other side).
- Use for: action, sport, architectural tours, music videos, game trailers, big transitions.
- Don't confuse: FPV doesn't mean full rolls. Constant rolling makes the subject and space unreadable; cap the bank angle on the first pass.
- Example: *Continuous first-person FPV flight. The camera starts half a metre above the entrance to a hydroponics farm, races forward between two rows of plant towers, banks about fifteen degrees right to follow an irrigation channel, skims under a catwalk, then climbs and slows to a stop in front of the control booth. Continuous path clearing every obstacle cleanly with controlled bank recovery in one unbroken shot.*

### Horizon and perspective

**19. Barrel roll.** The camera rotates around the axis of the lens. The subject can stay centred while the horizon and the whole frame turn around it. The angle sets the feeling: 10–20° is unease, 90° turns the world sideways, 180° flips it, 360° is dizzy showmanship.
- Variants: *small roll* (emotion starting to tip), *90° roll* (entering another space or set of rules), *180° invert* (falling, dreams, a world upside down), *full roll* (flight, action transitions, big visual moments).
- Use for: vertigo, losing control, dreams, falling, surreal transitions, flight.
- Don't confuse: a Dutch angle tilts and holds; a roll is the rotation itself. Write direction, angle and end state.
- Example: *Close-up of the pilot's face. The camera rolls slowly clockwise ninety degrees around her eyes; her size and position hold while the horizon turns from horizontal to vertical over five seconds, then stops. Camera position and focal length hold fixed, stopping cleanly at ninety degrees.*

**20. Dolly zoom.** Also called the Vertigo shot. Camera movement and an opposite zoom are locked together, so the subject keeps its size while background perspective keeps changing. Two directions: *push in while zooming out* (the background seems to fall away and the space opens), *pull out while zooming in* (the background crowds toward the subject and the space closes in). Very demanding for AI: use a single centred subject, a clear deep background, and strong perspective lines like a door frame, corridor or road.
- Use for: a sudden realisation of danger, psychological shock, fear, vertigo, fate closing in, spatial wrongness.
- Don't confuse: if the subject visibly grows, it's just a push or a zoom.
- Example: *Medium shot of a crew member standing in a symmetrical ship corridor. The camera pulls back slowly while the lens zooms in continuously, holding his head-and-shoulders size and central position exactly. The corridor walls and hatch frames compress and crowd toward him in a restrained dolly zoom. Four seconds of straight-axis travel while his pose holds steady.*

### Time: long take and combined moves

**21. Long take.** One continuous shot with no visible cut. It can stay static or move between tracking, panning, orbiting and rising; the core is that time and space stay continuous. AI clips are short, so "single continuous unbroken shot" is the practical wording. It needs the subject and the camera choreographed together: where they walk, when they stop, who enters, where the camera changes direction. Draw the route first, then write.
- Use for: walk-and-talks, tours, real-time tension, dance, backstage, continuous action, immersion.
- Don't confuse: "long" refers to duration without cuts, not to a long lens, and it doesn't mean slow.
- Example: *Single continuous unbroken shot. The camera starts under the canopy outside the canteen module, follows a steward through the door, overtakes him on his right and turns into a lead; as he sets a tray on a table, it pans left to the woman waiting there and pushes in slowly on her expression. Everything continuous in one unbroken take with consistent direction and smooth framing transitions.*

**22. Combined move.** Two or more camera moves in one continuous shot. There's no single name for it; the key is to stage the moves and give each stage a trigger. Common pairs: *track + orbit* (walk with them, then round to the face), *push + rack focus* (close in, then shift attention to a foreground clue), *rise + pull out* (from the relationship to the scale of the place), *truck + tilt* (past the foreground, then up the building), *FPV + roll* (a fast traverse ending in one controlled roll).
- Use for: introductions, character entrances, performances, product reveals, spatial transitions, a clear visual climax.
- Don't confuse: a combined move isn't every term in one sentence. Keep a short shot to two main moves; the clearer the order, the higher the hit rate.
- Example: *Single continuous shot. It opens on a medium shot behind the commander as she walks toward the edge of the observation deck; when she stops, the camera arcs a quarter circle from her right to her front; when she looks up, it rises back and up along a slow arc, from her face to a high wide shot of the orbital city. Three stages, one after another, never overlapping; same person and costume in one unbroken take.*

---

# Turning a move into an executable instruction

The six things every move needs, choreography for multi-move shots, and the staged long-take structure.

"Use a push in" still leaves the model guessing: from where to where, how fast, following whom, and when it stops. Every move needs six things:

1. **Name:** push in, pan, truck, tracking…
2. **Direction:** forward, back, left, right, up, down, clockwise
3. **Speed:** slow, steady, sudden, fast then slowing
4. **Object:** who it follows, who it centres on, from what to what
5. **Start and end frames:** which size and framing it begins on, where it ends
6. **Stability and limits:** smooth or handheld, does the focal length change, does the subject's size hold

Before:

> The camera moves slowly, cinematic.

After:

> Eye-level medium shot, 50mm, shallow depth of field. The surgeon walks toward the medbay. The camera backs away in front of him, holding three metres and a chest-up frame the whole time, at his walking pace. Camera height, focal length and his size stay constant; the camera stops when he stops at the medbay doors.

Every phrase has a job. Size and lens set the frame. "Backs away in front of him" sets the route. Three metres and chest-up set the follow. The last sentence sets the end.

### Complex moves are choreography

For anything with more than one move, write four things:

- **Main move:** the most important path in the shot
- **Secondary move:** a second action that happens only at one point
- **Trigger:** a subject action or a place in space
- **Holds:** subject size, eye line, focus, axis, continuity

Before:

> The camera follows the girl, then moves in front of her.

After:

> The camera follows the cadet from her left rear at a steady one and a half metres. As she passes the second support pillar, it speeds up, overtakes on her left and arcs a quarter circle to her front, then backs away in a lead. She goes from a back view to a frontal medium shot naturally; direction stays consistent; the shot is continuous.

"The second support pillar" is the trigger. Without it, the model tends to blend the follow and the orbit from the first frame.

**The rule: a short shot gets at most two main moves.** Five to eight seconds fits a follow plus one orbit. Climbing, rolling and flying through a window go in the next shot.

For staged long takes, structure it like this:

> Stage 1: where it starts, which move, approaching whom
> Trigger: what the subject does, or where the camera arrives
> Stage 2: the new path, and what it reveals
> Trigger: what happens
> End: the shot size and framing it settles on

---

### Clip length

Generative video models produce clips of a few seconds (often 4 to 10). For a shot shorter than the model's minimum, prompt the full clip with the move completing early and trim on the beat in the edit. For a shot longer than the maximum, split it at a trigger and make the second clip start exactly where the first ended.

---

# Prompt templates

Fill the brackets, delete what you do not need. Pair with **Turning a move into an executable instruction** above for the rules behind them.

**Single move**

> [shot size], [angle / height], [lens or depth of field].
> [subject] is [action]; the camera does a [move], from [start position / subject] moving [direction] at [speed], following or circling [object].
> It starts on [start size / framing] and stops on [end size / framing] when [event] happens.
> The image stays [smooth / lightly handheld]; [distance / subject position / focal length / focus] holds throughout.

**Follow with constant subject size**

> [shot size]; the camera follows [subject] from [front / behind / side].
> It holds [distance] and matches their speed, so their size and position in frame stay steady.
> Natural background parallax; one continuous move with camera height and focal length holding steady.

**Reveal**

> The shot starts on [known information] and moves by [pan / tilt / truck / pedestal / pull out], [direction and speed].
> On the way it shows [middle information] in order, and stops on [key information].
> The key information stays hidden until the end; once it's reached, the camera settles and holds.

**Handheld presence**

> [shot size and angle], [restrained / documentary / violent] handheld.
> The camera follows [subject's action] from [direction], keeping [distance and framing].
> The image keeps [slight breathing drift / footstep bob / obvious chasing shake]; the subject stays readable.
> Framing holds steady on the subject with locked focal length and controlled distance.

**Continuous gimbal follow**

> Single continuous gimbal follow.
> The camera follows [subject] from [front / behind / side] through [waypoint 1] and [waypoint 2];
> after [trigger], it moves smoothly from [old position] to [new position].
> [subject size / distance / focus] holds throughout; smooth, with natural inertia in one continuous unbroken shot.

**FPV route**

> First-person FPV shot, starting at [start point and height], flying [direction] at [speed];
> first [through / around waypoint 1], then [climb / dive / turn] past [waypoint 2];
> finally slows and stops at [end point].
> Maximum bank about [angle], clearing every obstacle cleanly with horizon recovery in one unbroken shot.

**Dolly zoom**

> A [symmetrical / deep] [location], the subject centred.
> The camera slowly [pushes in / pulls out] while the lens zooms the opposite way [out / in],
> keeping the subject's [head and shoulders / full body] the same size and position in frame,
> so the background perspective keeps [stretching / compressing]. Continuous straight-axis travel with the subject's pose holding steady.

**Long take and combined move**

> Single continuous unbroken shot.
> Stage 1: the camera starts at [start point] and uses [main move] to follow [subject] to [waypoint];
> when [trigger] happens, stage 2 switches to [secondary move] and reveals [new information];
> it ends on [final size and framing].
> Identity, screen direction, spatial continuity, and lighting hold seamless from start to finish.

**Choreography (main + secondary + trigger + holds)**

> Main move: [the most important path]
> Secondary move: [the second action, only at one point]
> Trigger: [subject action or place in space]
> Holds: [subject size, eye line, focus, axis, continuity]

---

# Cheat sheets

Choose a move by feeling or by scene task, the fastest decision path, and worked examples of one scene shot several ways.

### Choose by feeling

Start by asking how the viewer's relationship to the subject should change: closer, away, toward new information, or along with them. The same move carries different feelings depending on action, sound, light, speed and where it ends, so treat these as starting points.

| Feeling | First choice | Why | Watch out |
|---|---|---|---|
| Calm, restrained, objective | Static | Time to watch the performance and composition | If the action is already busy, don't rush to move |
| Intimate, understanding, tender | Slow push in | Distance shrinks, expression matters more | Keep it small; stop on the emotional beat |
| Tense, pressured, suspicious | Slow push, slow zoom, or orbit | The frame keeps tightening, the background shifts | Pick one; don't use all three in a few seconds |
| Lonely, lost, goodbye | Slow pull out | They shrink into the space | The end must show the space surrounding them |
| Curious, waiting, suspense | Pan, tilt, rack focus | Key information arrives late | Write what's hidden first, then where it stops |
| Sudden, surprised, comic | Whip pan, fast push, crash zoom | Attention is forced over in an instant | Clear start and end; settle immediately |
| Free, together, journey | Tracking, truck | We share their speed and space | Say which side and how far |
| Awe, scale, power | Tilt up, pedestal up, orbit | Height and volume unfold | Tilt to show height, pedestal to clear cover |
| Documentary, raw, present | Restrained handheld | Like standing next to the operator | Start light; add shake only when it erupts |
| Unhurried, smooth, accompanied | Gimbal follow | One smooth shared path | Keep inertia, avoid floating |
| Immersed, discovering | POV | We see what they see | Write the eye line, head turns, hand edges |
| Freedom, speed, flight | FPV | The body skims through space | The route matters more than "cool" |
| Release, vastness | Crane, drone | Lifting off the ground, the world opens | Write the height change and the final wide |
| Vertigo, falling, losing control | Barrel roll | The horizon loses direction | Small for unease, big for transitions or falls |
| Shock, fear, closing in | Dolly zoom | The subject holds, the space lunges or recedes | Keep corridor or door-frame depth cues |
| Relentless, no escape | Long take | Real time, no cut to escape into | Route the subject first, then the camera |

"Tense" is too vague to choose from. Ask where the tension comes from: a decision being made (slow push), danger off-screen (slow pan or tilt toward it), two people tightening (small orbit), a detail suddenly mattering (rack focus or a quick zoom). Speed and size carry the feeling too: a slow 15° roll is a mind drifting; a fast full roll is a fall.

### Choose by scene task

| Scene | Default | Upgrade |
|---|---|---|
| Interview, monologue, a key line | Static | One slight push at the emotional turn |
| Two-person dialogue | Static, gentle pan | Rack focus to pass attention when they're at different depths |
| Someone walking across frame | Truck | Side track with foreground parallax to show the route |
| Someone walking into depth | Follow from behind | Lead from the front to see their reaction |
| Discovering a clue | Rack focus, pan, tilt | Fast push for a sudden find, slow push for a slow realisation |
| Establishing place and scale | Static wide, pan, tilt | Pull out when the subject brings us into the space; pedestal when something blocks the view |
| Product or object | Static, rack focus, orbit | Zoom for detail, small orbit for shape |
| Chase, dance, sport | Tracking, truck | One whip pan to a new target when direction changes |
| Hero entrance, tall building | Tilt up, pedestal up | A quarter orbit to change the background too |
| Scene ending, someone leaves | Static, pull out | Let the camera hold after they've gone |
| Backstage, news, real events | Handheld | Controlled shake; the subject always readable |
| Walk-and-talk, entrances | Gimbal follow | Write front, back or side and the distance |
| Stage, ceremony, opening a space | Crane / jib | Write the arc and the final high wide |
| Architecture, nature, geography | Drone | Write altitude, lens angle, speed and target |
| Finding a clue, operating gear | POV | Body edges and head turns that fit the character |
| Racing, chases, fly-through transitions | FPV | Limit the bank; don't pass through objects |
| Psychological shock, danger closing in | Dolly zoom | One centred subject, a deep background |
| Continuous performance, real-time tension | Long take or combined move | Two main moves at most, clear triggers |

There's rarely one right answer. Two people arguing can be static for realism or a slow push for pressure. The only test: does this move show the viewer one more layer, or make the change in the relationship clearer?

### The fastest path

When you don't want to read tables:

- The performance is strong enough on its own → **static**
- Something is changing inside the character → **push in**
- The surroundings change what the character means → **pull out**
- The new information is off-frame → **pan or tilt**
- The new information is already in frame → **rack focus**
- The character is crossing the space → **tracking or truck**
- We need to see the subject in three dimensions → **orbit**
- You just want a detail bigger → **zoom**

For advanced shots, ask in order:

1. Are we outside the character, or in their eyes?
2. Steady, slight shake, or off-balance?
3. Does the camera move on the ground, rise on a mechanical arc, or fly?
4. Must this happen in one go, or can it be cut?
5. Which two main moves, at most?
6. Where does the shot end, and what do we see there?

### Same scene, different feelings

An astronaut walks into an empty hangar and sits down. Same person, same room, same action:

- **Calm observation (static):** *Wide shot, eye level, static. She walks in from the doorway and sits on a crate in the middle of the hangar. Position, framing and focal length never change; she walks into and out of the visual centre on her own.*
- **Rising tension (slow push):** *Eye-level medium shot. After she sits, the camera pushes in slowly from medium to a close-up of her face, smooth, focal length holding fixed, and stops when a sound outside makes her look up.*
- **Loneliness (slow pull out):** *From a close-up of her face after she sits, the camera pulls back slowly, revealing rows of empty crates and the dim hangar, and stops on a symmetrical wide. She grows smaller but stays centred.*
- **Something's wrong (rack focus):** *Shallow-focus medium shot. Focus starts on her, then racks slowly to a helmet on the bench behind her, its visor light blinking. Camera and framing hold; she blurs as the helmet sharpens.*

And an advanced version. A courier runs into an office tower in a storm and finds the lobby empty:

- **Presence:** light over-the-shoulder handheld, following him through the doors, rain and footsteps giving a restrained shake.
- **Immersion:** a gimbal follows from behind, swings to his side after the doors and slowly reveals the empty lobby.
- **Let the viewer discover it:** first-person POV, pushing through the glass doors, looking at the front desk, then turning to the dead elevators.
- **The space presses in:** when he stops, one short dolly zoom compresses the lobby toward him.
- **No escape:** a single continuous long take from the street to the lobby as one unbroken take.

When in doubt, generate a static version first. If the action and composition don't work still, no move will save them. Then add exactly one move and compare.

**A drill worth doing once:** take one scene and generate three versions with everything identical except the camera: static, slow push, slow pull out. Watch them side by side. It's the fastest way to feel how camera distance changes the viewer's relationship with a character.

---

# Directing time and space

Beyond the move vocabulary: scale, geography, screen direction, depth staging, the three clocks, converging timelines, moves in time, picture, story, extra moves and a director's toolbox. Inspired mostly by Christopher Nolan.

A vocabulary tells the camera how to move. It doesn't tell you why a film feels big, or why two hours pass like twenty minutes. For that, the clearest teacher is Christopher Nolan. His films are built on two materials most AI video ignores: **time** and **space**. Below are lessons from him and from a few other directors, translated into things that can be written into a shot list.

### Space: make the audience feel where they are

**Scale needs a ruler.** A huge structure only feels huge next to something we know the size of. Nolan's wide shots put a person, a plane or a ship against the landscape so the eye can measure it: the Endurance as a speck beside Saturn in Interstellar, soldiers standing in lines on the beach in Dunkirk. In a prompt, always give a wide shot a size reference: "a single figure at the lower edge of frame", "a shuttle the size of a fingernail against the hull". In HOME, the small ships drifting past the mothership are what make those shots read as big.

**Establish the geography before you play in it.** Dunkirk shows us the beach, the mole and the sea early, so later we always know where the danger is coming from. Before an action beat, spend one shot on the layout: where the subject is, where the threat is, where safety is. Then every later shot can be tight, because the audience carries the map.

**Hold the line.** Keep screen direction consistent: if the ship travels left to right toward home, it travels left to right in every shot until something changes on purpose. Draw an imaginary line between two characters (or a character and their goal) and keep the camera on one side of it: the 180° rule. AI clips are generated one at a time and love to flip direction between them. Write it in: "the ship moves from frame left to frame right", "camera stays on her right side".

**Stage in depth.** Build frames in three layers: something near, the subject in the middle, the world behind. Depth is what makes parallax pay off, and what makes a still read as space. Write it as: "foreground: [object], midground: [subject], background: [world]".

**Use vertical space.** Nolan's spaces fold: Inception's city bends over itself, the tesseract in Interstellar stacks time as rooms. For us, vertical moves (tilt, pedestal, crane) and overhead angles are the cheapest way to make a space feel taller than the frame.

### Time: the material most videos waste

**Every film has three clocks.** *Story time* (how long events take in the world), *screen time* (how long we watch), and *rhythm* (how often things change). A two-minute film can cover a journey across space, or one hour, or one held breath. Decide which before you write a single shot.

**Run timelines at different speeds, and make them converge.** Dunkirk tells three stories at three scales: one week on the mole, one day at sea, one hour in the air. Cross-cut between them and they collide in the same moment. Inception nests dream levels where time runs slower the deeper you go; Interstellar's water planet costs seven years per hour. You don't need a feature to use this: cross-cutting a ship's approach (minutes) with a city waking (one morning) and landing them on the same beat is the same idea at two-minute scale.

**Give the audience a ticking clock.** Dunkirk is built around a ticking sound and a score that keeps seeming to rise. Tension is a deadline the audience can hear. Let shot length shrink as the film approaches its climax so the pacing clock seems to speed up (lock beat-driven cuts cleanly to the dialogue/action rhythm and 24 fps `17k+5` frame grid).

**Hold longer than comfortable.** The power of a reveal comes from the wait before it. Let the wide shot sit; let the camera stop a beat before the cut. Speed is only felt against stillness.

**Moves in time, not just in space.** The dictionary covers how the camera travels. Time has its own moves:

- **Slow motion:** stretch a moment the audience must not miss. Expensive emotionally; use once.
- **Speed ramp:** normal speed into slow (or the reverse) inside one shot, for impact or a hit on the beat.
- **Time-lapse / hyperlapse:** compress hours into seconds, static or moving. Great for "the world keeps turning".
- **Reverse:** Tenet builds whole sequences out of inverted motion. Even one reversed shot (smoke flowing back, debris reassembling) tells the audience the rules of time have changed.
- **Freeze:** stop time completely, while the camera keeps moving through the frozen moment if you want the full effect.

### Picture: make it feel real

**Practical beats perfect.** Nolan prefers real sets, real explosions and real aircraft, shot large-format, because the eye knows when weight and light are real. In AI video, "real" comes from physics: true parallax, motion blur, lens behaviour, grain, things that have weight and don't float. Write the physics: "heavy, slow", "motion blur on the fast pass", "slight film grain", "the container hangs still".

**Light has a source.** Every light in frame should come from somewhere the audience could point to: a window, a screen, a sun, a fire. Roger Deakins' images are often one strong source and deep shadow. "Single warm light from the hatch, the rest in shadow" beats "cinematic lighting".

**Colour can carry point of view.** Oppenheimer cuts between colour (his subjective experience) and black and white (the objective record). Memento runs one timeline in colour backwards and another in black and white forwards. Grade by meaning, not by mood: cold for the journey out, warm for home; one look for memory, another for the present.

**Compose with intent.** Symmetry and one-point perspective feel controlled, even inevitable (Kubrick's corridors). Negative space makes a subject feel alone. A silhouette against a bright source turns a person into a shape, which is often more powerful than a face.

### Story: what does the audience know right now?

**Every shot should change what the audience knows or feels.** If it doesn't, it's decoration. Before each shot ask: what do they learn here, and what are they still waiting for?

**Withhold, then reveal.** Memento tells its story backwards so we're as lost as the hero. You don't need a puzzle box: start a shot on a detail before showing the context, or show the reaction before the cause. Information delayed is information felt.

**Cut across time and space with a match.** A match cut links two shots by shape, motion or sound, so a jump in time or place feels inevitable instead of abrupt: a ring becomes a planet, a falling drop becomes a falling star. In HOME, the station's ring and the planet's ring could have been one cut.

**Let sound do the cutting.** Cut on a sound, let a sound bridge carry us into the next scene, drop to silence before an impact. Interstellar leaves some of its space exteriors silent, so the noise inside the ship hits harder. For us this means designing the cut list with the music open, not after.

### Moves the dictionary leaves out

- **Vehicle mount.** The camera is rigidly fixed to a car, cockpit or wing. The vehicle stays still in frame while the world rushes past. Nolan bolted cameras to real aircraft for Dunkirk's dogfights. Write: "camera fixed to the shuttle's hull, the shuttle locked in frame, the station sweeping past".
- **Body mount.** The camera is fixed to the actor, facing them, so their face stays locked while the world lurches behind: panic, drunkenness, exhaustion.
- **Locked-to-set rotation.** The camera is fixed to a room that rotates, so gravity seems to swing while the frame stays square, like Inception's rotating corridor. It's a barrel roll of the world instead of the camera.
- **Insert.** A tight shot of a detail (a hand on a lever, a gauge needle) that gives a scene its clock and its stakes.
- **Shot–reverse shot.** Two people facing each other, alternating angles from the same side of the line. The backbone of every conversation; get the eye lines right.

### A director's toolbox

One transferable rule from each of the people worth stealing from:

- **Christopher Nolan:** structure the film around time; let the audience feel scale and deadline.
- **Stanley Kubrick:** symmetry and one-point perspective; the camera as an inevitable, cold observer.
- **Steven Spielberg:** stage long scenes in depth so one moving shot replaces five cuts; push in on a face to show awe.
- **David Fincher:** the camera moves only when the subject moves, and exactly as much. No handheld unless it means something.
- **Alfonso Cuarón:** the long take as immersion; the audience can't look away because the film never cuts away.
- **Denis Villeneuve:** slow pace, huge scale, minimal movement; let the image breathe until it becomes overwhelming.
- **Roger Deakins:** one source of light, strong shapes, silhouettes; simplicity reads as beauty.

### Worked example: HOME in hindsight

Reviewed against these ideas, HOME's biggest wins were scale references (small ships against big structures) and a physical feel (real parallax, motion blur, grain). What it could add:

- **A second timeline.** Cross-cut the ship's journey with home waking up, and let them meet on the title beat.
- **One screen direction.** The ship always moves toward frame right, toward home, until the moment it arrives.
- **A clock.** A ticking element locked to the 125 BPM grid, and shot lengths that shrink before the reveal.
- **A held silence.** One beat of near-silence before the final pull-back, so the music's return lands.
- **One match cut.** Ring to ring, or hull curve to planet curve, to jump space without a seam.

---

# Review: failures to expect

Check every shot list and every generated clip against this list before calling it done.

From the basic moves:

- **Too many moves in one short shot.** "Push, orbit, climb, then pull out fast" in a few seconds and identity, space and continuity collapse together. Keep one main move; cut for the rest.
- **Subject and camera fighting.** The subject runs at the camera while it pushes in, and the distance collapses. Decide: does the camera meet them, wait, or back away? "Hold two metres, subject size constant" beats "tracking".
- **Direction with no start or end.** "Pan right" may pan until the clip ends. "Start on the empty doorway, pan right to the man at the window, stop at medium" seals it.
- **Mixing a move and a zoom.** "Push in and zoom in and keep the background fixed" is several competing instructions. Unless you want a dolly zoom, choose: push for walking in, zoom for optical enlargement.
- **Every shot moving.** Constant pushing, pulling, panning and sliding remove the viewer's reference point. A static shot holds information and makes the next move hit harder. If the action, background or dialogue is already busy, try a static version first.

From the advanced moves:

- **A device name with no route.** "Drone shot", "gimbal shot" describe gear. Add height, direction, speed, who it follows and where it stops.
- **Handheld as random shake.** Give it a controlled strength: start with "slight footstep bob, restrained breathing drift", add more only for impact.
- **The hero's whole body in POV.** POV sees hands, feet and sleeves, not its own face. Don't ask for "first person" and "hero full front" together unless there's a mirror.
- **FPV with no executable path.** "Fly through the city" is too big. Break it into three or four waypoints and say what to go around and what to go through.
- **Dolly zoom where the subject changes size.** Put "head-and-shoulders size constant, always centred" in the prompt, then the opposite directions for camera and lens. Give the background a corridor, a row of trees or door frames for depth.
- **A long take that sneaks in a cut.** "One-shot" alone can still jump. Add "single continuous unbroken shot, seamless spatial continuity, consistent screen direction", and make each stage start where the last one ended.

Not every model renders advanced angles, lenses and optical effects reliably, and results depend on the whole prompt and the scene. A vocabulary buys precision, not a guaranteed first-try result. Get one subject, one action and one move working first, then add lens, foreground, complex staging and sound.

---

## Sequence failures

Check the whole cut, not just each shot:

- **Screen direction flips.** A subject or vehicle travelling toward frame right suddenly travels left between clips. Keep one direction per sequence unless the story turns.
- **No geography.** Action starts before the audience knows where subject, threat and safety are. Add one layout shot first.
- **No scale reference.** A wide shot of something huge with nothing of known size in it reads small. Add a figure, a vehicle, a window.
- **Flat rhythm.** Every shot the same length. Shorten shots toward the climax; hold one beat longer than comfortable before the reveal.
- **No still moment.** Everything moves, so nothing lands. Place one held, near-silent beat before the biggest moment.
- **Shots that change nothing.** A shot that doesn't change what the audience knows or feels is decoration. Cut it.
- **Cuts off the emotional or action beat**, or a transition that interrupts spoken dialogue.
- **A first frame that can't be the cover.** Most platforms show frame 0 as the thumbnail. Opening on black, on an empty frame or on half-typed text wastes it.
