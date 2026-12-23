#!/usr/bin/env python3
"""Programmatic surgery on sharksynth.tosc, the TouchOSC iPad control surface.

The .tosc is a single zlib stream wrapping one XML document (see SCHEMA.md).
It is the owner's live performance surface: positions, colours, the hues matched
to the Novation axis pairs and the /sync handshake are all hand-tuned. So this
tool NEVER regenerates the layout -- it edits the existing XML **as text**,
splicing at exact anchors, so every byte it does not deliberately touch survives
unchanged. ElementTree is used only to parse, validate and inventory; never to
re-serialise the document.

    ./build_layout.py roundtrip           # decompress -> recompress, prove identity
    ./build_layout.py dump -o out.xml     # the decompressed XML
    ./build_layout.py inventory           # widget tree: type / name / frame / OSC
    ./build_layout.py apply               # apply every mutation below (idempotent)
    ./build_layout.py apply --dry-run     # ...and report without writing
    ./build_layout.py diff A B            # structural diff of two .tosc or .xml
    ./build_layout.py test                # run the shipped root Lua (needs `lua`)

Mutations `apply` performs, each idempotent and independently skippable:

  state-lamps   the /layer/<n>/state branch in the root group's Lua, colouring
                each strip's pause button and name label (amber parked / green
                playing / dim armed-and-waiting) from the host's bit-packed int.
  grid-row-7    the eighth row of set cells: cell_<x>_7 for x=0..7, cloned from
                row 6 byte-for-byte with only name, frame.y and the OSC y
                argument changed.
  grid-clamp    the root script's /grid/cells loop, 56 -> 64 cells.
  grid-reflow   makes room for row 7: the page row, its labels and HOME move
                down exactly one row pitch; gridTab and the canvas grow to match.
                Nothing overlaps and no existing cell moves.  See SCHEMA.md
                "Why the canvas grew" for the measurements.
  page-split    the second page: everything above the SET band is wrapped in a
                new `ctlTab` group and gridTab moves up onto the same rect, so
                the two are alternatives rather than a 1426px column.
  page-tabs     the CONTROL / SET tab row beneath both pages, cloned from the
                set-page row with its OSC message disabled.
  page-canvas   shrinks the canvas onto the taller page (1426 -> 924), which is
                the whole point: every widget renders ~1.54x larger.
  page-script   showPage()/pageChild() in the root Lua, the tab poll in
                update(), and the strip/slot lookups rebased through ctlTab.

  v3-pages      (2026-10-02) the three-tab surface, SET / MIX / LIVE: the SET grid
                as four framed quadrants of named swatch pads under transparent
                touch buttons, 16 page buttons and an outlined HOME; MIX with
                taller faders and two-line names; LIVE with the response faders,
                four input trims and eight agency slots.  Supersedes the grid
                and page mutations above, which skip once it is in.
  v3-script     the root Lua for it, replaced whole.
  grid-release  (2026-10-18) a second message on every set pad, /grid/release x y
                when the finger lifts, so the host can hold to change pad as the
                AKAI does: a tap shows the pad's preview, a 400 ms hold applies it.

  gestures-rename (2026-12-22) the engine's fingerprint is a gesture: a layout that
                carries the PRINTS tab takes the gesture names for the tab, its
                widgets and their OSC addresses (/fingerprint/... -> /gesture/...).
                gestures-page and gestures-script build the tab and its root Lua
                under those names.

Everything is recoverable from git -- the .tosc is versioned, so this tool
writes no backup files.  `git checkout touchosc/sharksynth.tosc` undoes it.
"""

from __future__ import annotations

import argparse
import difflib
import os
import re
import shutil
import sys
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_TOSC = HERE / "sharksynth.tosc"

# The layout was first emitted by Python's ElementTree, and every later pass has
# kept its conventions: single-quoted XML declaration + newline, no pretty
# printing, and text escaped for & < > only (apostrophes and quotes left raw).
XML_DECL = "<?xml version='1.0' encoding='UTF-8'?>\n"
# Level 9 reproduces the shipped file byte for byte; see `roundtrip`.
ZLIB_LEVEL = 9


# --------------------------------------------------------------------------- #
# container: zlib in, zlib out
# --------------------------------------------------------------------------- #

def read_xml(path: Path) -> str:
    """Decompressed XML text of a .tosc (a .xml path is passed through)."""
    blob = path.read_bytes()
    if path.suffix == ".xml" or blob.lstrip()[:5] == b"<?xml":
        return blob.decode("utf-8")
    return zlib.decompress(blob).decode("utf-8")


