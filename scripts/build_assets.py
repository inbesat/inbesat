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
- One accent (vermilion) marks the "next" commit and the italic phrase in
  the headline. Everything else is ink and greys.
- Motif: a git commit line. It runs under the hero with the real repo
  creation dates and returns in every section header.
- Motion: the commit line draws once and the nodes land in order (under
  2.5s, then still). prefers-reduced-motion turns it off.
"""

from __future__ import annotations

import base64
import io
import re
from dataclasses import dataclass
from pathlib import Path
from textwrap import wrap
from xml.sax.saxutils import escape

from fontTools import subset
from fontTools.ttLib import TTFont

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


DARK = Theme("dark", ink="#eceae4", muted="#b0aea6", faint="#8f8d86", line="#30363d",
             surface="#151b23", border="#2b313a", accent="#ff6a33", accent_text="#ff7d4d")
LIGHT = Theme("light", ink="#1d1c1a", muted="#4f4d48", faint="#66645e", line="#d6d3cb",
              surface="#fbfaf7", border="#e2dfd7", accent="#e8541c", accent_text="#b93c0c")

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
    'class="serif"': "Instrument Serif",
    "serif-i": "Instrument Serif Italic",
    'class="sans"': "Figtree",
    "sans-b": "Figtree SemiBold",
    'class="mono"': "IBM Plex Mono",
}

# Shared motion. Purpose: entrances guide the eye top to bottom; the slow
# "runner" (an accent highlight travelling along a border or rule) is the one
# ambient loop, so images that load below the fold still show life when seen.
MOTION = """
.reveal { animation: rv .8s cubic-bezier(.2,.7,.2,1) both; animation-delay: var(--d, 0s); }
@keyframes rv { from { opacity: 0; transform: translateY(12px); } }
.runner { stroke-dasharray: 90 1310; animation: run 7s cubic-bezier(.45,0,.25,1) infinite; animation-delay: var(--d, 0s); }
@keyframes run { from { stroke-dashoffset: 90; } 60%, 100% { stroke-dashoffset: -1310; } }
.edge { stroke-dasharray: 140 860; animation: edge 9s linear infinite; animation-delay: var(--d, 0s); }
@keyframes edge { to { stroke-dashoffset: -1000; } }
.drift { animation: drift 16s ease-in-out infinite alternate; animation-delay: var(--d, 0s); }
@keyframes drift { to { transform: translate(46px, -18px); } }
.ring { transform-box: fill-box; transform-origin: center; animation: ring 2.8s ease-out infinite; }
@keyframes ring { from { opacity: .7; transform: scale(1); } to { opacity: 0; transform: scale(2.6); } }
"""
REDUCED = MOTION + "@media (prefers-reduced-motion: reduce) { * { animation: none !important; } }"


def font_css(body: str) -> str:
    """Embed a subset of every font family the SVG body actually uses."""
    text = re.sub(r"<[^>]+>", " ", body)
    text = text.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&apos;", "'")
    chars = "".join(sorted(set(text))) + " .,"
    rules = []
    for marker, family in CLASS_FONTS.items():
        if marker not in body:
            continue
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
VIEWBOX_CROP = {"sqlite": "0 0 200 228"}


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

# Real creation dates from the GitHub API, oldest first.
TIMELINE = [
    ("jarvis", "Jul 17"),
    ("safesphere", "Aug 08"),
    ("resume-scanner", "Aug 28"),
    ("reposplice", "Aug 29"),
    ("forge", "Aug 30"),
    ("ultron", "Aug 30"),
    ("waddlebyte", "Oct 25"),
    ("arbitrageiq", "Oct 26"),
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
    ("Waddlebyte", "website-buisness", "react", "React",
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

def hero(t: Theme) -> str:
    w, h = 1200, 470
    line_y = 410
    x0, x1 = 6, 1090
    step = (x1 - x0) / len(TIMELINE)
    draw = 1.8
    nodes = []
    for i, (name, date) in enumerate(TIMELINE):
        cx = x0 + step * i + 8
        delay = 0.5 + draw * (cx / x1)
        ly = line_y - 22 if i % 2 == 0 else line_y + 38
        nodes.append(
            f'<g class="node" style="animation-delay:{delay:.2f}s">'
            f'<circle cx="{cx:.1f}" cy="{line_y}" r="5" fill="{t.ink}" />'
            f'<text x="{cx - 6:.1f}" y="{ly}" class="mono" font-size="16">{escape(name)}'
            f'<tspan fill-opacity="0.75"> {date}</tspan></text></g>'
        )
    head_x = x1 + 50
    head_delay = 0.5 + draw
    extra = f"""
