"""Generate the profile README graphics, once per GitHub theme.

    python scripts/build_assets.py

Writes assets/dark/*.svg and assets/light/*.svg. The README swaps between them
with <picture> + prefers-color-scheme, and every SVG has a transparent
background so it sits directly on GitHub's own page colour.

Fonts are subset to the glyphs each file uses and embedded as base64 WOFF2,
because GitHub renders README SVGs as <img> and those cannot fetch web fonts.
Logos come from svgl (found through the 21st.dev logo search) and keep their
brand colours.

Design decisions (one line each):
- Instrument Serif for headlines: an editorial voice that separates the page
  from the sans-serif defaults most developer profiles use.
- Figtree for body copy: open, readable at small sizes after GitHub scales
  the images down.
- IBM Plex Mono only for small factual metadata (repo paths, dates), never as
  decoration.
- Suit red marks what is live: the spider, the knots in the web, the italic
  phrase. Suit blue only supports it. Amber belongs to lit windows, in the
  masthead and in the footer city.
- Motif: an orb web. In the hero it holds the eight real repos, tied to the
  headline; every section hangs off the same silk. The spider, the web-slinger
  (scripts/scene, scripts/spider.py) are original drawings; the web-slinger wears the classic red and blue suit.
- Masthead: the name on suit red, Spidey hanging in front of the moon on suit
  blue, cut like a comic cover. One strong image instead of a banner and a strip.
- Motion: one walking spider works the hero web, Spidey swings over the
  footer skyline. In Activity the year is a tilted web of glass beads that he
  shoots silk at. Project cards are liquid glass over
  webbed suit colour, each with its own spider.
  prefers-reduced-motion swaps in still versions.
"""

from __future__ import annotations

import base64
import io
import json
import math
import random
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from textwrap import wrap
from xml.sax.saxutils import escape

from fontTools import subset
from fontTools.ttLib import TTFont

import activity as ac
import spider as sp

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "scripts" / "fonts"
LOGOS = ROOT / "scripts" / "logos"
OUT = ROOT / "assets"


@dataclass(frozen=True)
class Theme:
    name: str
    ink: str
    muted: str
    faint: str
    line: str
    surface: str
    border: str
    accent: str
    accent_text: str
    blue: str
    page: str
    silk: str
    silk_hi: str        # silk that has to read on glass
    shot: str           # freshly fired silk


DARK = Theme("dark", ink="#eceae4", muted="#b0aea6", faint="#8f8d86", line="#30363d",
             surface="#151b23", border="#2b313a", accent="#f0364a", accent_text="#ff6b7a",
             blue="#3b6ee0", page="#0d1117", silk="#4d5663", silk_hi="#8b96a8", shot="#f6f0e2")
LIGHT = Theme("light", ink="#1d1c1a", muted="#4f4d48", faint="#66645e", line="#d6d3cb",
              surface="#fbfaf7", border="#e2dfd7", accent="#c9182b", accent_text="#a31424",
              blue="#2f55b8", page="#ffffff", silk="#b3b1ab", silk_hi="#8d8b86", shot="#1d1c1a")

SERIF = "'Instrument Serif'"
SERIF_I = "'Instrument Serif Italic'"
SANS = "'Figtree'"
SANS_B = "'Figtree SemiBold'"
MONO = "'IBM Plex Mono'"
FALLBACK_SERIF = "Georgia, 'Times New Roman', serif"
FALLBACK_SANS = "'Segoe UI', Ubuntu, Helvetica, Arial, sans-serif"
FALLBACK_MONO = "Consolas, Menlo, monospace"

FONT_FILES = {
    "Instrument Serif": "instrument-serif.woff2",
    "Instrument Serif Italic": "instrument-serif-italic.woff2",
    "Figtree": "figtree-400.woff2",
    "Figtree SemiBold": "figtree-600.woff2",
    "IBM Plex Mono": "plex-mono-400.woff2",
}

# class name -> font family it uses
CLASS_FONTS = {
    "serif": "Instrument Serif",
    "serif-i": "Instrument Serif Italic",
    "sans": "Figtree",
    "sans-b": "Figtree SemiBold",
    "mono": "IBM Plex Mono",
    "tag": "IBM Plex Mono",
}

# Shared motion. Purpose: entrances guide the eye top to bottom; webs spin
# themselves in, and slow loops keep images alive when they load below the fold.
MOTION = """
.reveal { animation: rv .8s cubic-bezier(.2,.7,.2,1) both; animation-delay: var(--d, 0s); }
@keyframes rv { from { opacity: 0; transform: translateY(12px); } }
.spin { stroke-dasharray: 1; animation: spin 2.4s cubic-bezier(.4,0,.2,1) both; animation-delay: var(--d, 0s); }
@keyframes spin { from { stroke-dashoffset: 1; } to { stroke-dashoffset: 0; } }
.sway { animation: sway 5s ease-in-out infinite alternate; animation-delay: var(--d, 0s); }
@keyframes sway { from { transform: rotate(-1.8deg); } to { transform: rotate(1.8deg); } }
.still { display: none; }
.edge { stroke-dasharray: 140 860; animation: edge 9s linear infinite; animation-delay: var(--d, 0s); }
@keyframes edge { to { stroke-dashoffset: -1000; } }
.drift { animation: drift 16s ease-in-out infinite alternate; animation-delay: var(--d, 0s); }
@keyframes drift { to { transform: translate(46px, -18px); } }
.ring { transform-box: fill-box; transform-origin: center; animation: ring 2.8s ease-out infinite; }
@keyframes ring { from { opacity: .7; transform: scale(1); } to { opacity: 0; transform: scale(2.6); } }
"""
REDUCED = MOTION + "@media (prefers-reduced-motion: reduce) { * { animation: none !important; } .live, .glint, .sweep { display: none; } .still { display: inline; } }"


def font_css(body: str) -> str:
    """Embed a subset of every font family the SVG body actually uses."""
    text = re.sub(r"<[^>]+>", " ", body)
    text = text.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&apos;", "'")
    chars = "".join(sorted(set(text))) + " .,"
    used = {c for group in re.findall(r'class="([^"]+)"', body) for c in group.split()}
    rules = []
    for family in dict.fromkeys(f for c, f in CLASS_FONTS.items() if c in used):
        font = TTFont(FONTS / FONT_FILES[family])
        opts = subset.Options()
        opts.flavor = "woff2"
        opts.layout_features = ["kern", "liga"]
        sub = subset.Subsetter(opts)
        sub.populate(text=chars)
        sub.subset(font)
        buf = io.BytesIO()
        font.flavor = "woff2"
        font.save(buf)
        b64 = base64.b64encode(buf.getvalue()).decode()
        rules.append(f"@font-face {{ font-family: '{family}'; src: url(data:font/woff2;base64,{b64}) format('woff2'); }}")
    return "\n".join(rules)


def finish(svg: str) -> str:
    body = svg.split("</style>", 1)[-1]
    return svg.replace("/*FONTS*/", font_css(body))


# ---------------------------------------------------------------- logos

# SQLite ships as a wordmark; crop to the feather icon so it reads at tile size.
VIEWBOX_CROP = {"sqlite": "0 0 212 228"}


def logo(key: str, theme: Theme, x: float, y: float, size: float) -> str:
    """Nest a brand logo as an inner <svg>, with ids prefixed so files don't clash."""
    fname = f"react_{theme.name}" if key == "react" else key
    raw = (LOGOS / f"{fname}.svg").read_text(encoding="utf-8")
    raw = re.sub(r"<\?xml[^>]*\?>", "", raw)
    vb = re.search(r'viewBox="([^"]+)"', raw).group(1)
    vb = VIEWBOX_CROP.get(key, vb)
    inner = re.sub(r"^.*?<svg[^>]*>", "", raw, count=1, flags=re.S).rsplit("</svg>", 1)[0]
    pre = f"{key}-"
    inner = re.sub(r'id="([^"]+)"', lambda m: f'id="{pre}{m.group(1)}"', inner)
    inner = re.sub(r"url\(#([^)]+)\)", lambda m: f"url(#{pre}{m.group(1)})", inner)
    return (f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="{vb}" '
            f'preserveAspectRatio="xMidYMid meet">{inner}</svg>')


# ---------------------------------------------------------------- data

ACTIVITY = json.loads(ac.FILE.read_text(encoding="utf-8"))

# Real creation dates from the GitHub API, oldest first, clockwise around the
# web: (label, date, distance from hub, angle in degrees, label side).
WEB_REPOS = [
    ("jarvis", "Jul 17", 176, -112, "end"),
    ("safesphere", "Aug 08", 196, -58, "start"),
    ("resume-scanner", "Aug 28", 117, -14, "start"),
    ("reposplice", "Aug 29", 180, 24, "start"),
    ("forge", "Aug 30", 138, 70, "end"),
    ("ultron", "Aug 30", 214, 104, "start"),
    ("waddlebyte", "Oct 25", 142, 152, "end"),
    ("arbitrageiq", "Oct 26", 190, 196, "end"),
]

