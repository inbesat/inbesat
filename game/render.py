"""Draw the Connect Four board and its column buttons as themed SVGs.

Layout contract with the README: the board SVG is 1200 wide and shown at 100%
width. The 7 columns sit in the middle 588px (x 306..894). Each button image is
shown at width 7% (84 / 1200), so the row of buttons lines up under the columns
at every screen size.
"""

from __future__ import annotations

import sys
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "game"))

import build_assets as b  # noqa: E402
import engine as e  # noqa: E402

OUT = ROOT / "assets" / "game"
CELL = 84
BX, BY = 306, 40  # top-left of the 7x6 grid
W, H = 1200, 584

HEADLINES = {
    "playing": ("Your move.", ["You are the orange discs.", "Pick a column below."]),
    "visitor_won": ("You won.", ["Four in a row.", "Any column restarts."]),
    "bot_won": ("The bot won.", ["Four in a row for ink.", "Any column restarts."]),
    "draw": ("A draw.", ["The board filled up.", "Any column restarts."]),
}

EXTRA = """
.drop { animation: drop .75s cubic-bezier(.3,.9,.35,1.05) both; animation-delay: var(--d, 0s); }
@keyframes drop { from { opacity: 0; transform: translateY(var(--y)); } 12% { opacity: 1; } }
"""


def _disc_pos(r: int, c: int) -> tuple[float, float]:
    return BX + CELL * c + CELL / 2, BY + CELL * r + CELL / 2


def board_svg(state: dict, t: b.Theme) -> str:
    dark = t.name == "dark"
    slot = "#0d1117" if dark else "#e9e6de"
    me_fill, bot_fill = t.accent, t.ink
    last = state["last"]
    win_cells = {tuple(x) for x in last["win"]}
    lastmap = {}
    if last["visitor"]:
        lastmap[tuple(last["visitor"])] = 0.0
    if last["bot"]:
        lastmap[tuple(last["bot"])] = 0.75

    cells = []
    for r in range(e.ROWS):
        for c in range(e.COLS):
            x, y = _disc_pos(r, c)
            who = state["board"][r][c]
            cells.append(f'<circle cx="{x}" cy="{y}" r="33" fill="{slot}" stroke="{t.border}" stroke-width="1.5" />')
            if who == e.EMPTY:
                continue
            fill = me_fill if who == e.VISITOR else bot_fill
            anim = ""
            if (r, c) in lastmap:
                rise = -(BY + CELL * r + 80)
                anim = f' class="drop" style="--y:{rise}px;--d:{lastmap[(r, c)]}s"'
            cells.append(f'<circle cx="{x}" cy="{y}" r="30"{anim} fill="{fill}" />')
    rings = []
    for (r, c) in sorted(win_cells):
        x, y = _disc_pos(r, c)
        rings.append(f'<circle cx="{x}" cy="{y}" r="38" fill="none" stroke="{t.accent}" stroke-width="3" class="ring" />')
        rings.append(f'<circle cx="{x}" cy="{y}" r="38" fill="none" stroke="{t.accent}" stroke-width="3" />')

    head, sub = HEADLINES[state["status"]]
    sub_svg = "".join(
        f'<text x="2" y="{138 + i * 30}" class="sans" font-size="21">{escape(line)}</text>' for i, line in enumerate(sub)
    )
    s = state["stats"]
    rows = [("visitors", s["visitor"]), ("bot", s["bot"]), ("draws", s["draw"]), ("games", s["games"])]
    spec = "".join(
        f'<text x="940" y="{70 + i * 44}" class="mono" font-size="18">{k}</text>'
        f'<text x="1198" y="{70 + i * 44}" class="sans-b" font-size="22" text-anchor="end">{v}</text>'
        f'<line x1="940" y1="{70 + i * 44 + 16}" x2="1198" y2="{70 + i * 44 + 16}" stroke="{t.border}" stroke-width="1.2" />'
        for i, (k, v) in enumerate(rows)
    )
    recent = state["recent"][::-1]
    recent_svg = ""
    if recent:
        recent_svg = f'<text x="940" y="298" class="mono" font-size="18">latest players</text>' + "".join(
            f'<text x="940" y="{334 + i * 32}" class="sans" font-size="21">@{escape(n)}</text>' for i, n in enumerate(recent)
        )
    else:
        recent_svg = f'<text x="940" y="298" class="mono" font-size="18">no moves yet</text>'

    legend_y = H - 64
    return b.finish(f"""{b.svg_open(W, H)}
{b.style(t, EXTRA)}
<text x="2" y="46" class="mono" font-size="18">connect four</text>
<text x="0" y="110" class="serif" font-size="58" letter-spacing="-0.5">{escape(head)}</text>
{sub_svg}
<circle cx="14" cy="{legend_y}" r="9" fill="{me_fill}" /><text x="34" y="{legend_y + 6}" class="sans" font-size="19">you</text>
<circle cx="104" cy="{legend_y}" r="9" fill="{bot_fill}" /><text x="124" y="{legend_y + 6}" class="sans" font-size="19">bot</text>

<rect x="{BX - 14}" y="{BY - 14}" width="{CELL * 7 + 28}" height="{CELL * 6 + 28}" rx="22" fill="{t.surface}" stroke="{t.border}" stroke-width="1.5" />
{''.join(cells)}
{''.join(rings)}

{spec}
{recent_svg}
</svg>
""")


def button_svg(col: int, full: bool, t: b.Theme) -> str:
    w, h = 84, 52
    op = 0.4 if full else 1
    return b.finish(f"""{b.svg_open(w, h)}
{b.style(t)}
<rect x="6" y="4" width="{w - 12}" height="{h - 8}" rx="12" fill="{t.surface}" stroke="{t.border}" stroke-width="1.5" />
<text x="{w / 2}" y="34" class="serif" font-size="30" text-anchor="middle" opacity="{op}">{col + 1}</text>
</svg>
""")


def render_all(state: dict) -> int:
    n = 0
    for t in (b.DARK, b.LIGHT):
        d = OUT / t.name
        d.mkdir(parents=True, exist_ok=True)
        (d / "board.svg").write_text(board_svg(state, t), encoding="utf-8", newline="\n")
        n += 1
        full_cols = set(range(e.COLS)) - set(e.legal_cols(state["board"]))
        if state["status"] != "playing":
            full_cols = set()  # the next move starts a fresh board, so nothing is full
        for c in range(e.COLS):
            (d / f"btn-{c + 1}.svg").write_text(button_svg(c, c in full_cols, t), encoding="utf-8", newline="\n")
            n += 1
    return n
