# TouchOSC iPad control surface

`sharksynth.tosc` is the iPad control surface for driving MarkSynth over OSC,
alongside the MIDI controllers and the GUI. It pairs with
[`../src/OscController.h`](../src/OscController.h) /
[`.cpp`](../src/OscController.cpp).

Open it in **TouchOSC** (Hexler, the modern `.tosc` app) on the iPad. The file is
a single zlib-compressed XML document.

**To change it, run the generator — do not hand-edit.**
[`build_layout.py`](build_layout.py) decompresses the layout, edits the XML in
place and re-emits a valid `.tosc`, so every hand-tuned position, colour and hue
survives byte-for-byte. [`SCHEMA.md`](SCHEMA.md) documents the format it works
on. The editor is still the right place for genuinely visual work, but anything
mechanical — a new row of pads, a script branch — belongs in the tool, committed,
so the next pass does not start from scratch.

```sh
./build_layout.py roundtrip     # prove decompress -> recompress is byte-identical
./build_layout.py apply         # apply every mutation (idempotent)
./build_layout.py apply --dry-run   # ...and show the diff without writing
./build_layout.py inventory     # every widget: type / path / frame / OSC binding
./build_layout.py test          # run the layout's own Lua against a stub TouchOSC
./build_layout.py preview gesturesTab   # an SVG picture of one page: frames, kinds, text
```

Then re-send the layout to the iPad from the TouchOSC editor (see **Picking up a
new build** below).

## Connection (set in TouchOSC → Connections → OSC, slot 1)

- Protocol **UDP**
- **Host** = the Mac's LAN IP
- **Send Port `8000`** (iPad → Mac; `OscController` listens here)
- **Receive Port `9000`** (Mac → iPad; `OscController` echoes state here)

Every widget message sends/receives on **all connections** (the "∞" option), so
you can map several — e.g. **connection 0 = home Wi-Fi, connection 1 = travel
router** — and the surface uses whichever is live, no per-venue reconfiguring.
Unreachable connections just fail silently.

Both devices on the same Wi-Fi/LAN. The app needs the
`com.apple.security.network.{server,client}` entitlements (already set) **and**
macOS **Local Network** permission granted to the app (System Settings → Privacy
& Security → Local Network) — required for the Mac→iPad feedback direction. A
Developer-ID-signed build (Debug or Release) keeps that grant across rebuilds.

## Address map

All control values are normalised **0..1** on the wire; `OscController` scales
them to each parameter's real range (and back), exactly like the MIDI
controllers. Every interactive widget is **Send + Receive**, feedback off.