FEATURED = [
    {
        "name": "forge", "repo": "Munchkin-CLI", "logo": "typescript",
        "desc": "A CLI coding agent written from scratch. Every session is an event log you can replay, "
                "every tool asks before it acts, and almost everything is a plugin.",
        "spec": [("runtime", "Bun"), ("language", "TypeScript"), ("sessions", "event-sourced"),
                 ("tools", "permission-first"), ("extends via", "plugins")],
    },
    {
        "name": "JARVIS", "repo": "Jarvis-agent", "logo": "python",
        "desc": "A desktop assistant that runs on your own machine. It listens, reads the screen, "
                "moves the mouse and keyboard, and keeps a memory of the conversation.",
        "spec": [("runs", "locally"), ("input", "voice"), ("perception", "screen vision"),
                 ("acts with", "mouse + keyboard"), ("interface", "HUD overlay")],
    },
]

COMPACT = [
    ("RepoSplice", "RepoSplice-", "typescript", "TypeScript",
     "Pulls pieces out of several repositories and stitches them into one working project."),
    ("ULTRON", "ULTRON", "python", "Python",
     "A personal AI system: event bus, planning loop, long-term memory and computer control."),
    ("SafeSphere", "Disaster-management-", "typescript", "TypeScript",
     "Flood response for Patna, built at the Bharat Shakti Hackathon: forecasts, PostGIS maps and FM/SMS alerts."),
    ("Resume Scanner", "RESUME-SCANNER", "nextjs_icon_dark", "Next.js",
     "Scores a resume against a job description, checks ATS readiness, rewrites weak bullets."),
    ("ArbitrageIQ", "ArbitrageIQ", "fastapi", "FastAPI",
     "Shows a reseller which SKUs actually make money once fees, GST and refunds are counted."),
    ("Waddlebyte", "https://waddle-byte.vercel.app/", "react", "React",
     "Site for a small web studio. All of its design and copy live in one config file."),
]

STACK = [
    ("Languages", [("typescript", "TypeScript"), ("python", "Python")]),
    ("Frontend", [("react", "React"), ("nextjs_icon_dark", "Next.js"), ("vite", "Vite"), ("tailwindcss", "Tailwind")]),
    ("Backend and data", [("fastapi", "FastAPI"), ("bun", "Bun"), ("postgresql", "PostgreSQL"), ("sqlite", "SQLite")]),
]


def style(t: Theme, extra: str = "") -> str:
    return f"""<style>
/*FONTS*/
.serif {{ font-family: {SERIF}, {FALLBACK_SERIF}; fill: {t.ink}; }}
.serif-i {{ font-family: {SERIF_I}, {FALLBACK_SERIF}; font-style: italic; }}
.sans {{ font-family: {SANS}, {FALLBACK_SANS}; fill: {t.muted}; }}
.sans-b {{ font-family: {SANS_B}, {FALLBACK_SANS}; font-weight: 600; fill: {t.ink}; }}
.mono {{ font-family: {MONO}, {FALLBACK_MONO}; fill: {t.faint}; }}
{extra}
{REDUCED}
</style>"""


def svg_open(w: int, h: int) -> str:
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'


# ---------------------------------------------------------------- hero

def spider_body(t: Theme) -> str:
    """Original spider seen from above, facing +x, origin between the legs."""
    return (f'<g fill="{t.accent}" stroke="{t.page}" stroke-width="1.5">'
            '<path d="M-7 0C-9 -13 -24 -15 -35 -8Q-42 0 -35 8C-24 15 -9 13 -7 0Z"/>'
            '<path d="M-9 0C-8 -9 2 -11 9 -8Q17 -4 17 0Q17 4 9 8C2 11 -8 9 -9 0Z"/></g>'
            f'<path d="M-13 0L-20 -5L-24 -1.6L-33 0L-24 1.6L-20 5Z" fill="{t.blue}"/>'
            f'<g fill="none" stroke="{t.page}" stroke-width="1" stroke-opacity=".7">'
            '<path d="M-7 0H16M-4 0Q3 -3 8 -8M-4 0Q3 3 8 8M3 -3Q5 0 3 3M9 -5Q12 0 9 5"/></g>'
            f'<path d="M15 -4Q21 -6 24 -2M15 4Q21 6 24 2" fill="none" stroke="{t.accent}" '
            'stroke-width="3" stroke-linecap="round"/>')


def legs_svg(t: Theme, legs: list, animate: list[str] | None, uid: str) -> str:
    """Each leg is one path drawn twice: full length thin, then the femur thick.

    pathLength makes the dash a share of the leg, so it always ends at the knee.
    """
    defs, uses = "", ""
    for i, (hip, knee, foot) in enumerate(legs):
        d = "M{:.1f} {:.1f}L{:.1f} {:.1f}L{:.1f} {:.1f}".format(*hip, *knee, *foot)
        defs += f'<path id="{uid}{i}" d="{d}" pathLength="100">{animate[i] if animate else ""}</path>'
        uses += (f'<use href="#{uid}{i}" stroke="{t.page}" stroke-width="7" stroke-opacity=".75"/>'
                 f'<use href="#{uid}{i}" stroke="{t.ink}" stroke-width="2.8"/>'
                 f'<use href="#{uid}{i}" stroke="{t.ink}" stroke-width="5" stroke-dasharray="{100 * sp.KNEE:.0f} 300"/>')
    return (f'<defs>{defs}</defs><g fill="none" stroke-linecap="round" stroke-linejoin="round">{uses}</g>')


HERO_W, HERO_H = 1200, 640
HUB = (868, 322)
HERO_WEB = sp.OrbWeb(*HUB, [(690, -10), (1210, 30), (1210, 600), (1010, 650), (640, 610), (548, 330), (584, 70)])
HERO_STOPS = [(HUB[0] + r * math.cos(math.radians(a)), HUB[1] + r * math.sin(math.radians(a)))
              for _, _, r, a, _ in WEB_REPOS]
WALK = sp.simulate(HERO_WEB, HERO_STOPS)


def smil(attr: str, values: list[str], dur: float, extra: str = "") -> str:
    return (f'<animate attributeName="{attr}" dur="{dur:.1f}s" repeatCount="indefinite" '
            f'values="{";".join(values)}"{extra}/>')


def walking_spider(t: Theme) -> str:
    fr, dur = WALK.frames, WALK.duration
    legs = [smil("d", ["M{:.1f} {:.1f}L{:.1f} {:.1f}L{:.1f} {:.1f}".format(*(c for p in f.legs[i] for c in p))
                       for f in fr], dur) for i in range(8)]
    pos = ";".join(f"{f.body[0]:.1f} {f.body[1]:.1f}" for f in fr)
    rot = ";".join(f"{math.degrees(f.heading):.1f}" for f in fr)
    timing = f'dur="{dur:.1f}s" repeatCount="indefinite"'
    f0 = fr[0]
    still = (f'<g transform="translate({f0.body[0]:.1f} {f0.body[1]:.1f}) '
             f'rotate({math.degrees(f0.heading):.1f})">{spider_body(t)}</g>')
    return (f'<g class="live">{legs_svg(t, f0.legs, legs, "leg")}'
            f'<g><animateTransform attributeName="transform" type="translate" {timing} values="{pos}"/>'
            f'<g><animateTransform attributeName="transform" type="rotate" {timing} values="{rot}"/>'
            f'{spider_body(t)}</g></g></g>'
            f'<g class="still">{legs_svg(t, f0.legs, None, "st")}{still}</g>')


def during(attr: str, off: str, on: str, a: float, b: float) -> str:
    """Loop with the walk; `on` only between seconds a and b."""
    keys = [0, a, a + .25, b, b + .5, WALK.duration]
    return smil(attr, [off, off, on, on, off, off], WALK.duration,
                f' keyTimes="{";".join(f"{k / WALK.duration:.4f}" for k in keys)}"')


def web_nodes(t: Theme) -> tuple[str, str]:
    """Repo beads and their labels. While the spider is on one it glows, the web
    ripples from it and the label turns to glass."""
    dots, labels = "", ""
    dur = WALK.duration
    for i, ((name, date, _, _, side), (x, y), (t0, t1)) in enumerate(zip(WEB_REPOS, HERO_STOPS, WALK.visits)):
        a, b = max(t0 - .25, .05), min(t1 + .5, dur - .6)
        kind, tint = (("hot", t.accent), ("cool", t.blue))[i % 2]
        for wait, reach in ((0, 170), (.35, 120)):
            start = (a + wait) / dur
            stop = min(start + 2.2 / dur, .999)
            keys = f'keyTimes="0;{start:.4f};{start + .001:.4f};{stop:.4f};1"'
            dots += (f'<circle class="live" cx="{x:.1f}" cy="{y:.1f}" r="12" fill="none" stroke="{tint}" stroke-width="2.4" opacity="0">'
                     f'{smil("r", ["12", "12", "12", str(reach), str(reach)], dur, " " + keys)}'
                     f'{smil("opacity", ["0", "0", ".85", "0", "0"], dur, " " + keys)}</circle>')
        dots += (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="34" fill="url(#{kind}glow)" opacity=".5">{during("opacity", ".5", "1", a, b)}'
                 f'{during("r", "30", "58", a, b)}</circle><g transform="translate({x:.1f} {y:.1f})">{bead(11, kind)}</g>')
        wide = 12.6 * max(len(name), len(date) * .81) + 22
        left = x + 17 if side == "start" else x - 17 - wide
        tx = left + 11 if side == "start" else left + wide - 11
        box = f'x="{left:.1f}" y="{y - 47:.1f}" width="{wide:.1f}" height="56" rx="15"'
        labels += (f'<rect {box} fill="{t.page}" fill-opacity=".74"/>'
                   f'<g class="live" opacity="0">{during("opacity", "0", "1", a, b)}<rect {box} fill="{tint}" fill-opacity=".34"/>'
                   f'<rect {box} fill="url(#cap)" fill-opacity=".6"/><rect {box} fill="none" stroke="{tint}" stroke-width="1.6"/>'
                   f'<rect {box} fill="none" stroke="url(#rim)" stroke-width="1.6"/></g>'
                   f'<text x="{tx:.1f}" y="{y - 22:.1f}" class="mono" style="fill:{t.ink}" font-size="21" text-anchor="{side}">{escape(name)}</text>'
                   f'<text x="{tx:.1f}" y="{y - 1:.1f}" class="mono" style="fill:{t.muted}" font-size="17" text-anchor="{side}">{date}</text>')
    return dots, labels


