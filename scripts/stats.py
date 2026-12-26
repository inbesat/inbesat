"""Draw the two stat cards in the Activity section.

    python scripts/stats.py LOGIN

Asks the GitHub API through the gh CLI and writes assets/{dark,light}/stats.svg
and langs.svg, so the README does not depend on an outside card service.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from collections import Counter
from xml.sax.saxutils import escape

from build_assets import DARK, LIGHT, OUT, Theme, finish, style, svg_open

QUERY = """query($login:String!){user(login:$login){
  pullRequests{totalCount}
  contributionsCollection{totalCommitContributions contributionCalendar{totalContributions}}
  repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){totalCount
    nodes{languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}}}"""
W, H = 600, 272


def parse(user: dict) -> dict:
    seen, repos = user["contributionsCollection"], user["repositories"]
    langs: Counter = Counter()
    for repo in repos["nodes"]:
        for edge in repo["languages"]["edges"]:
            langs[edge["node"]["name"]] += edge["size"]
    return {
        "numbers": [("contributions, past year", seen["contributionCalendar"]["totalContributions"]),
                    ("commits, past year", seen["totalCommitContributions"]),
                    ("pull requests, all time", user["pullRequests"]["totalCount"]),
                    ("public repos", repos["totalCount"])],
        "languages": langs.most_common(),
    }


def shares(languages: list, top: int = 5) -> list[tuple[str, float]]:
    """Percentages of the biggest languages, the rest folded into Other."""
    total = sum(size for _, size in languages)
    if not total:
        return []
    out = [(name, 100 * size / total) for name, size in languages[:top]]
    rest = 100 - sum(p for _, p in out)
    return out + [("Other", rest)] if rest > .05 else out


def card(t: Theme, title: str, delay: float, body: str) -> str:
    return finish(f"""{svg_open(W, H)}
{style(t)}
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16" fill="{t.surface}" stroke="{t.border}" stroke-width="1.5" />
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16" fill="none" stroke="{t.accent}" stroke-width="2" stroke-linecap="round" pathLength="1000" class="edge" style="--d:-{delay}s" />
<text x="34" y="62" class="serif" font-size="40" letter-spacing="-0.5">{title}</text>
{body}
</svg>
""")


def numbers(t: Theme, data: dict) -> str:
    out = ""
    for i, (label, value) in enumerate(data["numbers"]):
        x, y = 36 + (i % 2) * 270, 132 + (i // 2) * 88
        out += (f'<g class="reveal" style="--d:{i * .1:.1f}s"><text x="{x}" y="{y}" class="sans-b" font-size="42">{value:,}</text>'
                f'<text x="{x}" y="{y + 28}" class="mono" font-size="16">{label}</text></g>')
    return card(t, "Numbers", 2, out)


def languages(t: Theme, data: dict) -> str:
    # One accent for the leader, then ink fading out: the page has no other hues.
    tones = [(t.accent, 1), (t.ink, 1), (t.ink, .7), (t.ink, .48), (t.ink, .3), (t.ink, .16)]
    bar, legend, x = "", "", 36.0
    span = W - 72
    for i, ((name, pct), (color, alpha)) in enumerate(zip(shares(data["languages"]), tones)):
        wide = span * pct / 100
        paint = f'fill="{color}" fill-opacity="{alpha}"'
        bar += f'<rect x="{x:.1f}" y="92" width="{max(wide - 3, 1.5):.1f}" height="14" rx="1.5" {paint}/>'
        x += wide
        lx, ly = 36 + (i % 2) * 278, 152 + (i // 2) * 38
        legend += (f'<g class="reveal" style="--d:{i * .08:.2f}s"><circle cx="{lx + 6}" cy="{ly - 6}" r="6" {paint}/>'
                   f'<text x="{lx + 24}" y="{ly}" class="sans" font-size="20">{escape(name)}</text>'
                   f'<text x="{lx + 250}" y="{ly}" class="mono" font-size="17" text-anchor="end">{pct:.1f}%</text></g>')
    return card(t, "Languages", 6, bar + legend)


def cards(t: Theme, data: dict) -> dict[str, str]:
    return {"stats": numbers(t, data), "langs": languages(t, data)}


def main(login: str) -> None:
    if not re.fullmatch(r"[A-Za-z0-9-]{1,39}", login):
        sys.exit("not a GitHub login")
    done = subprocess.run(["gh", "api", "graphql", "-f", f"login={login}", "-f", f"query={QUERY}"],
                          capture_output=True, text=True, encoding="utf-8", check=True)
    data = parse(json.loads(done.stdout)["data"]["user"])
    for t in (DARK, LIGHT):
        for slug, svg in cards(t, data).items():
            (OUT / t.name / f"{slug}.svg").write_text(svg, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1])
