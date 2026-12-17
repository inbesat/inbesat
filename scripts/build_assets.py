"""Generate the animated SVGs used by the profile README.

Run from the repo root:  python scripts/build_assets.py
Everything is plain SVG + CSS/SMIL so it animates inside GitHub's <img> sandbox
(no JavaScript, no web fonts).
"""

from pathlib import Path
from textwrap import wrap
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent.parent / "assets"

PINK = "#ff2a6d"
CYAN = "#05d9e8"
PURPLE = "#7b2ff7"
YELLOW = "#ffd319"
INK = "#d1f7ff"
BG = "#07020f"

SANS = "'Segoe UI', Ubuntu, 'Helvetica Neue', Arial, sans-serif"
MONO = "Consolas, 'SF Mono', Menlo, 'DejaVu Sans Mono', monospace"


def hero() -> str:
    w, h, horizon, vx = 1200, 440, 270, 600

    stars = []
    for i in range(46):
        x = (i * 263) % w
        y = (i * 97) % (horizon - 40) + 8
        r = 0.6 + (i % 3) * 0.5
        dur = 2 + (i % 5) * 0.7
        stars.append(
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="#fff">'
            f'<animate attributeName="opacity" values="0.1;1;0.1" dur="{dur}s" '
            f'begin="-{i * 0.37:.2f}s" repeatCount="indefinite"/></circle>'
        )

    verticals = "".join(
        f'<line x1="{vx}" y1="{horizon}" x2="{x}" y2="{h}"/>'
        for x in range(-1800, 3001, 120)
    )
    moving = []
    for i in range(10):
        moving.append(
            f'<line x1="0" x2="{w}" y1="{horizon}" y2="{horizon}">'
            f'<animate attributeName="y1" values="{horizon};{h}" dur="4s" begin="-{i * 0.4:.1f}s" '
            f'repeatCount="indefinite" calcMode="spline" keyTimes="0;1" keySplines="0.7 0 1 1"/>'
            f'<animate attributeName="y2" values="{horizon};{h}" dur="4s" begin="-{i * 0.4:.1f}s" '
            f'repeatCount="indefinite" calcMode="spline" keyTimes="0;1" keySplines="0.7 0 1 1"/>'
            f'<animate attributeName="stroke-opacity" values="0;1" dur="4s" begin="-{i * 0.4:.1f}s" '
            f'repeatCount="indefinite"/></line>'
        )

    sun_bands = "".join(
        f'<rect x="0" y="{y}" width="{w}" height="{hgt}" fill="#000">'
        f'<animate attributeName="y" values="{y};{y - 14}" dur="2.4s" repeatCount="indefinite"/></rect>'
        for y, hgt in [(196, 3), (212, 5), (228, 7), (244, 9), (260, 11)]
    )

    title = "INBESAT"
    tx, ty = vx, 190
    title_attrs = f'x="{tx}" y="{ty}" text-anchor="middle"'

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
<defs>
  <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#05010d"/><stop offset="0.75" stop-color="#1a0533"/><stop offset="1" stop-color="#3b0a45"/>
  </linearGradient>
  <linearGradient id="floor" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#2a0640"/><stop offset="1" stop-color="#05010d"/>
  </linearGradient>
  <linearGradient id="sun" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="{YELLOW}"/><stop offset="0.55" stop-color="{PINK}"/><stop offset="1" stop-color="{PURPLE}"/>
  </linearGradient>
  <linearGradient id="fadeFloor" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#fff" stop-opacity="0.15"/><stop offset="0.35" stop-color="#fff"/>
  </linearGradient>
  <mask id="sunMask"><rect width="{w}" height="{horizon}" fill="#fff"/>{sun_bands}</mask>
  <mask id="floorMask"><rect y="{horizon}" width="{w}" height="{h - horizon}" fill="url(#fadeFloor)"/></mask>
  <filter id="glow" x="-30%" y="-30%" width="160%" height="160%">
    <feGaussianBlur stdDeviation="6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
  <filter id="bigGlow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="28"/></filter>
  <pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="2" fill="#000"/></pattern>
  <clipPath id="typeClip"><rect x="0" y="0" width="0" height="{h}">
    <animate attributeName="width" dur="2.6s" begin="0.8s" fill="freeze" calcMode="discrete"
      keyTimes="{';'.join(f'{k/40:.3f}' for k in range(41))}" values="{';'.join(str(int(k * w / 40)) for k in range(41))}"/>
  </rect></clipPath>