| Address | Dir | Target |
|---|---|---|
| `/layer/<i>/alpha` | ⇄ | layer `i` composite alpha (`i` = 0..6) |
| `/layer/<i>/pause` | ⇄ | layer `i` pause toggle |
| `/layer/<i>/name` | ← | layer `i` name (relabels the strip) |
| `/layer/<i>/active` | ← | 0 hides / 1 shows strip `i` (config-defined layers) |
| `/layer/<i>/state` | ← | int 0..7 — strip `i`'s **R/M/S lamps** (see Strip state) |
| `/master/alpha` | ⇄ | master composite alpha |
| `/intent/<i>` | ⇄ | intent pole `i` (0..6 = Dense, Sparse, Still, Agitated, Persistent, Ephemeral, Chaotic) |
| `/intent/impacts` | ← | ONE msg, 7 int32 in fader order: −1 unmeasured, 0 below-noise, 1/2/3 moderate/solid/strong. The root script rides pole-fader brightness on it |
| `/intent/strength` | ⇄ | master intent strength |
| `/synth/agency` | ⇄ | `LiveAgency` (the address keeps its old name for layout compatibility) |
| `/synth/audiogain` | ⇄ | `AudioResp` |
| `/synth/motiongain` | ⇄ | `VideoResp` |
| `/agency/level` | ← | overall agency level (read-only meter) |
| `/agency/<i>/budget` | ← | controller `i` charge-to-fire = budget ÷ threshold (read-only) |
| `/agency/<i>/armed` | ← | controller `i` armed (budget ≥ threshold; lights the fire-line) |
| `/agency/<i>/name` | ← | controller `i` name, "Agency" dropped wherever it sits and the rest spaced: `RoomAgencyOmni` → `Room Omni`, `Agency1` → `Agency 1` |
| `/agency/<i>/active` | ← | 0 hides / 1 shows controller slot `i` |
| `/agency/<i>/force` | → | force-trigger controller `i` (momentary) |
| `/grid/press` | → | finger down on set cell `x y` (no set → ignored) |
| `/grid/release` | → | finger up on set cell `x y`: held 400 ms applies the cell (Config / Snapshot / Scene), a shorter press only shows its preview in the GUI. A layout without this message applies every tap after 400 ms |
| `/grid/page` | → | switch to 1-based page (the page row's highlight now rides `/grid/pages`) |
| `/grid/home` | → | load the set's designated home config |
| `/grid/cells` | ← | ONE msg, 64 `0xRRGGBB` int32 (row-major `y`=0..7, `x`=0..7): the cell's authored colour, **undimmed**; 0 = no pad |
| `/grid/state` | ← | ONE msg, 64 int32: `0` empty · `1` in the current quadrant · `2` another quadrant · `3` unavailable (foreign family, or waiting for memory) · `+8` the active pad · `+16` the active pad whose pose has since moved |
| `/grid/labels` | ← | ONE msg, 64 strings: each pad's name (scene name, cell label, world, config; `Snap N`), ASCII, at most two lines joined by `\n` |
| `/grid/quadrants` | ← | int current quadrant (`0` NW `1` NE `2` SW `3` SE, `-1` none), then the 4 quadrant names (the home pad's `world`) |
| `/grid/now` | ← | one line: quadrant · pad · page |
| `/grid/pages` | ← | int page count, int 1-based current page, then one name per page (up to 16) |
| `/mix/heading` | ← | `GROUPS`, whatever the strips ride |
| `/input/<i>/gain` | ⇄ | audio source `i`'s analysis-path trim; 0..1 = −12..+12 dB, live, not saved. A looper lane has no slot: it takes the trim of the lane it loops. The inputs of a swap group (session `swapGroup`) move together |
| `/input/<i>/reset` | → | trim back to the `inputGainDb` of the rig, or of the session file (momentary) |
| `/input/<i>/name` `/db` `/active` | ← | source id, `+1.5 dB` readout, 0 hides / 1 shows slot `i` (`i` = 0..3) |
| `/input/<i>/level` | ← | post-trim analysis RMS ÷ 0.4 (what the mods hear), streamed at 5 Hz |
| `/calibrate/press` | → | one string: press a step of Live Calibration by name, and show that tab. `levels`, `audio`, `dancer`, `check` show a stage. `room` starts the room capture; `music` starts the music capture, and stops it while it runs; `stop` stops a capture; `gains` sets the gains the rows ask for; `save` saves; `details` opens what is under the rows. No control sends it yet |
| `/take/mark` | → | drop a marker in the take being recorded: a chapter in the muxed video named for the pad playing (momentary; the Mac's Shift-K does the same). No control sends it yet |
| `/loop/record` | → | the record button: LOOP starts a loop, STOP LOOP closes it and plays it, NEW LOOP replaces it (momentary; the session's `loopOf` lane) |
| `/loop/stop` | → | the play button: STOP silences the loop, PLAY plays it from its top; nothing while empty or recording (momentary) |
| `/loop/level` | ⇄ | the loop's level in the musician's monitor |
| `/loop/active` | ← | 1 when the session has a looper lane |
| `/loop/state` | ← | int 0 empty, 1 recording, 2 looping, 3 stopped, streamed at 5 Hz |
| `/loop/length` `/loop/pos` | ← | `12.3 s`; playhead 0..1 (while recording, of the 60 s maximum), streamed at 5 Hz |
| `/gesture/<i>/fire` | → | fire the gesture in slot `i` (0..11) with the settings of the desk (momentary) |
| `/gesture/stop` | → | stop the gestures that play (momentary). The ink on the carrier stays |
| `/gesture/size` `/gesture/opacity` | ⇄ | the size (0..1 = the least size..its own size) and the strength of the ink |
| `/gesture/carrier` | → | one int: `0` AUTO, `k` the `k`-th drawn layer of the world that plays |
| `/gesture/place` | → | one int: a cell of the 5 × 5 square over the canvas, row-major from the top left. Two floats in place of the int are `x` and `y` as fractions of the canvas |
| `/gesture/asdrawn` | → | back to the place where the marks were made (momentary) |
| `/gesture/<i>/active` `/name` `/length` | ← | 0 hides / 1 shows slot `i`, its name, `6.9 s`. `8.0 s erases` is a gesture that takes ink away |
| `/gesture/<i>/playing` | ← | how far through it is, 0..1, sent at 5 Hz when it changes; 0 when it does not play |
| `/gesture/carriers` | ← | ONE msg: int chosen (`0` AUTO), then 8 names (`AUTO` first, empty for no layer, two lines joined by `\n`), then 8 int32 (`0` no layer, `1` shows, `2` hidden). Sent when it changes |
| `/gesture/place` | ← | int: the cell chosen, `-1` for where it was drawn. Sent when it changes |
| `/gesture/status` | ← | one line: `3 LOADED`, `2 PLAYING`, `ASLEEP: A PRESS WAITS FOR THE WAKE` or `NO GESTURES IN THIS SESSION` |

Until 22 December 2026 the engine called a gesture a fingerprint: this tab was PRINTS and its addresses
began with `/fingerprint/`. The app answers the `/gesture/` addresses alone. After an update of the app, load
this folder's `sharksynth.tosc` on the iPad again, or the tab's buttons do nothing.
| `/sync` | → | heartbeat / discovery (see below) |

> **Eighth row — fixed.** The host has always sent all **64** grid cells (`y`=0..7,
> since the meta row was retired and row 7 became a cell row), but the layout
> carried only 56 `cell_<x>_<y>` buttons (`y`=0..6) and clamped its script to 56,
> so the bottom row of set pads was neither shown nor pressable. `build_layout.py`
> now adds `cell_0_7..cell_7_7` — cloned from row 6, so identical in size, colour
> and styling — and lifts the clamp to 64. Row 7 did not fit under the page
> buttons, so the page row, its labels and `HOME` moved down one row pitch (56 px)
> and the canvas grew 1370 → 1426; no existing cell moved. See
> [`SCHEMA.md`](SCHEMA.md) § "Grid geometry, and why the canvas grew".
>
> That last 4 % is what prompted the page split (see **Layout** below), which
> took the canvas back down to 924. The row and the reflow are unchanged; only
> `gridTab`'s position in the document moved.

The `/grid/*` addresses drive the **SET** band (see Layout). They are live only
while the Synth has a set loaded (`session-config.json` `setName`); with no set
the pads/GUI/iPad keep their `buttonGrid` behaviour. Cell colours (including the
memory-dependent 25% dim) are computed host-side and pushed as `/grid/cells`;
the layout's root script recolours each `cell_<x>_<y>` button by name.

## Strip state (R/M/S) — the same three facts as the Korg

The nanoKONTROL2 tells the performer three things per strip: R (the strip exists),
S Showing (its alpha is above zero) and M Marking (it runs, not paused). The desktop
GUI shows S and M as two pips under each group fader; this layout shows them as the
colour of each strip's pause button and name. Neither draws a strip that does not
exist, so R would always be lit there. The int below carries PARKED, the inverse of M.

| Lamp | Lit when |
|---|---|
| **R** | a strip exists here |
| **M** | the chain is **PARKED** (paused) |
| **S** | the chain is **AUDIBLE** (its alpha is above zero) |

The state that matters most is the one with **only R lit** on the Korg, both pips
dark on screen — *armed and waiting*:
running, but silent. That is what the crossover gesture is aiming at, and it must
not look like either "playing" or "parked".

`/layer/<i>/state` carries all three as one int, bit-packed exactly as the Korg
lights them:

Bits: `1` = R exists · `2` = M parked · `4` = S audible. So the values a surface
actually sees are:

| Value | Reads as |
|---|---|
| `0` | no strip here |
| `1` | **armed and waiting** — running, silent |
| `5` | playing |
| `3` | parked |
| `7` | parked, picture still held on screen |

Unlike `/layer/<i>/alpha` and `/layer/<i>/pause` — which only travel on the three
full-state pushes, so they can be up to ~2 s stale and are suppressed entirely
while you are touching the surface — `state` is **delta-tracked and pushed the
instant it changes**. That is safe here precisely because no interactive widget
binds it: it can never fight a finger on a fader. It uses the Korg's own
audibility threshold (`NanoKontrol2Controller::kAudibleAlphaEpsilon`), so the
iPad and the hardware cannot disagree about where audible begins.

### What the layout does with it — shipped

**This is live in `sharksynth.tosc`; there is nothing to paste.** No new widget
was needed: every `layer<i>` group already carries a `pause` button and a `name`
label, and the root script already proved Lua can set `.color` on a button and
`.textColor` on a label. `build_layout.py`'s `state-lamps` mutation splices this
branch into the root group's `onReceiveOSC`, immediately after the existing
`/agency/<n>/active` branch:

```lua
  local s = path:match('^/layer/(%d+)/state$')
  if s then
    local args = message[2]
    local state = (#args >= 1) and args[1].value or 0
    local exists  = state % 2 == 1
    local parked  = math.floor(state / 2) % 2 == 1
    local audible = math.floor(state / 4) % 2 == 1
    local strip = self.children['layer' .. s]
    if strip and exists then
      local c
      if parked then      c = Color(1.00, 0.69, 0.19, 1.0)   -- amber: PARKED
      elseif audible then c = Color(0.36, 0.82, 0.44, 1.0)   -- green: playing
      else                c = Color(0.34, 0.36, 0.42, 1.0)   -- dim: armed and waiting
      end
      if strip.children.pause then strip.children.pause.color = c end
      if strip.children.name then strip.children.name.textColor = c end
    end
    return true
  end
```

`return true` is correct here — nothing else receives this address, so consuming
it cannot starve a widget. (The `/layer/<i>/alpha` and `/layer/<i>/pause`
messages have no script branch at all; they reach their fader and button through
the script's final `return false`, which is why that must stay last.)

Two things to keep in mind if you ever touch it:

- **Reach the widgets through the strip group, never `findByName`.** `fader`,
  `pause` and `name` each occur seven times (and `name` again in the four
  `agency<i>` groups), so `self:findByName('pause', true)` is ambiguous.
  `self.children['layer'..s].children.pause` is not. `build_layout.py check`
  fails on any *new* duplicate name for this reason.
- The `layer<i>` **group itself is not usable as a lamp**: it is authored with
  `background = 0` and `color.a = 0`, so setting its `.color` paints nothing.
  Strip existence stays where it already is — `/layer/<i>/active` drives the
  group's `.visible`.

State `0` (no strip here) deliberately leaves the colours alone: the same config
load that reports `0` also sends `/layer/<i>/active 0`, which hides the strip
outright.

## Picking up a new build

`build_layout.py` writes the `.tosc` in this repo; it cannot reach the iPad. To
pick up a change:

1. Open `touchosc/sharksynth.tosc` in the **TouchOSC editor** on the Mac.
2. **Send** it to the iPad over the network (or AirDrop / re-import the file).
3. On the iPad, leave edit mode and reconnect — the surface pings `/sync` on
   load, so the Mac pushes full state within a second or two. The host must be
   a build with the matching `OscController` (the v3 surface needs
   `/grid/state`, `/grid/labels`, `/grid/pages` and the `/input/*` addresses).

The previous file is always recoverable from git (`git checkout
touchosc/sharksynth.tosc`), so no backup copies are kept alongside it.

## Sync behaviour (surface Lua + `OscController`)

- **Heartbeat / discovery:** the surface pings `/sync` on connect and every
  ~2 s thereafter, so the Mac learns — and relearns, after an app restart or an
  iPad IP change — the surface's address. The Mac treats `/sync` as keepalive
  only: it pushes state on **first contact** and on **config load**, never on
  the heartbeat itself, so the heartbeat can't fight live edits.
- **The IPAD lamp:** the lamp in the GUI is lit while the surface sends. With no
  message from the surface for 5 s (`OscController::kSurfaceSilenceMs`), the lamp
  goes out and the log says so. The next message lights it again.
- **Slow state sync:** beyond those pushes, `OscController` re-pushes the full
  control state every ~2 s **while the surface is idle** (no control message for
  ~1.5 s), so parameter moves from the desktop GUI or a MIDI controller reach
  the surface. The idle gate keeps it from yanking a fader you're mid-drag on,
  and doubles as a robustness backstop if a first-contact push is ever missed.
- **Agency meters:** each controller meter shows **charge-to-fire** (budget ÷
  its trigger threshold), so near-the-top = about to fire and full = armed; the
  amber bar at the top of the meter is the trigger line and lights when armed.
  `Force` triggers immediately regardless of budget.
- **Inactive layers / agency slots:** `OscController` sends `/layer/<i>/active`
  (all 7 strips) and `/agency/<i>/active` (all 4 slots) on every config load;
  the surface **hides** the ones a config doesn't define.
- **Strip state:** `/layer/<i>/state` is the exception to the slow sync — it is
  delta-tracked per frame and pushed the moment a strip parks, un-parks, or
  crosses the audibility threshold, however that change was made (iPad, GUI,
  nanoKONTROL2, a scene press). See **Strip state** above.

## Layout — three tabs: SET / MIX / LIVE

Portrait canvas (640 × 924): four full-height pages sharing the 640 × 840 rect
at the top, and a tab row underneath. SET is the page on load. (The heading
predates LOOP and GESTURES, the fourth and fifth tabs.)

| Tab | Group | Holds |
|---|---|---|
| **SET** | `gridTab` | the "now" line (quadrant · pad · page) · the 8×8 set as **four framed 4×4 quadrants**, each captioned with its home pad's world, the current one framed bright · 64 named pads · a white ring on the active pad · 16 quiet page buttons in two rows, named · `HOME` outlined |
| **MIX** | `ctlTab` | **GROUPS** — 7 strips with two-line names, taller faders, pause/R-M-S lamp, master at right · **INTENT** — 7 poles + strength |
| **LIVE** | `liveTab` | **RESPONSE** — agency / audio / motion · **INPUTS** — a trim fader, level meter, dB readout and RESET per audio source (4 slots) · **AGENCY** — overall level and 8 controller slots, each a charge meter, fire line and a big FORCE pad |
| **LOOP** | `loopTab` | for a solo musician on a duo grid: a state lamp, the loop's length, a position bar, a big record button (**LOOP** / **STOP LOOP** / **NEW LOOP**), a play button (**STOP** / **PLAY**, grey when there is nothing to play), her monitor level and three one-line hints. Each caption says what a press does now. It needs a session with a `loopOf` lane; otherwise the lamp reads NO LOOPER IN THIS SESSION |
| **GESTURES** | `gesturesTab` | the gesture desk (ofxMarkSynth `docs/dev/gestures.md`): a status line, 12 gesture slots (a fire button with the name and the length on it, and a progress bar), the carrier row (**AUTO** and up to 7 drawn layers; the chosen one bright, a hidden layer amber), a 5 × 5 square to pick the place on the canvas with a ring on the chosen cell, **WHERE IT WAS DRAWN**, a size fader, an opacity fader and **STOP ALL**. The settings are the same settings as the `Gestures` section of the GUI. It needs a session with a `gestures` folder |

**Why the pads look the way they do.** A momentary TouchOSC button paints its
colour only while pressed, and the host used to send pads pre-dimmed for the
APC's LEDs (0.55 at rest, 0.30 for a foreign family) — together, near-black. Now
each pad's colour lives on a `sw_<x>_<y>` LABEL behind the `cell_<x>_<y>` button
(a label paints its colour solidly, with the pad's name on it), the button is a
transparent touch target that flashes white, and the host sends colours
undimmed plus a tier in `/grid/state`. The surface decides the look: pads in the
current quadrant as authored, other quadrants greyed and darker but readable,
unavailable pads dark. The APC keeps its own LED tiers.

**Why three tabs.** The configs in the five current performances need up to 6
group strips (fits 7), up to **8** agency controllers (the old surface had 4
slots, filled alphabetically, so baroque `world-ne`'s Trio controllers were
unreachable) and up to **5** set pages (the old row had 4). Moving agency and
the response faders to LIVE gives MIX the room for taller faders and two-line
names, and gives the per-source trims a home.

**How the switch works** is unchanged: ordinary groups with exactly one
`visible`, switched by the root script, which polls the `tab_<n>` buttons in
`update()`. [`SCHEMA.md` § Pages](SCHEMA.md) has the format evidence.

### What to check on the iPad after sending this

The Mac can check the structure (`./build_layout.py apply`'s checks) and run the
real script against a stub (`./build_layout.py test`, 128 checks), but these are
TouchOSC rendering behaviours nothing here can prove:

1. **Pads show their colour at rest**, with their name on them. If they are
   black, labels are not painting `background` and the swatch idea needs another
   widget. If a white veil covers them, the button's `background = 0` is not
   suppressing its idle fill.
2. **A pad flashes when pressed** and the white ring jumps to it. No flash is
   acceptable (the ring confirms the press); no ring means `frame` is not
   settable from Lua.
3. **Two-line names break onto two lines** (group strips, pads). If a literal
   `\n` or one long clipped line shows, labels do not honour newlines and the
   host's wrapping needs another approach.
4. **The current quadrant's frame is bright**, the others dim, and the frames are
   full outlines (`outlineStyle 0`) rather than corner brackets.
5. **LIVE**: trims move the source's level meter and dB readout, RESET snaps the
   fader back, FORCE fires.
6. **The pages underneath are deaf**, as before: on SET, press where a MIX fader
   would be; nothing should move.
7. **LOOP** (with a loop rig: a rig with an input that has `loopOf`, such as
   `--rig motu-loop-a`): the lamp turns red on LOOP and green on
   STOP LOOP, the captions change with it, the bar runs, STOP turns it amber,
   and the level fader changes what the headphones play.
8. **GESTURES** (with a launch that has gestures in its `gestures` folder):
   - Each loaded gesture shows one button with its name and its length.
     The other slots are hidden.
   - A press of a button plays the gesture. The bar at the left of the
     button rises while it plays.
   - The carrier row shows AUTO and the drawn layers of the world. A press
     makes that button bright. A hidden layer has an amber name.
   - A press of a cell of the square puts the ring on that cell. WHERE IT WAS
     DRAWN removes the ring.
   - The names sit on their buttons and a press goes through the name to the
     button.

## Alternative iPad surfaces and image support

[`open-stage-control-assessment.md`](open-stage-control-assessment.md) is an assessment of a
swap to Open Stage Control, written on 14 November 2026. It maps each message, tab and script
function of this layout to that tool. Section 11, expanded on 16 November 2026, compares
Lemur, OSC/PILOT v1/v2, Ctrl for iPad, Ctrl Suite, Companion and other iPad options, including
runtime image delivery, maintenance risk and the tests needed before choosing. Nothing in
the assessment is built or tested on an iPad.