.rise {{ animation: rise .9s cubic-bezier(.2,.7,.2,1) both; }}
.rise2 {{ animation: rise .9s .15s cubic-bezier(.2,.7,.2,1) both; }}
@keyframes rise {{ from {{ opacity: 0; transform: translateY(14px); }} }}
.draw {{ stroke-dasharray: 1200; animation: draw {draw}s .5s cubic-bezier(.4,0,.2,1) both; }}
@keyframes draw {{ from {{ stroke-dashoffset: 1200; }} }}
.node {{ animation: land .45s cubic-bezier(.2,.7,.2,1) both; }}
@keyframes land {{ from {{ opacity: 0; transform: translateY(4px); }} }}
"""
    return finish(f"""{svg_open(w, h)}
{style(t, extra)}
<text x="2" y="28" class="mono" font-size="17">@inbesat</text>
<text x="{w - 2}" y="28" class="mono" font-size="17" text-anchor="end">TypeScript, Python</text>

<g class="rise">
  <text x="0" y="138" class="serif" font-size="104" letter-spacing="-1.5">I build AI agents</text>
  <text x="0" y="238" class="serif" font-size="104" letter-spacing="-1.5">and the tools <tspan class="serif-i" fill="{t.accent}">around them.</tspan></text>
</g>
<g class="rise2">
  <text x="3" y="306" class="sans" font-size="24">Assistants that run on your own machine, a CLI coding agent written from scratch,</text>
  <text x="3" y="340" class="sans" font-size="24">and full-stack apps, from hackathon builds to agency sites.</text>
</g>

<line x1="{x0}" y1="{line_y}" x2="{head_x}" y2="{line_y}" stroke="{t.line}" stroke-width="2" class="draw" />
{''.join(nodes)}
<g class="node" style="animation-delay:{head_delay:.2f}s">
  <circle cx="{head_x}" cy="{line_y}" r="9" fill="none" stroke="{t.accent}" stroke-width="2.5" class="ring" />
  <circle cx="{head_x}" cy="{line_y}" r="9" fill="none" stroke="{t.accent}" stroke-width="2.5" />
  <circle cx="{head_x}" cy="{line_y}" r="4" fill="{t.accent}" />
  <text x="{head_x}" y="{line_y - 22}" class="mono" font-size="16" text-anchor="middle" style="fill:{t.accent_text}">next</text>