def write_tosc(path: Path, xml: str) -> bytes:
    """Write the layout in one step. The bytes go to a file beside the layout and are read back:
    they must decompress to `xml`. Only then does that file take the layout's place, so a write
    that is cut short, or bytes that do not read back, leave the layout as it was."""
    data = zlib.compress(xml.encode("utf-8"), ZLIB_LEVEL)
    beside = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        with open(beside, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if zlib.decompress(beside.read_bytes()).decode("utf-8") != xml:
            raise ValueError(f"the new layout does not read back as the XML that made it; {path} is as it was")
        if path.exists():
            shutil.copymode(path, beside)
        os.replace(beside, path)
    finally:
        beside.unlink(missing_ok=True)
    return data


def escape(text: str) -> str:
    """Escape exactly as ElementTree escapes a text node -- and as this file does."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def unescape(text: str) -> str:
    return text.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")


# --------------------------------------------------------------------------- #
# raw-text node index
# --------------------------------------------------------------------------- #

_NODE_TOKEN = re.compile(r"<node[\s>]|</node>")


class Span:
    """One <node>...</node> region of the raw XML, with its own properties."""

    __slots__ = ("start", "end", "depth", "xml")

    def __init__(self, xml: str, start: int, end: int, depth: int):
        self.xml, self.start, self.end, self.depth = xml, start, end, depth

    @property
    def text(self) -> str:
        return self.xml[self.start:self.end]

    @property
    def own_properties(self) -> tuple[int, int]:
        """Span of this node's OWN <properties> block.

        Safe because the serialisation order is fixed: <node> [<includes/>]
        <properties> <values> [<messages>] [<children>].  A child's properties
        can only appear after <children>, i.e. after this first match.
        """
        i = self.xml.index("<properties>", self.start, self.end)
        j = self.xml.index("</properties>", i, self.end) + len("</properties>")
        return i, j

    def prop(self, key: str) -> str | None:
        """Raw inner text of one property's <value>, or None."""
        lo, hi = self.own_properties
        m = re.search(
            r"<property type=\"[a-z]\"><key>" + re.escape(key) + r"</key><value>(.*?)</value></property>",
            self.xml[lo:hi], re.DOTALL,
        )
        return m.group(1) if m else None

    @property
    def name(self) -> str | None:
        return self.prop("name")

    @property
    def type(self) -> str:
        m = re.match(r"<node[^>]*type=\"([A-Z]+)\"", self.text)
        return m.group(1) if m else "?"

    @property
    def frame(self) -> dict[str, int] | None:
        raw = self.prop("frame")
        if raw is None:
            return None
        return {k: int(v) for k, v in re.findall(r"<([xywh])>(-?\d+)</\1>", raw)}


def index_nodes(xml: str) -> list[Span]:
    """Every node span, in document order of its closing tag."""
    stack: list[int] = []
    spans: list[Span] = []
    for m in _NODE_TOKEN.finditer(xml):
        if m.group(0) == "</node>":
            start = stack.pop()
            spans.append(Span(xml, start, m.end(), len(stack)))
        else:
            stack.append(m.start())
    if stack:
        raise ValueError("unbalanced <node> tags")
    return sorted(spans, key=lambda s: s.start)


def find_node(xml: str, name: str) -> Span:
    """The single node whose own `name` property is `name`."""
    hits = [s for s in index_nodes(xml) if s.name == name]
    if len(hits) != 1:
        raise KeyError(f"expected exactly one node named {name!r}, found {len(hits)}")
    return hits[0]


# --------------------------------------------------------------------------- #
# property edits
# --------------------------------------------------------------------------- #

def set_frame(xml: str, node: "str | Span", **fields: int) -> str:
    """Rewrite named components of one node's frame, leaving the rest alone."""
    span = find_node(xml, node) if isinstance(node, str) else node
    node_name = span.name
    frame = span.frame
    if frame is None:
        raise KeyError(f"{node_name} has no frame")
    frame.update(fields)
    lo, hi = span.own_properties
    old = re.search(
        r"<property type=\"r\"><key>frame</key><value>.*?</value></property>",
        xml[lo:hi],
    )
    if not old:
        raise KeyError(f"{node_name}: no frame property")
    new = (
        '<property type="r"><key>frame</key><value>'
        f"<x>{frame['x']}</x><y>{frame['y']}</y><w>{frame['w']}</w><h>{frame['h']}</h>"
        "</value></property>"
    )
    a, b = lo + old.start(), lo + old.end()
    return xml[:a] + new + xml[b:]


def get_script(xml: str) -> tuple[str, int, int]:
    """The root group's Lua, unescaped, plus the span of its escaped form."""
    key = "<key>script</key><value>"
    i = xml.index(key) + len(key)
    j = xml.index("</value>", i)
    return unescape(xml[i:j]), i, j


def set_script(xml: str, lua: str) -> str:
    _, i, j = get_script(xml)
    return xml[:i] + escape(lua) + xml[j:]


# --------------------------------------------------------------------------- #
# mutation: the /layer/<n>/state lamps
# --------------------------------------------------------------------------- #

# Verbatim from README.md's "What the layout does with it".  Reached through the
# strip group rather than findByName because `pause` and `name` each occur seven
# times; `self.children[...]` is the same lookup setActive already relies on.
STATE_BRANCH = """\
  -- /layer/<n>/state: the strip's R/M/S lamps packed into one int, exactly as
  -- the nanoKONTROL2 lights them -- 1 = exists (R), 2 = parked (M), 4 = audible
  -- (S). Colour the pause button and the name label so the strip says the same
  -- thing as the Korg and the desktop GUI's pips. Bits are pulled arithmetically,
  -- matching the /grid/cells unpacking above.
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
"""

# Anchor: the last of the two existing /active branches.  Putting `state` right
# after it keeps the /layer/... handling together and leaves the fall-through to
# `return false` -- and therefore /layer/<i>/alpha and /pause reaching their
# widgets -- exactly as it was.
STATE_ANCHOR = "  local a = path:match('^/agency/(%d+)/active$')\n" \
               "  if a then setActive('agency', a, message[2]); return true end\n"


def mutate_state_lamps(xml: str) -> tuple[str, str]:
    lua, _, _ = get_script(xml)
    if "/layer/(%d+)/state" in lua:
        return xml, "state-lamps: already present, skipped"
    if STATE_ANCHOR not in lua:
        raise RuntimeError("state-lamps: anchor (the /agency/<n>/active branch) not found")
    lua = lua.replace(STATE_ANCHOR, STATE_ANCHOR + STATE_BRANCH, 1)
    return set_script(xml, lua), "state-lamps: inserted after the /agency/<n>/active branch"


# --------------------------------------------------------------------------- #
# mutation: the /grid/cells clamp, 56 -> 64
# --------------------------------------------------------------------------- #

CLAMP_EDITS = [
    ("    for i = 1, math.min(#args, 56) do",
     "    for i = 1, math.min(#args, 64) do"),
    ("    -- Set-pages grid (tab 2). One host message, 56 packed 0xRRGGBB ints in",
     "    -- Set-pages grid (tab 2). One host message, 64 packed 0xRRGGBB ints in"),
    ("    -- row-major order (y=0..6, x=0..7); recolour each cell_<x>_<y>. 0 = dark.",
     "    -- row-major order (y=0..7, x=0..7); recolour each cell_<x>_<y>. 0 = dark."),
]


def mutate_grid_clamp(xml: str) -> tuple[str, str]:
    lua, _, _ = get_script(xml)
    if "math.min(#args, 64)" in lua:
        return xml, "grid-clamp: already 64, skipped"
    for old, new in CLAMP_EDITS:
        if old not in lua:
            raise RuntimeError(f"grid-clamp: expected line not found: {old.strip()!r}")
        lua = lua.replace(old, new, 1)
    return set_script(xml, lua), "grid-clamp: /grid/cells loop 56 -> 64 (comments too)"


# --------------------------------------------------------------------------- #
# mutation: the eighth row of set cells
# --------------------------------------------------------------------------- #

def grid_geometry(xml: str) -> dict:
    """Derive the cell pitch and the next row's y from the rows that exist."""
    frames = {}
    for span in index_nodes(xml):
        m = re.fullmatch(r"cell_(\d+)_(\d+)", span.name or "")
        if m:
            frames[(int(m.group(1)), int(m.group(2)))] = span.frame
    if not frames:
        raise RuntimeError("no cell_<x>_<y> buttons found")
    rows = sorted({y for _, y in frames})
    cols = sorted({x for x, _ in frames})
    ys = [frames[(cols[0], y)]["y"] for y in rows]
    pitches = {b - a for a, b in zip(ys, ys[1:])}
    if len(pitches) != 1:
        raise RuntimeError(f"cell rows are not evenly pitched: {sorted(pitches)}")
    pitch = pitches.pop()
    heights = {f["h"] for f in frames.values()}
    if len(heights) != 1:
        raise RuntimeError(f"cell heights differ: {sorted(heights)}")
    return {
        "rows": rows, "cols": cols, "pitch": pitch,
        "height": heights.pop(), "last_row": rows[-1],
        "last_row_y": ys[-1], "next_row_y": ys[-1] + pitch,
        "frames": frames,
    }


def clone_cell(src: str, x: int, src_y: int, dst_y: int, y_px: int) -> str:
    """One row-6 button re-badged for row 7: name, frame.y and the OSC y arg."""
    out = src
    old_name, new_name = f"cell_{x}_{src_y}", f"cell_{x}_{dst_y}"
    anchor = f"<key>name</key><value>{old_name}</value>"
    if out.count(anchor) != 1:
        raise RuntimeError(f"{old_name}: name anchor not unique")
    out = out.replace(anchor, f"<key>name</key><value>{new_name}</value>", 1)

    frame = re.search(r"<key>frame</key><value><x>(-?\d+)</x><y>(-?\d+)</y>"
                      r"<w>(\d+)</w><h>(\d+)</h></value>", out)
    if not frame:
        raise RuntimeError(f"{old_name}: frame not found")
    out = out[:frame.start()] + (
        f"<key>frame</key><value><x>{frame.group(1)}</x><y>{y_px}</y>"
        f"<w>{frame.group(3)}</w><h>{frame.group(4)}</h></value>"
    ) + out[frame.end():]

    # <arguments> is two CONSTANT INTEGER partials: the cell's x then its y.
    def partial(v: int) -> str:
        return ("<partial><type>CONSTANT</type><conversion>INTEGER</conversion>"
                f"<value>{v}</value><scaleMin>0</scaleMin><scaleMax>1</scaleMax></partial>")

    old_args = f"<arguments>{partial(x)}{partial(src_y)}</arguments>"
    new_args = f"<arguments>{partial(x)}{partial(dst_y)}</arguments>"
    if out.count(old_args) != 1:
        raise RuntimeError(f"{old_name}: /grid/press arguments not in the expected shape")
    return out.replace(old_args, new_args, 1)


def mutate_grid_row(xml: str) -> tuple[str, str]:
    geo = grid_geometry(xml)
    src_y, dst_y = geo["last_row"], geo["last_row"] + 1
    if dst_y >= 8:
        return xml, f"grid-row: rows 0..{src_y} already present, skipped"

    tail = find_node(xml, f"cell_{geo['cols'][-1]}_{src_y}")
    clones = "".join(
        clone_cell(find_node(xml, f"cell_{x}_{src_y}").text, x, src_y, dst_y, geo["next_row_y"])
        for x in geo["cols"]
    )
    xml = xml[:tail.end] + clones + xml[tail.end:]
    return xml, (f"grid-row: added cell_0_{dst_y}..cell_{geo['cols'][-1]}_{dst_y} "
                 f"at y={geo['next_row_y']} (pitch {geo['pitch']}, h {geo['height']}), "
                 f"cloned from row {src_y}")


# --------------------------------------------------------------------------- #
# mutation: reflow so the new row does not land on the page buttons
# --------------------------------------------------------------------------- #

REFLOW_MOVES = ["page_1", "pageLabel_1", "page_2", "pageLabel_2",
                "page_3", "pageLabel_3", "page_4", "pageLabel_4",
                "home", "homeLabel"]


def mutate_grid_reflow(xml: str) -> tuple[str, str]:
    geo = grid_geometry(xml)
    pitch = geo["pitch"]
    # Where the bottom cell row ends once row 7 exists -- whether or not it does
    # yet, so the reflow can run before or after grid-row-7 and settles either way.
    wanted = max(geo["last_row"], 7)
    bottom = geo["frames"][(geo["cols"][0], geo["rows"][0])]["y"] \
        + wanted * pitch + geo["height"]
    page = find_node(xml, "page_1").frame
    if page["y"] >= bottom:
        return xml, "grid-reflow: page row already clears the last cell row, skipped"

    for name in REFLOW_MOVES:
        f = find_node(xml, name).frame
        xml = set_frame(xml, name, y=f["y"] + pitch)
    grid = find_node(xml, "gridTab").frame
    xml = set_frame(xml, "gridTab", h=grid["h"] + pitch)
    root_frame = index_nodes(xml)[0].frame
    xml = set_frame(xml, index_nodes(xml)[0], h=root_frame["h"] + pitch)
    return xml, (f"grid-reflow: page row + HOME moved down {pitch}px "
                 f"({page['y']} -> {page['y'] + pitch}); gridTab h {grid['h']} -> "
                 f"{grid['h'] + pitch}; canvas h {root_frame['h']} -> {root_frame['h'] + pitch}")


# --------------------------------------------------------------------------- #
# mutation: two pages -- the control bands and the SET grid share one rect
# --------------------------------------------------------------------------- #

# MK2 *does* have a native paged container: a PAGER control whose children are
# page GROUPs, each carrying tabLabel / tabColorOn / tabColorOff / textColorOn /
# textColorOff, with an integer `page` value on the pager itself.  This document
# contains no PAGER, so every byte of one would have to be invented rather than
# cloned -- and the published property tables are provably incomplete against
# this very file (they omit `shape`, which all 159 nodes here carry, and
# `metaActive`, which the root carries).  See SCHEMA.md "Pages".
#
# So the split is built from vocabulary the file already proves: two sibling
# GROUPs occupying the same rect, exactly one visible, switched by the root Lua
# -- the same `.visible` mechanism /layer/<i>/active has driven for months.
# Promoting the pair to a real PAGER is an editor operation; this tool can adopt
# the result afterwards.

PAGE_GROUP = "ctlTab"       # page 1: LAYERS / INTENT / SYNTH
GRID_GROUP = "gridTab"      # page 2: the SET grid, already self-contained
PAGE_GROUPS = (PAGE_GROUP, GRID_GROUP)

# All four numbers are gridTab's own page-row rhythm, reused so the tab row
# reads as the same kind of object as the set-page row it sits under.
TAB_GAP = 14                # gridTab: last cell row 472 -> page_1 486
TAB_LABEL_OFFSET = 42       # gridTab: page_1 486 -> pageLabel_1 528
TAB_MARGIN = 14             # gridTab: pageLabel_1 bottom 542 -> group bottom 556
TAB_X = (16, 320)           # the layout's 16px side margins, split in two
TAB_W = 300
TAB_TEXT = ("CONTROL", "SET")

# Cool grey, deliberately not the amber the set-page row uses: a tab is a
# different kind of switch from a set page, and the two rows sit near each other.
TAB_ON, TAB_OFF = (0.8, 0.84, 0.92, 1), (0.2, 0.21, 0.26, 1)
TAB_TEXT_ON, TAB_TEXT_OFF = (0.85, 0.85, 0.9, 1), (0.4, 0.42, 0.48, 1)


def root_children(xml: str) -> list[Span]:
    return [s for s in index_nodes(xml) if s.depth == 1]


def direct_children(xml: str, parent: Span) -> list[Span]:
    """Spans one level below `parent` -- the only ones whose frames are in its
    coordinate system.  A grandchild's frame is relative to its own group, so
    measuring containment against those would be meaningless."""
    return [s for s in index_nodes(xml)
            if parent.start < s.start < parent.end and s.depth == parent.depth + 1]


def set_bool(xml: str, node: "str | Span", key: str, on: bool) -> str:
    span = find_node(xml, node) if isinstance(node, str) else node
    lo, hi = span.own_properties
    pat = '<property type="b"><key>' + re.escape(key) + r"</key><value>[01]</value></property>"
    m = re.search(pat, xml[lo:hi])
    if not m:
        raise KeyError(f"{span.name}: no boolean property {key!r}")
    new = f'<property type="b"><key>{key}</key><value>{1 if on else 0}</value></property>'
    return xml[:lo + m.start()] + new + xml[lo + m.end():]


def _colour(key: str, rgba) -> str:
    r, g, b, a = rgba
    return (f'<property type="c"><key>{key}</key><value>'
            f"<r>{r}</r><g>{g}</g><b>{b}</b><a>{a}</a></value></property>")


def _swap_colour(node_xml: str, key: str, rgba: tuple) -> str:
    pat = ('<property type="c"><key>' + re.escape(key)
           + r"</key><value><r>[-\d.]+</r><g>[-\d.]+</g><b>[-\d.]+</b><a>[-\d.]+</a></value></property>")
    hits = re.findall(pat, node_xml)
    if len(hits) != 1:
        raise RuntimeError(f"page-tabs: {key} colour not unique in the clone source")
    return re.sub(pat, _colour(key, rgba), node_xml, count=1)


def _swap_frame(node_xml: str, x: int, y: int, w: int, h: int) -> str:
    pat = r"<key>frame</key><value><x>-?\d+</x><y>-?\d+</y><w>\d+</w><h>\d+</h></value>"
    if len(re.findall(pat, node_xml)) != 1:
        raise RuntimeError("page-tabs: frame not unique in the clone source")
    return re.sub(pat, f"<key>frame</key><value><x>{x}</x><y>{y}</y><w>{w}</w><h>{h}</h></value>",
                  node_xml, count=1)


def _swap_name(node_xml: str, old: str, new: str) -> str:
    anchor = f"<key>name</key><value>{old}</value>"
    if node_xml.count(anchor) != 1:
        raise RuntimeError(f"page-tabs: name anchor {old!r} not unique")
    return node_xml.replace(anchor, f"<key>name</key><value>{new}</value>", 1)


def mutate_page_split(xml: str) -> tuple[str, str]:
    """Wrap the control bands in their own group, and stack the SET grid on it."""
    if any(s.name == PAGE_GROUP for s in index_nodes(xml)):
        return xml, f"page-split: {PAGE_GROUP} already present, skipped"

    kids = root_children(xml)
    if kids[-1].name != GRID_GROUP:
        raise RuntimeError(f"page-split: expected {GRID_GROUP} to be the last root child, "
                           f"found {kids[-1].name!r}")
    moving = kids[:-1]
    top = min(k.frame["y"] for k in moving)
    bottom = max(k.frame["y"] + k.frame["h"] for k in moving)
    height = bottom + top          # mirror the band's top margin below it
    root = index_nodes(xml)[0]
    width = root.frame["w"]

    open_tag = "<children>"
    i = xml.index(open_tag, root.start) + len(open_tag)
    if i != moving[0].start:
        raise RuntimeError("page-split: the root's <children> does not open on its first child")

    # The wrapper is layer0's own <properties>/<values> verbatim -- a transparent,
    # non-interactive container whose every key, type and value this file already
    # proves -- with only the name changed here and the frame set below.  No ID:
    # 75 nodes already ship without one (SCHEMA.md "ID attributes are optional"),
    # and layer0's ID is in any case not unique (gridTab carries the same UUID).
    template = find_node(xml, "layer0")
    lo, hi = template.own_properties
    props = _swap_name(xml[lo:hi], "layer0", PAGE_GROUP)
    values = xml[hi:xml.index("<children>", hi, template.end)]

    moved = xml[i:moving[-1].end]
    xml = (xml[:i] + f'<node type="GROUP">{props}{values}<children>'
           + moved + "</children></node>" + xml[moving[-1].end:])

    xml = set_frame(xml, PAGE_GROUP, x=0, y=0, w=width, h=height)
    xml = set_frame(xml, GRID_GROUP, y=0)          # the two pages share one rect
    xml = set_bool(xml, GRID_GROUP, "visible", False)   # CONTROL is the page on load
    return xml, (f"page-split: {len(moving)} root children wrapped in {PAGE_GROUP} "
                 f"(0,0,{width},{height}); {GRID_GROUP} y 860 -> 0, visible -> 0. "
                 f"No moved child's frame changed -- they were already relative to (0,0)")


def mutate_page_tabs(xml: str) -> tuple[str, str]:
    """The always-visible tab row under the two pages."""
    if any(s.name == "tab_1" for s in index_nodes(xml)):
        return xml, "page-tabs: tab row already present, skipped"
    if not all(any(s.name == n for s in index_nodes(xml)) for n in PAGE_GROUPS):
        return xml, "page-tabs: no page split yet, skipped"

    pages = [find_node(xml, n) for n in PAGE_GROUPS]
    y = max(p.frame["y"] + p.frame["h"] for p in pages) + TAB_GAP
    btn_src, lab_src = find_node(xml, "page_1").text, find_node(xml, "pageLabel_1").text
    lab_h = find_node(xml, "pageLabel_1").frame["h"]
    btn_h = find_node(xml, "page_1").frame["h"]

    # The set-page row is the right thing to clone: same size, same corner
    # radius, same outline, and its OSC block is the shape we need to neutralise.
    # These tabs are surface-local -- the host has no page of its own to hear
    # about -- so the message is kept for shape and switched off at <enabled>.
    old_args = ("<arguments><partial><type>CONSTANT</type><conversion>INTEGER</conversion>"
                "<value>1</value><scaleMin>0</scaleMin><scaleMax>1</scaleMax></partial></arguments>")
    nodes = []
    for i, (x, text) in enumerate(zip(TAB_X, TAB_TEXT), start=1):
        b = _swap_name(btn_src, "page_1", f"tab_{i}")
        b = _swap_frame(b, x, y, TAB_W, btn_h)
        b = _swap_colour(b, "color", TAB_ON if i == 1 else TAB_OFF)
        for old, new in (("<enabled>1</enabled>", "<enabled>0</enabled>"),
                         ("<value>/grid/page</value>", "<value>/tab</value>"),
                         (old_args, old_args.replace("<value>1</value>", f"<value>{i}</value>"))):
            if b.count(old) != 1:
                raise RuntimeError(f"page-tabs: {old!r} not unique in the page_1 clone")
            b = b.replace(old, new, 1)

        lb = _swap_name(lab_src, "pageLabel_1", f"tabLabel_{i}")
        lb = _swap_frame(lb, x, y + TAB_LABEL_OFFSET, TAB_W, lab_h)
        lb = _swap_colour(lb, "textColor", TAB_TEXT_ON if i == 1 else TAB_TEXT_OFF)
        caption = "<key>text</key><locked>0</locked><lockedDefaultCurrent>1</lockedDefaultCurrent>" \
                  "<default>1</default>"
        if lb.count(caption) != 1:
            raise RuntimeError("page-tabs: the label's text default is not in the expected shape")
        lb = lb.replace(caption, caption.replace("<default>1</default>",
                                                 f"<default>{escape(text)}</default>"), 1)
        nodes += [b, lb]

    # Last in document order, so the tab row draws above whichever page is up.
    tail = find_node(xml, GRID_GROUP).end
    xml = xml[:tail] + "".join(nodes) + xml[tail:]
    return xml, (f"page-tabs: tab_1/tabLabel_1 {TAB_TEXT[0]!r} and tab_2/tabLabel_2 "
                 f"{TAB_TEXT[1]!r} added at root, y={y} (buttons) / {y + TAB_LABEL_OFFSET} "
                 f"(labels), cloned from the set-page row with OSC disabled")


def mutate_page_canvas(xml: str) -> tuple[str, str]:
    """Shrink the canvas onto the taller page -- the whole point of the split."""
    if not any(s.name == PAGE_GROUP for s in index_nodes(xml)):
        return xml, "page-canvas: no page split yet, skipped"
    root = index_nodes(xml)[0]
    deepest = max(k.frame["y"] + k.frame["h"] for k in root_children(xml))
    want = deepest + TAB_MARGIN
    if root.frame["h"] == want:
        return xml, f"page-canvas: canvas already {root.frame['w']}x{want}, skipped"
    was = root.frame["h"]
    xml = set_frame(xml, index_nodes(xml)[0], h=want)
    return xml, (f"page-canvas: canvas h {was} -> {want} (deepest root child {deepest} "
                 f"+ {TAB_MARGIN} margin) -- widgets render {was / want:.2f}x larger")


# --------------------------------------------------------------------------- #
# mutation: the page switcher in the root Lua
# --------------------------------------------------------------------------- #

PAGE_BLOCK = """
-- Pages. The surface is two full-height pages sharing one rect at the top of the
-- canvas -- ctlTab (LAYERS / INTENT / SYNTH) and gridTab (the SET grid) -- with
-- exactly one visible at a time and a tab row below them that always is. That is
-- what buys each page the whole screen, instead of every band being scaled down
-- to fit one 1426px canvas. TouchOSC associates a pointer with a control only
-- when its visible property is true, so the page that is put away cannot be
-- pressed through the one on top.
local PAGES = {'ctlTab', 'gridTab'}
local currentPage = 1

local function showPage(p)
  currentPage = p
  for i = 1, #PAGES do
    local on = (i == p)
    local page = self.children[PAGES[i]]
    if page then page.visible = on end
    local tab = self.children['tab_' .. i]
    if tab then
      if on then tab.color = Color(0.80, 0.84, 0.92, 1.0)
      else tab.color = Color(0.20, 0.21, 0.26, 1.0) end
    end
    local label = self.children['tabLabel_' .. i]
    if label then
      if on then label.textColor = Color(0.85, 0.85, 0.90, 1.0)
      else label.textColor = Color(0.40, 0.42, 0.48, 1.0) end
    end
  end
end

-- The layer strips and the agency slots sit on page 1 now, so they are the
-- root's GRANDchildren. Reach them through the page group and never by name:
-- `fader`, `pause` and `name` are not unique (see SCHEMA.md).
local function pageChild(name)
  local page = self.children[PAGES[1]]
  return page and page.children[name] or nil
end
"""

PAGE_SCRIPT_EDITS = [
    # showPage and pageChild must exist before init() and setActive close over them.
    ("local frameCount = 0\n",
     "local frameCount = 0\n" + PAGE_BLOCK),
    ("function init()\n  sendOSC('/sync')\nend\n",
     "function init()\n  showPage(1)\n  sendOSC('/sync')\nend\n"),
    ("""    sendOSC('/sync')
  end
end
""",
     """    sendOSC('/sync')
  end
  -- Page tabs. A child button cannot call back into the root script, so poll the
  -- two of them here instead: a finger holds x = 1 for several frames at 60fps,
  -- and the currentPage guard makes the switch fire once per press.
  for i = 1, #PAGES do
    local tab = self.children['tab_' .. i]
    if tab and tab.values.x == 1 and i ~= currentPage then showPage(i) end
  end
end
"""),
    ("  local node = self.children[prefix .. n]\n",
     "  local node = pageChild(prefix .. n)\n"),
    ("    local strip = self.children['layer' .. s]\n",
     "    local strip = pageChild('layer' .. s)\n"),
]


def mutate_page_script(xml: str) -> tuple[str, str]:
    lua, _, _ = get_script(xml)
    if "showPage" in lua:
        return xml, "page-script: page switcher already present, skipped"
    for old, new in PAGE_SCRIPT_EDITS:
        if lua.count(old) != 1:
            raise RuntimeError(f"page-script: anchor not unique ({lua.count(old)} hits): "
                               f"{old.strip().splitlines()[0]!r}")
        lua = lua.replace(old, new, 1)
    return set_script(xml, lua), ("page-script: showPage/pageChild spliced in; init() shows "
                                  "page 1; update() polls the tabs; setActive and the state "
                                  "lamps now reach the strips through ctlTab")


# --------------------------------------------------------------------------- #
# v3: three tabs -- SET / MIX / LIVE (2026-10-02)
# --------------------------------------------------------------------------- #
#
# The owner's audit of the two-tab surface: the set page row out-shouted the
# pads (amber against pads the host had dimmed and TouchOSC dimmed again), the
# pads could not be told apart or placed in their 4x4 quadrant, names were
# truncated everywhere, four agency slots could not hold the eight a config
# carries, four page buttons could not reach a five-page set, and the audio
# trims lived only in the desktop GUI.
#
# Unlike the earlier passes this one re-lays-out every page, so it works on
# whole page groups: each is split into its head and its child nodes, the
# children are edited (frames, a property or two) or cloned, and the group is
# joined back. Every existing widget keeps its bytes apart from the properties
# named here -- OSC bindings, hues and fader styling survive -- and every new
# widget is a clone of an existing one of the same kind, so nothing is
# invented. Clones drop their ID attribute (optional; see SCHEMA.md).

V3_PAGES = ("gridTab", "ctlTab", "liveTab")          # SET, MIX, LIVE -- tab order
V3_TAB_TEXT = ("SET", "MIX", "LIVE")
V3_PAGE_H = 840                                       # every page fills the rect
V3_TAB_X, V3_TAB_W = (16, 222, 428), 196

# SET tab geometry. Two quadrant columns 296 wide with a 16px gutter fill the
# 608px between the 16px margins; inside a quadrant, a 6px inset and a 72x66
# pad pitch leave a 4px gap between 68x62 pads.
Q_X, Q_Y, Q_W, Q_H = (16, 328), (56, 356), 296, 272
Q_NAME_Y = (34, 334)
PAD_INSET, PAD_PITCH_X, PAD_PITCH_Y, PAD_W, PAD_H = 6, 72, 66, 68, 62
PAGE_ROW_Y, PAGE_ROW_PITCH, PAGE_BTN_W, PAGE_BTN_H, PAGE_PITCH_X = 640, 44, 72, 40, 76
SURFACE_PAGES = 16
HOME_FRAME = (484, 740, 140, 44)

SWATCH_EMPTY = (0.07, 0.07, 0.08, 1)
QFRAME_DIM = (0.3, 0.3, 0.34, 1)
PAD_PRESS = (1, 1, 1, 0.45)
HOME_AMBER = (1.0, 0.55, 0.0, 1)


def _strip_ids(t: str) -> str:
    return re.sub(r'<node ID="[^"]*" ', "<node ", t)


def _own_props(t: str) -> tuple[int, int]:
    i = t.index("<properties>")
    return i, t.index("</properties>", i) + len("</properties>")


def n_set(t: str, key: str, typ: str, inner: str) -> str:
    """Set (or add) one of a node's OWN properties, on the node's own text."""
    i, j = _own_props(t)
    props = t[i:j]
    pat = re.compile(r'<property type="' + typ + r'"><key>' + re.escape(key)
                     + r"</key><value>.*?</value></property>", re.S)
    new = f'<property type="{typ}"><key>{key}</key><value>{inner}</value></property>'
    props = pat.sub(lambda _m: new, props, count=1) if pat.search(props) \
        else props.replace("</properties>", new + "</properties>")
    return t[:i] + props + t[j:]


def n_frame(t: str, x: int, y: int, w: int, h: int) -> str:
    return n_set(t, "frame", "r", f"<x>{x}</x><y>{y}</y><w>{w}</w><h>{h}</h>")


def n_colour(t: str, key: str, rgba) -> str:
    r, g, b, a = rgba
    return n_set(t, key, "c", f"<r>{r}</r><g>{g}</g><b>{b}</b><a>{a}</a>")


def n_bool(t: str, key: str, on: bool) -> str:
    return n_set(t, key, "b", "1" if on else "0")


def n_int(t: str, key: str, v: int) -> str:
    return n_set(t, key, "i", str(v))


def n_name(t: str, name: str) -> str:
    return n_set(t, "name", "s", name)


def n_text(t: str, text: str) -> str:
    """A leaf LABEL's authored text."""
    pat = re.compile(r"(<key>text</key><locked>0</locked><lockedDefaultCurrent>1"
                     r"</lockedDefaultCurrent><default>).*?(</default>)", re.S)
    if len(pat.findall(t)) != 1:
        raise RuntimeError(f"{Span(t, 0, len(t), 0).name}: text default not unique")
    return pat.sub(lambda m: m.group(1) + escape(text) + m.group(2), t, count=1)


def n_osc(t: str, old: str, new: str) -> str:
    anchor = f"<value>{old}</value>"
    if t.count(anchor) != 1:
        raise RuntimeError(f"OSC path {old!r} not unique in clone source")
    return t.replace(anchor, f"<value>{new}</value>", 1)


def _nm(t: str) -> str:
    return Span(t, 0, len(t), 0).name or "?"


def split_group(t: str) -> tuple[str, list[str]]:
    spans = index_nodes(t)
    if spans[0].start != 0 or spans[0].end != len(t):
        raise RuntimeError("split_group: not a single node")
    return t[:t.index("<children>")], [s.text for s in spans if s.depth == 1]


def join_group(head: str, kids: list[str]) -> str:
    return head + "<children>" + "".join(kids) + "</children></node>"


def _by_name(kids: list[str]) -> dict[str, str]:
    out = {}
    for k in kids:
        n = _nm(k)
        if n in out:
            raise RuntimeError(f"duplicate sibling {n!r}")
        out[n] = k
    return out


def _edit_kids(group: str, edits: dict) -> str:
    """Apply fn(child_text) -> child_text to named children of a group."""
    head, kids = split_group(group)
    out = []
    for k in kids:
        fn = edits.get(_nm(k))
        out.append(fn(k) if fn else k)
    return join_group(head, out)


def _label(src: str, name: str, frame, text: str, size: int | None = None) -> str:
    t = n_name(_strip_ids(src), name)
    t = n_frame(t, *frame)
    t = n_text(t, text)
    return n_int(t, "textSize", size) if size else t


def _no_osc(t: str) -> str:
    """A clone that must never send or receive: drop its <messages> block."""
    return re.sub(r"<messages>.*?</messages>", "", t, count=1, flags=re.S)


def _lit_swatch(toggle_src: str, name: str, frame) -> str:
    """A pad's colour: a toggle BUTTON held ON. TouchOSC draws every widget's
    background heavily dimmed (a label's included -- the first v3 swatches came
    out at about a third of their authored colour on the iPad), and only a
    button that is on paints its colour at full strength, as the amber PARKED
    pause buttons always have. No OSC, not interactive, x = 1 from the file and
    re-asserted by the script."""
    t = _no_osc(n_name(_strip_ids(toggle_src), name))
    t = n_bool(n_bool(n_frame(t, *frame), "interactive", False), "outline", False)
    t = n_int(n_colour(t, "color", SWATCH_EMPTY), "buttonType", 1)
    pat = re.compile(r"(<value><key>x</key><locked>0</locked><lockedDefaultCurrent>0"
                     r"</lockedDefaultCurrent><default>)0(</default>)")
    if len(pat.findall(t)) != 1:
        raise RuntimeError(f"{name}: x default not in the expected shape")
    return pat.sub(lambda m: m.group(1) + "1" + m.group(2), t, count=1)


def _build_set(grid: str, label_src: str, toggle_src: str) -> str:
    head, kids = split_group(grid)
    k = _by_name(kids)
    head = n_frame(head + "<children></children></node>", 0, 0, 640, V3_PAGE_H)
    head = head[:head.index("<children>")]

    hdr = n_frame(k["gridHeader"], 16, 6, 608, 26)
    hdr = n_int(n_text(hdr, "SET"), "textSize", 14)
    out = [hdr]

    # Quadrant frames (outline only) and their captions, under everything else.
    for q in range(4):
        qx, qy = Q_X[q % 2], Q_Y[q // 2]
        f = _label(label_src, f"qframe_{q}", (qx, qy, Q_W, Q_H), "")
        f = n_bool(n_bool(f, "background", False), "outline", True)
        out.append(n_colour(n_int(f, "outlineStyle", 0), "color", QFRAME_DIM))
    for q in range(4):
        qn = _label(label_src, f"qname_{q}", (Q_X[q % 2], Q_NAME_Y[q // 2], Q_W, 20), "", 12)
        out.append(n_int(qn, "textAlignH", 1))

    def pad_frame(x, y):
        q = (0 if y < 4 else 2) + (0 if x < 4 else 1)
        return (Q_X[q % 2] + PAD_INSET + (x % 4) * PAD_PITCH_X,
                Q_Y[q // 2] + PAD_INSET + (y % 4) * PAD_PITCH_Y, PAD_W, PAD_H)

    # Each pad is three layers: its colour (a lit toggle, see _lit_swatch), its
    # name on two labels -- TouchOSC labels do not break lines, so the script
    # splits the host's two-line name across t1/t2 -- and on top the original
    # button, transparent at rest, for the touch.
    for y in range(8):
        for x in range(8):
            out.append(_lit_swatch(toggle_src, f"sw_{x}_{y}", pad_frame(x, y)))
    for y in range(8):
        for x in range(8):
            px, py, pw, ph = pad_frame(x, y)
            for line, ly in (("t1", py + 8), ("t2", py + ph // 2)):
                t = _label(label_src, f"{line}_{x}_{y}", (px, ly, pw, ph // 2 - 8), "", 10)
                out.append(n_colour(t, "textColor", (1, 1, 1, 1)))
    for y in range(8):
        for x in range(8):
            c = n_frame(k[f"cell_{x}_{y}"], *pad_frame(x, y))
            c = n_bool(n_bool(c, "background", False), "outline", False)
            out.append(n_colour(c, "color", PAD_PRESS))

    fx, fy, fw, fh = pad_frame(0, 0)
    ring = _label(label_src, "padRing", (fx - 3, fy - 3, fw + 6, fh + 6), "")
    ring = n_bool(n_bool(ring, "background", False), "outline", True)
    ring = n_colour(n_int(ring, "outlineStyle", 0), "color", (1, 1, 1, 1))
    out.append(n_bool(ring, "visible", False))

    # Sixteen page buttons in two rows of eight, the label ON the button.
    for p in range(1, SURFACE_PAGES + 1):
        row, col = divmod(p - 1, 8)
        frame = (16 + col * PAGE_PITCH_X, PAGE_ROW_Y + row * PAGE_ROW_PITCH, PAGE_BTN_W, PAGE_BTN_H)
        if f"page_{p}" in k:
            btn = k[f"page_{p}"]
        else:
            btn = n_name(_strip_ids(k["page_1"]), f"page_{p}")
            btn = btn.replace(
                "<conversion>INTEGER</conversion><value>1</value>",
                f"<conversion>INTEGER</conversion><value>{p}</value>", 1)
        btn = n_colour(n_frame(btn, *frame), "color", TAB_OFF)
        out.append(btn)
        lab = k.get(f"pageLabel_{p}") or n_name(_strip_ids(k["pageLabel_1"]), f"pageLabel_{p}")
        lab = n_text(n_frame(lab, *frame), str(p))
        out.append(n_colour(lab, "textColor", TAB_TEXT_OFF))

    home = n_frame(k["home"], *HOME_FRAME)
    out.append(n_colour(n_bool(home, "background", False), "color", HOME_AMBER))
    hl = n_int(n_frame(k["homeLabel"], *HOME_FRAME), "textSize", 12)
    out.append(n_colour(hl, "textColor", HOME_AMBER))
    return join_group(head, out)


MOVE_TO_LIVE = ("hdrSynth", "agencyLabel", "agency", "audiogainLabel", "audiogain",
                "motiongainLabel", "motiongain", "hdrAgency", "agencyLevelLabel",
                "agencyLevel", "agency0", "agency1", "agency2", "agency3")


def _build_mix(ctl: str) -> tuple[str, dict[str, str]]:
    head, kids = split_group(ctl)
    k = _by_name(kids)
    moved = {n: k.pop(n) for n in MOVE_TO_LIVE}
    head = n_frame(head + "<children></children></node>", 0, 0, 640, V3_PAGE_H)
    head = head[:head.index("<children>")]

    out = [n_text(n_frame(k["hdrLayers"], 12, 8, 300, 20), "GROUPS")]
    # Strips: a two-line name on top, then a taller fader -- the room the SYNTH
    # band used to take. Labels do not break lines, so the name is two labels
    # and the root script splits the host's wrapped name across them; `name`
    # stops taking /layer/<i>/name itself (receive off) so the raw two-line
    # string never lands on it.
    for i in range(7):
        g = n_frame(k[f"layer{i}"], 12 + 78 * i, 32, 72, 384)
        g = _edit_kids(g, {
            "name": lambda t: n_int(n_frame(t, 2, 0, 68, 18), "textSize", 12)
                              .replace("<receive>1</receive>", "<receive>0</receive>", 1),
            "fader": lambda t: n_frame(t, 16, 40, 40, 290),
            "pause": lambda t: n_frame(t, 14, 338, 44, 40),
        })
        head_g, kids_g = split_group(g)
        name2 = _no_osc(n_name(_strip_ids(_by_name(kids_g)["name"]), "name2"))
        name2 = n_text(n_frame(name2, 2, 18, 68, 18), "")
        kids_g.insert(1, name2)
        out.append(join_group(head_g, kids_g))
    out.append(n_frame(k["masterAlphaLabel"], 558, 32, 72, 36))
    out.append(n_frame(k["masterAlpha"], 574, 72, 40, 290))
    out.append(n_frame(k["hdrIntent"], 12, 432, 200, 20))
    for i in range(7):
        out.append(n_frame(k[f"intent{i}Label"], 8 + 66 * i, 456, 64, 20))
        out.append(n_frame(k[f"intent{i}"], 20 + 66 * i, 480, 40, 340))
    out.append(n_frame(k["strengthLabel"], 558, 456, 72, 20))
    out.append(n_frame(k["intentStrength"], 574, 480, 40, 340))
    leftover = set(k) - {_nm(t) for t in out}
    if leftover:
        raise RuntimeError(f"mix: unplaced children {sorted(leftover)}")
    return join_group(head, out), moved


def _agency_slot(src: str, j: int) -> str:
    g = src if j < 4 else _strip_ids(src)
    if j >= 4:
        g = n_name(g, f"agency{j}")
        for leaf in ("name", "armed", "budget", "force"):
            g = n_osc(g, f"/agency/0/{leaf}", f"/agency/{j}/{leaf}")
    col, row = j % 4, j // 4
    g = n_frame(g, 56 + 146 * col, 330 + 254 * row, 140, 248)
    edits = {
        "name": lambda t: n_int(n_frame(t, 2, 0, 136, 30), "textSize", 12),
        "armed": lambda t: n_frame(t, 6, 34, 28, 4),
        "budget": lambda t: n_frame(t, 12, 36, 16, 206),
        "force": lambda t: n_frame(t, 40, 36, 98, 206),
        "forceLabel": lambda t: n_int(n_frame(t, 40, 36, 98, 206), "textSize", 14),
    }
    if j >= 4:
        edits["name"] = lambda t: n_int(n_text(n_frame(t, 2, 0, 136, 30), f"A{j + 1}"),
                                        "textSize", 12)
    return _edit_kids(g, edits)


def _input_strip(i: int, agency0: str, layer_fader: str) -> str:
    """A trim strip, assembled from parts the file already has: agency0's slot
    (name label, meter, momentary button and its caption) plus a layer fader."""
    head, kids = split_group(_strip_ids(agency0))
    k = _by_name(kids)
    head = n_frame(n_name(head + "<children></children></node>", f"input{i}"),
                   330 + 76 * i, 32, 72, 270)
    head = head[:head.index("<children>")]
    name = n_osc(k["name"], "/agency/0/name", f"/input/{i}/name")
    name = n_int(n_text(n_frame(name, 2, 0, 68, 20), f"in{i + 1}"), "textSize", 12)
    level = n_name(n_osc(k["budget"], "/agency/0/budget", f"/input/{i}/level"), "level")
    level = n_frame(level, 4, 24, 12, 200)
    gain = n_osc(_strip_ids(layer_fader), "/layer/0/alpha", f"/input/{i}/gain")
    gain = n_colour(n_frame(n_name(gain, "gain"), 20, 24, 44, 200), "color", (0.95, 0.65, 0.1, 1))
    db = n_name(n_osc(_strip_ids(k["name"]), "/agency/0/name", f"/input/{i}/db"), "db")
    db = n_text(n_frame(db, 0, 228, 72, 16), "")
    reset = n_name(n_osc(k["force"], "/agency/0/force", f"/input/{i}/reset"), "reset")
    reset = n_frame(reset, 10, 248, 52, 22)
    cap = n_text(n_frame(n_name(k["forceLabel"], "resetLabel"), 10, 248, 52, 22), "RESET")
    return join_group(head, [name, level, gain, db, reset, cap])


def _build_live(ctl_head: str, moved: dict[str, str], layer0: str) -> str:
    head = n_name(ctl_head + "<children></children></node>", "liveTab")
    head = n_bool(n_frame(head, 0, 0, 640, V3_PAGE_H), "visible", False)
    head = _strip_ids(head[:head.index("<children>")])
    m = moved
    out = [n_text(n_frame(m["hdrSynth"], 12, 8, 300, 20), "RESPONSE")]
    for cap, fader, x, text in (("agencyLabel", "agency", 12, "Agency"),
                                ("audiogainLabel", "audiogain", 90, "Audio"),
                                ("motiongainLabel", "motiongain", 168, "Motion")):
        out.append(n_text(n_frame(m[cap], x, 32, 72, 20), text))
        out.append(n_frame(m[fader], x + 16, 56, 40, 220))
    out.append(_label(m["hdrSynth"], "hdrInputs", (330, 8, 300, 20), "INPUTS"))
    _, lkids = split_group(layer0)
    fader = _by_name(lkids)["fader"]
    for i in range(4):
        out.append(_input_strip(i, m["agency0"], fader))
    out.append(n_text(n_frame(m["hdrAgency"], 12, 306, 300, 20), "AGENCY"))
    out.append(n_text(n_frame(m["agencyLevelLabel"], 8, 330, 40, 20), "level"))
    out.append(n_frame(m["agencyLevel"], 20, 354, 16, 476))
    for j in range(8):
        out.append(_agency_slot(m[f"agency{j}"] if j < 4 else m["agency0"], j))
    return join_group(head, out)


def mutate_v3_pages(xml: str) -> tuple[str, str]:
    if any(s.name == "liveTab" for s in index_nodes(xml)):
        return xml, "v3-pages: liveTab already present, skipped"
    root = index_nodes(xml)[0]
    kids = root_children(xml)
    names = [k.name for k in kids]
    if names != [PAGE_GROUP, GRID_GROUP, "tab_1", "tabLabel_1", "tab_2", "tabLabel_2"]:
        raise RuntimeError(f"v3-pages: unexpected root children {names}")
    ctl, grid = kids[0].text, kids[1].text
    tab1, lab1, tab2, lab2 = (k.text for k in kids[2:])
    label_src = find_node(xml, "pageLabel_1").text

    _, ctl_kids = split_group(ctl)
    layer0 = _by_name(ctl_kids)["layer0"]
    mix, moved = _build_mix(ctl)
    live = _build_live(ctl[:ctl.index("<children>")], moved, layer0)
    toggle_src = _by_name(split_group(layer0)[1])["pause"]
    sett = n_bool(_build_set(grid, label_src, toggle_src), "visible", True)
    mix = n_bool(mix, "visible", False)

    tabs = []
    for i, (x, text) in enumerate(zip(V3_TAB_X, V3_TAB_TEXT), start=1):
        b = tab1 if i == 1 else n_name(_strip_ids(tab2), f"tab_{i}") if i == 3 else tab2
        if i == 3:
            b = b.replace("<conversion>INTEGER</conversion><value>2</value>",
                          "<conversion>INTEGER</conversion><value>3</value>", 1)
        f = Span(b, 0, len(b), 0).frame
        b = n_colour(n_frame(b, x, f["y"], V3_TAB_W, f["h"]), "color", TAB_ON if i == 1 else TAB_OFF)
        lb = lab1 if i == 1 else n_name(_strip_ids(lab2), f"tabLabel_{i}") if i == 3 else lab2
        lf = Span(lb, 0, len(lb), 0).frame
        lb = n_text(n_frame(lb, x, lf["y"], V3_TAB_W, lf["h"]), text)
        lb = n_colour(lb, "textColor", TAB_TEXT_ON if i == 1 else TAB_TEXT_OFF)
        tabs += [b, lb]

    i = xml.index("<children>", root.start) + len("<children>")
    j = kids[-1].end
    xml = xml[:i] + sett + mix + live + "".join(tabs) + xml[j:]
    return xml, ("v3-pages: SET (gridTab: quadrant frames + names, 64 swatches under "
                 "transparent pads, active ring, 16 page buttons, outlined HOME) / MIX "
                 "(ctlTab: GROUPS + INTENT, taller faders, two-line names) / LIVE (liveTab: "
                 "RESPONSE, 4 INPUT trims, 8 AGENCY slots); tabs SET / MIX / LIVE")


V3_SCRIPT = r"""-- sharksynth root script, v3 (2026-10-02): three tabs, SET / MIX / LIVE.
--
-- Heartbeat: ping /sync on connect and every ~2s so the host learns our
-- address and can send feedback, no matter when the app launches. The host
-- treats /sync as keepalive only (it pushes state on first contact and on
-- config load, NOT on every ping), so this does not fight live edits.
local frameCount = 0

-- Pages: three full-height groups sharing the rect above the tab row, exactly
-- one visible. TouchOSC associates a pointer with a control only when it is
-- visible, so a page that is put away cannot be pressed through the one up.
-- gridTab = SET, ctlTab = MIX, liveTab = LIVE (the names predate the tabs).
local PAGES = {'gridTab', 'ctlTab', 'liveTab'}
local currentPage = 1

local function showPage(p)
  currentPage = p
  for i = 1, #PAGES do
    local on = (i == p)
    local page = self.children[PAGES[i]]
    if page then page.visible = on end
    local tab = self.children['tab_' .. i]
    if tab then
      if on then tab.color = Color(0.80, 0.84, 0.92, 1.0)
      else tab.color = Color(0.20, 0.21, 0.26, 1.0) end
    end
    local label = self.children['tabLabel_' .. i]
    if label then
      if on then label.textColor = Color(0.85, 0.85, 0.90, 1.0)
      else label.textColor = Color(0.40, 0.42, 0.48, 1.0) end
    end
  end
end

-- Widgets live inside the page groups, and `fader`, `pause`, `name` repeat in
-- every strip, so reach them through their page and never by name.
local function onPage(page, name)
  local g = self.children[page]
  return g and g.children[name] or nil
end
local function pageChild(name)
  return onPage('ctlTab', name) or onPage('liveTab', name)
end

-- ---- SET tab -------------------------------------------------------------
-- The host sends each pad's authored colour (/grid/cells), its tier
-- (/grid/state: 0 empty, 1 here, 2 another quadrant, 3 unavailable; +8 the
-- active pad, +16 the active pad whose pose has since moved) and its name
-- (/grid/labels). They arrive as separate messages, so keep all three and
-- redraw from the lot whenever any of them lands.
local gridColor, gridState, gridLabel = {}, {}, {}
local curQuad = -1

local function unpackColour(packed)
  local r = math.floor(packed / 65536) % 256
  local g = math.floor(packed / 256) % 256
  local b = packed % 256
  return r / 255, g / 255, b / 255
end

local function renderGrid()
  local page = self.children.gridTab
  if not page then return end
  local ring = page.children.padRing
  local ringShown = false
  for i = 1, 64 do
    local x = (i - 1) % 8
    local y = math.floor((i - 1) / 8)
    local sw = page.children['sw_' .. x .. '_' .. y]
    if sw then
      local st = gridState[i] or 0
      local tier = st % 8
      local active = math.floor(st / 8) % 2 == 1
      local moved = math.floor(st / 16) % 2 == 1
      local r, g, b = unpackColour(gridColor[i] or 0)
      local k, grey, text = 1.0, 0.0, 1.0
      sw.values.x = 1   -- a lit toggle is the only widget that shows its colour at full strength
      if tier == 0 then
        sw.color = Color(0.07, 0.07, 0.08, 1.0)
      else
        -- here: as authored. another quadrant: two-thirds of the way to its own
        -- grey and darker, still readable. unavailable: dark.
        if tier == 2 then grey, k, text = 0.65, 0.6, 0.6
        elseif tier == 3 then grey, k, text = 0.3, 0.3, 0.45 end
        local l = (r + g + b) / 3
        r = (r + (l - r) * grey) * k
        g = (g + (l - g) * grey) * k
        b = (b + (l - b) * grey) * k
        sw.color = Color(r, g, b, 1.0)
      end
      -- White text on every pad (owner, 2026-10-02), dimmer off the current
      -- quadrant. Labels do not break lines, so a two-line name is split over
      -- t1/t2; a one-line name sits in t1, moved to the middle of the pad.
      local t1 = page.children['t1_' .. x .. '_' .. y]
      local t2 = page.children['t2_' .. x .. '_' .. y]
      if t1 and t2 then
        local name = gridLabel[i] or ''
        local a, b2 = name:match('^(.-)\n(.*)$')
        if a then
          t1.values.text, t2.values.text = a, b2
          t1.frame.y = sw.frame.y + 8
        else
          t1.values.text, t2.values.text = name, ''
          t1.frame.y = sw.frame.y + math.floor((sw.frame.h - t1.frame.h) / 2)
        end
        t1.textColor = Color(1.0, 1.0, 1.0, text)
        t2.textColor = Color(1.0, 1.0, 1.0, text)
      end
      if (active or moved) and ring then
        ring.frame.x = sw.frame.x - 3
        ring.frame.y = sw.frame.y - 3
        ring.frame.w = sw.frame.w + 6
        ring.frame.h = sw.frame.h + 6
        if active then ring.color = Color(1.0, 1.0, 1.0, 1.0)
        else ring.color = Color(0.55, 0.55, 0.6, 1.0) end
        ringShown = true
      end
    end
  end
  if ring then ring.visible = ringShown end
  for q = 0, 3 do
    local on = (q == curQuad)
    local f = page.children['qframe_' .. q]
    if f then
      if on then f.color = Color(0.92, 0.92, 0.96, 1.0)
      else f.color = Color(0.30, 0.30, 0.34, 1.0) end
    end
    local n = page.children['qname_' .. q]
    if n then
      if on then n.textColor = Color(0.95, 0.95, 0.98, 1.0)
      else n.textColor = Color(0.45, 0.46, 0.52, 1.0) end
    end
  end
end

local function renderPages(count, cur, names)
  local page = self.children.gridTab
  if not page then return end
  for p = 1, 16 do
    local btn = page.children['page_' .. p]
    local lab = page.children['pageLabel_' .. p]
    local shown = (p <= count)
    if btn then btn.visible = shown end
    if lab then
      lab.visible = shown
      local name = names[p] or ''
      if name ~= '' then lab.values.text = p .. ' ' .. name
      else lab.values.text = tostring(p) end
    end
    -- TouchOSC draws an idle button's colour dimmed, so the current page
    -- reads by its text: bright white on the brighter button, grey elsewhere.
    if p == cur then
      if btn then btn.color = Color(0.80, 0.84, 0.92, 1.0) end
      if lab then lab.textColor = Color(1.0, 1.0, 1.0, 1.0) end
    else
      if btn then btn.color = Color(0.20, 0.21, 0.26, 1.0) end
      if lab then lab.textColor = Color(0.50, 0.52, 0.58, 1.0) end
    end
  end
end

function init()
  showPage(1)
  sendOSC('/sync')
end

function update()
  frameCount = frameCount + 1
  if frameCount >= 120 then   -- ~2s at 60fps
    frameCount = 0
    sendOSC('/sync')
  end
  -- Page tabs. A child button cannot call back into the root script, so poll
  -- them here: a finger holds x = 1 for several frames at 60fps, and the
  -- currentPage guard makes the switch fire once per press.
  for i = 1, #PAGES do
    local tab = self.children['tab_' .. i]
    if tab and tab.values.x == 1 and i ~= currentPage then showPage(i) end
  end
end

-- /layer|agency|input/<n>/active 0|1 -> hide/show that strip or slot.
local function setActive(prefix, n, args)
  local active = (#args >= 1) and (args[1].value ~= 0) or false
  local node = pageChild(prefix .. n)
  if node then node.visible = active end
end

function onReceiveOSC(message, connections)
  local path = message[1]
  local args = message[2]
  local n = path:match('^/layer/(%d+)/active$')
  if n then setActive('layer', n, args); return true end
  local a = path:match('^/agency/(%d+)/active$')
  if a then setActive('agency', a, args); return true end
  local inp = path:match('^/input/(%d+)/active$')
  if inp then setActive('input', inp, args); return true end
  -- /layer/<n>/state: the strip's R/M/S lamps packed into one int, exactly as
  -- the nanoKONTROL2 lights them -- 1 = exists (R), 2 = parked (M), 4 = audible
  -- (S). Colour the pause button and the name label so the strip says the same
  -- thing as the Korg and the desktop GUI's pips.
  local s = path:match('^/layer/(%d+)/state$')
  if s then
    local state = (#args >= 1) and args[1].value or 0
    local exists  = state % 2 == 1
    local parked  = math.floor(state / 2) % 2 == 1
    local audible = math.floor(state / 4) % 2 == 1
    local strip = onPage('ctlTab', 'layer' .. s)
    if strip and exists then
      local c
      if parked then      c = Color(1.00, 0.69, 0.19, 1.0)   -- amber: PARKED
      elseif audible then c = Color(0.36, 0.82, 0.44, 1.0)   -- green: playing
      else                c = Color(0.34, 0.36, 0.42, 1.0)   -- dim: armed and waiting
      end
      if strip.children.pause then strip.children.pause.color = c end
      if strip.children.name then strip.children.name.textColor = c end
      if strip.children.name2 then strip.children.name2.textColor = c end
    end
    return true
  end
  -- /layer/<n>/name: the host wraps long group names onto two lines with a
  -- newline; labels do not break lines, so split it over name / name2.
  local ln = path:match('^/layer/(%d+)/name$')
  if ln then
    local strip = onPage('ctlTab', 'layer' .. ln)
    local name = (#args >= 1) and args[1].value or ''
    local a, b = name:match('^(.-)\n(.*)$')
    if strip then
      if strip.children.name then strip.children.name.values.text = a or name end
      if strip.children.name2 then strip.children.name2.values.text = b or '' end
    end
    return true
  end
  if path == '/mix/heading' then
    local hdr = onPage('ctlTab', 'hdrLayers')
    if hdr and #args >= 1 then hdr.values.text = args[1].value end
    return true
  end
  if path == '/intent/impacts' then
    -- Measured intent surface for the active config (one int per pole fader:
    -- -1 unmeasured, 0 below-noise, 1/2/3 moderate/solid/strong). Impact rides
    -- BRIGHTNESS of the axis-pair hue; labels dim in step.
    local axis = {
      {1.0, 0.47, 0.35}, {1.0, 0.47, 0.35},   -- presence: coral
      {0.35, 0.78, 1.0}, {0.35, 0.78, 1.0},   -- motion:   cyan
      {0.43, 0.86, 0.55}, {0.43, 0.86, 0.55}, -- memory:   green
      {0.75, 0.51, 1.0},                      -- chaotic:  violet (solo)
    }
    local dim = { [-1]=1.0, [0]=0.22, [1]=0.55, [2]=0.8, [3]=1.0 }
    for i = 1, math.min(#args, 7) do
      local d = dim[args[i].value] or 1.0
      local h = axis[i]
      local c = Color(h[1]*d, h[2]*d, h[3]*d, 1.0)
      local fader = self:findByName('intent'..(i-1), true)
      if fader then fader.color = c end
      local label = self:findByName('intent'..(i-1)..'Label', true)
      if label then label.textColor = c end
    end
    return true
  end
  if path == '/grid/cells' then
    -- 64 authored 0xRRGGBB ints, row-major (y=0..7, x=0..7); 0 = no pad.
    for i = 1, math.min(#args, 64) do gridColor[i] = args[i].value end
    renderGrid()
    return true
  end
  if path == '/grid/state' then
    for i = 1, math.min(#args, 64) do gridState[i] = args[i].value end
    renderGrid()
    return true
  end
  if path == '/grid/labels' then
    for i = 1, math.min(#args, 64) do gridLabel[i] = args[i].value end
    renderGrid()
    return true
  end
  if path == '/grid/quadrants' then
    curQuad = (#args >= 1) and args[1].value or -1
    local page = self.children.gridTab
    for q = 0, 3 do
      local lab = page and page.children['qname_' .. q]
      if lab then lab.values.text = (args[q + 2] and args[q + 2].value) or '' end
    end
    renderGrid()
    return true
  end
  if path == '/grid/now' then
    local hdr = onPage('gridTab', 'gridHeader')
    if hdr and #args >= 1 then hdr.values.text = args[1].value end
    return true
  end
  if path == '/grid/pages' then
    local count = (#args >= 1) and args[1].value or 0
    local cur = (#args >= 2) and args[2].value or 0
    local names = {}
    for p = 1, count do names[p] = (args[p + 2] and args[p + 2].value) or '' end
    renderPages(count, cur, names)
    return true
  end
  if path == '/grid/page' then
    return true   -- pre-v3 hosts; the page row now rides /grid/pages
  end
  return false
end
"""


def mutate_v3_script(xml: str) -> tuple[str, str]:
    lua, _, _ = get_script(xml)
    if lua in (V3_SCRIPT, LOOP_SCRIPT, GESTURES_SCRIPT):
        return xml, "v3-script: already current, skipped"
    return set_script(xml, V3_SCRIPT), (f"v3-script: root Lua replaced ({len(lua.splitlines())} "
                                        f"-> {len(V3_SCRIPT.splitlines())} lines)")


GRID_PRESS_TRIGGER = "<triggers><trigger><var>x</var><condition>RISE</condition></trigger></triggers>"
GRID_PRESS_PATH = "<value>/grid/press</value>"


def mutate_grid_release(xml: str) -> tuple[str, str]:
    """Clone each set pad's /grid/press message as /grid/release on the finger's lift (FALL).
    The owner, 2026-10-18: "let's make that hold to change pad update everywhere including the
    OSC surface". A pad that already sends the release is left alone."""
    added = 0
    for span in sorted((s for s in index_nodes(xml) if re.fullmatch(r"cell_\d_\d", s.name or "")),
                       key=lambda s: s.start, reverse=True):
        node = xml[span.start:span.end]
        if "<value>/grid/release</value>" in node:
            continue
        m = re.search(r"<osc>(?:(?!</osc>).)*" + re.escape(GRID_PRESS_PATH) + r"(?:(?!</osc>).)*</osc>", node, re.S)
        if not m or m.group(0).count(GRID_PRESS_TRIGGER) != 1:
            raise RuntimeError(f"{span.name}: /grid/press message not in the expected shape")
        release = (m.group(0).replace(GRID_PRESS_TRIGGER, GRID_PRESS_TRIGGER.replace("RISE", "FALL"))
                   .replace(GRID_PRESS_PATH, "<value>/grid/release</value>"))
        node = node[:m.end()] + release + node[m.end():]
        xml = xml[:span.start] + node + xml[span.end:]
        added += 1
    if not added:
        return xml, "grid-release: every set pad already sends /grid/release, skipped"
    return xml, f"grid-release: /grid/release on the lift added to {added} set pads"


# ---- LOOP tab (2026-10-29) ----------------------------------------------------
# A fourth page for a solo musician playing a duo grid against her own loop (the
# session's 'loopOf' lane; see ofxMarkSynth audio/Looper.hpp). Built like LIVE:
# every widget is a clone of one of LIVE's own, with its OSC path rewritten.
#   record button /loop/record  LOOP starts a loop, STOP LOOP closes it, NEW LOOP replaces it
#   play button   /loop/stop    STOP silences the loop, PLAY plays it from the top
#   level fader   /loop/level   the loop in her headphones
#   position bar  /loop/pos     playhead (while recording: the 60 s maximum used)
#   length label  /loop/length  "12.3 s"
# The state lamp, the record button's colour and both buttons' captions come
# from /loop/state and /loop/active in the root script: a caption always says
# what a press does now.

LOOP_TAB_X, LOOP_TAB_W = (16, 170, 324, 478), 146   # four tabs between the 16px margins
LOOP_REC = (0.90, 0.22, 0.22, 1)
LOOP_HINTS = ("LOOP records. STOP LOOP closes the loop and plays it.",
              "STOP silences the loop. PLAY plays it again from the top.",
              "NEW LOOP records a new loop in its place (60 s at most).")


def _build_loop(live: str) -> str:
    head, kids = split_group(live)
    k = _by_name(kids)
    _, ikids = split_group(k["input0"])
    ik = _by_name(ikids)
    head = n_name(head + "<children></children></node>", "loopTab")
    head = n_bool(n_frame(head, 0, 0, 640, V3_PAGE_H), "visible", False)
    head = _strip_ids(head[:head.index("<children>")])
    out = [_label(k["hdrSynth"], "hdrLoop", (12, 8, 616, 20), "LOOP")]
    out.append(_label(k["hdrSynth"], "loopState", (16, 36, 608, 64), "EMPTY", 40))
    length = n_osc(_strip_ids(ik["db"]), "/input/0/db", "/loop/length")
    out.append(n_int(n_text(n_frame(n_name(length, "loopLength"), 16, 104, 608, 28), ""), "textSize", 20))
    pos = n_osc(_strip_ids(ik["level"]), "/input/0/level", "/loop/pos")
    out.append(n_frame(n_name(pos, "loopPos"), 16, 144, 24, 560))
    for name, path, frame, cap, size, colour in (
            ("loopRecord", "/loop/record", (52, 144, 372, 560), "LOOP", 48, LOOP_REC),
            ("loopStop", "/loop/stop", (436, 144, 120, 560), "STOP", 24, None)):
        b = n_frame(n_name(n_osc(_strip_ids(ik["reset"]), "/input/0/reset", path), name), *frame)
        out.append(n_colour(b, "color", colour) if colour else b)
        out.append(_label(ik["resetLabel"], name + "Label", frame, cap, size))
    level = n_osc(_strip_ids(ik["gain"]), "/input/0/gain", "/loop/level")
    out.append(n_frame(n_name(level, "loopLevel"), 568, 144, 56, 560))
    out.append(_label(ik["resetLabel"], "loopLevelLabel", (560, 708, 72, 20), "level", 14))
    for i, text in enumerate(LOOP_HINTS):
        out.append(_label(k["hdrSynth"], f"loopHint{i}", (16, 740 + 30 * i, 608, 24), text, 14))
    return join_group(head, out)


def mutate_loop_page(xml: str) -> tuple[str, str]:
    if any(s.name == "loopTab" for s in index_nodes(xml)):
        return xml, "loop-page: loopTab already present, skipped"
    kids = root_children(xml)
    names = [k.name for k in kids]
    want = list(V3_PAGES) + ["tab_1", "tabLabel_1", "tab_2", "tabLabel_2", "tab_3", "tabLabel_3"]
    if names != want:
        raise RuntimeError(f"loop-page: unexpected root children {names}")
    by = {k.name: k for k in kids}
    loop = _build_loop(by["liveTab"].text)

    tab4 = n_name(_strip_ids(by["tab_3"].text), "tab_4")
    anchor = "<conversion>INTEGER</conversion><value>3</value>"
    if tab4.count(anchor) != 1:
        raise RuntimeError("loop-page: tab_3's page argument not in the expected shape")
    tab4 = tab4.replace(anchor, anchor.replace(">3<", ">4<"), 1)
    lab4 = n_text(n_name(_strip_ids(by["tabLabel_3"].text), "tabLabel_4"), "LOOP")
    tabs = []
    for i, (b, lb) in enumerate(((by["tab_1"].text, by["tabLabel_1"].text),
                                 (by["tab_2"].text, by["tabLabel_2"].text),
                                 (by["tab_3"].text, by["tabLabel_3"].text), (tab4, lab4))):
        f = Span(b, 0, len(b), 0).frame
        lf = Span(lb, 0, len(lb), 0).frame
        tabs += [n_frame(b, LOOP_TAB_X[i], f["y"], LOOP_TAB_W, f["h"]),
                 n_frame(lb, LOOP_TAB_X[i], lf["y"], LOOP_TAB_W, lf["h"])]

    i = by["liveTab"].end
    j = kids[-1].end
    xml = xml[:i] + loop + "".join(tabs) + xml[j:]
    return xml, ("loop-page: LOOP (loopTab: state lamp, length, position bar, LOOP and STOP "
                 "buttons, monitor level, three hints); tabs SET / MIX / LIVE / LOOP")


def mutate_loop_hints(xml: str) -> tuple[str, str]:
    if not any(s.name == "loopTab" for s in index_nodes(xml)):
        return xml, "loop-hints: no loopTab, skipped"
    changed = 0
    for i, text in enumerate(LOOP_HINTS):
        span = find_node(xml, f"loopHint{i}")
        node = n_text(span.text, text)
        if node != span.text:
            xml = xml[:span.start] + node + xml[span.end:]
            changed += 1
    if not changed:
        return xml, "loop-hints: already current, skipped"
    return xml, f"loop-hints: {changed} hint line(s) rewritten"


LOOP_SCRIPT_SPLICES = (
    ("-- sharksynth root script, v3 (2026-10-02): three tabs, SET / MIX / LIVE.\n",
     "-- sharksynth root script, v3 (2026-10-02): three tabs, SET / MIX / LIVE;\n"
     "-- LOOP added 2026-10-29 for a solo musician's looper.\n"),
    ("local PAGES = {'gridTab', 'ctlTab', 'liveTab'}\n",
     "local PAGES = {'gridTab', 'ctlTab', 'liveTab', 'loopTab'}\n"),
    ("function onReceiveOSC(message, connections)\n",
     """-- ---- LOOP tab --------------------------------------------------------------
-- /loop/state: 0 empty, 1 recording, 2 looping, 3 stopped. /loop/active 0 means
-- the session has no looper lane. The lamp and the LOOP button share a colour.
local loopActive, loopState = false, 0
local LOOP_TEXT = { [0] = 'EMPTY', 'RECORDING', 'LOOPING', 'STOPPED' }
local LOOP_REC_TEXT = { [0] = 'LOOP', 'STOP LOOP', 'NEW LOOP', 'NEW LOOP' }
local LOOP_COLOR = { [0] = {0.34, 0.36, 0.42}, {0.90, 0.22, 0.22}, {0.36, 0.82, 0.44},
                     {1.00, 0.69, 0.19} }
local function renderLoop()
  local page = self.children.loopTab
  if not page then return end
  local text, c = 'NO LOOPER IN THIS SESSION', LOOP_COLOR[0]
  if loopActive then
    text = LOOP_TEXT[loopState] or ''
    c = LOOP_COLOR[loopState] or LOOP_COLOR[0]
  end
  local col = Color(c[1], c[2], c[3], 1.0)
  if page.children.loopState then
    page.children.loopState.values.text = text
    page.children.loopState.textColor = col
  end
  if page.children.loopRecord then page.children.loopRecord.color = col end
  -- Captions say what a press does now. The play button only acts on a loop that
  -- exists, so it greys out while empty or recording.
  local rec, play, live = 'LOOP', 'PLAY', false
  if loopActive then
    rec = LOOP_REC_TEXT[loopState] or 'LOOP'
    play = (loopState == 2) and 'STOP' or 'PLAY'
    live = (loopState == 2 or loopState == 3)
  end
  if page.children.loopRecordLabel then page.children.loopRecordLabel.values.text = rec end
  if page.children.loopStopLabel then
    page.children.loopStopLabel.values.text = play
    if live then page.children.loopStopLabel.textColor = Color(1.0, 1.0, 1.0, 1.0)
    else page.children.loopStopLabel.textColor = Color(0.40, 0.42, 0.48, 1.0) end
  end
end

function onReceiveOSC(message, connections)
"""),
    ("  if path == '/grid/cells' then\n",
     """  if path == '/loop/active' or path == '/loop/state' then
    local v = (#args >= 1) and args[1].value or 0
    if path == '/loop/active' then loopActive = (v ~= 0) else loopState = v end
    renderLoop()
    return true
  end
  if path == '/grid/cells' then
"""),
)


def _loop_script() -> str:
    lua = V3_SCRIPT
    for old, new in LOOP_SCRIPT_SPLICES:
        if lua.count(old) != 1:
            raise RuntimeError(f"loop-script: anchor not unique: {old!r}")
        lua = lua.replace(old, new, 1)
    return lua


LOOP_SCRIPT = _loop_script()


def mutate_loop_script(xml: str) -> tuple[str, str]:
    if not any(s.name == "loopTab" for s in index_nodes(xml)):
        return xml, "loop-script: no loopTab, skipped"
    lua, _, _ = get_script(xml)
    if lua in (LOOP_SCRIPT, GESTURES_SCRIPT):
        return xml, "loop-script: already current, skipped"
    return set_script(xml, LOOP_SCRIPT), "loop-script: root Lua gains the LOOP tab"


# --------------------------------------------------------------------------- #
# GESTURES, the fifth tab (2026-11-13, named PRINTS until 2026-12-22): the gesture desk
# --------------------------------------------------------------------------- #
# The artist plays marks from the past into the world now playing (ofxMarkSynth
# docs/dev/gestures.md). The tab is the GESTURES row of the GUI's Perform tab
# again, on the same settings the engine holds for both:
#   12 slots      /gesture/<i>/fire      a press fires that gesture
#                 /gesture/<i>/name, /length, /playing, /active   from the host
#   carrier row   /gesture/carrier k     0 AUTO, k the k-th drawn layer of the world
#   place square  /gesture/place n       a cell of 5 x 5 over the canvas, row-major
#   WHERE IT WAS DRAWN   /gesture/asdrawn
#   size, opacity /gesture/size, /gesture/opacity
#   STOP ALL      /gesture/stop
# The carrier row's names and lamps come from /gesture/carriers, the ring on
# the place square from /gesture/place, both in the root script. Every widget
# is a clone of one the file already has.

GESTURES_TAB_X, GESTURES_TAB_W = (16, 139, 262, 385, 508), 116   # five tabs between the 16px margins
GESTURE_SLOTS, GESTURE_COLS = 12, 4
CARRIER_SLOTS = 8
PLACE_GRID = 5
GESTURE_AMBER = (1.0, 0.69, 0.19, 1)
GESTURE_DIM = (0.2, 0.21, 0.26, 1)
GESTURE_FIRE = (0.20, 0.55, 0.60, 1)   # the fire buttons: a colour no other tab uses for a press


def _const_int_button(page_btn: str, name: str, frame, path: str, value: int) -> str:
    """A press button that sends `path value`: a page button with its path and
    its one constant argument rewritten."""
    b = n_osc(n_name(_strip_ids(page_btn), name), "/grid/page", path)
    anchor = "<conversion>INTEGER</conversion><value>1</value>"
    if b.count(anchor) != 1:
        raise RuntimeError("gestures-page: page_1's argument not in the expected shape")
    b = b.replace(anchor, anchor.replace(">1<", f">{value}<"), 1)
    return n_bool(n_colour(n_frame(b, *frame), "color", GESTURE_DIM), "visible", True)


def _gesture_slot(i: int, input0: str) -> str:
    """One gesture: a progress bar, a fire button, its name and its length."""
    head, kids = split_group(_strip_ids(input0))
    k = _by_name(kids)
    col, row = i % GESTURE_COLS, i // GESTURE_COLS
    head = n_frame(n_name(head + "<children></children></node>", f"gesture{i}"),
                   16 + 154 * col, 60 + 116 * row, 146, 108)
    head = head[:head.index("<children>")]
    base = f"/gesture/{i}"
    # Named by slot: a name that repeats across the slots could not be found by name.
    playing = n_name(n_osc(k["level"], "/input/0/level", base + "/playing"), f"gesturePlaying_{i}")
    playing = n_frame(playing, 0, 0, 10, 108)
    fire = n_frame(n_name(n_osc(k["reset"], "/input/0/reset", base + "/fire"), f"gestureFire_{i}"), 14, 0, 132, 108)
    fire = n_colour(fire, "color", GESTURE_FIRE)
    name = n_name(n_osc(k["name"], "/input/0/name", base + "/name"), f"gestureName_{i}")
    name = n_int(n_text(n_frame(name, 16, 30, 128, 24), ""), "textSize", 15)
    length = n_name(n_osc(k["db"], "/input/0/db", base + "/length"), f"gestureLength_{i}")
    length = n_int(n_text(n_frame(length, 16, 58, 128, 18), ""), "textSize", 12)
    return join_group(head, [playing, fire, name, length])


def _build_gestures(live: str, grid: str) -> str:
    head, kids = split_group(live)
    k = _by_name(kids)
    _, ikids = split_group(k["input0"])
    ik = _by_name(ikids)
    _, gkids = split_group(grid)
    g = _by_name(gkids)
    head = n_name(head + "<children></children></node>", "gesturesTab")
    head = n_bool(n_frame(head, 0, 0, 640, V3_PAGE_H), "visible", False)
    head = _strip_ids(head[:head.index("<children>")])

    out = [_label(k["hdrSynth"], "hdrGestures", (12, 8, 616, 20), "GESTURES")]
    status = n_osc(_strip_ids(ik["db"]), "/input/0/db", "/gesture/status")
    out.append(n_int(n_text(n_frame(n_name(status, "gesturesStatus"), 16, 30, 608, 24), ""), "textSize", 16))
    for i in range(GESTURE_SLOTS):
        out.append(_gesture_slot(i, k["input0"]))

    out.append(_label(k["hdrSynth"], "hdrCarrier", (12, 410, 616, 20), "CARRIER: THE LAYER THAT TAKES THE INK"))
    for c in range(CARRIER_SLOTS):
        frame = (16 + 76 * c, 434, 72, 52)
        out.append(_const_int_button(g["page_1"], f"carrier_{c}", frame, "/gesture/carrier", c))
    for c in range(CARRIER_SLOTS):   # the names sit ON the buttons, so they draw after them
        x = 16 + 76 * c
        out.append(n_bool(_label(g["pageLabel_1"], f"carrierLabel_{c}", (x, 440, 72, 20), "AUTO" if c == 0 else "", 11),
                          "visible", True))
        out.append(n_bool(_label(g["pageLabel_1"], f"carrierLabel2_{c}", (x, 460, 72, 20), "", 11), "visible", True))

    out.append(_label(k["hdrSynth"], "hdrPlace", (12, 496, 304, 20), "PLACE ON THE CANVAS"))
    out.append(n_bool(n_frame(n_name(_strip_ids(g["qframe_0"]), "placeFrame"), 14, 518, 304, 264), "visible", True))
    for n in range(PLACE_GRID * PLACE_GRID):
        col, row = n % PLACE_GRID, n // PLACE_GRID
        out.append(_const_int_button(g["page_1"], f"place_{n}", (18 + 60 * col, 522 + 52 * row, 56, 48),
                                     "/gesture/place", n))
    out.append(n_bool(n_frame(n_name(_strip_ids(g["padRing"]), "placeRing"), 15, 519, 62, 54), "visible", False))
    drawn = (16, 790, 300, 42)
    out.append(n_colour(n_frame(n_name(n_osc(_strip_ids(ik["reset"]), "/input/0/reset", "/gesture/asdrawn"),
                                       "asDrawn"), *drawn), "color", GESTURE_DIM))
    out.append(_label(ik["resetLabel"], "asDrawnLabel", drawn, "WHERE IT WAS DRAWN", 14))

    out.append(_label(k["hdrSynth"], "hdrInk", (332, 496, 292, 20), "SIZE AND OPACITY"))
    for name, path, x, cap in (("gestureSize", "/gesture/size", 340, "size"),
                               ("gestureOpacity", "/gesture/opacity", 424, "opacity")):
        fader = n_osc(_strip_ids(ik["gain"]), "/input/0/gain", path)
        out.append(n_frame(n_name(fader, name), x, 522, 60, 232))
        out.append(_label(ik["resetLabel"], name + "Label", (x - 12, 758, 84, 20), cap, 14))
    stop = (508, 522, 116, 232)
    out.append(n_colour(n_frame(n_name(n_osc(_strip_ids(ik["reset"]), "/input/0/reset", "/gesture/stop"),
                                       "gestureStop"), *stop), "color", GESTURE_AMBER))
    out.append(_label(ik["resetLabel"], "gestureStopLabel", stop, "STOP ALL", 18))
    out.append(_label(k["hdrSynth"], "gesturesHint", (332, 790, 292, 42), "A PRESS FIRES WITH WHAT IS SET HERE", 12))
    return join_group(head, out)


# Until 2026-12-22 the engine called a gesture a fingerprint, and this tab was PRINTS. A layout
# that carries that tab takes the names of now: the page and its widgets (printsTab ->
# gesturesTab, printFire_3 -> gestureFire_3), their OSC addresses (/fingerprint/... ->
# /gesture/...), the page's heading and the tab's label. gestures-script then gives it the root
# script of now. The host knows the new addresses alone, so the layout on the iPad and the
# app must come from the same side of the rename.
OLD_GESTURE_NAME = re.compile(r"<key>name</key><value>(hdrPrints|prints(?:Tab|Status|Hint)|"
                              r"print(?:\d+|(?:Playing|Fire|Name|Length)_\d+|(?:Size|Opacity|Stop)(?:Label)?))</value>")
OLD_GESTURE_PATH = "<value>/fingerprint/"
OLD_GESTURE_TEXTS = (("<default>FINGERPRINTS</default>", "<default>GESTURES</default>"),   # the page's heading
                     ("<default>PRINTS</default>", "<default>GESTURES</default>"))         # the tab's label


def _gesture_name(old: str) -> str:
    if old == "hdrPrints":
        return "hdrGestures"
    return ("gestures" + old[len("prints"):]) if old.startswith("prints") else ("gesture" + old[len("print"):])


def mutate_gestures_rename(xml: str) -> tuple[str, str]:
    if not any(s.name == "printsTab" for s in index_nodes(xml)):
        return xml, "gestures-rename: no printsTab to rename, skipped"
    if any(s.name == "gesturesTab" for s in index_nodes(xml)):
        raise RuntimeError("gestures-rename: the layout has both printsTab and gesturesTab")
    for old, _ in OLD_GESTURE_TEXTS:
        if xml.count(old) != 1:
            raise RuntimeError(f"gestures-rename: expected one {old}")
    xml, names = OLD_GESTURE_NAME.subn(lambda m: f"<key>name</key><value>{_gesture_name(m.group(1))}</value>", xml)
    paths = xml.count(OLD_GESTURE_PATH)
    xml = xml.replace(OLD_GESTURE_PATH, "<value>/gesture/")
    for old, new in OLD_GESTURE_TEXTS:
        xml = xml.replace(old, new)
    return xml, (f"gestures-rename: {names} widgets and {paths} addresses of the PRINTS tab take the gesture "
                 "names; its heading and its tab read GESTURES")


def mutate_gestures_page(xml: str) -> tuple[str, str]:
    if any(s.name == "gesturesTab" for s in index_nodes(xml)):
        return xml, "gestures-page: gesturesTab already present, skipped"
    kids = root_children(xml)
    names = [k.name for k in kids]
    want = list(V3_PAGES) + ["loopTab"] + [n for i in range(1, 5) for n in (f"tab_{i}", f"tabLabel_{i}")]
    if names != want:
        raise RuntimeError(f"gestures-page: unexpected root children {names}")
    by = {k.name: k for k in kids}
    gestures = _build_gestures(by["liveTab"].text, by["gridTab"].text)

    tab5 = n_name(_strip_ids(by["tab_4"].text), "tab_5")
    anchor = "<conversion>INTEGER</conversion><value>4</value>"
    if tab5.count(anchor) != 1:
        raise RuntimeError("gestures-page: tab_4's page argument not in the expected shape")
    tab5 = tab5.replace(anchor, anchor.replace(">4<", ">5<"), 1)
    lab5 = n_text(n_name(_strip_ids(by["tabLabel_4"].text), "tabLabel_5"), "GESTURES")
    pairs = [(by[f"tab_{i}"].text, by[f"tabLabel_{i}"].text) for i in range(1, 5)] + [(tab5, lab5)]
    tabs = []
    for i, (b, lb) in enumerate(pairs):
        f = Span(b, 0, len(b), 0).frame
        lf = Span(lb, 0, len(lb), 0).frame
        tabs += [n_frame(b, GESTURES_TAB_X[i], f["y"], GESTURES_TAB_W, f["h"]),
                 n_frame(lb, GESTURES_TAB_X[i], lf["y"], GESTURES_TAB_W, lf["h"])]

    i = by["loopTab"].end
    j = kids[-1].end
    xml = xml[:i] + gestures + "".join(tabs) + xml[j:]
    return xml, (f"gestures-page: GESTURES (gesturesTab: {GESTURE_SLOTS} gesture slots, the carrier row, the place "
                 "square, size, opacity, STOP ALL); tabs SET / MIX / LIVE / LOOP / GESTURES")


GESTURES_SCRIPT_SPLICES = (
    ("-- LOOP added 2026-10-29 for a solo musician's looper.\n",
     "-- LOOP added 2026-10-29 for a solo musician's looper; GESTURES added 2026-11-13,\n"
     "-- the gesture desk (named PRINTS until 2026-12-22).\n"),
    ("local PAGES = {'gridTab', 'ctlTab', 'liveTab', 'loopTab'}\n",
     "local PAGES = {'gridTab', 'ctlTab', 'liveTab', 'loopTab', 'gesturesTab'}\n"),
    ("function onReceiveOSC(message, connections)\n",
     """-- ---- GESTURES tab ------------------------------------------------------------
-- The gesture desk. /gesture/carriers: the chosen slot (0 AUTO), then 8
-- names and 8 states (0 no layer, 1 shows, 2 hidden). The chosen one is bright;
-- a hidden layer is amber, because ink laid on it waits for its fader.
local function renderCarriers(chosen, names, states)
  local page = self.children.gesturesTab
  if not page then return end
  for k = 0, 7 do
    local btn = page.children['carrier_' .. k]
    local l1 = page.children['carrierLabel_' .. k]
    local l2 = page.children['carrierLabel2_' .. k]
    local name = names[k + 1] or ''
    local state = states[k + 1] or 0
    local shown = (state ~= 0)
    local a, b = name:match('^(.-)\\n(.*)$')
    local c
    if state == 2 then c = Color(1.00, 0.69, 0.19, 1.0)
    elseif k == chosen then c = Color(1.0, 1.0, 1.0, 1.0)
    else c = Color(0.50, 0.52, 0.58, 1.0) end
    if btn then
      btn.visible = shown
      if k == chosen then btn.color = Color(0.80, 0.84, 0.92, 1.0)
      else btn.color = Color(0.20, 0.21, 0.26, 1.0) end
    end
    if l1 then
      l1.visible = shown
      l1.values.text = a or name
      l1.textColor = c
      -- one line sits in the middle of the button, two lines share it
      if b then l1.frame.y = 440 else l1.frame.y = 450 end
    end
    if l2 then
      l2.visible = shown
      l2.values.text = b or ''
      l2.textColor = c
    end
  end
end

-- /gesture/place: the cell chosen in the 5 x 5 square over the canvas, or
-- -1 for where the marks were made. The ring sits on the cell; WHERE IT WAS
-- DRAWN reads bright while it holds.
local function renderPlace(cell)
  local page = self.children.gesturesTab
  if not page then return end
  local ring = page.children.placeRing
  local target = nil
  if cell >= 0 then target = page.children['place_' .. cell] end
  if ring then
    if target then
      ring.frame.x = target.frame.x - 3
      ring.frame.y = target.frame.y - 3
      ring.frame.w = target.frame.w + 6
      ring.frame.h = target.frame.h + 6
    end
    ring.visible = (target ~= nil)
  end
  local drawn = page.children.asDrawnLabel
  if drawn then
    if target then drawn.textColor = Color(0.50, 0.52, 0.58, 1.0)
    else drawn.textColor = Color(1.0, 1.0, 1.0, 1.0) end
  end
end

function onReceiveOSC(message, connections)
"""),
    ("  if path == '/loop/active' or path == '/loop/state' then\n",
     """  local gs = path:match('^/gesture/(%d+)/active$')
  if gs then
    local slot = onPage('gesturesTab', 'gesture' .. gs)
    if slot then slot.visible = (#args >= 1) and (args[1].value ~= 0) or false end
    return true
  end
  if path == '/gesture/carriers' then
    local chosen = (#args >= 1) and args[1].value or 0
    local names, states = {}, {}
    for k = 1, 8 do
      names[k] = (args[k + 1] and args[k + 1].value) or ''
      states[k] = (args[k + 9] and args[k + 9].value) or 0
    end
    renderCarriers(chosen, names, states)
    return true
  end
  if path == '/gesture/place' then
    renderPlace((#args >= 1) and args[1].value or -1)
    return true
  end
  if path == '/loop/active' or path == '/loop/state' then
"""),
)


def _gestures_script() -> str:
    lua = LOOP_SCRIPT
    for old, new in GESTURES_SCRIPT_SPLICES:
        if lua.count(old) != 1:
            raise RuntimeError(f"gestures-script: anchor not unique: {old!r}")
        lua = lua.replace(old, new, 1)
    return lua


GESTURES_SCRIPT = _gestures_script()


def mutate_gestures_script(xml: str) -> tuple[str, str]:
    if not any(s.name == "gesturesTab" for s in index_nodes(xml)):
        return xml, "gestures-script: no gesturesTab, skipped"
    lua, _, _ = get_script(xml)
    if lua == GESTURES_SCRIPT:
        return xml, "gestures-script: already current, skipped"
    return set_script(xml, GESTURES_SCRIPT), "gestures-script: root Lua gains the GESTURES tab"


def _is_v3(xml: str) -> bool:
    return any(s.name == "liveTab" for s in index_nodes(xml))


def _pre_v3(fn):
    """The two-tab mutations assume an evenly pitched 8x8; v3's quadrant gutter
    breaks that on purpose, so once v3 is in they have nothing left to do."""
    def wrapped(xml):
        if _is_v3(xml):
            return xml, f"{fn.__name__.replace('mutate_', '').replace('_', '-')}: superseded by v3, skipped"
        return fn(xml)
    return wrapped


MUTATIONS = [
    ("state-lamps", _pre_v3(mutate_state_lamps)),
    ("grid-clamp", _pre_v3(mutate_grid_clamp)),
    ("grid-reflow", _pre_v3(mutate_grid_reflow)),
    ("grid-row-7", _pre_v3(mutate_grid_row)),
    ("page-split", _pre_v3(mutate_page_split)),
    ("page-tabs", _pre_v3(mutate_page_tabs)),
    ("page-canvas", mutate_page_canvas),
    ("page-script", _pre_v3(mutate_page_script)),
    ("v3-pages", mutate_v3_pages),
    ("v3-script", mutate_v3_script),
    ("grid-release", mutate_grid_release),
    ("loop-page", mutate_loop_page),
    ("loop-script", mutate_loop_script),
    ("loop-hints", mutate_loop_hints),
    ("gestures-rename", mutate_gestures_rename),
    ("gestures-page", mutate_gestures_page),
    ("gestures-script", mutate_gestures_script),
]


# --------------------------------------------------------------------------- #
# inventory + structural diff
# --------------------------------------------------------------------------- #

def inventory(xml: str) -> dict[str, dict]:
    """path -> {type, frame, osc} for every node, keyed by name-path."""
    root = ET.fromstring(xml).find("node")
    out: dict[str, dict] = {}

    def prop(node, key):
        for pr in node.find("properties").findall("property"):
            if pr.find("key").text == key:
                v = pr.find("value")
                if len(list(v)):
                    return {c.tag: c.text for c in v}
                return v.text
        return None

    def osc(node):
        msgs = node.find("messages")
        if msgs is None:
            return None
        paths = []
        for o in msgs.findall("osc"):
            bits = [p.findtext("value", "") for p in o.find("path").findall("partial")]
            argnode = o.find("arguments")
            args = ([p.findtext("value", "") for p in argnode.findall("partial")]
                    if argnode is not None else [])
            off = "" if o.findtext("enabled") == "1" else "[off] "
            paths.append(off + "".join(bits) + (" " + " ".join(args) if args else ""))
        return "; ".join(paths) or None

    def walk(node, path):
        name = prop(node, "name") or "?"
        here = f"{path}/{name}"
        f = prop(node, "frame") or {}
        out[here] = {
            "type": node.get("type"),
            "frame": tuple(f.get(k) for k in "xywh") if f else None,
            "osc": osc(node),
            "color": prop(node, "color"),
            "visible": prop(node, "visible"),
        }
        kids = node.find("children")
        for k in (kids.findall("node") if kids is not None else []):
            walk(k, here)

    walk(root, "")
    return out


def structural_diff(old_xml: str, new_xml: str) -> str:
    a, b = inventory(old_xml), inventory(new_xml)
    lines: list[str] = []
    added = [k for k in b if k not in a]
    removed = [k for k in a if k not in b]
    changed = [k for k in a if k in b and a[k] != b[k]]

    # A re-parented node looks like one removal plus one addition, which for a
    # whole band is a hundred lines of noise hiding the few real changes.  Pair
    # them back up: same trailing path below the root, byte-identical record.
    moves = []
    for k in list(removed):
        if "/" not in k[1:]:
            continue
        tail = k[k.index("/", 1):]
        hits = [j for j in added if j.endswith(tail) and b[j] == a[k]]
        if len(hits) == 1:
            moves.append((k, hits[0]))
            removed.remove(k)
            added.remove(hits[0])

    lines.append(f"nodes: {len(a)} -> {len(b)}  (+{len(added)} / -{len(removed)} / "
                 f"~{len(changed)} / moved {len(moves)})")
    buckets: dict[tuple[str, str], list[str]] = {}
    for old, new in moves:
        tail = old[old.index("/", 1):]
        buckets.setdefault((old[:-len(tail)], new[:-len(tail)]), []).append(tail)
    for (src_path, dst), tails in sorted(buckets.items()):
        lines.append(f"  > {len(tails)} nodes re-parented {src_path or '/'} -> {dst}, "
                     f"frames unchanged (e.g. {', '.join(sorted(tails)[:3])})")
    for k in added:
        lines.append(f"  + {k}  {b[k]['type']} frame={b[k]['frame']} osc={b[k]['osc']}")
    for k in removed:
        lines.append(f"  - {k}  {a[k]['type']}")
    for k in changed:
        deltas = [f"{f}: {a[k][f]} -> {b[k][f]}" for f in a[k] if a[k][f] != b[k][f]]
        lines.append(f"  ~ {k}  " + "; ".join(deltas))

    old_lua, _, _ = get_script(old_xml)
    new_lua, _, _ = get_script(new_xml)
    if old_lua != new_lua:
        lines.append(f"\nroot script: {len(old_lua.splitlines())} -> "
                     f"{len(new_lua.splitlines())} lines")
        lines += list(difflib.unified_diff(
            old_lua.splitlines(), new_lua.splitlines(),
            "root script (before)", "root script (after)", lineterm="", n=1))
    else:
        lines.append("\nroot script: unchanged")
    return "\n".join(lines)


# --------------------------------------------------------------------------- #
# checks
# --------------------------------------------------------------------------- #

def name_counts(xml: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for span in index_nodes(xml):
        if span.name:
            counts[span.name] = counts.get(span.name, 0) + 1
    return counts


def check_v3(xml: str, notes: list[str]) -> list[str]:
    """The three-tab layout: pages, pads, buttons, tabs and the script's hooks."""
    root = index_nodes(xml)[0]
    rw, rh = root.frame["w"], root.frame["h"]
    names = [s.name for s in root_children(xml)]
    has_loop = "loopTab" in names
    has_gestures = "gesturesTab" in names
    page_names = list(V3_PAGES) + (["loopTab"] if has_loop else []) + (["gesturesTab"] if has_gestures else [])
    want = page_names + [n for i in range(1, len(page_names) + 1) for n in (f"tab_{i}", f"tabLabel_{i}")]
    notes.append(f"root children: {names}" + (" -- as expected" if names == want
                                               else f" -- EXPECTED {want}"))
    pages = [find_node(xml, n) for n in page_names]
    bad = [p.name for p in pages if (p.frame["x"], p.frame["y"], p.frame["w"], p.frame["h"])
           != (0, 0, rw, V3_PAGE_H)]
    notes.append(f"pages share one rect (0,0,{rw},{V3_PAGE_H})"
                 + (f" -- MISPLACED: {bad}" if bad else ""))
    lit = [p.name for p in pages if p.prop("visible") == "1"]
    notes.append(f"exactly one page visible on load: {lit}"
                 + ("" if lit == [V3_PAGES[0]] else " -- WARNING"))
    for p in pages:
        kids = [s for s in direct_children(xml, p) if s.frame]
        spill = [s.name for s in kids
                 if s.frame["x"] < 0 or s.frame["y"] < 0
                 or s.frame["x"] + s.frame["w"] > rw or s.frame["y"] + s.frame["h"] > V3_PAGE_H]
        notes.append(f"{p.name}: {len(kids)} children"
                     + (f" -- OVERFLOWS: {spill}" if spill else ", all inside the page"))
        # Group children (strips, slots) must sit inside their own group too.
        for g in kids:
            if g.type != "GROUP":
                continue
            out = [c.name for c in direct_children(xml, g) if c.frame and (
                c.frame["x"] + c.frame["w"] > g.frame["w"] or c.frame["y"] + c.frame["h"] > g.frame["h"])]
            if out:
                notes.append(f"  WARNING {p.name}/{g.name} children overflow it: {out}")

    grid = find_node(xml, "gridTab")
    gk = {s.name: s for s in direct_children(xml, grid)}
    cells = [n for n in gk if re.fullmatch(r"cell_\d_\d", n)]
    sws = [n for n in gk if re.fullmatch(r"sw_\d_\d", n)]
    notes.append(f"SET: {len(cells)}/64 pads, {len(sws)}/64 swatches")
    misfit = [n for n in cells if gk.get("sw" + n[4:]) is None
              or gk["sw" + n[4:]].frame != gk[n].frame]
    notes.append("every pad sits exactly on its swatch" if not misfit
                 else f"WARNING pad/swatch frames differ: {misfit[:6]}")
    order = [s.name for s in direct_children(xml, grid)]
    behind = all(order.index("sw" + n[4:]) < order.index(n) for n in cells)
    notes.append("swatches draw behind their pads" if behind else "WARNING a swatch draws over its pad")
    touch = [gk[n] for n in gk if n.startswith(("cell_", "page_")) or n == "home"]
    boxes = [(s.name, s.frame["x"], s.frame["y"], s.frame["x"] + s.frame["w"],
              s.frame["y"] + s.frame["h"]) for s in touch]
    clashes = [f"{p[0]}/{q[0]}" for i, p in enumerate(boxes) for q in boxes[i + 1:]
               if p[1] < q[3] and q[1] < p[3] and p[2] < q[4] and q[2] < p[4]]
    notes.append(f"no two of the {len(touch)} SET touch targets overlap" if not clashes
                 else f"WARNING touch targets overlap: {clashes[:6]}")
    for q in range(4):
        f = gk[f"qframe_{q}"].frame
        inside = [n for n in cells
                  if ((0 if int(n[7]) < 4 else 2) + (0 if int(n[5]) < 4 else 1)) == q]
        stray = [n for n in inside if not (f["x"] <= gk[n].frame["x"]
                 and gk[n].frame["x"] + gk[n].frame["w"] <= f["x"] + f["w"]
                 and f["y"] <= gk[n].frame["y"]
                 and gk[n].frame["y"] + gk[n].frame["h"] <= f["y"] + f["h"])]
        if len(inside) != 16 or stray:
            notes.append(f"WARNING quadrant {q}: {len(inside)} pads, outside frame: {stray}")
    notes.append("each quadrant frame holds its 16 pads")

    live = find_node(xml, "liveTab")
    lk = [s.name for s in direct_children(xml, live)]
    notes.append(f"LIVE: {sum(n.startswith('agency') and n[6:].isdigit() for n in lk)} agency "
                 f"slots, {sum(n.startswith('input') for n in lk)} input strips")

    tabs = [find_node(xml, n) for n in want[len(page_names):]]
    top = min(t.frame["y"] for t in tabs)
    base = max(t.frame["y"] + t.frame["h"] for t in tabs)
    notes.append(f"tab row y={top}..{base}"
                 + (" -- clear of the pages and inside the canvas"
                    if top >= V3_PAGE_H and base <= rh else " -- WARNING"))
    sends = [t.name for t in tabs if "<enabled>1</enabled>" in t.text]
    notes.append("tab buttons send nothing to the host" if not sends
                 else f"WARNING tabs have live OSC: {sends}")

    lua, _, _ = get_script(xml)
    for hook in ("showPage", "/layer/(%d+)/state", "/layer/(%d+)/name", "/input/(%d+)/active", "/grid/state",
                 "/grid/labels", "/grid/quadrants", "/grid/now", "/grid/pages", "/mix/heading"):
        if hook not in lua:
            notes.append(f"WARNING root script lacks {hook}")
    if has_loop and ("/loop/state" not in lua or "'loopTab'" not in lua):
        notes.append("WARNING root script lacks the LOOP tab")
    if has_gestures:
        gestures = find_node(xml, "gesturesTab")
        pk = {s.name: s for s in direct_children(xml, gestures)}
        slots = [n for n in pk if re.fullmatch(r"gesture\d+", n)]
        carriers = [n for n in pk if re.fullmatch(r"carrier_\d", n)]
        places = [n for n in pk if re.fullmatch(r"place_\d+", n)]
        notes.append(f"GESTURES: {len(slots)}/{GESTURE_SLOTS} gesture slots, {len(carriers)}/{CARRIER_SLOTS} carrier "
                     f"buttons, {len(places)}/{PLACE_GRID * PLACE_GRID} place cells")
        touch = [pk[n] for n in pk if n.startswith(("gesture", "carrier_", "place_")) and pk[n].type in ("BUTTON", "GROUP", "FADER")]
        touch += [pk[n] for n in ("asDrawn",) if n in pk]
        boxes = [(s.name, s.frame["x"], s.frame["y"], s.frame["x"] + s.frame["w"],
                  s.frame["y"] + s.frame["h"]) for s in touch]
        clashes = [f"{p[0]}/{q[0]}" for i, p in enumerate(boxes) for q in boxes[i + 1:]
                   if p[1] < q[3] and q[1] < p[3] and p[2] < q[4] and q[2] < p[4]]
        notes.append(f"no two of the {len(touch)} GESTURES touch targets overlap" if not clashes
                     else f"WARNING GESTURES touch targets overlap: {clashes[:6]}")
        order = [s.name for s in direct_children(xml, gestures)]
        under = all(order.index(f"carrier_{c}") < order.index(f"carrierLabel_{c}") for c in range(CARRIER_SLOTS))
        notes.append("carrier names draw over their buttons" if under else "WARNING a carrier name draws under its button")
        if "/gesture/carriers" not in lua or "'gesturesTab'" not in lua:
            notes.append("WARNING root script lacks the GESTURES tab")
    notes.append("root script: every v3 address handled; falls through to `return false` "
                 + ("(intact)" if lua.rstrip().endswith("return false\nend") else "-- CHECK"))
    return notes


def check(xml: str, baseline: str | None = None) -> list[str]:
    """Everything that must hold for TouchOSC to load the result."""
    notes = []
    ET.fromstring(xml)  # raises on malformed XML
    notes.append("XML parses")

    # findByName searches the whole tree, so a name that repeats is only safe if
    # nothing resolves it that way.  What matters is that WE did not add a new
    # collision: the layout already ships several by design (see SCHEMA.md).
    now = name_counts(xml)
    was = name_counts(baseline) if baseline is not None else {}
    inherited = {n for n, c in was.items() if c > 1}
    dupes = {n: c for n, c in now.items() if c > 1}
    # v3's input strips repeat their children the way the layer strips always
    # have (`name`/`fader`/`pause`): reached through the strip, never by name.
    by_design = {"level", "gain", "db", "reset", "resetLabel", "name2"} if _is_v3(xml) else set()
    fresh = {n: c for n, c in dupes.items() if n not in inherited and n not in by_design}
    if fresh:
        notes.append(f"WARNING new duplicate names, unsafe for findByName: {fresh}")
    else:
        notes.append(f"no NEW duplicate names (pre-existing, by design: "
                     f"{ {n: dupes[n] for n in sorted(inherited & set(dupes))} })")
    if _is_v3(xml):
        return check_v3(xml, notes)

    geo = grid_geometry(xml)
    missing = [(x, y) for y in range(8) for x in range(8)
               if (x, y) not in geo["frames"]]
    notes.append(f"grid: {len(geo['frames'])}/64 cells"
                 + (f", missing {missing}" if missing else ", complete"))

    # No child may overflow or overlap inside gridTab.  Only DIRECT children
    # share a group's coordinate system, so they are the only frames it makes
    # sense to measure against it.
    grid = find_node(xml, "gridTab")
    gh = grid.frame["h"]
    boxes = [(s.name, s.frame["x"], s.frame["y"],
              s.frame["x"] + s.frame["w"], s.frame["y"] + s.frame["h"])
             for s in direct_children(xml, grid) if s.frame]
    over = [b[0] for b in boxes if b[4] > gh]
    notes.append(f"gridTab h={gh}, deepest child bottom={max(b[4] for b in boxes)}"
                 + (f" -- OVERFLOWS: {over}" if over else " -- fits"))
    clashes = []
    for i, p in enumerate(boxes):
        for q in boxes[i + 1:]:
            if p[1] < q[3] and q[1] < p[3] and p[2] < q[4] and q[2] < p[4]:
                clashes.append(f"{p[0]}/{q[0]}")
    notes.append("no overlapping widgets in gridTab" if not clashes
                 else f"WARNING overlaps: {clashes}")

    root = index_nodes(xml)[0]
    rh = root.frame["h"]
    gf = grid.frame
    notes.append(f"canvas {root.frame['w']}x{rh}, gridTab bottom={gf['y'] + gf['h']}"
                 + (" -- fits" if gf["y"] + gf["h"] <= rh else " -- OVERFLOWS canvas"))

    # The page split: two groups on one rect, a tab row clear of both, and
    # exactly one page up in the authored file.
    names = [s.name for s in root_children(xml)]
    if PAGE_GROUP in names:
        want = [PAGE_GROUP, GRID_GROUP, "tab_1", "tabLabel_1", "tab_2", "tabLabel_2"]
        notes.append(f"root children: {names}"
                     + (" -- as expected" if names == want else f" -- EXPECTED {want}"))
        pages = [find_node(xml, n) for n in PAGE_GROUPS]
        bad = [p.name for p in pages
               if (p.frame["x"], p.frame["y"], p.frame["w"]) != (0, 0, root.frame["w"])]
        notes.append(f"pages share one rect at (0,0,{root.frame['w']}): "
                     + str({p.name: p.frame["h"] for p in pages})
                     + (f" -- MISPLACED: {bad}" if bad else ""))
        lit = [p.name for p in pages if p.prop("visible") == "1"]
        notes.append(f"exactly one page visible on load: {lit}"
                     + ("" if len(lit) == 1 else " -- WARNING"))
        # The control page is hand-tuned authored geometry -- hdrAgency and
        # agencyLevelLabel have always overlapped by 2px -- so only overflow is
        # worth asserting there; overlap stays a gridTab-only invariant.
        page = find_node(xml, PAGE_GROUP)
        kids = [s for s in direct_children(xml, page) if s.frame]
        deep = max(s.frame["y"] + s.frame["h"] for s in kids)
        spill = [s.name for s in kids if s.frame["y"] + s.frame["h"] > page.frame["h"]]
        notes.append(f"{PAGE_GROUP} h={page.frame['h']}, {len(kids)} children, "
                     f"deepest bottom={deep}"
                     + (f" -- OVERFLOWS: {spill}" if spill else " -- fits"))
        tabs = [find_node(xml, n) for n in ("tab_1", "tabLabel_1", "tab_2", "tabLabel_2")]
        top = min(t.frame["y"] for t in tabs)
        base = max(t.frame["y"] + t.frame["h"] for t in tabs)
        pbot = max(p.frame["y"] + p.frame["h"] for p in pages)
        notes.append(f"tab row y={top}..{base}, deeper page ends at {pbot}"
                     + (" -- clear of both pages and inside the canvas"
                        if top >= pbot and base <= rh
                        else " -- WARNING tab row clashes with a page or overflows"))
        sends = [t.name for t in tabs if "<enabled>1</enabled>" in t.text]
        notes.append("tab buttons send nothing to the host"
                     if not sends else f"WARNING tabs have live OSC: {sends}")

    lua, _, _ = get_script(xml)
    clamp = re.search(r"math\.min\(#args, (\d+)\)", lua.split("/grid/cells")[-1])
    notes.append(f"root script: /grid/cells clamp = {clamp.group(1) if clamp else 'NOT FOUND'}")
    notes.append("root script: /layer/<n>/state branch "
                 + ("present" if "/layer/(%d+)/state" in lua else "ABSENT"))
    notes.append("root script: falls through to `return false` for "
                 "/layer/<i>/alpha and /pause "
                 + ("(intact)" if lua.rstrip().endswith("return false\nend") else "-- CHECK"))
    notes.append("root script: page switcher "
                 + ("present" if "showPage" in lua else "ABSENT"))
    stale = [f for f in ("self.children[prefix .. n]", "self.children['layer' .. s]")
             if f in lua]
    notes.append("root script: strip and slot lookups rebased through the page group"
                 if not stale else
                 f"WARNING root script still resolves strips at root level: {stale}")
    return notes


# --------------------------------------------------------------------------- #
# commands
# --------------------------------------------------------------------------- #

def cmd_roundtrip(args) -> int:
    path = Path(args.file)
    blob = path.read_bytes()
    xml = zlib.decompress(blob).decode("utf-8")
    again = zlib.compress(xml.encode("utf-8"), ZLIB_LEVEL)
    print(f"{path.name}: {len(blob)} bytes -> {len(xml)} chars of XML")
    print(f"zlib header: {blob[:2].hex()}  (level {ZLIB_LEVEL})")
    if again == blob:
        print("ROUND-TRIP OK: recompressed output is byte-identical to the shipped file")
        ok = True
    else:
        ok = zlib.decompress(again) == xml.encode("utf-8")
        print(f"recompressed to {len(again)} bytes, NOT byte-identical "
              f"({'XML-equivalent' if ok else 'AND NOT XML-EQUIVALENT'})")
    ET.fromstring(xml)
    print(f"XML parses; {len(index_nodes(xml))} nodes")
    return 0 if again == blob else (1 if not ok else 0)


def cmd_dump(args) -> int:
    xml = read_xml(Path(args.file))
    if args.out:
        Path(args.out).write_text(xml, encoding="utf-8")
        print(f"wrote {args.out} ({len(xml)} chars)")
    else:
        sys.stdout.write(xml)
    return 0


def cmd_inventory(args) -> int:
    for path, info in inventory(read_xml(Path(args.file))).items():
        print(f"{info['type']:7} {path:44} {str(info['frame']):28} {info['osc'] or ''}")
    return 0


def cmd_preview(args) -> int:
    """A picture of one page as an SVG: every widget's frame, its kind and its
    authored text. TouchOSC draws the real thing; this shows where things sit, so a
    page can be read on the Mac before it is sent to the iPad."""
    xml = read_xml(Path(args.file))
    root = ET.fromstring(xml).find("node")

    def prop(node, key):
        for pr in node.find("properties").findall("property"):
            if pr.find("key").text == key:
                v = pr.find("value")
                return {c.tag: c.text for c in v} if len(list(v)) else v.text
        return None

    def kids(node):
        ch = node.find("children")
        return ch.findall("node") if ch is not None else []

    page = next((k for k in kids(root) if prop(k, "name") == args.page), None)
    if page is None:
        print(f"no page called {args.page}; pages: {[prop(k, 'name') for k in kids(root) if k.get('type') == 'GROUP']}")
        return 1
    width = int(prop(root, "frame")["w"])
    # Square, the page in the middle: the thumbnailers that turn an SVG into a PNG crop to a square.
    side = max(width, V3_PAGE_H)
    left = (side - width) // 2
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{side}" height="{side}" '
           f'viewBox="{-left} 0 {side} {side}" font-family="Helvetica, Arial, sans-serif">',
           f'<rect x="{-left}" width="{side}" height="{side}" fill="#000000"/>',
           f'<rect width="{width}" height="{V3_PAGE_H}" fill="#111216"/>']
    stroke = {"BUTTON": "#8f96a8", "FADER": "#e0a030", "LABEL": "none", "GROUP": "none"}

    def colour(c, fallback):
        if not c:
            return fallback
        return "#%02x%02x%02x" % tuple(int(round(float(c[k]) * 255)) for k in "rgb")

    def draw(node, ox, oy):
        f = prop(node, "frame")
        x, y, w, h = ox + int(f["x"]), oy + int(f["y"]), int(f["w"]), int(f["h"])
        kind = node.get("type")
        shown = prop(node, "visible") == "1"
        dash = "" if shown else ' stroke-dasharray="3 3" opacity="0.45"'
        if kind == "GROUP":
            for k in kids(node):
                draw(k, x, y)
            return
        if kind == "LABEL":
            if prop(node, "outline") == "1":
                out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" '
                           f'stroke="{colour(prop(node, "color"), "#ffffff")}"{dash}/>')
            text = ""
            for v in node.find("values").findall("value"):
                if v.findtext("key") == "text":
                    text = v.findtext("default") or ""
            if not text and node.find("messages") is not None:
                text = "<" + (prop(node, "name") or "") + ">"   # filled by the host
            size = int(prop(node, "textSize") or 12)
            if text:
                out.append(f'<text x="{x + w / 2}" y="{y + h / 2 + size * 0.35}" font-size="{size}" text-anchor="middle" '
                           f'fill="{colour(prop(node, "textColor"), "#cccccc")}"{dash}>{escape(text)}</text>')
            return
        fill = colour(prop(node, "color"), "#333333")
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="2" fill="{fill}" fill-opacity="0.35" '
                   f'stroke="{stroke.get(kind, "#888888")}"{dash}/>')
        if kind == "FADER":
            out.append(f'<text x="{x + w / 2}" y="{y + h - 6}" font-size="9" text-anchor="middle" fill="#e0a030">'
                       f'{"fader" if prop(node, "interactive") == "1" else "meter"}</text>')

    for k in kids(page):
        draw(k, 0, 0)
    out.append("</svg>")
    target = Path(args.out or (HERE / f"preview-{args.page}.svg"))
    target.write_text("\n".join(out))
    print(f"wrote {target}")
    return 0


def cmd_diff(args) -> int:
    print(structural_diff(read_xml(Path(args.a)), read_xml(Path(args.b))))
    return 0


def cmd_test(args) -> int:
    """Run the layout's own root Lua against test_script.lua's stub TouchOSC.

    The .tosc carries a 163-line script that nothing else in this repo executes,
    so a page split that rebased half its lookups would otherwise be unverifiable
    short of the iPad.  This gets most of the way: the real node tree, the real
    script, and every branch driven through the addresses the host actually sends.
    """
    import shutil
    import subprocess
    import tempfile

    lua_bin = shutil.which("lua") or shutil.which("lua5.4")
    harness = HERE / "test_script.lua"
    if lua_bin is None:
        print(f"SKIP: no `lua` on PATH (brew install lua) -- {harness.name} not run")
        return 0
    xml = read_xml(Path(args.file))
    root = ET.fromstring(xml).find("node")

    def prop(node, key):
        for pr in node.find("properties").findall("property"):
            if pr.find("key").text == key:
                v = pr.find("value")
                return {c.tag: c.text for c in v} if len(list(v)) else v.text
        return None

    lines: list[str] = []

    def emit(node, depth):
        pad = "  " * depth
        f = prop(node, "frame") or {}
        frame = "{" + ", ".join(f"{k} = {f.get(k, 0)}" for k in "xywh") + "}"
        lines.append(f'{pad}node("{prop(node, "name")}", '
                     f'{"true" if prop(node, "visible") == "1" else "false"}, {frame}, {{')
        kids = node.find("children")
        for k in (kids.findall("node") if kids is not None else []):
            emit(k, depth + 1)
        lines.append(f"{pad}}}),")

    emit(root, 1)
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "tree.lua").write_text("return " + "\n".join(lines).rstrip(",") + "\n")
        Path(tmp, "script.lua").write_text(get_script(xml)[0])
        return subprocess.call([lua_bin, str(harness), tmp])


def cmd_apply(args) -> int:
    path = Path(args.file)
    before = read_xml(path)
    xml = before
    print(f"-- {path.name}: {len(before)} chars, {len(index_nodes(before))} nodes")
    for name, fn in MUTATIONS:
        xml, note = fn(xml)
        print(f"   {note}")
    if xml == before:
        print("-- nothing to do; the layout already carries every mutation")
        return 0

    print("\n-- checks")
    for note in check(xml, before):
        print(f"   {note}")
    print("\n-- structural diff")
    print(structural_diff(before, xml))

    if args.dry_run:
        print("\n-- dry run, nothing written")
        return 0
    out = Path(args.out) if args.out else path
    data = write_tosc(out, xml)          # read back and compared before it takes the layout's place
    print(f"\n-- wrote {out} ({len(data)} bytes, verified to decompress back to the "
          f"exact XML above)")
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0],
                                formatter_class=argparse.RawDescriptionHelpFormatter,
                                epilog=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    def add(name, fn, **kw):
        s = sub.add_parser(name, **kw)
        s.set_defaults(fn=fn)
        return s

    for name, fn in (("roundtrip", cmd_roundtrip), ("dump", cmd_dump),
                     ("inventory", cmd_inventory), ("apply", cmd_apply),
                     ("test", cmd_test)):
        s = add(name, fn)
        s.add_argument("--file", default=str(DEFAULT_TOSC))
        if name in ("dump", "apply"):
            s.add_argument("-o", "--out")
        if name == "apply":
            s.add_argument("--dry-run", action="store_true")

    s = add("diff", cmd_diff)
    s.add_argument("a")
    s.add_argument("b")

    s = add("preview", cmd_preview)
    s.add_argument("page")
    s.add_argument("--file", default=str(DEFAULT_TOSC))
    s.add_argument("-o", "--out")

    args = p.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