def dew(t: Theme, count: int) -> str:
    """Drops caught where the spiral sags, twinkling out of step."""
    rnd = random.Random(21)
    out = ""
    for p, m, q in rnd.sample(HERO_WEB.ring_segments, count):
        x, y = (p[0] + 2 * m[0] + q[0]) / 4, (p[1] + 2 * m[1] + q[1]) / 4
        r = rnd.uniform(1.6, 3.1)
        out += (f'<g class="dew" style="--d:-{rnd.uniform(0, 5):.1f}s"><circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{t.silk_hi}"/>'
                f'<circle cx="{x - r * .3:.1f}" cy="{y - r * .3:.1f}" r="{r * .45:.1f}" fill="#fff"/></g>')
    return out


def hero(t: Theme) -> str:
    rings = "".join(f'<path d="{d}" pathLength="1" class="spin" style="--d:{.5 + i * .09:.2f}s"/>'
                    for i, d in enumerate(HERO_WEB.rings_d()))
    glints = "".join(f'<path d="{d}" pathLength="1" class="glint" style="--d:-{i * 1.9:.1f}s"/>'
                     for i, d in enumerate(HERO_WEB.rings_d()) if i % 3 == 1)
    dots, labels = web_nodes(t)
    glow = .5 if t.name == "dark" else .2
    extra = CARD_MOTION + """
.dew { animation: dew 5s ease-in-out infinite; animation-delay: var(--d, 0s); }
@keyframes dew { 0%, 100% { opacity: .35; } 50% { opacity: 1; } }
"""
    light = lambda name, c, o: (f'<radialGradient id="{name}"><stop offset="0" stop-color="{c}" stop-opacity="{o}"/>'
                                f'<stop offset=".5" stop-color="{c}" stop-opacity="{o * .36:.2f}"/><stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient>')
    return finish(f"""{svg_open(HERO_W, HERO_H)}
{style(t, extra)}
<defs>{glass_defs()}{bead_defs(t)}{light("redlight", t.accent, glow)}{light("bluelight", t.blue, glow * 1.2)}{light("hotglow", t.accent, .8)}{light("coolglow", t.blue, .9)}</defs>
<ellipse class="drift" cx="790" cy="226" rx="300" ry="206" fill="url(#bluelight)"/>
<ellipse class="drift" style="--d:-8s" cx="890" cy="424" rx="264" ry="208" fill="url(#redlight)"/>
<g fill="none" stroke="{t.silk_hi}" stroke-opacity=".72" stroke-linecap="round">
  <path d="{HERO_WEB.spokes_d()}" stroke-width="1.5" pathLength="1" class="spin"/>
  <g stroke-width="1.3">{rings}</g>
</g>
<g fill="none" stroke="{t.shot}" stroke-width="1.9" stroke-linecap="round"><path d="{HERO_WEB.spokes_d()}" pathLength="1" class="glint"/>{glints}</g>
{dew(t, 46)}
{dots}
{walking_spider(t)}
<g class="reveal" style="--d:.3s">{labels}</g>
<g class="reveal">
  <text x="0" y="130" class="serif" font-size="100" letter-spacing="-1.5">I build</text>
  <text x="0" y="226" class="serif" font-size="100" letter-spacing="-1.5">AI agents</text>
  <text x="0" y="322" class="serif" font-size="100" letter-spacing="-1.5">and the tools</text>
  <text x="0" y="418" class="serif-i" fill="{t.accent}" font-size="100" letter-spacing="-1.5">around them.</text>
</g>
<g class="reveal" style="--d:.15s">
  <text x="3" y="484" class="sans" font-size="24">Assistants that run on your own machine,</text>
  <text x="3" y="517" class="sans" font-size="24">a CLI coding agent written from scratch, and</text>
  <text x="3" y="550" class="sans" font-size="24">full-stack apps, from hackathons to agency sites.</text>
</g>
<text x="3" y="612" class="mono" font-size="18">@inbesat</text>
</svg>
""")


# ---------------------------------------------------------------- headers

def twang(w: int, y: int, sag: int, dur: float) -> str:
    """A silk thread that gets plucked now and then and settles again."""
    amps = [0, 0, 11, -8, 5, -3, 1.5, 0, 0]
    keys = "0;.55;.575;.6;.625;.65;.675;.7;1"
    vals = [f"M0 {y}Q{w / 2} {y + sag + a} {w} {y}" for a in amps]
    return f'<path d="{vals[0]}">{smil("d", vals, dur, f""" keyTimes="{keys}" """)}</path>'


def header(t: Theme, title: str, note: str) -> str:
    w, h = 1200, 124
    # The thread is tied off in a small web at the right edge.
    return finish(f"""{svg_open(w, h)}
{style(t)}
<text x="0" y="64" class="serif reveal" font-size="58" letter-spacing="-0.5">{escape(title)}</text>
<text x="{w - 150}" y="62" class="mono reveal" style="--d:.2s" font-size="19" text-anchor="end">{escape(note)}</text>
<g fill="none" stroke="{t.silk_hi}" stroke-opacity=".8" stroke-width="1.5">
  <path d="{sp.corner_web(w, 0, 118, 88, 182, 6, 5, len(title))}" pathLength="1" class="spin"/>
  {twang(w, 94, 14, 6 + len(title) % 4)}
</g>
<circle r="5" fill="{t.accent}" class="live"><animateMotion dur="14s" repeatCount="indefinite" keyPoints="0;1;0" keyTimes="0;.5;1" calcMode="spline" keySplines=".4 0 .6 1;.4 0 .6 1" path="M0 94Q{w / 2} 108 {w} 94"/></circle>
<circle cx="6" cy="94" r="5" fill="{t.accent}" class="still" />
</svg>
""")


# ---------------------------------------------------------------- project cards

# red, blue, deep red, ink, cream of the comic strip
SUIT = {"dark": ("#c9182b", "#1c3b8f", "#840a19", "#08090f", "#f6f0e2"),
        "light": ("#d0212f", "#2649a7", "#9a0f1f", "#11111a", "#fbf6ea")}

# Cards are liquid glass: a clear pane over suit colour and webbing. What lies
# behind is drawn again, magnified, inside the thick edge, so the web bends there
# the way it would through a lens. No filters, so it stays cheap to animate.
CARD_MOTION = """
.glint { stroke-dasharray: .035 .965; animation: glint 7s linear infinite; animation-delay: var(--d, 0s); }
@keyframes glint { from { stroke-dashoffset: 1; } to { stroke-dashoffset: 0; } }
.drop { animation: drop 5.5s cubic-bezier(.45,0,.55,1) infinite alternate; animation-delay: var(--d, 0s); }
@keyframes drop { from { transform: translateY(-16px); } to { transform: translateY(8px); } }
.sweep { animation: sweep 9s ease-in-out infinite; animation-delay: var(--d, 0s); }
@keyframes sweep { 0%, 35% { transform: translateX(-60%); } 75%, 100% { transform: translateX(130%); } }
"""
# tinted glass: (body, depth) per suit colour
TINT = {"red": ("#c0172b", "#33101f"), "blue": ("#2450b8", "#101b42")}
CREAM, INK = "#f6f0e2", "#08090f"


def rounded(x: float, y: float, w: float, h: float, r: float) -> str:
    return (f"M{x + r} {y}H{x + w - r}A{r} {r} 0 0 1 {x + w} {y + r}V{y + h - r}A{r} {r} 0 0 1 {x + w - r} {y + h}"
            f"H{x + r}A{r} {r} 0 0 1 {x} {y + h - r}V{y + r}A{r} {r} 0 0 1 {x + r} {y}Z")


def glass_defs() -> str:
    white = lambda *stops: "".join(f'<stop offset="{o}" stop-color="#fff" stop-opacity="{a}"/>' for o, a in stops)
    return (f'<linearGradient id="rim" x1="0" y1="0" x2="1" y2="1">{white((0, .95), (.28, .25), (.6, .1), (.82, .3), (1, .85))}</linearGradient>'
            f'<linearGradient id="bevel" x1="0" y1="0" x2="0" y2="1">{white((0, .1), (.3, .02), (.75, .01), (1, .07))}</linearGradient>'
            f'<radialGradient id="light">{white((0, .34), (.5, .1), (1, 0))}</radialGradient>'
            f'<linearGradient id="beam">{white((0, 0), (.42, .02), (.5, .2), (.56, .05), (1, 0))}</linearGradient>'
            f'<linearGradient id="cap" x1="0" y1="0" x2="0" y2="1">{white((0, .3), (.45, .1), (1, .16))}</linearGradient>')


