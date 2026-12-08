# Fingerprints audition backlog

Oct 26, 2026 · @Geo.me

## How we use this

We add items here during live auditions and work through them in later development sessions. Each item says when and where it was seen (grid, world, pad or device), what happens, and what we think the fix is. To do holds actionable items, Thoughts and ideas holds things to weigh later, and Done records what closed each item. Done text is ticked, grey and struck through, and it stays for the record. A point with an open box still stands. Tick the box of a point to mark it done.

## To do

Thirty-nine items in seven buckets: calibration (eight), how the worlds answer the playing (ten), pads (four), controls and timing (two), performance load (three), takes and naming (three) and the looper (nine). Each bucket has its table, then a section for each item. The Seen column gives where and when each item came up, and the Status of each row is Open, In progress or Done.

### Calibration

| Item | Seen | Status |
| --- | --- | --- |
| ☑ ~~Calibration: every input is captured and saved at once~~ | ☑ ~~Live Calibration, duo with a room mic, 31 October~~ | Done |
| A quick path to put a voice back in range | Calibration at the Ulster Orchestra venue, 31 October | In progress |
| ☑ ~~One step to bring every grid up to a new calibration~~ | Rehearsal, Ulster Orchestra venue, 31 October | Done |
| ☑ ~~Asked-for "strong" is louder than loud in the music~~ | ☑ ~~Take audit, Ulster Orchestra venue, 31 October~~ | Done |
| ☑ ~~Replay the 31 October takes against a corrected fit~~ | ☑ ~~Take audit, Ulster Orchestra venue, 31 October~~ | Done |
| ☑ ~~One music capture in place of quiet, normal and strong~~ | ☑ ~~Belfast replays, owner viewing 13 November~~ | Done |
| ☑ ~~Swap groups: any instrument on any mic in the group~~ | ☑ ~~Owner, 13 November~~ | Done |
| ☑ ~~Leave headroom at the preamp stage~~ | ☑ ~~Take notes, baroque-duo-1 violin + flute, 31 October~~ | Done |

#### ~~Calibration: every input is captured and saved at once~~

- [x] ~~Owner, 31 October: "we need to consider configurations where a mic might not be dedicated to a single player, where players move between them freely. so perhaps the workflow needs a little adjustment."~~

* [x] ~~**How it works today:** each Live Calibration capture (room, quiet, normal, strong) records every input together, and Save fits and writes a block for every input from what it heard (ofxMarkSynth `AudioRangesCalibratePanel::buildPatchJsonText`). The Audio stage's Now line asks for this: "nobody plays, then everyone".~~
* [x] ~~**The trap:** when the players take turns, each save writes every lane from the latest captures. A silent player's mic is fitted to the other player's bleed, and the room mic to one player alone.~~
* [x] ~~**Shared mics:** when players move between mics, a lane's ranges have to cover everyone who may play into it, so a capture per player on each mic, pooled at the save, may be the shape.~~
* [x] ~~**Doubling instruments:** the same holds when one player swaps instruments on one mic, for example violin and viola, or flute and piccolo. They differ in level and brightness, a save keeps only the instrument that played in the captures, and a capture taken again replaces the last. Either the lane's ranges cover both (captures per instrument, pooled), or the grid switches between a calibration per instrument.~~
* [x] ~~**Ideas:** a tick box per lane on Save, so only the ticked lanes are written; captures kept per player and pooled at the save. Meanwhile `scripts/copy_voice_calibration.py` (ofxMarkSynth) puts back a lane that a save overwrote.~~
* [x] ~~**Built 5 November (ofxMarkSynth 717f0166):** the tick box per lane. A `save inputs` row under the buttons has one box per input, and save writes the ranges, floor and gain of the ticked inputs only. Each box shows the median level of that input's playing. An input more than 12 dB under the loudest is in amber as probable bleed. The Audio stage and `docs/guides/calibration.md` give the turn-by-turn steps: room once, then each player captures, ticks only their input and saves; tick the room mic on a turn when everyone plays. **Next step:** try it on the rig. Pooling captures for a shared mic, and the doubling case, are still open.~~
* [x] ~~**Built 6 November (ofxMarkSynth 9d924b6f):** a shared mic's calibration saved onto other mics. Owner, 6 November: "it would be useful to be able to save a particular mic that everyone is using onto all the other mics (that they might want to use during performance)." Next to each tick in `save inputs`, a menu reads `own capture` or `from <input>`. Save writes the shared mic's ranges, noise floor and input gain under each input set to copy it, and sets those inputs' live gains to match. It is right only for the same kind of mic at the same preamp setting. **Next step:** try it on the rig with the tick boxes. Pooling captures of several players on one mic, and the doubling case, are still open.~~
* [x] ~~**For 31 October:** captures with everyone playing at once, loudly, each into their own dedicated mic, and one instrument per player so each calibration stays clear.~~
* [x] ~~**13 November:** the music capture covers players who share a mic, at once or in turns, and a player who doubles on one mic, when the capture is played as the set will be. Players who move between mics go to swap groups (its own row).~~
* [x] ~~**Built 13 November** (ofxMarkSynth 709a19f1): the save ticks are now played ticks, set by the music capture, and the from \<input> menu gave way to swap groups. Closed 13 November with the calibration phase.~~
* [ ] A turn-by-turn calibration has not yet been done with players.
* [x] ~~Since 3c370f65 a mic that only hears its neighbour says so while the music runs.~~

#### A quick path to put a voice back in range

Owner, 31 October: "we have to have confidence that worlds will respond to an instrument, and if the calibration is off for whatever reason then we need to be able to fix that quickly when we see that it isn't working correctly. we do have input gain sliders in the gui, so maybe that's enough. maybe there just needs to be a clear path to getting an audio voice within the "correct" range for a world."