</g>
</svg>
""")


# ---------------------------------------------------------------- headers

def header(t: Theme, title: str, note: str) -> str:
    w, h = 1200, 112
    return finish(f"""{svg_open(w, h)}
{style(t)}
<text x="0" y="62" class="serif reveal" font-size="58" letter-spacing="-0.5">{escape(title)}</text>
<text x="{w - 2}" y="62" class="mono reveal" style="--d:.2s" font-size="18" text-anchor="end">{escape(note)}</text>
<line x1="0" y1="92" x2="{w}" y2="92" stroke="{t.line}" stroke-width="1.5" />
<line x1="0" y1="92" x2="{w}" y2="92" stroke="{t.accent}" stroke-width="2" stroke-linecap="round" pathLength="1400" class="runner" />
<circle cx="6" cy="92" r="5" fill="{t.accent}" />
</svg>
""")


# ---------------------------------------------------------------- featured cards

def featured(t: Theme, idx: int, p: dict) -> str:
    w, h = 1200, 340
    desc = wrap(p["desc"], 56)
    desc_svg = "".join(
        f'<text x="48" y="{196 + i * 34}" class="sans" font-size="23">{escape(line)}</text>'
        for i, line in enumerate(desc)
    )
    rows = []
    top = 84
    for i, (k, v) in enumerate(p["spec"]):
        y = top + i * 46
        rows.append(
            f'<g class="reveal" style="--d:{0.25 + i * 0.1:.2f}s"><text x="784" y="{y}" class="mono" font-size="18">{escape(k)}</text>'
            f'<text x="1150" y="{y}" class="sans-b" font-size="21" text-anchor="end">{escape(v)}</text>'
            f'<line x1="784" y1="{y + 17}" x2="1150" y2="{y + 17}" stroke="{t.border}" stroke-width="1.2" /></g>'
        )
    # Glass accent (antislop R-10 cap: two elements, these two cards only).
    # Purpose: the two flagship projects are the page focal point; a pane of
    # frosted glass over a blurred accent light lifts them above the flat cards.
    dark = t.name == "dark"
    fill_op = 0.06 if dark else 0.55
    blob_op = 0.34 if dark else 0.22
    slate = "#6f8fb8" if dark else "#8aa4c8"
    hi, lo = ("#ffffff", "#ffffff") if dark else ("#cfcbc2", t.border)
    hi_op, lo_op = (0.42, 0.04) if dark else (1, 1)
    ox = 0 if idx == 1 else 220
    glass = f"""
<defs>
  <filter id="blur{idx}" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="46"/></filter>
  <linearGradient id="rim{idx}" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="{hi}" stop-opacity="{hi_op}"/><stop offset="1" stop-color="{lo}" stop-opacity="{lo_op}"/>
  </linearGradient>
  <linearGradient id="spec{idx}" x1="0" x2="1">
    <stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="0.5" stop-color="#fff" stop-opacity="{0.55 if dark else 0.95}"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>
  </linearGradient>
  <clipPath id="clip{idx}"><rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="18"/></clipPath>
</defs>
<g clip-path="url(#clip{idx})">
  <circle class="drift" style="--d:-{idx * 4}s" cx="{560 + ox}" cy="330" r="140" fill="{t.accent}" fill-opacity="{blob_op}" filter="url(#blur{idx})"/>
  <circle class="drift" style="--d:-{idx * 7}s" cx="{1160 - ox}" cy="20" r="120" fill="{slate}" fill-opacity="{blob_op}" filter="url(#blur{idx})"/>