def pane(w: int, h: int, rx: int, near: str, far: str, webs: str, over: str, edge: int, delay: float) -> str:
    """A slab of liquid glass over suit colour. `over` hangs in front of the glass."""
    (a, a2), (b, b2) = TINT[near], TINT[far]
    glow = lambda name, c: (f'<radialGradient id="{name}"><stop offset="0" stop-color="{c}" stop-opacity=".95"/>'
                            f'<stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient>')
    inner = rounded(edge, edge, w - 2 * edge, h - 2 * edge, max(rx - edge * .6, 8))
    lip = "".join(f'<rect x="{k}" y="{k}" width="{w - 2 * k}" height="{h - 2 * k}" rx="{max(rx - k, 6)}" fill="none" stroke="url(#rim)" '
                  f'stroke-opacity="{.34 * (1 - k / edge) ** 1.6:.3f}" stroke-width="2.4"/>' for k in range(2, edge, 2))
    return f"""<defs>{glass_defs()}{glow("ga", a)}{glow("gb", b)}
  <linearGradient id="deep" x1="0" y1="0" x2="1" y2=".6"><stop offset="0" stop-color="{a2}"/><stop offset=".5" stop-color="#14121f"/><stop offset="1" stop-color="{b2}"/></linearGradient>
  <clipPath id="panel"><rect width="{w}" height="{h}" rx="{rx}"/></clipPath>
  <clipPath id="edge"><path clip-rule="evenodd" d="{rounded(0, 0, w, h, rx)}{inner}"/></clipPath>
  <g id="behind"><rect width="{w}" height="{h}" fill="url(#deep)"/>
    <ellipse class="drift" style="--d:-{delay:.1f}s" cx="{w * .16:.0f}" cy="{h * .3:.0f}" rx="{w * .42:.0f}" ry="{h * .9:.0f}" fill="url(#ga)"/>
    <ellipse class="drift" style="--d:-{delay + 7:.1f}s" cx="{w * .93:.0f}" cy="{h * .75:.0f}" rx="{w * .38:.0f}" ry="{h * .95:.0f}" fill="url(#gb)"/>
    {webs}</g>
</defs>
<g clip-path="url(#panel)">
  <use href="#behind"/>
  <ellipse cx="{w * .2:.0f}" cy="0" rx="{w * .45:.0f}" ry="{h * .42:.0f}" fill="url(#light)"/>
  <g clip-path="url(#edge)"><use href="#behind" transform="translate({w / 2} {h / 2}) scale(1.13 1.34) translate({-w / 2} {-h / 2})"/><rect width="{w}" height="{h}" fill="url(#bevel)"/></g>
  {lip}
  <g transform="skewX(-18)"><rect class="sweep" style="--d:-{delay:.1f}s" x="0" y="0" width="{w}" height="{h}" fill="url(#beam)"/></g>
  {over}
</g>
<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="{rx - 1}" fill="none" stroke="url(#rim)" stroke-width="2"/>"""


def capsule(x: float, y: float, w: float, h: float, r: float = 0, shade: float = .3) -> str:
    """A smaller drop of the same glass, for labels."""
    r = r or h / 2
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" rx="{r}" fill="{INK}" fill-opacity="{shade}"/>'
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" rx="{r}" fill="url(#cap)" fill-opacity=".62"/>'
            f'<rect x="{x + .8:.1f}" y="{y + .8:.1f}" width="{w - 1.6:.1f}" height="{h - 1.6:.1f}" rx="{r - .8}" fill="none" stroke="url(#rim)" stroke-width="1.5"/>')


def webbing(d: str, width: float, delay: float) -> str:
    return (f'<path d="{d}" fill="none" stroke="{INK}" stroke-opacity=".78" stroke-width="{width}" stroke-linecap="round" pathLength="1" class="spin"/>'
            f'<path d="{d}" fill="none" stroke="{CREAM}" stroke-width="{width * .7:.1f}" stroke-linecap="round" pathLength="1" class="glint" style="--d:-{delay:.1f}s"/>')


def dangling(x: float, y: float, size: float, mark: str, delay: float) -> str:
    """A spider on its own silk, swaying from the top edge."""
    return (f'<g class="sway" style="--d:-{delay:.1f}s;transform-origin:{x}px 0px"><g class="drop" style="--d:-{delay * 1.7:.1f}s">'
            f'<path d="M{x} -40V{y - 18 * size:.1f}" stroke="{CREAM}" stroke-width="2"/>'
            f'{spider(CREAM, "", x, y, size)}'
            f'<path transform="translate({x} {y + 12 * size:.1f}) scale({size})" d="M-5 -8H5L1.4 0L5 8H-5L-1.4 0Z" fill="{mark}"/></g></g>')


def featured(t: Theme, idx: int, p: dict) -> str:
    """A flagship project on a wide pane; the second one swaps the suit colours."""
    w, h = 1200, 340
    near, far = ("red", "blue") if idx == 1 else ("blue", "red")
    ink = f'style="fill:{CREAM}"'
    desc_svg = "".join(f'<text x="50" y="{212 + i * 34}" class="sans" {ink} font-size="23">{escape(line)}</text>'
                       for i, line in enumerate(wrap(p["desc"], 54)))
    rows = "".join(
        f'<g class="reveal" style="--d:{.25 + i * .1:.2f}s"><text x="786" y="{88 + i * 48}" class="mono" {ink} font-size="19">{escape(k)}</text>'
        f'<text x="1132" y="{88 + i * 48}" class="sans-b" {ink} font-size="21" text-anchor="end">{escape(v)}</text>'
        + (f'<path d="M786 {105 + i * 48}H1132" stroke="#fff" stroke-opacity=".2" stroke-width="1.2"/>' if i < len(p["spec"]) - 1 else "") + "</g>"
        for i, (k, v) in enumerate(p["spec"]))
    webs = webbing(sp.corner_web(w, 0, 540, 91, 179, 9, 9, idx + 4), 2.2, idx * 2)
    label = "inbesat/" + p["repo"]
    return finish(f"""{svg_open(w, h)}
{style(t, CARD_MOTION)}
{pane(w, h, 34, near, far, webs, dangling(610, 96, 1.05, TINT[far][0], idx * 2.3), 20, idx * 3)}
{capsule(752, 44, 414, 252, 28, .55)}
<g class="reveal">{capsule(44, 38, 74 + 11.45 * len(label), 44)}{logo(p['logo'], DARK, 60, 47, 26)}
<text x="98" y="66" class="mono" {ink} font-size="19">{escape(label)}</text>
<text x="46" y="164" class="serif" {ink} font-size="86" letter-spacing="-1">{escape(p['name'])}</text>
{desc_svg}</g>
{rows}
</svg>
""")


def compact(t: Theme, idx: int, name: str, repo: str, logo_key: str, lang: str, desc: str) -> str:
    """Red and blue alternate like a checkerboard, so no pane sits next to its own colour."""
    w, h = 592, 272
    row, col = divmod(idx - 1, 2)
    near, far = ("red", "blue") if (row + col) % 2 == 0 else ("blue", "red")
    ink = f'style="fill:{CREAM}"'
    desc_svg = "".join(f'<text x="34" y="{112 + i * 28}" class="sans" {ink} font-size="20.5">{escape(line)}</text>'
                       for i, line in enumerate(wrap(desc, 46)[:3]))
    link = repo.removeprefix("https://").rstrip("/") if repo.startswith("http") else "inbesat/" + repo if repo else "private repo"
    wide = 32 + 9.65 * len(link)
    webs = webbing(sp.corner_web(w, 0, 142 + idx % 3 * 12, 91, 179, 7, 6, idx + 20), 2.3, idx * 1.3)
    return finish(f"""{svg_open(w + 8, h + 14)}
{style(t, CARD_MOTION)}
<g transform="translate({0 if idx % 2 else 8} 0)">
{pane(w, h, 30, near, far, webs, dangling(388, 48, .54, TINT[far][0], idx * 1.1), 14, idx * 1.4)}
<g class="reveal" style="--d:{.1 * idx:.1f}s">
<text x="32" y="70" class="serif" {ink} font-size="52" letter-spacing="-0.5">{escape(name)}</text>
{desc_svg}
{capsule(26, 210, 62 + 10.3 * len(lang), 40)}{logo(logo_key, DARK, 38, 218, 24)}
<text x="72" y="236" class="mono" {ink} font-size="17">{escape(lang)}</text>
{capsule(w - 26 - wide, 210, wide, 40)}
<text x="{w - 26 - wide / 2:.1f}" y="235.5" class="mono" {ink} font-size="16" text-anchor="middle">{escape(link)}</text>
</g>
</g>
</svg>
""")


# ---------------------------------------------------------------- stack