- [ ] **Seen today:** two calibrations of the same rig an hour apart differed a lot (voice 1's top of range 0.76 at 12:38 and 0.12 at 14:44), and voice 2's +24 dB for the ocarina was carried into grids where a flute now plays. Either would leave a world answering weakly or pinned at full, and nothing on screen says which.
- [ ] **What exists:** the input gain per lane (GUI and the iPad's trim), which shifts the signal against the saved range, and Live Calibration, which refits the range but takes several minutes.
- [x] **What is missing:** ~~a plain answer to "is this voice in range?" while playing. For example, a meter per voice that shows where the live level sits against its calibrated range (under the noise floor, in range, or pinned at the top), with the gain slider beside it.~~
- [ ] Possibly a one-press suggestion: "play normally for 5 s", then the gain that puts normal playing in the middle of the range.
- [ ] **Open question:** is the gain alone enough, or does a quick fix also need to move the noise floor and the onset trim?

* [x] ~~**13 November:** step 2 of Live Calibration now shows each input's level now as a needle over the range the file holds, with no capture needed, and step 1 says where the last seconds of playing sat against the -26 band.~~

The one-press fix is still open.&#32;

- [x] ~~15 November: INPUTS on the Perform tab now draws each input's calibrated range as white marks on its meter, beside its trim (ofxMarkSynth ad83c55d). A level that sits outside the marks says which way to move the trim.~~

Left: the one-press fix.

#### One step to bring every grid up to a new calibration

Owner, 31 October: "fiddling with the copy calibration script was too involved in the heat of rehearsal. maybe there needs to be an easy way to sync up all configs to the same level based on a newly calibrated one."

- **Today:** each copy was a run of `copy_voice_calibration.py` per voice and per file, with care over which lanes loop another. By the end of the day the grids disagreed: baroque-duo-1's loop session and seven grids still held the 12:38 calibration, and baroque-solo-1's voice 1 held the flute's values on the violin's channel.
- **What it could be:** a save in Live Calibration that offers "apply to every grid on this rig": every session file of every WIP grid whose lanes read the same device and channels, matched lane by lane by channel and skipping loop lanes, each grid committed with the source named. A dry run lists what would change first.
- **Matching by channel** avoids the mistake above: a calibration belongs to a mic, so it would land on whichever lane reads that MOTU channel, whatever the lane is called.

Done 21 November with the rigs (ofxMarkSynth 80da7d03, docs/tools/launch.md). A rig holds each input's calibration once, keyed by the input (audio-room, audio-1, audio-2), and every grid of a performance plays through that rig. A Live Calibration save in a launch writes the rig back keyed by input, so the calibration lands on the mic whichever voice is bound to it. The launcher plays every grid through a rig, and the grids' session files are obsolete. Not yet tried live: a calibration save on a MOTU rig in a performance launch. Done 6 December: the 9 Studio grids have no session files, play scripts or calibration-from.sh (99 files out, one commit a grid). A Studio grid is read and played through studio.json and the rig chosen at launch: every Studio tool reads that (ofxMarkSynth ce69e7da), grid new writes no session file, and the Takes tab and the capture job play a take through the session a launch writes beside its takes. The launcher plays a dropped studio.json or grid folder, and the app has --help (fingerprint2 cd943cb, 62ce310). Each grid's how-to documents name the rig that replaces each old script. The Belfast performance's archived grids keep their session files as the weekend's record. Engine dumps: a session-less grid gives the same values as its old session-recorded.json. The preview manifests were restamped, so no preview went stale.

#### ~~Asked-for "strong" is louder than loud in the music~~

- [x] ~~Owner, 31 October: "in real playing, "loud" doesn't mean the same as when you ask for "loud". i can relay that finding to the players but i suspect that is a root cause that we need to be able to compensate for live."~~

* [x] ~~**Seen:** in the 14:44 calibration of baroque-duo-1, the loud end of the real playing (95th percentile RMS) was 0.026 on the violin against a saved top of 0.122, and 0.043 on the flute against 0.34. Worlds answered, but faintly: the violin sat in the bottom fifth of its range and the flute in the bottom eighth.~~
* [x] ~~**Cause:** the save fits the top of the range from the 95th percentile of the quiet, normal and strong captures together, plus 3 dB. Asked for "strong", the players played much louder than anything in the set, so the top overshoots.~~
* [x] ~~**For 1 November:** tell the players before the captures, and ask for "strong" as the loudest passage of the piece as they will play it in the set. Then check where real playing sits on step 4 or on a short run of the piece.~~
* [x] ~~**Ideas for live compensation:** fit the top from the normal capture, or from a capture of a passage of the piece, in place of strong; refit the tops from a rehearsal take with Offline Calibration, which exists today; a top that follows the playing slowly within limits, with a freeze for the show (it can drift, so it needs care).~~
* [x] ~~**Related:** A quick path to put a voice back in range, above.~~
* [x] ~~**Chosen fix, 13 November:** the music capture (its own row), in place of quiet, normal and strong.~~
* [x] ~~**Built 13 November:** see One music capture, below. Done 13 November.~~

#### ~~Replay the 31 October takes against a corrected fit~~

- [x] ~~Owner, 31 October: "i think replaying everything is a good idea but i want to save that to the todo list for now."~~

* [x] ~~**What:** put the audit's suggested corrections on a branch (violin top about 0.04, flute top about 0.06 to 0.08, room noise floor about 0.006, violin onset trim about 25), replay the afternoon takes through the engine, and check that the worlds use their range. The take WAVs are raw, before the input gain, so any fit can replay them.~~
* [x] ~~**Limit:** the MOTU preamps moved between the morning and the afternoon (room hiss up about 23 dB, flute channel up about 20 dB, violin down about 15 dB). Only the afternoon takes match the 14:44 calibration; the morning takes need a fit of their own.~~
* [x] ~~**Use:** it tests the live-compensation ideas in the item above against real playing.~~

- [x] ~~Replays done 7 November: 12 takes, 32 recordings, 30 videos in `Calibration-Replay-2026-11/videos/`. Results are in [the plan doc](https://claude.ai/artifact/BhVpeAvDuhsq7FAu4ywK2V). Next step: the owner watches the videos and rules on whether the live route needs a `music` capture.~~
- [x] ~~**Closed 13 November.** The owner's viewing: on 10:55 the corrected fit is "significantly more responsive to the music" than the live calibration, the rehearsal fit is "significantly poorer", and the corrected fit is a significant improvement on the live take. On 11:09 the violin's harmonics barely register live and come through clearly with the corrected fit: the lane's calibration, made on the cello's full tone, set a floor above them.~~
- [x] ~~Conclusions: fit from real music played as in the set, from the softest playing to the loudest. A fit holds for one level and one way of playing, and a fit from music that is too loud costs more than one from music that is too quiet. Follow-ups: the music capture and swap groups, the two rows after this one.~~

The replay gap on 11:09, 15:39 and the end of 10:32 stays unexplained, parked as a limit of the replay tool.

#### ~~One music capture in place of quiet, normal and strong~~

- [x] ~~Owner, 13 November: "the music capture is a good replacement that is less likely to skew the playing and more likely to capture a "normal" range."~~
- [x] ~~Why: in the Belfast replays the corrected fit, made from the takes' own music, responded much better than the live calibration. Asked-for "strong" had set the tops 5 to 12 dB above anything played in the set.~~
- [x] ~~What: Live Calibration's step 2 becomes Room and music. The room capture stays (10 s of silence, the noise floor). Quiet, normal and strong give way to one music capture: a few minutes of the set's music, played as in the set, from its softest playing (harmonics included) to its loudest.~~
- [x] ~~The fit rule does not change. Step 2 already pools its captures as one recording, and fits them by the rule Offline Calibration uses for a take (RangeFit.hpp). Only the material changes. The gain check reads ordinary playing as the median of the music, and keeps the -12 dBFS ceiling on its loud end.~~
- [x] ~~The capture screen says: play at the level of the set, and include the softest and loudest passages. A fit from music played louder than the set leaves the set dull (10:39 against 10:55).~~
- [x] ~~Decided, owner 13 November: started and stopped by hand, with at least 30 s of playing above the floor before save is offered, so a simple solo fits as well as a larger group. Lowered to 20 s the same day, once the owner had used the surface: "i manually press the stop button at any time beyond the min".~~
- [x] ~~**Built 13 November** (ofxMarkSynth 709a19f1, fingerprint2 92e608e). Step 2 is now Room and music. The room capture stays. One music capture, stopped by hand, replaces quiet, normal and strong, and an input needs 20 s of playing before a save writes it (30 s at first, 20 s since facd7cb8).~~
- [x] ~~Every input has a row that shows at once: what the room and the music heard, the noise floor, the range a save would write, the range in the file, and one line that says if the input is ready, with the button that sets its gain. Each input has a played tick in place of the save tick. The capture sets it and you can change it. A mic that only heard its neighbour is left out until you tick it.~~
- [x] ~~Added in the build, for you to rule on:~~

* [x] ~~A room capture with a noise in it is flagged at once, before the music.~~
* [x] ~~A gain moved 6 dB or more after the music asks for the music once more, because the tone colours do not follow a gain.~~
* [x] ~~The steps can be pressed over OSC (/calibrate/press).~~
* [ ] No iPad control sends it yet.

- [x] ~~**Done, 13 November.** The owner tried the surface: "the new calibration surface is a huge improvement. it works well to guide me through the process." Changes from that trial, in ofxMarkSynth: the minimum is 20 s of playing (facd7cb8). A mic that only hears its neighbour says so while the music runs, so a resting player's row does not fill its count from the other player's sound (3c370f65). The legend says that a save replaces the grey bar, which is the range in the session file (0c375db5). Calibration at a glance takes the surface's colours (75ec5dd5).~~

#### ~~Swap groups: any instrument on any mic in the group~~

- [x] ~~Owner, 13 November: "there is a difference between having them all play into the same mic at the same time (which will blow past any single instrument "loud") and taking the widest range of all mics (which allows room for any instrument on any mic). it might be that some mics are shared and some are not so we need to be a little flexible."~~
- [x] ~~The music capture covers players on one mic at the same time, as long as they play together in the capture. It does not cover players who move between mics: a lane's fit knows only the player it heard.~~
- [x] ~~Proposed design:~~

* [x] ~~**A group per lane.** In save inputs, each lane's menu reads alone, group 1 or group 2. Lanes left alone keep their own fit, so some mics can swap and others not.~~
* [x] ~~**The widest range.** Each lane in a group saves the group's range: the lowest quiet end and the highest loud end of any member, with the timbre ranges widened the same way.~~
* [x] ~~**One gain.** Every lane in a group gets the same input gain: the group's ordinary playing to -26 dBFS, with the -12 dBFS ceiling on its loudest player. Mic sensitivity is matched at the preamps, the first step at a venue.~~
* [x] ~~**Own noise floor.** Each mic keeps the floor from its own room capture.~~
* [x] ~~**Unplayed lanes.** A grouped lane nobody played in the capture (amber: 12 dB under the loudest) adds nothing and takes the group's fit.~~
* [x] ~~**One save.** A group is saved from one music capture with all its players. Offline Calibration's save fit follows the same groups.~~

- [x] ~~Cost: a wider range means each instrument fills less of it, so the quietest instrument in a group answers less than on its own mic. Group only the mics that really swap.~~
- [x] ~~Decided, owner 13 November: groups replace the from \<input> menu (built 6 November, untried), which goes. A group in which one mic was played gives the others that mic's range and gain, with each mic's own floor. Two groups, not one: percussion is likely to be a group of its own.~~
- [x] ~~**Built 13 November** (ofxMarkSynth 9dce025d, 4c49caac, 709a19f1, aef004df). The group buttons are in step 1, beside each input's gain, not in step 2: a group shares its gain there at once, so moving one slider or one iPad trim moves the group's others. Step 2 shows a grouped input in its group's colour with the group's one range. The save writes swapGroup to the session file, and Offline Calibration's save fit follows the groups. The from \<input> menu is gone.~~
- [x] ~~**Done, 13 November**, closed with the calibration phase. Tried in the app with voice1 and voice2 grouped in a test session.~~

Not yet used with players who move between mics: note here what the first rehearsal with a group shows.

#### ~~Leave headroom at the preamp stage~~

- [x] ~~Owner, 3 November, from the take notes: the flute clipped in the violin + flute take. The take WAVs are raw and pre-gain, so samples at exactly 0 dBFS mean the interface converter ran out of headroom.~~

* [x] ~~**Measured:** baroque-duo-1 `10-31 14-40-16`, flute channel: 910 clipped runs, none longer than 7 samples, all between 10:26 and 10:38 of the take. One strong passage went past full scale; the preamp was only slightly hot.~~
* [x] ~~**Cause:** the same overshoot as the asked-for "strong" item: the music went louder than the calibration's loudest note.~~
* [x] ~~**Fix:** the preamp stage advises 6 to 10 dB of headroom above the loudest calibration note; the software gain makes up the difference at no cost. The GUI's preamp-stage text could say so.~~
* [x] ~~**Done 5 November:** the preamp stage and the calibration guide now ask for the loudest calibration playing near -12 dBFS, low in the green band, because a performance plays louder than a calibration and the input gain makes up the level at no cost (ofxMarkSynth fbab1f3e).~~

### How the worlds answer the playing

| Item | Seen | Status |
| --- | --- | --- |
| The visual response to a note is instant only sometimes | baroque-solo-1, played live, 30 October | Open |
| Different visual responses to staccato and legato | Violin, Ulster Orchestra venue, 31 October | Open |
| What agency does to each world, and seeing it live | Take audit, Ulster Orchestra venue, 1 November | Open |
| Onsets and blooms arrive too suddenly | Take notes, baroque-duo-1, baroque-solo-1, duet-1, 30 October to 1 November | Open |
| Rooms are faint, alike, and add little | Take notes, baroque-solo-1, baroque-duo-1, duet-1, common-air-duet-1 | Open |
| DividedArea springs to life at once and is loosely tied to the playing | Take notes, common-air-duet-1, 31 October and 1 November | Open |
| duet-1: ragged collage shapes, and marks pinned to the corners | Take notes, duet-1, 1 November | In progress |
| baroque-duo-1: crude echo traces, static background lines, a dense third column | Take notes, baroque-duo-1, 30 October and 1 November | Open |
| Telling the voices apart on a full canvas | Take notes, duet-1 and baroque-duo-1, 30 October and 1 November | Open |
| Layer buffer resolution: the side panels show soft shapes, not detail | Side panel replays, baroque-duo-1, 1 November 10:39, on 11 November | Open |

#### The visual response to a note is instant only sometimes

Owner, 30 October, playing baroque-solo-1: "sometimes there is an instant visual response but other times not. we need to look at that." Not yet looked into. These are the known mechanisms that can hold back or delay a mark, to check first:

- **Agency:** a trigger fires only when the onset clears the agency threshold (Subtle 0.60, Punchy 0.40, auditioned on this grid on 17 October), and not again until its cooldown ends.
- **Follower release:** the slow audio follower falls about 4.3 dB a second, so a gate stays open for about 7 seconds after she stops. A note inside that time adds little that is new, and a note after a longer rest starts from closed.
- **Calibration:** the MOTU session was calibrated on 30 October (Live Calibration, room mic and voice 1). The live-macbook sessions still read the venue's default ranges. Soft notes may sit under the gate or the onset threshold.
- **Pads:** baroque-solo-1 has 31 pads whose paused chains run anyway (see the pause item above), so the response may depend on the pad.

**Observed, 30 October (owner).** Two kinds of soft playing drew little or nothing on the particle sets:

- soft staccato attacks, too low to trigger agency;
- soft legato notes that may have been fighting the noise floor.

**What NW does with them**, read from the config and not yet measured:

- **Staccato:** a note under the accent threshold gets no spark (`AccentSpark1` multiplies the spawn chance by up to 5 for a moment), so it spawns at the base chance, `LineWebSpawnMap` 0.2 + 0.235 x loudness. Each spawn also needs a point from the pen `Pen1`, which drops one for each 0.006 it travels, and a short soft attack moves the pen little.
- **Legato:** voice 1's saved noise floor (`NoiseFloorRms` 0.00225) sits only 1.7 dB under the softest playing in its calibration (`MinRms` 0.00275). A soft held note near that level opens and closes the gate, and the points stop each time it closes.
- **Idea under discussion:** a floor on spawns per second, for example a minimum point rate while the gate is open. It is the same shape as the map's 0.2 step on the chance, and the gate still gives zero below the noise floor.

**Actions:**

- **Owner:** find a recording and a timestamp with soft staccato attacks and soft legato notes, to exercise this on the recorded rig.
- **Then:** replay that passage and read the gate, the onsets, the agency gauge and the pen's point flow at those times.

#### Different visual responses to staccato and legato

Owner, 31 October: "we want to add to the vocabulary so that the visuals react in different ways to different types of attack from the violin: staccato vs legato." For later.

- **Today:** the listener sends one onset per attack (`Onset1`, a strength), and a pitch change (`PitchChange`). Nothing says what kind of attack it was, so a short bowed note and a slurred note change land on the same mark.
- **What could tell them apart:** a staccato note is a sharp onset followed by a quick fall in level and a short gap; a legato change is a pitch change with no new onset and no gap. The analysis already measures the level, the onsets and the pitch, so a first version may need only a small classifier mod that sends `Staccato` and `Legato` events.
- **Then:** pads that answer each kind with its own mark, for example a dab or spark for staccato and a stretched line or smear for legato.
- **Related:** the soft-note item above (soft staccato attacks too low to trigger agency) and the arc idea (smooth, then scratchy, then smooth).

#### What agency does to each world, and seeing it live

Owner, 1 November: "comparing some renders at different agency is well worth adding to the todo list. the full item is to explore what agency actually does to different worlds and whether we need more observability live to be able to effectively manipulate it during a performance."

How it works today: the agency in effect is the `LiveAgency` fader plus what the room agency adds from the room mic (0 to 0.5). Each continuous setting mixes the pad's value with the music's value, and the music's share is agency times the mod's `AgencyFactor` (0.3 on about 370 settings, 1.0 on about 150). Triggers and accents do not follow it.

- **What 1 November showed:** `LiveAgency` stayed at 0.50. A replay of the room mic through the agency code gives the room's addition as a median of 0.04 to 0.14 in most takes, 0.36 in Fugue (the loudest) and 0.00 in Tracery and fluff. So the fader did most of the work, and the quiet and harmonic passages ran at 0.50. At 0.8, Fugue would sit at full agency for 81% of the take, and the pads would differ less.
- **Renders to compare:** a minute of a take at `LiveAgency` 0.5, 0.7 and 0.8, side by side. Candidates: the harmonic pads of Trio sonata (baroque-duo-1 NE, take 10:55), Fugue (10:39) for loud playing, and Tracery and fluff (common-air-duet-1, 11:09), where the room added nothing.
- **Explore:** which settings in each world follow agency and how far; whether some worlds barely change with it; whether the factors of 0.3 and 1.0 are where they should be.
- **Live observability:** today the effective agency (fader plus room) shows only on the Live Calibration step 4 panel, and the take captions record only the fader. Questions: show the effective agency and the room's share beside the fader on the GUI and the iPad; log the effective value in the captions; show which settings in the loaded world it moves.
- **Related:** the room mic placement (a central mic raises the room's share in active passages) and "A quick path to put a voice back in range".

Trigger statistics from the 1 November takes (seven takes, 38 minutes, replayed through the engine's onset and agency code at that day's calibration). Per minute across all takes: violin 6.6 triggers on Subtle and 14.2 on Punchy, cello 6.9 and 13.6, room 2.5 and 5.0. Subtle ran at a quarter to a third of what its cooldown allows; Fugue was the busiest world and Tracery and fluff the quietest. The predicted accents matched the logged ones (violin 4.8 against 4.2, cello 5.3 against 5.3, the duet-1 room exactly). Owner, 1 November: "yes let's add those items to the backlog."

- **Log every trigger in the take:** the events log and captions record accents only, so trigger rates can only be predicted by a replay. Log each controller's triggers with their time, so a take shows what fired.
- **The cello's accents double up:** with the 0.5 s accent cooldown, a bow attack re-crosses the 0.75 threshold within a second, so the cello fired 11.6 accents a minute for 5.3 separate attacks (the violin 8.4 for 4.8). Try an accent cooldown of about 1 s on the cello's controllers, or for each input in the session.
- **Look into the Tracery and fluff outlier:** in common-air-duet-1 NE (take 11:09) the captions logged 10.4 cello accents a minute where the replay predicts 4.3. The world's settings match the others, so the cause is not known yet.

#### Onsets and blooms arrive too suddenly

Owner, 3 November, from the take notes. The most common note across the weekend: the liquid bloom and the impulses come on too suddenly or too strongly, in at least eight takes.

- **Where:** baroque-duo-1 `10-30 14-39-02` (bloom at about 6:00), `10-31 14-40-16`, `11-01 10-55-25`; baroque-solo-1 `10-30 13-01-52` (fluid runs away at 1:20, impulses at 3:00 and 4:52); duet-1 `11-01 10-45-32` ("the impulses are way too strong").
- **Overdrive:** at 3:20 in baroque-duo-1 `11-01 10-32-09` the playing breaks the impulses and sends the fluid into overdrive: "need to cap what it can do".
- **Note:** the Friday takes were badly calibrated, so some of this may be input level. The well-calibrated Sunday takes show it too.
- **Next step:** needs an audition for the values. A ceiling on the fluid impulse (a clamp on what one event can add) could be built first and set by ear. Owner, 6 November, after the corrected replays: "the blooms are much better integrated in the new versions so i'm not sure whether there is anything else to do; maybe not." The ceiling waits for the owner's word.

#### Rooms are faint, alike, and add little

Owner, 3 November, from the take notes: "the room is not playing a huge role in anything". The same particlefield room appears in several worlds, "not very active or responsive", and it is not dropped into a fluid anywhere.

- **Where:** baroque-solo-1 `10-30 13-36-27` and `13-45-17` ("we need to think about more variety"); duet-1 `11-01 10-45-32`; common-air-duet-1 `10-31 13-07-40` (too faint to see).
- **But:** in baroque-duo-1 `11-01 10-55-25` the room adds depth in the later ensemble section, and one baroque-solo-1 world has a room that shows ("I think we lost that from some of the other worlds").
- **Related:** the owner's earlier note that the rooms' voice deposits grew a lot and should be knocked back.
- **Next step:** needs planning (which rooms, how they answer the room mic) and auditions.

#### DividedArea springs to life at once and is loosely tied to the playing

Owner, 3 November, from the common-air-duet-1 take notes: "The dividedarea comes to life immediately: that's part of the problem with it and maybe if it wasn't so eager then i could be tied to the audio cues more closely for an audience."

- **Seen:** the violin lays down a dry mesh that is not closely connected to the playing; the room's agency triggers fire more than the voices; whole sections, and the end of `10-31 15-24-01`, are "completely dumb to the music". "I think this must be frustrating for the players."
- **Ideas from the notes:** connect its abstract marks more tightly; triggers that remove lines; minor lines that last less long. The erasing circles into it, and the chaotic intent for negative marks, already work well.
- **Also:** the fluid is very fast throughout `11-01 10-16-49` and from 1:30 reveals the line structure.
- **Next step:** needs an audition; a line-removing trigger may need engine work, to be checked.

#### duet-1: ragged collage shapes, and marks pinned to the corners

Owner, 3 November, from the duet-1 take notes: "The collaged shapes in this are not good: need to use convex hulls to round them nicely. Wonder why the collaged shapes are pushed out top right?" In `11-01 10-45-32` "the voice regions get pinned bottom left", hard from 3:40.

- [x] ~~**What exists:** the Path mod already has a convex-hull strategy (Strategy 3) beside polypath, bounds and horizontals, so the hulls may be a config change.~~
- [ ] **Pinning:** not yet explained. It may be the points feeding the paths and regions saturating at one end of their range (calibration or Scale), which a replay of the take can show.
- [x] ~~**Found 5 November:** the collage in `10-24-14` is The Comb's `V2Shard`, cut by `V2ShardPath`. Home and *wake the mesh* already use the convex hull (Strategy 3), but the pads change it: *comb the mesh* and *panes* use bounds (1, rectangles), and *swap the mesh*, *voronoi* and *the medium runs* use polypath (0, ragged), from snapshot slots 1, 3 and 7. From 1:51 to the end of that take the hull was never on.~~
- [ ] **Next step:** owner 5 November: the ragged shapes become hulls, kept in the Library for later.
- [x] ~~Done in duet-1 3bf22c7: voronoi, swap the mesh and the medium runs now use the convex hull (comb the mesh and panes keep their rectangles, and no other WIP grid had polypath pads).~~
- [ ] Still to do: a short audition (the *voronoi* pads are named for the polypath look and may want new names). The pinning in `10-45-32` (A more restless room) still needs its replay.

#### baroque-duo-1: crude echo traces, static background lines, a dense third column

Owner, 3 November, from the baroque-duo-1 take notes.

- **Echo traces** are "too crude" (`10-30 14-39-02`).
- **Background lines** are "very static and maybe need to fade more quickly" (`11-01 10-32-09`).
- **Third column:** it barely showed on the badly calibrated Friday takes, and "maybe comes through too dense now that we are properly calibrated" (`11-01 10-39-07`).
- **Plain lines in a flat carrier look crude** (`10-30 14-48-43`); see Thoughts and ideas.
- **Next step:** needs an audition for the values.

#### Telling the voices apart on a full canvas

Owner, 3 November, from the take notes. In duet-1 `11-01 10-45-32` the cello sandlines overwhelm the violin circles, the canvas is full by 2:45, and "from 3:00 it's hard to tell who is who". In baroque-duo-1 the keys "don't show (or become mixed up with the violin)".

- **Idea from the notes:** give a quieter voice more of a platform by fading down a dominant one.
- **Next step:** needs planning: how a world keeps two voices legible when both are busy.

**Seen 13 November, in the new calibration rows:** in a duo each mic's music has a second, quieter hump well above its noise floor, about 20 dB under the other mic on the Belfast takes. It is the other player's sound. A resting player's voice therefore still answers the other player faintly, and the soft end of each range sits in that bleed. Nothing is changed yet. Calibration leaves out a mic that only heard its neighbour for a whole capture. Inside a capture where both play, the bleed still counts as that mic's playing.

#### Layer buffer resolution: the side panels show soft shapes, not detail

Owner, 11 November: the side panels show the detail that the main composite hides. Each panel is a 1:1 crop of the 7200 px composite, which the middle panel shows about 6.7 times smaller. Since ofxMarkSynth 020822f1 and 23e1489c, each panel takes the crop with the most in it, scored as the memory bank scores its crops. The panels now show something most of the time, but what they show at 1:1 is mostly soft.

- **Seen:** on a replay of baroque-duo-1 (1 November 10:39), sharp-edge strength in the panels was 1.6 to 1.75, against 17.5 in the middle panel. A frame of the left panel at 2:30 holds only soft colour fields.
- **Likely cause:** many layers are drawn smaller than the composite and scaled up, so at 1:1 they have no detail to show. The resolution model says a layer should be full resolution when it is sharp and not advected, and 58 layers broke that rule when it was last counted. The layer sizes of the worlds in these takes are not yet checked.
- **Next step:** list each world's layer sizes against the 7200 composite, mark the layers whose marks should hold detail at 1:1, and decide which to raise, within the memory and frame-time budget.

### Pads

| Item | Seen | Status |
| --- | --- | --- |
| Pauses do not stop chains that draw nothing | impressionist-solo-1 NW, 'Swell' and 'Key colour', 26 October | Open |
| Remembering what the pads do from the iPad | iPad GRID tab, practice, 30 October | Open |
| Cut the pads back to the strongest | Practice, 30 October | Open |
| Moving between sections is an abrupt fade | Take notes, baroque-duo-1, 31 October and 1 November | In progress |

#### Pauses do not stop chains that draw nothing

A pause stops a chain's mods drawing, and nothing else: they still update and send signals (`Mod::setChainPaused` gates drawing layers only). So running or pausing a chain with no drawing mods changes nothing on screen.

- [ ] Scale: across the WIP grids, 122 pads carry such a switch, and 110 chains marked paused at Home run there anyway. baroque-solo-1 has the most (31 pads), then impressionist-duo-1 (26).
- [ ] In impressionist-solo-1 NW, Swell halved the seeds' spawn at Home, and the seeds' agency snaps key colours at Home as well as on 'Key colour'.
- [ ] The studio assumes the opposite: `part add` reports that a paused part feeds nothing.
- [ ] Engine fix: a pause also stops a chain's signals, and any value it fed returns to its authored value. Every grid then needs a look and new previews.
- [ ] Per-world fix: pad values in place of pauses.
- [x] ~~Done for Swell in impressionist-solo-1 (38ab949 to 8417a93): x1 at Home and on every other pad, and its invert step now inverts.~~
- [ ] Met before on 17 October: a Punchy agency could not be switched in by pausing its chain.

#### Remembering what the pads do from the iPad

Owner, 30 October: remembering what the pads do was hard on the iPad, which has no previews and no descriptions. Today the iPad shows each pad's name only (`/grid/labels`, two short lines). A short press, under 400 ms, shows the pad's preview, but in the GUI on the Mac and not on the iPad. Every pad already has a description, written to the "what you see first" rule.

- **On the iPad:** a short press could also send the pad's description to a text field on the GRID tab, so a tap says what the pad does and a hold plays it. This is the cheapest step, and it uses descriptions that exist.
- **On paper or a second screen:** a sheet per page with each pad's preview, name and description, made from the previews the studio already renders, to read before and during a practice.
- **In the names:** pad names in audience words, so the label alone is a reminder.

#### Cut the pads back to the strongest

Owner, 30 October: "we might also want to cut back the number of pads so that only the strongest (most useful?) ones remain, otherwise it easily becomes a game of ever diminishing differences." A smaller set also makes the pads easier to remember (the item above).

- [ ] **Test for a near-duplicate:** the owner's ruling of 3 September says a pad earns its place by changing the picture visibly, compared with its neighbours. `scripts/visible_difference.py` (ofxMarkSynth) scores that for a pair of pads, so a run over a grid could list the pairs that barely differ, as candidates to merge or cut.
- [x] ~~**Evidence from playing:** nothing records which pads were pressed during a take. A log of pad presses beside each take, the same idea as the looper's press log, would show which pads get played in practice and which never do.~~
- [ ] **Open questions:** is there a target, for example a number of pads per quadrant? And is "strongest" the pad that changes the picture most, or the pad the players answer most?

#### Moving between sections is an abrupt fade

Owner, 3 November, from the baroque-duo-1 take notes. In `11-01 10-55-25` the transitions into part 2, back to part 3, and at 7:52 are abrupt fades, though each leads into a lovely ensemble section. In `10-31 14-40-16` the fade into the third section "is a bit jarring", while the transition from the first section to the second "is nice".

- [ ] **Related:** the crossing fade times, still owed a talk since 18 October.
- [x] ~~**To check:** the take's chapters show which pad presses made each fade, so the abrupt ones can be compared with the nice one.~~
- [ ] **Desk check, 5 November:** a pad's values and chain switches land the moment it is pressed; only a change in a group's alpha fades, along a smooth curve over the pad's `durationSeconds`. In Trio sonata the flagged changes are of two kinds. (1) Home to Retraced (1:16 on `10-55-25`) and Retraced to Answer and retrace (2:02) fade no group at all: Home, Retraced, Answer and retrace and Water each cut the line fluid's memory one step at the press (ValueDissipation 0.90, 0.82, 0.75, 0.68; Velocity Dissipation 0.97, 0.93, 0.90, 0.86), so the picture drains at once. That is the "fade" with no fade behind it. (2) Combed to Water (7:47 on `10-55-25`, 0.90 to 0.68 as well) and Retraced to Sand answers (9:18 on `14-40-16`) swap the room and fluid groups for the sand groups, over Water's 4 s and Sand answers' 8 s. Home to Retraced was heard as nice on 31 October and abrupt on 1 November, so the music around it counts too. **Next step:** the talk: glide the dissipation over the pad's duration instead of stepping it (engine work), or smaller steps between neighbouring pads (config), and longer group swaps; then an audition.

### Controls and timing

| Item | Seen | Status |
| --- | --- | --- |
| Novation LEDs show other colours than the GUI | Launch Control XL 3, intent buttons, 26 October | In progress |
| A timer per quadrant, and one for the whole performance | Owner's goal, 1 November | Open |

#### Novation LEDs show other colours than the GUI

- [x] ~~The Launch Control XL 3's lit button row (intent poles, buttons 1 to 8) still uses the old axis order. Buttons 5 and 6 (Persistent, Ephemeral) light violet where the GUI shows green, and button 7 (Chaotic) lights green where the GUI shows violet.~~

* [x] ~~Cause: `kAxisBrightIntentColors` and `kAxisDimIntentColors` in fingerprint2 `src/MidiController.h` run presence, motion, order, memory; the GUI's `IntentControlsPanel.cpp` runs presence, motion, memory, chaotic.~~
* [x] Fix: ~~swap the last two entries of both tables, then check every pole by eye on the device.~~ ~~15 November: the INTENT bars of the GUI are now 2 greys that take turns by pair (the colour scheme, section 18 of perform-surface-design.md), so no colour on screen is left to match. The owner decided the same day ("let's change the midi device to use different greys so everything matches"), and it is built (fingerprint2 9dfc3d8): the intent buttons, the master and the lit encoders have 2 greys that take turns by pair, as 2 levels of a cool white. The 2 poles that lit in each other's colour went with the hues.~~
* [ ] Next step: look at the device, since no controller was plugged in when it was built. The levels are 3 tables in src/MidiController.h.

#### A timer per quadrant, and one for the whole performance

Owner, 1 November: "now that we have quadrant worlds, a timer needs to apply to each quadrant, reset when a corner home is pressed. there should still be an overall performance timer."

Today the timer belongs to the world file: each world config has a top-level `duration` (every WIP world is at 6:00). It restarts only when a world loads, so a press of a corner Home does not restart it. It cues and never moves on by itself: a bar fills in the output window over the last 15 s, then the cue flashes. The status panel shows the countdown, and `Cue +15s` extends it.

- **What is wanted:** a countdown for each quadrant, restarted by a press of that corner's Home, and beside it a timer for the whole performance that runs from the start and is not restarted by a quadrant.
- **Open questions:** where each quadrant's length is set (the world's `duration`, or the set file); whether a pad press in another quadrant switches the countdown to that quadrant; whether the performance timer has a target length with its own cue; whether sleep pauses either timer; whether the iPad shows them too; whether takes log the restarts.
- **To use today:** set a shorter `duration` in each world of the grid for a quicker pace; it applies at the next load of that world.

### Performance load

| Item | Seen | Status |
| --- | --- | --- |
| Performance pressure should thin drawing to a floor | Particle sets under heavy pressure, 27 October | Open |
| ☑ ~~Show the frame rate beside the pressure gauge~~ | ☑ ~~Synth window, pressure bar, 27 October~~ | Done |
| ☑ ~~Core Audio holds 60,000 Mach ports: check whether a launch leaks~~ | ☑ ~~Activity Monitor, 1 November~~ | Done |

#### Performance pressure should thin drawing to a floor

Owner, 27 October: "performance responsiveness needs to cap out at some point, for example with a particleset where no particles are drawn at all under performance pressure. the goal of responding to performance pressure is to reduce drawing to some limit not to remove it completely." Another thread is working on performance pressure; this note is for it.

- Cause: a particle set shuts its spawn gate once its throttle falls to 0.5, then drops every new point (ofxMarkSynth `src/sinkMods/ParticleSetMod.cpp`). When its particles fade, it draws nothing.
- The throttle is 1 minus sqrt(pressure) × PerformanceWeight. At the default weight of 1 the gate shuts at pressure 0.25, which is 20 fps when the session asks for 25. It falls within a few frames and recovers slowly, so the gate stays shut for a while after the pressure eases.
- Only the particle set and the fluid respond to pressure. Their other responses stop at floors: the particle set's connection radius and sort window, and the fluid's solver iterations (PressureIterationsFloor, default 4).
- Fix: give the spawn a floor as well, thinning new points by the throttle down to a set share of the authored rate. Settle the share with the other thread.

#### ~~Show the frame rate beside the pressure gauge~~

- [x] ~~Owner, 27 October: "it would also be useful to show the fps in the GUI near the "pressure" gauge." The Synth window's status line already prints the frame rate, for example "25 FPS", just left of the pressure bar (ofxMarkSynth `src/gui/panels/StatusPanel.cpp`, line 107). No other window shows the gauge.~~

* [x] ~~**Done 5 November, nothing to build:** the Synth window's status line prints the frame rate right beside the pressure bar, and no other window draws the gauge. Reopen it if the number should sit somewhere else, such as inside the bar or in its tooltip.~~

#### ~~Core Audio holds 60,000 Mach ports: check whether a launch leaks~~

- [x] ~~Owner, 1 November: "add that to the backlog so we remember to check it." Activity Monitor showed `coreaudiod` with 60,773 Mach ports and 2.01 GB, the BlackHole driver host with 28,657 ports and the ARK driver host (Rogue Amoeba) with 16,505. A healthy `coreaudiod` holds a few thousand ports and tens of MB. All three had run since 2 October, 30 days, so the leak built up across a month of audio clients opening and closing.~~

* [x] ~~**What we know:** the app reads the device lists only when it opens its audio at launch, and does not poll while it runs. Third-party drivers like BlackHole and ARK are a known source of this kind of leak in `coreaudiod`.~~
* [x] ~~**The check, done 5 November:** `coreaudiod` held 4,394 ports after the reboot, 4,404 after one launch and quit of Fingerprints on a replay rig, and 4,461 after a second. That is tens of ports a launch, far from the hundreds a leak would show, so the app's audio shutdown is not the cause.~~
* [ ] The 60,000 most likely built up over days of drivers and apps; the advice below still holds.
* [ ] **Meanwhile:** before a session or performance, reboot or run `sudo killall coreaudiod` with the audio apps quit (audio drops for a second or two while it restarts). Never during a session.

### Takes and naming

| Item | Seen | Status |
| --- | --- | --- |
| ☑ ~~The review mux carries only the room mic~~ | ☑ ~~Take notes, looper takes, 31 October~~ | Done |
| ☑ ~~A command that makes faded, mixed copies of the best takes~~ | ☑ ~~Final copies of six takes, 4 November~~ | Done |
| ☑ ~~No instrument names in grids or tools~~ | ☑ ~~Take notes, common-air-duet-1, 1 November~~ | Done |

#### ~~The review mux carries only the room mic~~

- [x] ~~Owner, 3 November, from the take notes: in several looper takes "I only hear the looper track" and the voices seem missing from the muxed video.~~

* [x] ~~**Cause (found 4 November):** the take WAV holds every interface input (voice 1 on ch0, voice 2 on ch1, the room mic on ch3), but the mux keeps only the primary source's channel, and on these grids the primary is the room mic. With a live looper it averages that channel with the loop channel. The voices are all in the WAVs.~~
* [x] ~~**Fix:** the review mux mixes the voice lanes and the room in stereo, as the final copies do (voices balanced and panned slightly apart, room under them). The code is `makeMonoReductionFilter` and its call in `RecordingController::startRecordingTake`.~~
* [x] ~~**Done 5 November:** tested on duet-1's recorded rig (two voices on two replayed files). The first run showed a replay lane on its own file recorded no WAV, so it was left out of the mix; fixed in ofxMarkSynth 259f670a. The second run recorded both WAVs sample-locked, the plan read 2 voices and no room, the review mux came out stereo with chapters and captions, and `take final` read the take's `mix.json` with no flags. The stereo mix itself is 53deb8ab.~~

#### ~~A command that makes faded, mixed copies of the best takes~~

- [x] ~~Built as a scratch script on 4 November for six takes, now in each grid's `artefact-final/` (ignored by git): trim to a start and end, 2-second fades in picture and sound, voices balanced and panned, the room 14 LU under them, `adeclip` where the inputs clipped, -16 LUFS, no chapters, captions or metadata.~~

* [x] ~~**Done 4 November:** `python3 studio.py take final GRID TAKE --from T --to T --label WORDS [--declip]` writes `<grid>/artefact-final/take-<id>-<label>.mp4`. The app now writes `take-<id>-mix.json` beside each take, naming the voices and the room, so any number of voices is mixed. A take from before 4 November names them by hand: `--voices 0,1 --room 3`. ofxMarkSynth commits bfa9d646, 3099186b and 3d4d39c6.~~

#### ~~No instrument names in grids or tools~~

- [x] ~~Owner, 1 November, from the common-air-duet-1 take notes: "Why are the agency triggers named 'flute'? We should not use specific instrument names anywhere."~~

* [x] ~~**Found:** it is wider than the agency triggers: about 20 distinct identifiers such as `FluteAgencyVoice`, `FluteFluid`, `FlutePalette` and `ViolinShardImpulse` across the WIP grids, used hundreds of times, plus mentions in the studio code (`op_consolidate.py`, `op_close.py`).~~
* [x] ~~**Fix:** rename to voice-neutral names (for example `Voice2AgencyVoice`), in the builders and snapshot banks as well as the configs, then guard against instrument names.~~
* [x] ~~**Next step:** done 5 November. Names take the voice slot: Flute -> V2, Violin -> V1 (CutFlute2Spray -> Cut2Spray). common-air-duet-1 and common-air-duet-dance-1 renamed; the 10 Library cells renamed with a new sample rename verb (ofxMarkSynth 4310dde8, then one commit per cell). Each was checked against the engine's parameter dump, and every mod resolves the same. The guard's new instrument-name check refuses new instrument names. Regression baselines re-captured after an engine A/B with no differences (f1818d69); the gate passes. Nothing is left on this item.~~

### Looper

| Item | Seen | Status |
| --- | --- | --- |
| Looper: choose where she hears the loop | Solo looper, branch solo-looper, 29 October | Open |
| Looper: fold the delay line into the same mechanism | Solo looper, branch solo-looper, 29 October | Open |
| Looper: loops and delays on recorded rigs | Solo looper, branch solo-looper, 29 October | Open |
| Looper: let her phrase set the loop's edges | Solo looper, branch solo-looper, 29 October | Open |
| Looper: a surface of her own | Solo looper, branch solo-looper, 29 October | Open |
| Looper: log the button presses beside the take | Solo looper, branch solo-looper, 29 October | Open |
| Looper: a grid of saved loops to trigger live | Owner's goal, 31 October | Open |
| Looper: more than one loop at a time | Owner's goal, 31 October | Open |
| Looper: a loop in a changed world, and a carrier for it | Take notes, baroque-duo-1, 31 October | Open |

#### Looper: choose where she hears the loop

Owner, 29 October: "keep audio feedback pointed at the macbook's default output for now and we'll refine that later." The loop plays on the Mac's default output at the iPad's level fader (ofxMarkSynth `src/audio/Looper.hpp`, `openMonitor`). A session can already name another output with the lane's `monitorDevice` key.

- Decide the output: the MOTU's headphone socket, or the Mac's.
- Open question: with closed headphones, does she need her own instrument in the mix too, through the interface's direct monitoring?
- On the speakers, the MacBook mic hears the loop and feeds it back into voice 1, so the `live-macbook` sessions need headphones.

#### Looper: fold the delay line into the same mechanism

Planned 29 October as the next step. A delay is the looper's buffer written all the time instead of once: `"delayOf": "voice1", "delaySec": 3` would give voice 2 a fixed three-second echo of voice 1, live, on the same extra take channel.

- It replaces the hard-linked file copies behind `session-recorded-delayed-lane.json` in baroque-duo-1, duet-1 and common-air-duet-1, and works with live players too.
- The Chaconne's delayed voice could then come from the rig rather than from pads.

#### Looper: loops and delays on recorded rigs

A `loopOf` lane is live only: a session must be all-file or all-device (ofxMarkSynth `SessionResourceLoader.cpp`). A take replays exactly because the loop is recorded as its own channel, but a loop cannot yet be made, or a delay authored, against recorded material in the studio.

#### Looper: let her phrase set the loop's edges

A loop starts and ends on her button presses, rounded to an audio block (about 46 ms at 2048 frames). Trimming the silence at each end would let her phrase decide the edges rather than her finger, which matters most for a string player with a bow in hand.

#### Looper: a surface of her own

For the practice the iPad is hers and carries everything. A separate surface for the musician, or a Bluetooth page-turn pedal, needs `OscController` to echo to more than one iPad: it follows whichever host sent last (fingerprint2 `src/OscController.cpp`, `pollIncoming`), so two surfaces would take the feedback from each other.

#### Looper: log the button presses beside the take

A loop is a fixed function of voice 1's audio and the press times. A small log of the presses beside the take would let a recorded rig rebuild voice 2, or move a loop point in the studio and see what changes. It also feeds the delay-line work. 15 November, checked in the code: a take already logs each change of the looper's state with the take clock, to one frame (Synth.cpp, RecordingController.cpp). This item can close, or narrow to the exact sample of a press.

#### Looper: a grid of saved loops to trigger live

Owner, 31 October: "we want to build out the loop capability so that i can trigger saved loops live during a performance. that will need a grid of samples that i can replay from the gui and the ipad." Today the looper holds one loop, and each new loop replaces the last. This item keeps loops as a bank, laid out as a grid of samples the artist fires from the GUI and the iPad, beside the pads.

- **Open questions:** where saved loops live (the grid repo, beside the takes); which lane a triggered loop plays into (voice 2, or a lane of its own); whether a cell loops or plays once; how the iPad tab sits next to GRID and LOOP.
- **Replay:** a take must record which sample played and when, so the studio can replay it exactly. The press log above is the same need.
- **Next step:** a design with the owner before any build.

#### Looper: more than one loop at a time

Owner, 31 October: "extend the looper to multiple loops (i don't know whether that means multiple voices or muxed into one loop voice, or both as options?)." Today one loop plays, into voice 2, and a new loop replaces it.

- **Each loop its own voice:** a lane per loop (voice 2, voice 3 and so on), so the worlds can answer each loop apart, for example a mark and a colour per loop. It needs worlds with parts for the extra voices (`voice add` makes them), an extra take channel per loop, and it raises the cost of the analysis with each lane.
- **Loops mixed into one loop voice:** loops layered on the same lane, the way a guitar looper overdubs. No world changes; the worlds hear the layers as one player, so the more layers, the more the analysis reads a dense texture (pitch gets less certain, onsets blur).
- **Both as options:** a session key per loop lane could choose its own lane or a shared one. A first step could be the mix, which needs no world changes, then own lanes where a world is written for them.
- **Open questions:** how many loops; whether each loop can be stopped or cleared on its own; how the iPad LOOP tab shows several; whether layers on one lane keep their own levels.
- **Related:** the grid of saved loops above (a triggered sample is another loop) and the press log (a take must record every loop's presses to replay).

#### Looper: a loop in a changed world, and a carrier for it

Owner, 3 November, from the baroque-duo-1 take notes (`10-31 12-39-18`): "Loop is interesting in laying down a persistent framework and probably needs a carrier." And: "a loop played when the world has changed results in a 'transposed' mark."

- **Why it transposes:** the loop is audio, and the world now playing draws it, so the same phrase lands with that world's marks, colours and positions. This is how the looper works today; whether it should keep its own look is a design question.
- **Carrier:** a world built for the looper would give the loop lane a carrier (a fluid or fading layer) so its framework moves and settles.
- **Next step:** needs planning, with the grid of saved loops.

## Threads brought back, 15 November 2026

The owner, 15 November: "check back on our conversation to bring back any threads that we have forgotten about". A review of the whole conversation of 3 to 15 November found the threads below: each was raised and not closed. Each one says what waits. The ones that were small and clear were done the same day.

### Done on 15 November

- [x] ~~**Fingerprints in your own sessions.** No session file of a performance names a `fingerprints` folder, so PRINTS, the iPad tab and the Takes tab were empty outside the test sessions. A launch can now name the folder: `./play-recorded.sh --fingerprints DIR` (fingerprint2 58bd4c8).~~
- [x] ~~The final home: each launch plays and captures into its own fingerprints/ folder, Studio/fingerprints/ for the Studio (ofxMarkSynth 40d590df, 21 November). The 7 spike fingerprints moved there.~~
- [x] ~~**Is this voice in range?** INPUTS on Perform draws each input's calibrated range on its meter (ofxMarkSynth ad83c55d). See "A quick path to put a voice back in range".~~
- [x] ~~**Controls that lived only in the old column of the Patch tab.** Each now has a home in the drawer of the Patch tab or on Perform (ofxMarkSynth 6457cd50). Section 4 of perform-surface-design.md lists them.~~
- [x] ~~**A pad pressed for a look.** IN FOCUS keeps a pad for 5 s after a short press, on Perform and the Patch drawer (ofxMarkSynth 7f10a6de). The old column had this since 18 October and the new pads had lost it.~~
- [x] ~~**One group at a time in the node editor.** Promised on 14 November "with the Patch tab rework". Built as a view of one chain alone, in columns: the tool row of the Patch tab lists every chain of the world (ofxMarkSynth 46458fc0). The layout of the whole graph is unchanged.~~
- [x] ~~**Studio, and one window on one screen.** The owner, 15 November: "are we suggesting that studio functionality is just 'perform' with the notes drawer showing? that sounds sensible i think?". It is, so the Studio tab is gone: a studio launch opens Perform with the notebook showing, and a guided audition stops when the notebook goes out of view (ofxMarkSynth 3603a879, bd9537a1). On one screen the app now has one window, with --two-windows for the split of before (fingerprint2 8f073d4). The trial of 14 November, which was not reported then, held 25 fps in 3 readings over 24 s with the Output window covered.~~
- [x] ~~**Two doc lines that were behind the code** (ofxMarkSynth 71c51e69). The Studio guide named an export button that the tab no longer has. The design doc said the node layouts were too spread out to read.~~
- [x] ~~**The colours of the Launch Control.** Its 8 buttons lit in 4 pair colours while the INTENT bars of the GUI are 2 greys. The owner chose greys ("let's change the midi device to use different greys so everything matches"): the buttons, the master and the lit encoders have 2 greys that take turns by pair (fingerprint2 9dfc3d8).~~
- [ ] Not seen on the device yet. Row: "Novation LEDs show other colours than the GUI".
- [x] ~~**Palettes on Perform showed 4 colours.** Each palette was a square that cut its chips texture down to its middle: chips 4 and 5, over 2 of its novelty colours. A palette is now a strip of its 8 chips from dark to light, over a line of its novelty colours. The pointer on a strip names its mod (ofxMarkSynth d6deb2af). The line took the name "novelty colours" in the foot note and the tip on 16 November (cf021d40).~~
- [x] ~~**The Takes tab in a live launch.** The owner, 15 November: "it says there are no takes with muxed video and the video doesn't play". A live launch records from the first wake, so its newest take has no video until the recording ends, and the tab did not read a take again when its video was made. The tab now marks the take that records, loads a video when it is made, and moves the ruler with no video (ofxMarkSynth 3e3d2f89).~~
- [ ] Tried in a studio launch. Not yet tried on a live rig.

### Waiting for the owner's word

- **Abrupt fades between sections.** Asked on 5 November and never chosen: a glide in the engine (every grid at once, medium) or smaller steps in one grid (small, after the freeze). Row: "Moving between sections is an abrupt fade".
- **Sudden blooms.** The owner's verdict of 6 November ("maybe not") is now on the row. Is the ceiling on the fluid impulse still wanted?
- **The Library still plays the old source material.** Moving it to the Belfast take renders every cell picture again and changes the regression baselines. Large.
- **Stale pad previews.** No pad picture is newer than 5 November. The hull pads of duet-1 still show the ragged shapes, and these pictures are now on every pad of Perform and Studio. An overnight render; the freeze lifted on 21 November. Rendered on 22 November, see "Re-render the WIP pad previews".
- **The talk at the end of the replay take.** About 10 s of talk plays in each loop of the recorded sessions. An end position for the replay is a small engine change.
- **A rule for the automatic drawings.** They are 290 GB, about 94% of the Sample-Lab backup. 22 GB of empty drawings are still in the Trash. An unused 23 MB font file sits in `bin/data`.
- **The name of the PICTURE region**, asked on 14 November.
- **A Wake button on the calibration cards**, and a calibration started from the iPad (`/calibrate/press` exists, no control sends it).
- **Accents and typographic marks in grid text.** The GUI's fonts can show them now. The Studio writers still fold pad names and descriptions to plain ASCII.
- **The 13 comment threads on the design page.** Each was acted on. They can be resolved on the page.

### Work that has a clear next step

- **Take provenance.** A take does not record the commits of its grid, of ofxMarkSynth and of fingerprint2. The capture job has a field for the commit that nothing fills. 2 small jobs.
- **The weekend takes play with the room mic only.** Their review videos were muxed before the voice mix. A remux command can rebuild their sound and keep the chapters. The freeze lifted on 21 November, and the takes are now in Performances/2026-10-30-belfast/artefact.
- **duet-1: the pinned marks.** The replay videos of 7 November exist and nobody has watched them for this. 4 frames show that where the marks sit follows the calibration. Row: "duet-1: ragged collage shapes, and marks pinned to the corners".
- **The Belfast question, the half about the configs.** Calibration does not explain 3 takes: baroque-duo-1 of 31 October at 12:32 and 12:39, and baroque-solo-1 at 15:39. The room mic was under its noise floor much of the time on both days. Neither finding is on a row yet.
- **The iPad has no button to mark a take.** The host answers `/take/mark`. One button in the layout builder, then a send from the TouchOSC editor.
- **Fingerprints: the live case has no design.** Its simple form is a mark now and a cut after the take. DividedArea cannot be captured, and it is the main mark of common-air-duet-1.
- **"Cut the pads back" has its evidence.** 22 event logs of the weekend say which pads were played and for how long. A count only reads.
- **The looper's press log.** A take already logs each change of the looper's state to one frame. The row can close or narrow.
- **Small ones.** The audit script prints agency numbers from an old model. The first world of duet-1 has no agency controller for voice 1. 2 takes are empty. A session key for the layout that a launch starts with, and a clip in the take's event log, are in the design doc only. The Stream Deck route of the control-surface research was never told.

### Not yet tried live

The stereo review mux on live mics. `take final` on a new take. The music capture, the played switch and a swap group with players who move between mics. 3 Dancer with a live camera. Perform beside a controller, with a looper lane, with 4 or more inputs, with 9 or more groups. The clip lamp on a real clip. A fingerprint that plays through a sleep and a wake. The Takes tab on a live rig. KEEP IN LIBRARY and OPEN PERFORMANCE on the restyled Studio tab. The scored side panels in a show. The APC colours after the gamma change. The greys of the Launch Control on the device. On the restyled tabs: text typed in a field, a save and a capture, since the made-up pointer of 15 November has no keys.

## Thoughts and ideas

- [x] **Re-render the WIP pad previews** (owner, 21 November: "remind me that we need to re-render the previews"). All 454 rendered previews in the 9 WIP grids read stale: the recorded sessions changed after the last restamp on 26 October (the 1 November take, the start at 0:02), so each preview shows its pad played from the older recording. The default change of 20 November also floated baroque-duet-dance-1's `WindSmear.MixNew` 0.9 to 0.8. Neither the default change nor the config strip of 20 and 21 November needs a Library picture recut. duet-1's 17 hand captures stay. Next step: an overnight `studio.py pad render <grid> --stale` over the 9 grids. Done 22 November: all 455 previews rendered again with a scene helper rebuilt from engine 40d590df, one commit a grid (demo-duo 476f98e, impressionist-solo-1 896dced, duet-1 2740877, common-air-duet-1 79c9cb4, common-air-duet-dance-1 5afaa9c, baroque-duet-dance-1 b562eb2, impressionist-duo-1 30323a9, baroque-duo-1 f280d6a, baroque-solo-1 41633a4). The run of 21 November used the helper of 24 October and is replaced. Baseline re-render, 22 and 23 November (owner: "our current baseline state"): the 15 recorded session files of the 9 grids play the 1 November take from 3:00 with its corrected fit B. All 39 worlds were rendered again, one commit a world, and the stale check finds nothing. The Library session moved to the same take and fit (ofxMarkSynth 57961894; triskel kept as \_audioSources\_triskel). Its 337 pictures were rendered again in 34 commits (last 09c2807f), every cell except the 3 kept collage dancer rooms, the snapshot conditions and the glass cells' 6 minutes kept. Regression baselines captured again 23 November at that Library (ofxMarkSynth 42fee2fb), after an A/B from the last capture with zero unexplained deltas; the studio suite and the fast gate pass.

* [x] **impressionist-duo-1 draws almost nothing in world-nw and weir-pool on the 1 November take** (found 22 November in the preview render). All 22 of their previews are near blank, and a few glass pads of world-ne and ruled-echo too. 3 minutes of world-nw's Home on the take leave faint lines only. The same world drew on the triskel recording, with and without the config strip. Cause found 22 November: a preview plays 40 s of Home from 0:02, and voice 1 is silent until 0:40, the loud playing at 3 to 6 minutes. After 300 s of Home world-nw's Home draws a full web (c907e4a). Next step (in progress): render the near-blank pads after 300 s, then the owner chooses a longer default warm or a later start for grids on this take. Done 22 November: the owner chose the later start, so every recorded session plays the take from 3:00 with its corrected fit B, and all previews were rendered again (see "Re-render the WIP pad previews"). world-nw and weir-pool now have 1 near-blank preview each, where before all 11 of each were near blank.
* [x] **pad render keys its manifest by image hash**, so identical previews overwrite each other's record. impressionist-duo-1 holds 10 duplicate blank images, and `pad render --stale` reports 7 of its pads stale after every render. Done 22 November (ofxMarkSynth 77d2be94): a shared image keeps a record for each set of inputs.
* [x] **The Library's glass cells came out fainter on the 1 November take** (found 23 November in the baseline re-render). room-glass-panes, room-glass-tint and voice-back-glass-glow now draw faint purple shapes on purple, and the panes are hard to see; on triskel they drew clear green panes. room-deposit-cloud and ground-dark-layer-add were faint on both recordings. Closed 23 November, owner: the glass cells are ok as they are, faint, and get tuned when one comes into use in a performance grid.

- [ ] **Territories and the relational layout are a weak area** (owner, 21 November: "leave the layout mod for now but this is a weak area with the current crop of configs so we will return to it"). In the 9 WIP grids, 160 RegionRemap2d mods hold a fixed territory, 126 sit at identity with only Scale wired (the echo reach zoom pairs), and 32 follow the relational layout's Centre. Nothing changed yet.

* [ ] **Launch Control buttons for moving between grids** (owner, 21 November: "we'll come back to the launch control surface buttons: remind me later"). A performance will load one grid at a time, with back, forward and a picker on the Perform tab and over OSC. The Launch Control needs a back and forward pair: which buttons are free is still to choose.

- [ ] **How much of the launcher's last launch a plain app launch should reopen** (owner, 22 November: "we'll find out during development, whether the app needs to inherit more of the launcher's last settings"). The launcher remembers the launch file, grid, rig and practice mode, and offers them again. The app remembers only the last performance launched for a show (`lastSessionConfig.json`). A plain launch then opens that performance's first grid in show mode, and a Studio launch is never remembered. Next step: wait for a case in development that needs more. Saving the grid and mode beside the path is small.

* **More variety when we next build or rework configs** (owner, 20 November, from the move of the code defaults to the config consensus):
  - Agency: 418 to 431 of the 431 AgencyControllers play the Subtle feel preset. "we can and should have more variety when building configs."
  - ParticleSet: try stronger repulsion and a longer life. A negative attractionStrength pushes a particle away from its neighbours, so the configs already repel, weakly (-0.03, times forceScale 0.05). maxParticleAge 90 gives each particle a random life of 0 to 3.6 s.
  - VoiceDeposit: "this is an area that we want more variety in when we revisit the configs."
  - Collage: OutlineWidth is 0 in 57 of 63 Collages. Outlines may come back for glass pane effects.
  - AgencyFactor: 0.3 on ParticleField and the rooms comes from the room builders' damping. The engine default stays 1.0 and the rooms state 0.3 in their configs, so it is clear that a room compensates away from the default. The standard start point asked for on 18 August is still open.
  - TextureStamp: every stamp in the configs is full-frame and still, so EdgeSoftness and AppearSec are 0. Return to the old defaults (0.1 and 0.25, made for a stamp that moves) when we make video-responsive configs again.
  - Cluster: the default stays 5. Most configs raise it to 8 so that a centroid does not flicker when it moves too far too quickly.

- **A solo musician playing a duo** (owner, 29 October: "it does feel like we're about to extend marksynth into an interesting new direction"). With the looper, one player is both voices, and her other voice is a figure she placed on the wall herself. The musician owns time (what is looped, and for how long); the artist keeps space (the pads and groups). It answers the September note that a loop which persists after the player stops is something she can join, contradict or let die.
- **A prescribed arc: smooth, then scratchy, then smooth** (owner, 30 October). A performance gets a direction agreed in advance, for example starting smooth, going scratchy and coming back to smooth. The visuals are programmed around that arc, and then it is performed: the musicians play the arc and the artist plays the pads along it.
  - It fits the September ruling on musical form: form is a layer the artist plays on pads, and nothing in the mod network presses a pad. The arc is a score that the people on stage follow.
  - Smooth and scratchy are timbre, which the analysis already measures (spectral flatness and crest, zero crossings). The pads of each section could be tuned to that section's register, so the picture still answers a scratchy passage inside a smooth section.
  - Open questions: is the arc set per performance or per grid; does it live in the grid as an ordered run of pages or quadrants; and do the musicians see where they are in it, for example on the iPad?
- **The artist takes the lead: injecting a memory into a voice** (owner, 31 October: "the idea is to inject some marks (a past fingerprint) that the musicians can respond to so that i can take the lead whereas up to now the visuals have always followed (been derived from) the audio. this is a missing piece that is probably a major piece of thinking and implementation."). During a performance the artist plays a memory into a voice, possibly muting that live voice while it plays, and the musicians answer it. The memory comes from a past performance, or from the live performance as it happens.
  - [x] ~~**What a memory is:** the simplest is a stretch of a past take's audio, played into a voice's lane so the world draws it as that voice. Takes keep each lane's raw audio, so every past performance is already a library. A harder kind is the marks themselves (the mod events, or a past drawing), which would replay a fingerprint exactly, whatever the world's state.~~
  - [ ] **The live case may be practical:** in place of catching a moment as it happens, a rolling buffer keeps the last minutes of each voice all the time, and the artist picks a stretch afterwards ("the phrase 30 seconds ago"). This is the looper's buffer, written all the time, as the delay-line item proposes.
  - [x] ~~**Muting the live voice:** the lane takes the memory in place of the live input for as long as it plays, then hands back, with a short crossfade so the gate and the followers do not jump.~~
  - [ ] **What exists:** the looper (one buffer into a lane), the grid of saved loops on the backlog (fire a stored sample from the GUI or the iPad), the take WAVs, and the memory bank. Checked 13 November: five worlds now return its still crops of the composite as collage shards when a voice's agency fires, so it is in use, on the music's cue and with a slot chosen by dice, not on the artist's cue. Built since 31 October and useful here: the take replay made for the calibration work (a take's audio and its pad presses played back through the app, pads within 0.4 s of the night), and take markers (Shift-K or /take/mark) to flag a moment worth keeping.
  - [x] ~~An injected memory may be the saved-loop grid with a choice of lane and a mute, so design them together.~~
  - [ ] **It fits the two-way loop:** the musicians already answer the visuals; this gives the artist a way to start a phrase. The September ruling that form is a layer the artist plays on pads still holds: the memory is another thing the artist plays.
  - [x] ~~**Open questions:** audio or marks; which voice it enters, or a lane of its own; whether the musicians hear the memory or only see it; how a take records the injection so it replays exactly.~~
  - [x] ~~**Direction so far (owner, 31 October):** the marks themselves, kept as pixels from an offline re-render of a past take (motion-replay with the take's audio and annotation log), "the most faithful version". A fingerprint lasts seconds. Only the mark-making mods are kept (SoftCircle, Stroke, Path, PointSpray, SandLine, DividedArea), never the simulations, and a fingerprint draws into the current grid's carriers, whose fluid and fades then take it over.~~
  - [x] ~~**The fingerprint file:** each frame holds only the ink laid that frame (the mark mods rendered onto a layer cleared every frame; DividedArea, which redraws its whole structure, as the difference between frames, so each new line lands once), cropped to the box around the ink, with its offset and time. A few seconds should be tens to a few hundred MB at full 3600 px, to be measured.~~
  - [x] ~~**Playing it:** with seconds-long clips and 64 GB of unified memory, a fingerprint loads whole into GPU textures before it plays, so nothing streams during the show. A memory player mod stamps the frame for the current time (by time, so a slow frame does not slow it) into its target carrier, with opacity, speed, position and size. Ink must arrive in the carrier's alpha convention (straight or premultiplied).~~
  - [x] ~~**Placing and sizing a gesture (owner, 31 October):** "i'd take a particular gesture as a fingerprint and use it at a different size. so perhaps the ui has a (possibly fairly crude) way to size and position a new fingerprint deposit." A first UI: drag a box on the GUI's canvas preview, or an XY pad and a size fader on the iPad, defaulting to where the gesture was. Capture picks the take, the start and end, the voice or mods, and optionally a box round the gesture.~~
  - [ ] **Bigger can mean two things:** magnified, where the brush grows with the gesture (pixels scaled up; capture at a larger layer size so it stays sharp, checking any width set in pixels), or the same gesture traced larger with the brush unchanged, which needs the mark mods' input points replayed, not pixels. Decide which before the build.
  - [x] ~~**First version (owner, 31 October):** "we might limit the first version to actual size or smaller." Shrinking pixels keeps them sharp, so the first version needs no larger capture and no point replay. Recorded only for now: "let's not do any further work on this right now. i think we have enough direction to understand the problem."~~
  - [x] ~~**First spike:** capture one fingerprint of a few seconds of SoftCircle or SandLine from the 31 October baroque-duo-1 take, measure its size, and play it at another size into a carrier of another world.~~
  - [x] ~~**Rulings, 13 November (owner):** nothing is muted, "we're adding marks not audio". Calibration is not a question for the replay, because pixels are replayed. Colours and alpha come from the fingerprint's pixels.~~
  - [ ] The live case, and where fingerprints live and how they are fired, "need a little more design".
  - [x] ~~**What a fingerprint captures (13 November):** each frame, the ink that the chosen mods hand to their layer, before the layer's fluid, smear or fade acts on it. The capture draws those mods onto a layer cleared every frame.~~
  - [x] ~~**ParticleSet is in scope (owner, 13 November: "let's bring that in scope!"; checked in the code the same day):** its simulation lives in the mod and reads no layer, and each frame it draws its whole live population afresh, so its ink is captured like any other mark. Its blend (Under) composes exactly, so a replay equals the mod drawing live into the current carrier. The web's growth and movement come with the fingerprint. The swirl and the lingering come from the carrier it is played into. Three things follow: a clean bloom starts from an empty set (40 of the 54 sets in the WIP worlds keep a particle 3.6 s at most, so any rest longer than that empties them); the ink of one frame is faint by design, so frames need 16-bit float and not 8-bit; and the ink spreads wider than a circle or a stroke, so the file size must be measured. Fluid, Smear and Fade stay out: they move or fade what is on a layer and add no ink of their own. The October note that put ParticleSet with them was wrong.~~
  - [x] ~~**The unit is a group (owner, 13 November):** a fingerprint is captured from one group of one world over a stretch of a take, and keeps the ink of that group's mark mods, each with the blend it used. One group to a fingerprint. Carving groups are in.~~
  - [ ] **In progress.**
  - [x] ~~**Steps 1 to 5 built, 13 and 14 November.** Step 1, the file and a plain capture (ofxMarkSynth 6ca9f586, f4d36cd2, 68b4e9f1, 408b2a5d, b6d2bdae, bc703fb8, c0fcfdf0): frames are kept as 16 px cells in 8 bits (owner, 13 November: "8 bit colour seems like it should work. 16 bit is useful when fading over a long time but mark-making should be fine with 8 bit. the files look good so far: let's keep going."). A capture leaves the picture whole while it runs. It takes SoftCircle, ParticleSet, SandLine, ParticleField, VoiceDeposit and TextureStamp. DividedArea and Collage are refused, since neither is one blend on one layer. Faint frames are added together until 8 bits can hold them, so a soft mark that swells over a second is kept. Step 2, the player (c750784e, d3bfc4a5, c0fcfdf0, 19096d18): a session names a folder in `fingerprints`, and a fingerprint fired into a layer of the world now playing lays its frames there over the time each covers, with a place, a size of 1 or less and an opacity, several at once. It stops when its world unloads. Fired with no carrier, it lands on its own layer when the world shows it and otherwise on the layer that shows most. Step 3, the desk (c0f757b9, aa3195e4, d9cbeb8c, 09da9535): a Fingerprints section in the Synth window on the Patch tab, with a button and a picture for each fingerprint, the carrier, size, opacity and a square to pick the place in. Pressed in the running app by synthetic clicks. Step 4, the controls (fingerprint2 410d82d, f25eb07, 4805902): the same desk by OSC (`/fingerprint/...`) and a PRINTS tab on the iPad, on the same settings as the GUI. The OSC side answers a test client correctly. The owner tried the desk and the PRINTS tab on 14 November: "this all works very well, on the gui and the ipad". Step 5 (in c750784e): a recording take logs each firing and names it in the status caption, and a replay made from that log fires it again. Two corrections on the way. Marks drawn with the plain alpha blend write their alpha squared, so my first sand line replayed too thin over ink already there (b6d2bdae). And my first answer to a 2 GB wash, leaving faint frames out, emptied a voice's soft marks, so faint frames are now added together (c0fcfdf0). A GL test proves each blend (3776fc33): exact from a capture, within 8 bits from a file, and a frame laid in parts ends at the whole. Test fingerprints in `Fingerprint-Spike-2026-11/fingerprints`: sand-line, touch-line, web-bloom, carve (two erasers, which take ink away), mesh (a particle bloom from duet-1, 816 MB), room-sand and mark-hand (soft marks from duet-1).~~
  - [ ] Limits found: a mod that covers much of the canvas gives a large fingerprint (the mesh, or 664 MB for a faint wash), and ink still under 4 steps of 255 after 2 s is weather and is not kept.
  - [x] ~~To try it: `Fingerprint-Spike-2026-11/try/baroque-duo-1/play-recorded.sh`, then the Patch tab. For the iPad, send `fingerprint2/touchosc/sharksynth.tosc` from the TouchOSC editor first.~~
  - [ ] To capture from a weekend take: `scripts/candidates.py TAKE`, then `scripts/capture.py NAME TAKE GROUP START END`, both in `Fingerprint-Spike-2026-11`. Not checked: sleep and wake with a fingerprint playing, and a TextureStamp capture. **Next step:** the file layout, which decides where fingerprints live. A proposal is with the owner (14 November): a performance is an occasion that holds its rig, its takes and the fingerprints cut from them, the grids stay in the lab, and the 55 grids from before the 17 October break go to an archive. Then step 6, the capture as the owner would use it. Two background pieces of 14 November also wait for the owner. Pictures on the iPad: TouchOSC, to 1.5.4 of 2 November, has no image control and no drawing, so a fingerprint can show there as a one-colour silhouette in block characters, and real pictures need a browser surface.
  - [x] ~~The playing surface of the GUI: a proposal for a Perform tab that fills the Controls window, with the node editor on a tab of its own (ofxMarkSynth 51e274b4, docs/dev/perform-surface-design.md and gui-inventory.md; wireframes at https://claude.ai/artifact/7eEtFrdE2tbqc1aH6q6yWz). The owner commented on the page the same day ("definitely on the right track"): the pads zoomed to the playing world stay, two layouts to flip between (with the output and without), the keys in a popup, the notebook as a drawer, and a tab still missing for finding fingerprints in the video of a take. The page is being revised from the comments.~~
  - [ ] Open Stage Control was assessed as the way to real pictures on the iPad: about 5 to 6 days for a like-for-like port after a spike of 1 day (fingerprint2 816a705, touchosc/open-stage-control-assessment.md).
  - [x] ~~A finder of empty saved images is built (ofxMarkSynth 97a4aecd, scripts/find\_empty\_images.py): of 1,085 saved images, 28 are flat and 49 more are nearly empty (all 77 moved to the Trash on the owner's word). The owner then said to build the new GUI (14 November: "let's implement please, including the fingerprint capture surface"). Built so far: the GUI's own fonts with 44 named symbols (ofxMarkSynth afc44206), the Perform tab's shell with the NOW bar live (30e2259d), the tab row with the state of the show on every tab and a Log tab (7ca309fc), and the node editor packing a generated layout by the real size of each node (76fb2888). The node editor also folds the unwired parameters of a node under one line (ab49ec11). The Perform tab is now wired to the engine and was played in a test copy of the app: every region reads live data and its presses act (ofxMarkSynth 3ed78e76 and dd010833, fingerprint2 fc7f354).~~
  - [ ] Two findings for the owner: a letter key only answers with Shift, and Esc quits the app at once (the keys popup now says both).
  - [x] ~~Not built yet on Perform: the notebook drawer (NOTEBOOK and the N key show the Studio tab) and Patch with the column as a drawer. One window on one screen is a host flag, --one-window (fingerprint2 bb3d8c4), not the default. The Takes tab is built as a first version (ofxMarkSynth de076ef5, e5f5792d, e6edef78; fingerprint2 a314f2e): it lists the takes of the session, plays the muxed video of one against its pads, its notes and a lane for each group, and CAPTURE cuts a stretch of a lane as a fingerprint through a job that plays the take again in a second copy of the app. A real capture from the tab worked (8.1 s of one group, 32 s). A plain launch now opens on Perform.~~
  - [ ] Limits: a capture plays the take from its start at real speed, the lanes come from the grid as it is today, and nothing of the two tabs was tried on a live rig or with a controller attached.
  - [x] ~~The owner then ruled (14 November): Cmd-Q quits the app and Esc does not (fingerprint2 2975072; the keys popup closes on Esc again, ofxMarkSynth 7d23a33a), and the notebook goes over the right column or floats, so it is a floating window that opens over the right column on the N key and can be dragged and resized (ofxMarkSynth 60d02fc4). The Output window is untouched by all of this: it always exists, and on two screens it fills the audience's screen whatever tab shows. The Studio tab's pads are now drawn with the Perform view, at full height on the left of the tab, from one shared reading of the engine (ofxMarkSynth e8c9d851); a click still plays a pad at once there. The playing world is now named from its Home pad on any page (3cab4183). The owner then made the look of Perform the standard for the GUI (14 November: "perform looks great at the moment so that's our new standard") and asked for Studio in it fully: the whole Studio tab is now drawn in that look, its pads are played by a hold exactly as on Perform, and it has no docked log (ofxMarkSynth 02fb6b3e the form kit, c7c241cc the tab; section 17 of perform-surface-design.md says how a tab takes the look). On 15 November the owner asked for one colour scheme, the last log line on the tabs and one way of working on every tab ("it's time to make everything work the same way"). All 7 tabs now have the look of Perform, on one theme and one shell: Log, Live Calibration, Offline Calibration and Patch joined Perform, Takes and Studio (ofxMarkSynth 8e7803ef to f23b8b82, fingerprint2 af7fed3 to b5e15f1). The colour scheme is section 18 of perform-surface-design.md, with a sheet at docs/dev/gui-colour-scheme.png: amber is yours and next, green is live and well, red is wrong or hot, white is an event or a value that the pad or the instrument set, a fader is grey, each input has one colour on every tab, and a calibration has slate for the room and cyan for the music. The last log line is at the foot of every tab but Perform and Log, and a click on it opens the Log tab. Patch is the node editor at full width with a drawer on the D key: the pads, MIX and RESPONSE as Perform draws them, then a region for each control of the old column. A choice in its tool row shows one chain of the world alone, in columns (46458fc0). INPUTS on Perform marks each input's calibrated range (ad83c55d). A launch can open on a tab and press it with nobody at the Mac: --tab with named steps and the steps of a made-up pointer (280b6b32, dd04c769). ~~
  - [ ] ~~With the screen locked that pointer pressed controls on all 7 tabs in the app, and each did its job~~; typing in a field, a save and a capture were not tried.
  - [x] ~~The owner answered the same day. The scheme stands ("the scheme looks great"). ~~
  - [ ] ~~The Launch Control lights in the 2 greys of the faders (fingerprint2 9dfc3d8,~~ not seen on the device yet).
  - [x] ~~And Studio is the Perform tab with the notebook showing: the Studio tab is gone, the row has 6 tabs, a studio launch opens Perform with the notebook, and on one screen the app has one window, with --two-windows for the split of before (ofxMarkSynth 3603a879 and bd9537a1, fingerprint2 8f073d4).~~
  - [ ] Still open on the GUI: NOW does not name the cue of a guided audition, and the greys of the device wait for a look.
- **The artist draws: a point stream from the mouse or the iPad** (owner, 13 November: "one addition for the future (not for now) is to think about having a point stream from mouse or ipad that feeds into a mod to provide an even more direct route for me to 'take the initiative'"). Where a fingerprint plays marks that were made before, this would make marks now: the artist's pointer becomes a source of points, as a voice's playing is, and feeds a mark mod. Not designed and not started. To think about when its turn comes: which mod or group the points feed and how that is chosen in each world; what stands in for loudness and pitch (pressure, speed); whether it draws beside a voice or in place of one; how a take records the stream so it replays.
- **The visuals stop before the music** (owner, 3 November, from the take notes). At 2:50 and at the end of baroque-duo-1 `11-01 10-39-07` the visuals stop before the music: "We should do more of that." Stilling the visuals with the music needs everyone to know what is happening, which ties in with the prescribed arc above.
- **Give a quieter voice a platform** (owner, 30 October take notes): fade down a dominant voice so a quieter one can show. See the to-do item on telling the voices apart.
- **Soft circles from a fine structure?** (owner, take notes). Plain lines and circles in a flat carrier look crude, while Particle Sets drawn into a moving carrier add "a lovely complexity". Should soft circles be made from a fine structure too?
- **Harmonics and the whistle share a palette** (owner, take notes). Both bring out the distinctive red and yellow, as maybe the piccolo did: probably because high, pure tones land in the same part of the colour map (not checked). Worth knowing when choosing a world for a high instrument.

## Done

| Item | Closed | How |
| --- | --- | --- |
| ☑ ~~Looper: merge solo-looper after the practice weekend~~ | ☑ ~~29 October~~ | ☑ ~~Owner: "merge and push the looper as it stands. it works well." Fast-forwarded into main or master in all ten repos and pushed (ofxMarkSynth e76417e0, fingerprint2 dabba27); the branch is deleted.~~ |
| ☑ ~~Annotate each take: an event log, captions and chapters~~ | ☑ ~~30 October~~ | ☑ ~~Owner: "let's build it please." Built and pushed for the 31 October session (ofxMarkSynth c0c49245, fingerprint2 9154957). Chapters for each world, pad and scene, and markers (Shift-K or OSC /take/mark); a status caption for the looper, intent, LiveAgency and accents. Desk-tested on baroque-duo-1.~~ |

### Annotate each take: an event log, captions and chapters

- [x] ~~Owner, 30 October: "yes let's add that for sure" and "it would be very useful to have annotated videos for tomorrow's session." The app writes a small log of timed events beside each take, and the mux step builds two tracks from it into the muxed MP4: a text track (captions QuickTime and VLC can show) and chapters for world changes.~~

* [x] ~~**Events:** each pad that lands (page, pad, its name), each world change, the looper's states (recording, looping, stopped), and a marker you drop by hand, for example when a note does not draw.~~
* [x] ~~**Clock:** time from the start of the take, so events line up with the recorded audio.~~
* [x] ~~**It serves three items above:** the pads played in practice (cutting back), the looper's press log, and finding soft-note passages.~~

- [x] ~~**Built 30 October** (see Done). Chapters: each world change and each pad or scene that lands, named like "Toccata / Treacle", and each marker. Captions: one status line, for example "Loop: looping 4.1 s | Intent: Agitated 0.6 | Agency 0.80", plus "Accent Agency1" for a second when an accent fires. The marker is Shift-K on the Mac or OSC `/take/mark`;~~

an iPad button for it is still to add.