</defs>
<style>
  .title {{ font: 900 118px {SANS}; letter-spacing: 18px; }}
  .c {{ fill: {CYAN}; animation: gc 3.2s infinite steps(1); mix-blend-mode: screen; }}
  .m {{ fill: {PINK}; animation: gm 3.2s infinite steps(1); mix-blend-mode: screen; }}
  .w {{ fill: #fff; }}
  @keyframes gc {{ 0%{{transform:translate(-3px,0)}} 8%{{transform:translate(-14px,3px)}} 10%{{transform:translate(-3px,0)}}
                   52%{{transform:translate(9px,-2px)}} 54%{{transform:translate(-3px,0)}} 81%{{transform:translate(-22px,0)}} 82%{{transform:translate(-3px,0)}} }}
  @keyframes gm {{ 0%{{transform:translate(3px,0)}} 8%{{transform:translate(15px,-3px)}} 10%{{transform:translate(3px,0)}}
                   52%{{transform:translate(-10px,2px)}} 54%{{transform:translate(3px,0)}} 81%{{transform:translate(20px,1px)}} 82%{{transform:translate(3px,0)}} }}
  .slice {{ animation: sl 3.2s infinite steps(1); }}
  @keyframes sl {{ 0%{{opacity:0}} 8%{{opacity:1;transform:translate(26px,0)}} 10%{{opacity:0}} 81%{{opacity:1;transform:translate(-34px,0)}} 82%{{opacity:0}} }}
  .hud {{ font: 600 13px {MONO}; fill: {CYAN}; letter-spacing: 2px; }}
  .sub {{ font: 700 20px {MONO}; fill: {INK}; letter-spacing: 5px; }}
  .pulse {{ animation: p 1.4s ease-in-out infinite; }}
  @keyframes p {{ 50% {{ opacity: .2; }} }}
  .float {{ animation: f 6s ease-in-out infinite; }}
  @keyframes f {{ 50% {{ transform: translateY(-6px); }} }}
</style>

<rect width="{w}" height="{h}" fill="url(#sky)"/>
{''.join(stars)}

<circle cx="{vx}" cy="{horizon - 40}" r="170" fill="{PINK}" opacity="0.35" filter="url(#bigGlow)">
  <animate attributeName="r" values="160;190;160" dur="5s" repeatCount="indefinite"/>
</circle>
<circle cx="{vx}" cy="{horizon - 20}" r="130" fill="url(#sun)" mask="url(#sunMask)"/>

<rect y="{horizon}" width="{w}" height="{h - horizon}" fill="url(#floor)"/>
<g mask="url(#floorMask)" stroke="{PINK}" stroke-width="1.4" fill="none">
  <g stroke-opacity="0.7">{verticals}</g>
  {''.join(moving)}
</g>
<line x1="0" x2="{w}" y1="{horizon}" y2="{horizon}" stroke="{PINK}" stroke-width="2" filter="url(#glow)"/>

<g class="float">
  <text {title_attrs} class="title c">{title}</text>
  <text {title_attrs} class="title m">{title}</text>
  <text {title_attrs} class="title w" filter="url(#glow)">{title}</text>
  <g class="slice"><clipPath id="sc"><rect x="0" y="{ty - 62}" width="{w}" height="18"/></clipPath>
    <text {title_attrs} class="title" fill="{CYAN}" clip-path="url(#sc)">{title}</text></g>
</g>

<g clip-path="url(#typeClip)">
  <rect x="{vx - 430}" y="{horizon + 52}" width="860" height="46" rx="6" fill="#05010d" fill-opacity="0.72" stroke="{CYAN}" stroke-opacity="0.5"/>
  <text x="{vx}" y="{horizon + 82}" text-anchor="middle" class="sub">AI AGENTS <tspan fill="{PINK}">//</tspan> DEV TOOLS <tspan fill="{PINK}">//</tspan> LOCAL-FIRST SOFTWARE</text>
</g>

<text x="28" y="34" class="hud">&gt; PROFILE.EXE</text>
<text x="28" y="54" class="hud" fill-opacity="0.6" style="fill:{PINK}">BUILD 2026.12</text>
<text x="{w - 28}" y="34" text-anchor="end" class="hud">STATUS: ONLINE</text>
<circle cx="{w - 182}" cy="29" r="5" fill="#39ff14" class="pulse"/>
<text x="{w - 28}" y="54" text-anchor="end" class="hud" style="fill:{PINK}" fill-opacity="0.6">github.com/inbesat</text>

<rect width="{w}" height="{h}" fill="url(#scan)" opacity="0.12"/>
<rect width="{w}" height="3" fill="{CYAN}" opacity="0.08">
  <animate attributeName="y" values="-10;{h}" dur="5s" repeatCount="indefinite"/>
</rect>
</svg>
"""


def terminal() -> str:
    w = 1200
    lines = [
        ("cmd", "whoami"),
        ("out", f'<tspan fill="{INK}">builder of </tspan><tspan fill="{PINK}">AI agents</tspan>'
                f'<tspan fill="{INK}">, </tspan><tspan fill="{CYAN}">CLI tools</tspan>'
                f'<tspan fill="{INK}"> and things that actually ship</tspan>'),
        ("cmd", "cat stack.txt"),
        ("out", f'<tspan fill="{YELLOW}">TypeScript</tspan> · <tspan fill="{YELLOW}">Python</tspan> · React · Next.js · Bun · FastAPI · Postgres · SQLite'),
        ("cmd", "ls ~/projects"),
        ("out", f'<tspan fill="{CYAN}">forge/  reposplice/  jarvis/  ultron/  safesphere/  resume-scanner/  arbitrageiq/</tspan>'),
        ("cmd", "./ship --forever"),
        ("bar", ""),
        ("prompt", ""),
    ]
    top, step = 78, 36
    t = 0.4
    parts = []
    for i, (kind, text) in enumerate(lines):
        y = top + i * step
        if kind in ("cmd", "prompt"):
            begin = t
            parts.append(
                f'<g opacity="0"><set attributeName="opacity" to="1" begin="{begin:.2f}s" fill="freeze"/>'
                f'<text x="34" y="{y}" class="mono"><tspan fill="#39ff14">inbesat@dev</tspan>'
                f'<tspan fill="{INK}">:</tspan><tspan fill="{CYAN}">~</tspan><tspan fill="{INK}">$ </tspan></text></g>'
            )
            if kind == "cmd":
                cid = f"c{i}"
                typing = 0.07 * len(text)
                n = len(text)
                parts.append(
                    f'<clipPath id="{cid}"><rect x="214" y="{y - 24}" height="34" width="0">'
                    f'<animate attributeName="width" begin="{begin + 0.3:.2f}s" dur="{typing:.2f}s" fill="freeze" '
                    f'calcMode="discrete" keyTimes="{";".join(f"{k / n:.3f}" for k in range(n + 1))}" '
                    f'values="{";".join(str(round(k * 11.2)) for k in range(n + 1))}"/></rect></clipPath>'
                    f'<text x="214" y="{y}" class="mono" fill="#fff" clip-path="url(#{cid})">{escape(text)}</text>'
                )
                t = begin + 0.3 + typing + 0.35
            else:
                parts.append(
                    f'<rect x="214" y="{y - 20}" width="12" height="24" fill="{PINK}" opacity="0">'
                    f'<set attributeName="opacity" to="1" begin="{begin:.2f}s" fill="freeze"/>'
                    f'<animate attributeName="fill-opacity" values="1;0;1" dur="1s" begin="{begin:.2f}s" repeatCount="indefinite" calcMode="discrete"/></rect>'
                )
        elif kind == "out":
            parts.append(
                f'<text x="34" y="{y}" class="mono" fill="{INK}" opacity="0">'
                f'<set attributeName="opacity" to="1" begin="{t:.2f}s" fill="freeze"/>{text}</text>'
            )
            t += 0.25
        elif kind == "bar":
            parts.append(
                f'<g opacity="0"><set attributeName="opacity" to="1" begin="{t:.2f}s" fill="freeze"/>'
                f'<rect x="34" y="{y - 18}" width="520" height="20" rx="3" fill="none" stroke="{CYAN}" stroke-opacity="0.6"/>'
                f'<rect x="37" y="{y - 15}" width="0" height="14" rx="2" fill="url(#barg)">'
                f'<animate attributeName="width" values="0;514" dur="2.4s" begin="{t:.2f}s" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines="0.3 0 0.2 1"/></rect>'
                f'<text x="574" y="{y}" class="mono" fill="{PINK}">shipping side projects, one commit at a time</text></g>'
            )
            t += 2.6
    height = top + len(lines) * step + 8

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{height}" viewBox="0 0 {w} {height}">
<defs>
  <linearGradient id="barg" x1="0" x2="1"><stop offset="0" stop-color="{PINK}"/><stop offset="0.5" stop-color="{PURPLE}"/><stop offset="1" stop-color="{CYAN}"/></linearGradient>
  <linearGradient id="edge" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{PINK}"/><stop offset="0.5" stop-color="{PURPLE}"/><stop offset="1" stop-color="{CYAN}"/></linearGradient>
  <pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="2" fill="#000"/></pattern>
</defs>
<style>
  .mono {{ font: 500 20px {MONO}; }}
  .run {{ stroke-dasharray: 260 2400; animation: run 7s linear infinite; }}
  @keyframes run {{ to {{ stroke-dashoffset: -2660; }} }}
</style>
<rect x="1" y="1" width="{w - 2}" height="{height - 2}" rx="14" fill="{BG}" stroke="#2a1b4a" stroke-width="2"/>
<rect x="1" y="1" width="{w - 2}" height="{height - 2}" rx="14" fill="none" stroke="url(#edge)" stroke-width="3" pathLength="2660" class="run"/>
<rect x="2" y="2" width="{w - 4}" height="38" rx="13" fill="#140a26"/>
<rect x="2" y="26" width="{w - 4}" height="14" fill="#140a26"/>
<circle cx="28" cy="21" r="7" fill="#ff5f57"/><circle cx="52" cy="21" r="7" fill="#febc2e"/><circle cx="76" cy="21" r="7" fill="#28c840"/>
<text x="{w // 2}" y="26" text-anchor="middle" font-family="{MONO}" font-size="14" fill="#8a7fb0">inbesat@dev: ~ — zsh</text>
{''.join(parts)}
<rect width="{w}" height="{height}" fill="url(#scan)" opacity="0.10" rx="14"/>
</svg>
"""


def card(idx: int, icon: str, name: str, desc: str, tags: list[str], accent: str) -> str:
    w, h = 460, 200
    desc_lines = wrap(desc, 54)[:3]
    desc_svg = "".join(
        f'<tspan x="26" dy="{0 if i == 0 else 19}">{escape(line)}</tspan>' for i, line in enumerate(desc_lines)
    )
    x = 26
    pills = []
    for tag in tags:
        tw = len(tag) * 7.4 + 20
        pills.append(
            f'<rect x="{x}" y="158" width="{tw:.0f}" height="24" rx="12" fill="{accent}" fill-opacity="0.12" stroke="{accent}" stroke-opacity="0.55"/>'
            f'<text x="{x + tw / 2:.0f}" y="174" text-anchor="middle" class="tag">{escape(tag)}</text>'
        )
        x += tw + 8
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
<defs>
  <linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{accent}"/><stop offset="0.5" stop-color="{PURPLE}"/><stop offset="1" stop-color="{CYAN}"/></linearGradient>
  <radialGradient id="glow" cx="1" cy="0" r="1"><stop offset="0" stop-color="{accent}" stop-opacity="0.28"/><stop offset="0.6" stop-color="{accent}" stop-opacity="0"/></radialGradient>
  <pattern id="dots" width="14" height="14" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="#ffffff" fill-opacity="0.06"/></pattern>
</defs>
<style>
  .name {{ font: 800 24px {SANS}; fill: #fff; }}
  .desc {{ font: 400 14px {SANS}; fill: #b9c2dc; }}
  .tag {{ font: 600 12px {MONO}; fill: {INK}; }}
  .idx {{ font: 700 13px {MONO}; fill: {accent}; letter-spacing: 2px; }}
  .run {{ stroke-dasharray: 140 1180; animation: run 5s linear infinite; animation-delay: -{idx * 0.7:.1f}s; }}
  @keyframes run {{ to {{ stroke-dashoffset: -1320; }} }}
  .in {{ animation: in .9s cubic-bezier(.2,.8,.2,1) both; animation-delay: {0.15 * idx:.2f}s; }}
  @keyframes in {{ from {{ opacity: 0; transform: translateY(10px); }} }}
  .blink {{ animation: b 1.6s ease-in-out infinite; }}
  @keyframes b {{ 50% {{ opacity: .25; }} }}
</style>
<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="16" fill="{BG}"/>
<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="16" fill="url(#dots)"/>
<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="16" fill="url(#glow)"/>
<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="16" fill="none" stroke="#2a1b4a" stroke-width="2"/>
<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="16" fill="none" stroke="url(#g)" stroke-width="2.5" pathLength="1320" class="run"/>
<g class="in">
  <text x="26" y="36" class="idx">{idx:02d} //</text>
  <circle cx="{w - 30}" cy="31" r="4" fill="{accent}" class="blink"/>
  <text x="26" y="76" class="name">{icon} {escape(name)}</text>
  <text x="26" y="104" class="desc">{desc_svg}</text>
  {''.join(pills)}
</g>
</svg>
"""


def header(label: str, accent: str) -> str:
    w, h = 1200, 64
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
<defs>
  <linearGradient id="l" x1="0" x2="1"><stop offset="0" stop-color="{accent}"/><stop offset="1" stop-color="{accent}" stop-opacity="0"/></linearGradient>
  <filter id="glow" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
</defs>
<style>
  .t {{ font: 800 26px {MONO}; fill: #fff; letter-spacing: 4px; }}
  .p {{ font: 800 26px {MONO}; fill: {accent}; }}
  .flick {{ animation: fl 4s infinite steps(1); }}
  @keyframes fl {{ 0%,100%{{opacity:1}} 41%{{opacity:.3}} 42%{{opacity:1}} 44%{{opacity:.5}} 45%{{opacity:1}} }}
</style>
<g filter="url(#glow)" class="flick">
  <text x="4" y="40" class="p">&gt;_</text>
  <text x="54" y="40" class="t">{escape(label)}</text>
</g>
<rect x="{60 + len(label) * 19}" y="31" width="{w}" height="2" fill="url(#l)"/>
<circle cy="32" r="4" fill="{accent}" filter="url(#glow)">
  <animate attributeName="cx" values="{60 + len(label) * 19};{w - 20}" dur="3s" repeatCount="indefinite"/>
  <animate attributeName="opacity" values="1;1;0" keyTimes="0;0.7;1" dur="3s" repeatCount="indefinite"/>
</circle>
</svg>
"""


def footer() -> str:
    w, h = 1200, 120
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
<defs>
  <linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="{PINK}"/><stop offset="0.5" stop-color="{PURPLE}"/><stop offset="1" stop-color="{CYAN}"/></linearGradient>
  <filter id="glow" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
</defs>
<style>
  .t {{ font: 700 22px {MONO}; fill: {INK}; letter-spacing: 3px; }}
  .wave {{ animation: wv 6s ease-in-out infinite; }}
  @keyframes wv {{ 50% {{ transform: translateX(-60px); }} }}
</style>
<path class="wave" d="M-100 70 Q 50 40 200 70 T 500 70 T 800 70 T 1100 70 T 1400 70" fill="none" stroke="url(#g)" stroke-width="2.5" filter="url(#glow)"/>
<path class="wave" style="animation-delay:-3s" d="M-100 80 Q 50 110 200 80 T 500 80 T 800 80 T 1100 80 T 1400 80" fill="none" stroke="url(#g)" stroke-width="1.5" opacity="0.5"/>
<text x="{w // 2}" y="34" text-anchor="middle" class="t" filter="url(#glow)">[ EOF ] thanks for scrolling — go build something</text>
</svg>
"""


PROJECTS = [
    ("⚒️", "forge", "A from-scratch, open-source CLI coding agent. Event-sourced sessions, permission-first tools, plugins for everything.", ["TypeScript", "Bun", "CLI"], PINK, "Munchkin-CLI"),
    ("🧬", "RepoSplice", "Multi-repo composition engine with AI-assisted stitching: pull pieces from many repos into one working project.", ["TypeScript", "Bun", "MCP"], CYAN, "RepoSplice-"),
    ("🦾", "JARVIS", "Local-first agentic desktop assistant. Voice control, screen vision and mouse/keyboard automation behind an arc-reactor HUD.", ["Python", "Voice", "Vision"], YELLOW, "Jarvis-agent"),
    ("🤖", "ULTRON", "Autonomous personal AI ecosystem: event bus, cognitive loop, long-term memory, perception and computer control.", ["Python", "ChromaDB", "Agents"], PINK, "ULTRON"),
    ("🌊", "SafeSphere", "AI disaster-response platform (Bharat Shakti Hackathon). Flood forecasts, PostGIS maps, FM/SMS/push alerts and RAG.", ["TypeScript", "PostGIS", "RAG"], CYAN, "Disaster-management-"),
    ("📄", "Resume Scanner", "AI resume screener and job copilot: scores resumes against job descriptions, audits ATS readiness, rewrites bullets.", ["Next.js", "TypeScript", "LLM"], YELLOW, "RESUME-SCANNER"),
    ("📈", "ArbitrageIQ", "Decision support for ecommerce resellers: per-SKU contribution profit with fees, GST and refunds baked in.", ["Python", "FastAPI", "React"], PINK, "ArbitrageIQ"),
    ("🐧", "Waddlebyte", "Agency website with smooth-scroll motion design: React 19, Vite, Tailwind v4, Motion and Lenis.", ["React", "Tailwind", "Motion"], CYAN, "website-buisness"),
]

HEADERS = [
    ("whoami", "WHOAMI", PINK),
    ("projects", "PROJECTS", CYAN),
    ("stack", "STACK", YELLOW),
    ("stats", "STATS", PINK),
    ("contrib3d", "CONTRIBUTIONS // 3D", CYAN),
    ("snake", "SNAKE.EXE", PURPLE),
]


def main() -> None:
    OUT.mkdir(exist_ok=True)
    files = {"hero.svg": hero(), "terminal.svg": terminal(), "footer.svg": footer()}
    for i, (icon, name, desc, tags, accent, _repo) in enumerate(PROJECTS, 1):
        files[f"card-{i:02d}.svg"] = card(i, icon, name, desc, tags, accent)
    for slug, label, accent in HEADERS:
        files[f"h-{slug}.svg"] = header(label, accent)
    for fname, content in files.items():
        (OUT / fname).write_text(content, encoding="utf-8", newline="\n")
    print(f"wrote {len(files)} files to {OUT}")


if __name__ == "__main__":
    main()
