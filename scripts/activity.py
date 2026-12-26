"""Contribution data for the Activity panel and the footer skyline.

    python scripts/activity.py LOGIN

Asks the GitHub API through the gh CLI and rewrites settings/activity.json.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from collections import Counter
from datetime import date
from pathlib import Path

FILE = Path(__file__).resolve().parent.parent / "settings" / "activity.json"
QUERY = """query($login:String!){user(login:$login){
  pullRequests{totalCount}
  contributionsCollection{totalCommitContributions
    contributionCalendar{weeks{contributionDays{date contributionCount}}}}
  repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){
    nodes{languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}}}"""

Day = tuple[str, int]


def parse(user: dict) -> dict:
    seen = user["contributionsCollection"]
    langs: Counter = Counter()
    for repo in user["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            langs[edge["node"]["name"]] += edge["size"]
    return {
        "commits": seen["totalCommitContributions"],
        "pull_requests": user["pullRequests"]["totalCount"],
        "languages": langs.most_common(),
        "weeks": [[[d["date"], d["contributionCount"]] for d in w["contributionDays"]]
                  for w in seen["contributionCalendar"]["weeks"]],
    }


def streaks(days: list[Day]) -> tuple[int, int]:
    """(current, longest). An empty today does not end a streak, the day is not over."""
    longest = run = 0
    for _, n in days:
        run = run + 1 if n else 0
        longest = max(longest, run)
    past = days[:-1] if days and not days[-1][1] else days
    current = 0
    for _, n in reversed(past):
        if not n:
            break
        current += 1
    return current, longest


def shares(languages: list, top: int = 5) -> list[tuple[str, float]]:
    """Percentages of the biggest languages, the rest folded into Other."""
    total = sum(size for _, size in languages)
    if not total:
        return []
    out = [(name, 100 * size / total) for name, size in languages[:top]]
    rest = 100 - sum(p for _, p in out)
    return out + [("Other", rest)] if rest > .05 else out


def pretty(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d:%b} {d.day}"


def main(login: str) -> None:
    if not re.fullmatch(r"[A-Za-z0-9-]{1,39}", login):
        sys.exit("not a GitHub login")
    done = subprocess.run(["gh", "api", "graphql", "-f", f"login={login}", "-f", f"query={QUERY}"],
                          capture_output=True, text=True, encoding="utf-8", check=True)
    data = parse(json.loads(done.stdout)["data"]["user"])
    FILE.write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1])