</g>
<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="18" fill="#fff" fill-opacity="{fill_op}" />
<rect x="1.5" y="1.5" width="{w - 3}" height="{h - 3}" rx="17.5" fill="none" stroke="url(#rim{idx})" stroke-width="1.6" />
<line x1="70" y1="2.2" x2="{w - 70}" y2="2.2" stroke="url(#spec{idx})" stroke-width="1.4" />"""
    return finish(f"""{svg_open(w, h)}
{style(t)}
{glass}
<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="18" fill="none" stroke="{t.accent}" stroke-width="2" stroke-linecap="round" pathLength="1000" class="edge" style="--d:-{idx * 3}s" />
<g class="reveal"><text x="48" y="64" class="mono" font-size="18">0{idx}  /  inbesat/{escape(p['repo'])}</text>
<text x="44" y="146" class="serif" font-size="80" letter-spacing="-1">{escape(p['name'])}</text>
{logo(p['logo'], t, 664, 40, 40)}
{desc_svg}</g>
<line x1="740" y1="44" x2="740" y2="{h - 44}" stroke="{t.border}" stroke-width="1.2" />
{''.join(rows)}
</svg>
""")


# ---------------------------------------------------------------- compact cards

def compact(t: Theme, idx: int, name: str, repo: str, logo_key: str, lang: str, desc: str) -> str:
    w, h = 600, 272
    lines = wrap(desc, 46)[:3]
    desc_svg = "".join(
        f'<text x="36" y="{118 + i * 29}" class="sans" font-size="20">{escape(line)}</text>'
        for i, line in enumerate(lines)
    )
    return finish(f"""{svg_open(w, h)}
{style(t)}
<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="16" fill="{t.surface}" stroke="{t.border}" stroke-width="1.5" />
<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="16" fill="none" stroke="{t.accent}" stroke-width="2" stroke-linecap="round" pathLength="1000" class="edge" style="--d:-{idx * 1.5}s" />
<g class="reveal" style="--d:{0.1 * idx:.1f}s">
<text x="34" y="74" class="serif" font-size="50" letter-spacing="-0.5">{escape(name)}</text>
{desc_svg}
<line x1="36" y1="204" x2="{w - 36}" y2="204" stroke="{t.border}" stroke-width="1.2" />
{logo(logo_key, t, 36, 222, 24)}
<text x="70" y="240" class="mono" font-size="16">{escape(lang)}</text>
<text x="{w - 36}" y="240" class="mono" font-size="16" text-anchor="end">inbesat/{escape(repo)}</text>
</g>
</svg>
""")


# ---------------------------------------------------------------- stack

def stack(t: Theme) -> str:
    w, h = 1200, 200
    tile = 104
    gap_group = 44
    parts = []
    x = 0
    n = 0
    for label, items in STACK:
        parts.append(f'<text x="{x + 2}" y="26" class="mono" font-size="17">{escape(label)}</text>')
        parts.append(f'<line x1="{x}" y1="42" x2="{x + tile * len(items) - 16}" y2="42" stroke="{t.line}" stroke-width="1.2" />')
        for key, name in items:
            cx = x + (tile - 16) / 2
            parts.append(f'<g class="reveal" style="--d:{n * 0.07:.2f}s">' + logo(key, t, cx - 26, 70, 52)
                         + f'<text x="{cx}" y="166" class="sans" font-size="18" text-anchor="middle">{escape(name)}</text></g>')
            n += 1
            x += tile
        x += gap_group - 16
    return finish(f"""{svg_open(w, h)}
{style(t)}
{''.join(parts)}
</svg>
""")


# ---------------------------------------------------------------- footer

def footer(t: Theme) -> str:
    w, h = 1200, 120
    return finish(f"""{svg_open(w, h)}
{style(t)}
<line x1="0" y1="40" x2="{w - 16}" y2="40" stroke="{t.line}" stroke-width="1.5" />
<line x1="0" y1="40" x2="{w - 16}" y2="40" stroke="{t.accent}" stroke-width="2" stroke-linecap="round" pathLength="1400" class="runner" />
<circle cx="{w - 10}" cy="40" r="7" fill="none" stroke="{t.accent}" stroke-width="2.5" />
<text x="0" y="92" class="serif reveal" font-size="40">That's the log so far.</text>
<text x="{w - 2}" y="92" class="mono" font-size="15" text-anchor="end">graphics built by scripts/build_assets.py</text>
</svg>
""")


HEADERS = {
    "h-work": ("Selected work", f"{len(FEATURED) + len(COMPACT)} repositories"),
    "h-stack": ("Toolbox", "what the repos are built with"),
    "h-play": ("Play", "you vs the bot, live"),
    "h-activity": ("Activity", "live from the GitHub API"),
}


def main() -> None:
    count = 0
    for t in (DARK, LIGHT):
        out = OUT / t.name
        out.mkdir(parents=True, exist_ok=True)
        files = {"hero": hero(t), "stack": stack(t), "footer": footer(t)}
        for slug, (title, note) in HEADERS.items():
            files[slug] = header(t, title, note)
        for i, p in enumerate(FEATURED, 1):
            files[f"featured-{i}"] = featured(t, i, p)
        for i, c in enumerate(COMPACT, 1):
            files[f"card-{i}"] = compact(t, i, *c)
        for slug, svg in files.items():
            (out / f"{slug}.svg").write_text(svg, encoding="utf-8", newline="\n")
            count += 1
    print(f"wrote {count} files")


if __name__ == "__main__":
    main()