def stack(t: Theme) -> str:
    """Each group is a slack thread between two pins; the logos hang from it."""
    w, h = 1200, 262
    slot, gap = 114, 60
    parts, x, n = [], 0, 0
    drops = [62, 86, 70, 94, 66, 82, 74, 92, 64, 84]
    for label, items in STACK:
        width = slot * len(items)
        sag = 10 + 7 * len(items)
        parts.append(f'<text x="{x + 2}" y="20" class="mono" font-size="18">{escape(label)}</text>'
                     f'<path d="M{x + 4} 42Q{x + width / 2} {42 + 2 * sag} {x + width - 4} 42" fill="none" stroke="{t.silk}" stroke-width="1.6"/>'
                     f'<circle cx="{x + 4}" cy="42" r="4" fill="{t.accent}"/><circle cx="{x + width - 4}" cy="42" r="4" fill="{t.accent}"/>')
        for i, (key, name) in enumerate(items):
            u = (i + .5) / len(items)
            cx, top = x + width * u, 42 + 4 * sag * u * (1 - u)
            y = 42 + drops[n]
            parts.append(f'<g class="reveal" style="--d:{n * .07:.2f}s"><g class="sway" style="transform-origin:{cx:.1f}px {top:.1f}px;--d:-{n * 1.7:.1f}s;animation-duration:{4 + n % 3 * .9:.1f}s">'
                         f'<path d="M{cx:.1f} {top:.1f}V{y + 4}" stroke="{t.silk}" stroke-width="1.4"/>'
                         + logo(key, t, cx - 27, y + 10, 54)
                         + f'<text x="{cx:.1f}" y="{y + 92}" class="sans" font-size="19" text-anchor="middle">{escape(name)}</text></g></g>')
            n += 1
        x += width + gap - 30
    return finish(f"""{svg_open(w, h)}
{style(t)}
{''.join(parts)}
</svg>
""")


# ---------------------------------------------------------------- footer

# Same night and lamp light as the masthead, so the page ends where it began.
CITY = {
    "dark": dict(top="#0b1026", mid="#2a1a3a", low="#6b2445", far="#1a1636", wall="#141a36", edge="#2b3564",
                 lit="#ffb45e", off="#0a0e20", moon="#f7ead0", line="#f6f0e2"),
    "light": dict(top="#8fc0ea", mid="#c5cfe0", low="#ffd9b8", far="#b9c3dc", wall="#7787b0", edge="#94a2c6",
                  lit="#fff3d6", off="#5f6e98", moon="#fffdf2", line="#1d1c1a"),
}


def skyline(t: Theme, base: int, w: int) -> str:
    """One building per week of the last year; height is that week's contributions.

    The pale row behind it is scenery. Lit windows flicker in three slow groups.
    """
    c = CITY[t.name]
    rnd = random.Random(4)
    far, x = "", -10.0
    while x < w:
        bw, bh = rnd.uniform(34, 70), rnd.uniform(46, 118)
        far += f"M{x:.0f} {base}V{base - bh:.0f}H{x + bw:.0f}V{base}Z"
        x += bw + rnd.uniform(-6, 8)
    weeks = [sum(n for _, n in week) for week in ACTIVITY["weeks"]][-52:]
    peak = max(max(weeks), 1)
    bw = w / len(weeks)
    walls, edges, off, lit = "", "", "", ["", "", ""]
    for i, count in enumerate(weeks):
        height = 14 + 150 * math.sqrt(count / peak)
        x, top = i * bw, base - height
        walls += f"M{x:.1f} {base}V{top:.1f}H{x + bw:.1f}V{base}Z"
        edges += f"M{x + .6:.1f} {base}V{top + .6:.1f}H{x + bw:.1f}"
        for row in range(int((height - 10) // 13)):
            for col in range(2):
                pane = f"M{x + 5.5 + col * 8:.1f} {top + 9 + row * 13:.1f}h4.5v6h-4.5z"
                if rnd.random() < .5:
                    lit[rnd.randrange(3)] += pane
                else:
                    off += pane
    glow = "".join(f'<path d="{d}" fill="{c["lit"]}" class="lamp" style="--d:-{k * 2.3:.1f}s"/>' for k, d in enumerate(lit))
    return (f'<path d="{far}" fill="{c["far"]}"/><path d="{walls}" fill="{c["wall"]}"/>'
            f'<path d="{edges}" fill="none" stroke="{c["edge"]}" stroke-width="1.2"/>'
            f'<path d="{off}" fill="{c["off"]}"/>{glow}')


SPIDEY_SWING = ROOT / "scripts" / "scene" / "spidey-swing.webp"
SPIDEY_HAND = (0.3911, 0.1394)     # where the raised hand sits in that picture


def swinging_spidey(t: Theme, w: int) -> str:
    """Spidey crosses the skyline line by line. The picture turns around his hand."""
    out = 200                    # start and finish out of sight
    frames = sp.swing_frames(w + 2 * out, 0, 112, swings=6)
    seq = frames + [frames[-1]] * 14
    dur = len(seq) * .08
    timing = f'dur="{dur:.1f}s" repeatCount="indefinite"'
    pos = ";".join(f"{f.body[0] - out:.1f} {f.body[1]:.1f}" for f in seq)
    rot = ";".join(f"{-math.degrees(f.angle) * .8:.1f}" for f in seq)
    last, line, seen = frames[0].anchor, [], []
    for f in seq:
        last = f.anchor or last
        line.append(f"M{last[0] - out:.1f} 0L{f.body[0] - out:.1f} {f.body[1]:.1f}")
        seen.append("1" if f.anchor else "0")
    ph = 176
    pw = ph * 208 / 360
    b64 = base64.b64encode(SPIDEY_SWING.read_bytes()).decode()
    defs = (f'<defs><image id="spidey" x="{-pw * SPIDEY_HAND[0]:.1f}" y="{-ph * SPIDEY_HAND[1]:.1f}" width="{pw:.1f}" height="{ph}" '
            f'href="data:image/webp;base64,{b64}"/></defs>')
    discrete = ' calcMode="discrete"'
    return (f'{defs}<g class="live"><path fill="none" stroke="{CITY[t.name]['line']}" stroke-width="1.6" d="{line[0]}">'
            f'{smil("d", line, dur)}{smil("opacity", seen, dur, discrete)}</path>'
            f'<g><animateTransform attributeName="transform" type="translate" {timing} values="{pos}"/>'
            f'<g><animateTransform attributeName="transform" type="rotate" {timing} values="{rot}"/><use href="#spidey"/></g></g></g>'
            f'<g class="still"><path d="M760 0V100" stroke="{CITY[t.name]['line']}" stroke-width="1.6"/><use href="#spidey" x="760" y="100"/></g>')


def footer(t: Theme) -> str:
    w, h, base = 1200, 420, 340
    c = CITY[t.name]
    extra = """
.lamp { animation: lamp 7s ease-in-out infinite; animation-delay: var(--d, 0s); }
@keyframes lamp { 0%, 70%, 100% { opacity: 1; } 82% { opacity: .45; } }
"""
    return finish(f"""{svg_open(w, h)}
{style(t, extra)}
<defs>
  <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{c['top']}"/><stop offset=".55" stop-color="{c['mid']}"/><stop offset="1" stop-color="{c['low']}"/></linearGradient>
  <clipPath id="city"><rect width="{w}" height="{base}" rx="20"/></clipPath>
</defs>
<g clip-path="url(#city)">
  <rect width="{w}" height="{base}" fill="url(#sky)"/>
  <circle cx="196" cy="98" r="46" fill="{c['moon']}"/>
  {skyline(t, base, w)}
  {swinging_spidey(t, w)}
</g>
<text x="0" y="398" class="serif" font-size="46">Thanks for swinging by.</text>
<text x="{w - 2}" y="394" class="mono" font-size="18" text-anchor="end">one building per week, height = contributions</text>
</svg>
""")


# ---------------------------------------------------------------- spidey

SPIDEY_HANG = ROOT / "scripts" / "scene" / "spidey-hang.webp"
SPIDEY_HANG_LARGE = SPIDEY_HANG.with_name("spidey-hang-large.webp")   # same picture, for the masthead
SPIDEY_FOOT = (0.4002, 0.1151)   # where the silk ties on in that picture


def spider(fill: str, halo: str = "", x: float = 0, y: float = 0, size: float = 1) -> str:
    """A spider seen from above, head up: two body lobes and eight bent legs."""
    legs = "".join(f"M{sx * a:.1f} {b:.1f}L{sx * c:.1f} {d:.1f}L{sx * e:.1f} {f:.1f}"
                   for sx in (-1, 1)
                   for a, b, c, d, e, f in [(7, -12, 21, -26, 23, -41), (9, -8, 29, -15, 41, -22),
                                            (9, -2, 29, 5, 41, 12), (7, 2, 21, 16, 23, 33)])
    body = '<ellipse cx="0" cy="10" rx="12.5" ry="17"/><ellipse cx="0" cy="-10" rx="9" ry="10"/>'
    out = f'<g transform="translate({x:.1f} {y:.1f}) scale({size})">'
    if halo:
        out += (f'<g fill="{halo}" stroke="{halo}" stroke-linejoin="round">'
                f'<g stroke-width="5.2">{body}</g><path d="{legs}" fill="none" stroke-width="10.2" stroke-linecap="round"/></g>')
    return (out + f'<g fill="{fill}">{body}</g><path d="{legs}" fill="none" stroke="{fill}" stroke-width="5" '
            'stroke-linecap="round" stroke-linejoin="round"/></g>')


def halftone(x0: float, y0: float, cols: int, rows: int, dx: float, dy: float, r0: float, r1: float,
             fill: str, opacity: float) -> str:
    """Comic shading: dots that shrink from the first column to the last."""
    dots = "".join(f'<circle cx="{x0 + i * dx:.1f}" cy="{y0 + j * dy + (i % 2) * dy * .5:.1f}" '
                   f'r="{(r0 + (r1 - r0) * i / max(cols - 1, 1)):.2f}"/>'
                   for j in range(rows) for i in range(cols))
    return f'<g fill="{fill}" fill-opacity="{opacity}">{dots}</g>'


def sway(x: float, amp: float, dur: float) -> str:
    """Seamless pendulum around (x, 0)."""
    return (f'<animateTransform attributeName="transform" type="rotate" '
            f'values="0 {x:.1f} 0;{amp} {x:.1f} 0;0 {x:.1f} 0;{-amp} {x:.1f} 0;0 {x:.1f} 0" dur="{dur}s" '
            'repeatCount="indefinite" calcMode="spline" keyTimes="0;.25;.5;.75;1" '
            'keySplines=".4 0 .6 1;.4 0 .6 1;.4 0 .6 1;.4 0 .6 1"/>')


def city_row(base: float, x0: float, x1: float, low: float, high: float, seed: int, lit: str = "") -> tuple[str, str]:
    """(silhouette, lit windows) of a row of towers; some carry a mast or a water tank."""
    rnd = random.Random(seed)
    walls, panes, x = "", "", x0
    while x < x1:
        bw, bh = rnd.uniform(38, 74), rnd.uniform(low, high)
        top = base - bh
        walls += f"M{x:.0f} {base}V{top:.0f}H{x + bw:.0f}V{base}Z"
        extra = rnd.random()
        if extra < .25:
            walls += f"M{x + bw / 2 - 1.5:.1f} {top:.0f}v-24h3v24z"
        elif extra < .5:
            walls += f"M{x + bw * .3:.1f} {top:.0f}v-13l9 -7l9 7v13z"
        if lit:
            for row in range(int((bh - 12) // 17)):
                for col in range(int((bw - 12) // 13)):
                    if rnd.random() < .34:
                        panes += f"M{x + 8 + col * 13:.1f} {top + 11 + row * 17:.1f}h6v8h-6z"
        x += bw + rnd.uniform(-2, 5)
    return walls, panes


def masthead(t: Theme) -> str:
    """The page opens like a comic cover: the name on suit red, Spidey against the moon on suit blue."""
    w, h, rx = 1200, 470, 30
    red, blue, deep, ink, cream = SUIT[t.name]
    dark = t.name == "dark"
    night, dusk = ("#0f1f55", "#2a55c4") if dark else ("#1c3b8f", "#4a78dc")
    haze = "#1a357f" if dark else "#3158ac"
    ember = "#8a0f20" if dark else "#a81324"
    top, foot = 800, 672                                    # the cut between the two halves
    mx, my, mr = 962, 214, 176                              # moon
    ph = 400                                                # his picture, used as it is
    pw = ph * 520 / 780
    hx, hy = mx - .47 * pw, 6
    fx, fy = hx + SPIDEY_FOOT[0] * pw, hy + SPIDEY_FOOT[1] * ph
    b64 = base64.b64encode(SPIDEY_HANG_LARGE.read_bytes()).decode()
    far, _ = city_row(h, 640, w, 60, 128, 12)
    wall, lit = city_row(h, 640, w, 24, 78, 5, "lit")
    hang = (f'<path d="M{fx:.1f} -20V{fy + 4:.1f}" stroke="{ink}" stroke-width="7"/><path d="M{fx:.1f} -20V{fy + 4:.1f}" stroke="{cream}" stroke-width="3"/>'
            f'<image href="data:image/webp;base64,{b64}" x="{hx:.1f}" y="{hy}" width="{pw:.1f}" height="{ph}"/>')
    extra = CARD_MOTION + """
.lamp { animation: lamp 7s ease-in-out infinite; }
@keyframes lamp { 0%, 70%, 100% { opacity: 1; } 82% { opacity: .5; } }
"""
    fill = f'style="fill:{cream}"'
    return finish(f"""{svg_open(w, h)}
{style(t, extra)}
<defs>{glass_defs()}
  <linearGradient id="hot" x1="0" y1="0" x2=".9" y2="1"><stop offset="0" stop-color="{red}"/><stop offset=".55" stop-color="{red}"/><stop offset="1" stop-color="{ember}"/></linearGradient>
  <linearGradient id="nightsky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{night}"/><stop offset="1" stop-color="{dusk}"/></linearGradient>
  <radialGradient id="halo"><stop offset=".55" stop-color="{cream}" stop-opacity=".34"/><stop offset="1" stop-color="{cream}" stop-opacity="0"/></radialGradient>
  <clipPath id="panel"><rect width="{w}" height="{h}" rx="{rx}"/></clipPath>
  <clipPath id="redside"><path d="M0 0H{top}L{foot} {h}H0Z"/></clipPath>
  <clipPath id="blueside"><path d="M{top} 0H{w}V{h}H{foot}Z"/></clipPath>
  <clipPath id="moon"><circle cx="{mx}" cy="{my}" r="{mr}"/></clipPath>
</defs>
<g clip-path="url(#panel)">
  <g clip-path="url(#blueside)">
    <rect width="{w}" height="{h}" fill="url(#nightsky)"/>
    <circle cx="{mx}" cy="{my}" r="{mr * 1.7:.0f}" fill="url(#halo)"/>
    <circle cx="{mx}" cy="{my}" r="{mr}" fill="{cream}"/>
    <g clip-path="url(#moon)">{halftone(mx + mr, my - mr, 13, 26, -14, 14, 6, .5, "#d9a86a", .5)}</g>
    <path d="{far}" fill="{haze}"/>
    <path d="{wall}" fill="{ink}"/><path class="lamp" d="{lit}" fill="#ffb45e"/>
  </g>
  <g clip-path="url(#redside)">
    <rect width="{top}" height="{h}" fill="url(#hot)"/>
    <path d="{sp.corner_web(0, 0, 640, 4, 86, 9, 9, 3)}" fill="none" stroke="{ink}" stroke-opacity=".22" stroke-width="2.2" pathLength="1" class="spin"/>
    <path d="{sp.corner_web(0, 0, 640, 4, 86, 9, 9, 3)}" fill="none" stroke="{cream}" stroke-opacity=".75" stroke-width="1.8" pathLength="1" class="glint"/>
    <g>{"".join(f'<circle cx="{top - 14 - c * 17 - (r * 17 + c % 2 * 8) * (top - foot) / h:.1f}" cy="{r * 17 + c % 2 * 8}" r="{5 - c * .72:.2f}" fill="{deep}" fill-opacity=".8"/>' for c in range(6) for r in range(29))}</g>
  </g>
  <path d="M{top} 0L{foot} {h}" stroke="{ink}" stroke-width="13"/>
  <path d="M{top} 0L{foot} {h}" stroke="{cream}" stroke-width="4"/>
  <g class="live">{sway(fx, 2.2, 6.4)}{hang}</g><g class="still">{hang}</g>
  <g transform="skewX(-18)"><rect class="sweep" width="{w}" height="{h}" fill="url(#beam)"/></g>
</g>
<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="{rx - 1}" fill="none" stroke="url(#rim)" stroke-width="2"/>
{spider(cream, "", 70, 62, .42)}
<text x="100" y="69" class="mono" {fill} font-size="20" letter-spacing="2.4">SPIDER-SENSE</text>
<g class="reveal"><text x="50" y="286" class="serif-i" font-size="226" letter-spacing="-5" fill="{ink}" fill-opacity=".38" transform="translate(6 7)">Inbesat</text>
<text x="50" y="286" class="serif-i" {fill} font-size="226" letter-spacing="-5">Inbesat</text></g>
<g class="reveal" style="--d:.25s"><text x="58" y="366" class="serif-i" {fill} font-size="38">With great power comes great responsibility.</text>
<text x="60" y="412" class="mono" {fill} font-size="19">Uncle Ben, Amazing Fantasy #15, 1962</text></g>
</svg>
""")


# ---------------------------------------------------------------- activity

ACT_W, ACT_H = 1200, 960
ACT_HUB = (706, 588)          # hub of the web on the panel
ACT_TILT = .47                # how far the web leans back
ACT_LOOP = 24.0               # every loop in the panel divides this, so they stay in step
ACT_TURN = 20.0               # degrees the web swings each way
ACT_SPOKES = 26               # one spoke every two weeks
ACT_STEPS = 32
ACT_WEB = sp.OrbWeb(0, 0, [(404 * math.cos(i * math.tau / 60), 404 * math.sin(i * math.tau / 60)) for i in range(60)],
                    spokes=ACT_SPOKES, rings=7, inner=104, seed=5)
ACT_WALK = sp.simulate(ACT_WEB, [(r * math.cos(a), r * math.sin(a)) for r, a in
                                 [(250, -.4), (330, .9), (190, 2.0), (320, 3.1), (230, 4.4)]])
BUSY = 10                     # contributions that turn a bead from blue to red


def turn_at(sec: float) -> float:
    return math.radians(ACT_TURN) * math.sin(math.tau * sec / ACT_LOOP)


def on_web(r: float, a: float, sec: float) -> tuple[float, float]:
    """Panel position of a point on the leaning web at a given second."""
    a += turn_at(sec)
    return ACT_HUB[0] + r * math.cos(a), ACT_HUB[1] + ACT_TILT * r * math.sin(a)


def riding(r: float, a: float, body: str, cls: str = "") -> str:
    """Something that stands upright on the web and is carried round by it."""
    pos = ";".join("{:.1f} {:.1f}".format(*on_web(r, a, ACT_LOOP * i / ACT_STEPS)) for i in range(ACT_STEPS + 1))
    x, y = on_web(r, a, 0)
    return (f'<g{cls} transform="translate({x:.1f} {y:.1f})"><animateTransform attributeName="transform" type="translate" '
            f'dur="{ACT_LOOP:.0f}s" repeatCount="indefinite" values="{pos}"/>{body}</g>')


def between(attr: str, off: str, on: str, start: float, stop: float, ease: float = .12) -> str:
    """Loop an attribute that is `on` only from start to stop (seconds)."""
    keys = [0, start, start + ease, stop, stop + ease, ACT_LOOP]
    return smil(attr, [off, off, on, on, off, off], ACT_LOOP,
                f' keyTimes="{";".join(f"{k / ACT_LOOP:.4f}" for k in keys)}"')


def bead_defs(t: Theme) -> str:
    lens = lambda name, c, deep: (f'<radialGradient id="{name}" cx=".36" cy=".3" r=".8"><stop offset="0" stop-color="#fff" stop-opacity=".95"/>'
                                  f'<stop offset=".3" stop-color="{c}" stop-opacity=".72"/><stop offset=".72" stop-color="{c}" stop-opacity=".9"/>'
                                  f'<stop offset="1" stop-color="{deep}"/></radialGradient>')
    return lens("hot", t.accent, "#7d0c19") + lens("cool", t.blue, "#16307a")


def bead(size: float, kind: str) -> str:
    """A glass drop: tinted body, light pooled at the bottom, one hard highlight."""
    return (f'<circle r="{size:.1f}" fill="url(#{kind})"/>'
            f'<ellipse cy="{size * .52:.1f}" rx="{size * .55:.1f}" ry="{size * .28:.1f}" fill="#fff" fill-opacity=".28"/>'
            f'<circle r="{size - .6:.1f}" fill="none" stroke="#fff" stroke-opacity=".5" stroke-width="1.1"/>'
            f'<ellipse cx="{-size * .34:.1f}" cy="{-size * .42:.1f}" rx="{size * .3:.1f}" ry="{size * .19:.1f}" '
            f'transform="rotate(-32 {-size * .34:.1f} {-size * .42:.1f})" fill="#fff" fill-opacity=".92"/>')


def year_web(t: Theme) -> tuple[str, str, list]:
    """(beads, month names, active days). A spoke position is a week, a ring is a weekday."""
    weeks = ACTIVITY["weeks"][-53:]
    peak = max((n for week in weeks for _, n in week), default=0) or 1
    span = math.tau / (len(weeks) + 1)
    first = math.radians(132) + span                 # the newest week ends up front left, clear of Spidey
    drops, months, last = [], "", weeks[0][0][0][5:7]
    for i, week in enumerate(weeks):
        a = first + i * span
        month = week[0][0][5:7]
        if month != last:
            last = month
            months += riding(436, a, f'<text y="6" class="tag" font-size="21" fill="{t.muted}" text-anchor="middle">{ac.pretty(week[0][0])[:3]}</text>')
        for k, (day, n) in enumerate(week):
            if n:
                share = math.sqrt(n / peak)
                drops.append(dict(day=day, n=n, r=ACT_WEB.radii[min(k, 6)], a=a, size=5 + 14 * share, lift=12 + 172 * share))
    drops.sort(key=lambda d: d["r"] * math.sin(d["a"]))   # far side first
    beads = ""
    for i, d in enumerate(drops):
        size, lift = d["size"], d["lift"]
        kind = "hot" if d["n"] >= BUSY else "cool"
        tint = t.accent if kind == "hot" else t.blue
        body = (f'<ellipse rx="{size * .9:.1f}" ry="{size * .42:.1f}" fill="{tint}" fill-opacity=".34"/>'
                f'<g class="rise" style="--d:{.5 + i * .02:.2f}s"><path d="M0 0V{-lift + size:.1f}" stroke="{t.silk_hi}" stroke-width="1.3"/>'
                f'<g transform="translate(0 {-lift:.1f})"><g class="bob" style="--d:-{i * .73 % 5:.2f}s">{bead(size, kind)}</g></g></g>')
        beads += riding(d["r"], d["a"], body)
    return beads, months, drops


def web_shots(t: Theme, drops: list, hand: tuple[float, float]) -> str:
    """Silk fired at the five busiest days in turn; each hit splats and names the day."""
    top = sorted(drops, key=lambda d: -d["n"])[:5]
    out = ""
    for i, d in enumerate(top):
        fire = 1.2 + i * ACT_LOOP / 5
        hit = fire + .28
        x, y = on_web(d["r"], d["a"], hit)
        y -= d["lift"]
        # The line whips out with some slack, snaps straight, then dissolves.
        mx, my = (hand[0] + x) / 2, (hand[1] + y) / 2
        line = lambda k, slack: (f"M{hand[0]:.0f} {hand[1]:.0f}Q{hand[0] + (mx - hand[0]) * k:.0f} {hand[1] + (my - hand[1]) * k + slack:.0f} "
                                 f"{hand[0] + (x - hand[0]) * k:.0f} {hand[1] + (y - hand[1]) * k:.0f}")
        keys = [0, fire, hit, hit + .12, hit + .9, ACT_LOOP]
        vals = [line(0, 0), line(0, 0), line(1, 46), line(1, -8), line(1, 0), line(1, 0)]
        key = ";".join(f"{k / ACT_LOOP:.4f}" for k in keys)
        out += (f'<path class="live" fill="none" stroke="{t.shot}" stroke-width="3" stroke-linecap="round" opacity="0" d="{line(1, 0)}">'
                + smil("d", vals, ACT_LOOP, f' keyTimes="{key}"')
                + between("opacity", "0", "1", fire, hit + .75, .05) + "</path>")
        size = d["size"]
        splat = "".join(f"M{math.cos(a) * (size + 3):.1f} {math.sin(a) * (size + 3):.1f}L{math.cos(a) * (size + r):.1f} {math.sin(a) * (size + r):.1f}"
                        for a, r in ((k * math.tau / 10 + .2, 22 if k % 2 else 14) for k in range(10)))
        rings = " ".join("M" + "L".join(f"{math.cos(k * math.tau / 10 + .2) * (size + r):.1f} {math.sin(k * math.tau / 10 + .2) * (size + r):.1f}"
                                      for k in range(10)) + "Z" for r in (7, 14))
        name = f'{ac.pretty(d["day"])}: {d["n"]}'
        wide = 24 + 12.6 * len(name)
        side = -1 if x > ACT_HUB[0] + 150 else 1
        tx = side * (size + 24) - (wide if side < 0 else 0)
        tag = (f'<rect x="{tx:.0f}" y="-19" width="{wide:.0f}" height="38" rx="19" fill="{t.page}" fill-opacity=".86" stroke="{t.accent}" stroke-width="1.4"/>'
               f'<text x="{tx + wide / 2:.0f}" y="7" class="mono" style="fill:{t.ink}" font-size="21" text-anchor="middle">{name}</text>')
        body = f'<g transform="translate(0 {-d["lift"]:.1f})"><path d="{splat}{rings}" fill="none" stroke="{t.shot}" stroke-width="1.7" stroke-linecap="round"/>{tag}</g>'
        shown = between("opacity", "0", "1", hit, fire + ACT_LOOP / 5 - .5)
        out += f'<g class="live" opacity="0">{shown}{riding(d["r"], d["a"], body)}</g>'
        if i == 0:
            out += f'<g class="still">{riding(d["r"], d["a"], body)}</g>'
    return out


def web_walker(t: Theme) -> str:
    """The hero's spider, on its own round of this web."""
    fr, dur = ACT_WALK.frames, ACT_WALK.duration
    legs = [smil("d", ["M{:.0f} {:.0f}L{:.0f} {:.0f}L{:.0f} {:.0f}".format(*(c for p in f.legs[i] for c in p))
                       for f in fr], dur) for i in range(8)]
    timing = f'dur="{dur:.1f}s" repeatCount="indefinite"'
    f0 = fr[0]
    return (legs_svg(t, f0.legs, legs, "aw")
            + f'<g transform="translate({f0.body[0]:.1f} {f0.body[1]:.1f})"><animateTransform attributeName="transform" type="translate" {timing} '
              f'values="{";".join(f"{f.body[0]:.0f} {f.body[1]:.0f}" for f in fr)}"/>'
              f'<g transform="rotate({math.degrees(f0.heading):.0f})"><animateTransform attributeName="transform" type="rotate" {timing} '
              f'values="{";".join(f"{math.degrees(f.heading):.0f}" for f in fr)}"/>{spider_body(t)}</g></g>')


GLINT_KEYS = ' keyTimes="0;.45;1"'


def language_strand(t: Theme, x0: float, x1: float, y: float) -> str:
    """Languages share one strand of silk; a glint runs along it."""
    tones = [t.blue, t.accent, "#8fb0ff", "#ff9aa5", "#ffb45e", t.silk]
    out, x, tx = "", x0, x0
    parts = ac.shares(ACTIVITY["languages"])
    letters = sum(len(name) + 7 for name, _ in parts)       # longer names get more room
    for (name, pct), tone in zip(parts, tones):
        width = (x1 - x0) * pct / 100
        out += f'<rect x="{x:.1f}" y="{y}" width="{width:.1f}" height="14" fill="{tone}"/>'
        out += (f'<circle cx="{tx + 7:.1f}" cy="{y + 46}" r="6" fill="{tone}"/>'
                f'<text x="{tx + 22:.1f}" y="{y + 52}" class="sans" font-size="21">{escape(name)} '
                f'<tspan class="sans-b">{pct:.0f}%</tspan></text>')
        x, tx = x + width, tx + (x1 - x0) * (len(name) + 7) / letters
    length = x1 - x0
    bars, labels = "", ""
    for piece in re.findall(r"<rect.*?/>|<circle.*?/>|<text.*?</text>", out):
        if piece.startswith("<rect"):
            bars += piece
        else:
            labels += piece
    return (f'<clipPath id="strand"><rect x="{x0}" y="{y}" width="{length}" height="14" rx="7"/></clipPath>'
            f'<g clip-path="url(#strand)">{bars}<rect x="{x0}" y="{y + 2}" width="{length}" height="4" fill="#fff" fill-opacity=".28"/>'
            f'<rect class="live" x="{x0 - 160}" y="{y}" width="150" height="14" fill="url(#glint)">'
            f'{smil("x", [f"{x0 - 160}", f"{x1 + 20}", f"{x1 + 20}"], 6, GLINT_KEYS)}</rect></g>{labels}')


def activity(t: Theme) -> str:
    """The year as a leaning web of glass beads, on a pane of glass."""
    w, h = ACT_W, ACT_H
    dark = t.name == "dark"
    days = [day for week in ACTIVITY["weeks"] for day in week]
    now, best = ac.streaks(days)
    total = sum(n for _, n in days)
    beads, months, drops = year_web(t)
    blob = .34 if dark else .2
    plural = lambda n: f"{n} day" if n == 1 else f"{n} days"
    stats = ""
    for i, (value, label) in enumerate([(f'{ACTIVITY["commits"]:,}', "commits"), (f'{ACTIVITY["pull_requests"]:,}', "pull requests"),
                                        (plural(now), "current streak"), (plural(best), "longest streak")]):
        x = 48 + i * 206
        stats += (f'<g class="reveal" style="--d:{.2 + i * .1:.1f}s"><text x="{x}" y="222" class="serif" font-size="44">{value}</text>'
                  f'<text x="{x}" y="250" class="mono" font-size="21">{label}</text></g>')
    # His picture is used as it is; only the silk he hangs on moves.
    ph = 330
    pw = ph * 520 / 780
    hx, hy = 924, 34
    fx, fy = hx + SPIDEY_FOOT[0] * pw, hy + SPIDEY_FOOT[1] * ph
    hand = (hx + .2 * pw, hy + .97 * ph)
    b64 = base64.b64encode(SPIDEY_HANG.read_bytes()).decode()
    line = t.shot
    hang = (f'<path d="M{fx:.1f} 0V{fy + 4:.1f}" stroke="{line}" stroke-width="2.6"/>'
            f'<image href="data:image/webp;base64,{b64}" x="{hx}" y="{hy}" width="{pw:.1f}" height="{ph}"/>')
    turns = ";".join(f"{math.degrees(turn_at(ACT_LOOP * i / ACT_STEPS)):.2f}" for i in range(ACT_STEPS + 1))
    rings = "".join(f'<path d="{d}" pathLength="1" class="spin" style="--d:{.3 + i * .12:.2f}s"/>' for i, d in enumerate(ACT_WEB.rings_d()))
    # Spider-sense: a pulse leaves the hub each time silk lands.
    pulses = "".join(f'<circle class="live" r="20" fill="none" stroke="{t.accent}" stroke-width="3" opacity="0">'
                     f'<animate attributeName="r" values="20;400" dur="4.8s" begin="{b}s" repeatCount="indefinite" calcMode="spline" keyTimes="0;1" keySplines=".2 .6 .4 1"/>'
                     f'<animate attributeName="opacity" values=".7;0" dur="4.8s" begin="{b}s" repeatCount="indefinite"/></circle>' for b in (1.48, 1.78))
    extra = """
.rise { animation: rise 1.1s cubic-bezier(.2,.8,.2,1) both; animation-delay: var(--d, 0s); }
@keyframes rise { from { transform: scaleY(0); opacity: 0; } }
.bob { animation: bob 5s ease-in-out infinite alternate; animation-delay: var(--d, 0s); }
@keyframes bob { from { transform: translateY(-3px); } to { transform: translateY(3px); } }
"""
    extra += f".tag {{ font-family: {MONO}, {FALLBACK_MONO}; paint-order: stroke; stroke: {t.page}; stroke-opacity: .7; stroke-width: 5px; }}\n"
    rim = ("#ffffff", .42, "#ffffff", .06) if dark else ("#cfcbc2", 1, t.border, 1)
    return finish(f"""{svg_open(w, h)}
{style(t, extra)}
<defs>
  <filter id="soft" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="60"/></filter>
  <linearGradient id="rim" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{rim[0]}" stop-opacity="{rim[1]}"/><stop offset="1" stop-color="{rim[2]}" stop-opacity="{rim[3]}"/></linearGradient>
  <linearGradient id="glint"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".85"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
  {bead_defs(t)}
  <clipPath id="pane"><rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="22"/></clipPath>
</defs>
<g clip-path="url(#pane)">
  <circle class="drift" cx="300" cy="640" r="190" fill="{t.blue}" fill-opacity="{blob}" filter="url(#soft)"/>
  <circle class="drift" style="--d:-6s" cx="800" cy="600" r="210" fill="{t.accent}" fill-opacity="{blob}" filter="url(#soft)"/>
  <circle class="drift" style="--d:-11s" cx="1090" cy="90" r="150" fill="{t.blue}" fill-opacity="{blob}" filter="url(#soft)"/>
</g>
<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="22" fill="#fff" fill-opacity="{.05 if dark else .5}"/>
<rect x="1.5" y="1.5" width="{w - 3}" height="{h - 3}" rx="21.5" fill="none" stroke="url(#rim)" stroke-width="1.6"/>
<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="22" fill="none" stroke="{t.accent}" stroke-width="2" stroke-linecap="round" pathLength="1000" class="edge"/>
<g class="reveal">
  <text x="44" y="132" class="serif" font-size="116" letter-spacing="-2">{total:,}<tspan class="sans" dx="20" dy="-2" font-size="27" letter-spacing="0">contributions in the last year</tspan></text>
</g>
{stats}
<g transform="translate({ACT_HUB[0]} {ACT_HUB[1]}) scale(1 {ACT_TILT})">
  {pulses}
  <g><animateTransform attributeName="transform" type="rotate" dur="{ACT_LOOP:.0f}s" repeatCount="indefinite" values="{turns}"/>
    <g fill="none" stroke="{t.silk_hi}" stroke-opacity=".8" stroke-width="1.8"><path d="{ACT_WEB.spokes_d()}" pathLength="1" class="spin"/>{rings}</g>
    {web_walker(t)}
  </g>
</g>
{months}
{beads}
<g clip-path="url(#pane)">
  <g class="live">{sway(fx, 1.6, 6)}{hang}</g><g class="still">{hang}</g>
</g>
{web_shots(t, drops, hand)}
<g class="reveal">
  <g transform="translate(58 330)">{bead(10, "cool")}</g><text x="80" y="336" class="mono" font-size="21">1 to {BUSY - 1} in a day</text>
  <g transform="translate(58 366)">{bead(10, "hot")}</g><text x="80" y="372" class="mono" font-size="21">{BUSY} or more</text>
</g>
{language_strand(t, 48, w - 48, 868)}
</svg>
""")


HEADERS = {
    "h-work": ("Selected work", "eight repos, eight legs"),
    "h-stack": ("Toolbox", "what it all hangs on"),
    "h-activity": ("Activity", "live from the GitHub API"),
}


def frozen(svg: str) -> str:
    """The still twin shown by <picture> when prefers-reduced-motion is on.
    CSS-only because SMIL inside an <img> ignores the media query in Chromium."""
    return svg.replace("</style>", ".live,.glint,.sweep{display:none!important}.still{display:inline!important}*{animation:none!important}\n</style>", 1)


def main(daily_only: bool = False) -> None:
    """daily_only is what the scheduled Action uses to refresh the web and the skyline."""
    count = 0
    for t in (DARK, LIGHT):
        out = OUT / t.name
        out.mkdir(parents=True, exist_ok=True)
        if daily_only:
            files = {"activity": activity(t), "footer": footer(t)}
        else:
            files = {"hero": hero(t), "masthead": masthead(t), "stack": stack(t), "activity": activity(t), "footer": footer(t)}
            for slug, (title, note) in HEADERS.items():
                files[slug] = header(t, title, note)
            for i, p in enumerate(FEATURED, 1):
                files[f"featured-{i}"] = featured(t, i, p)
            for i, c in enumerate(COMPACT, 1):
                files[f"card-{i}"] = compact(t, i, *c)
        for slug, svg in files.items():
            for name, body in ((slug, svg), (f"{slug}-still", frozen(svg))):
                (out / f"{name}.svg").write_text(body, encoding="utf-8", newline="\n")
                count += 1
    print(f"wrote {count} files")


if __name__ == "__main__":
    main("--daily" in sys.argv)
