import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import activity as ac


def days(*counts):
    return [(f"2026-01-{i + 1:02d}", n) for i, n in enumerate(counts)]


class Activity(unittest.TestCase):
    def test_streaks(self):
        self.assertEqual(ac.streaks(days(1, 1, 1, 0, 2, 2)), (2, 3))

    def test_empty_today_keeps_the_streak(self):
        self.assertEqual(ac.streaks(days(0, 4, 4, 0)), (2, 2))

    def test_no_activity(self):
        self.assertEqual(ac.streaks(days(0, 0, 0)), (0, 0))
        self.assertEqual(ac.streaks([]), (0, 0))

    def test_shares_add_up(self):
        got = ac.shares([[c, 10] for c in "abcdefgh"], top=5)
        self.assertEqual(got[-1][0], "Other")
        self.assertAlmostEqual(sum(p for _, p in got), 100)
        self.assertEqual(ac.shares([]), [])

    def test_parse_merges_repos(self):
        lang = lambda n, s: {"size": s, "node": {"name": n}}
        got = ac.parse({"pullRequests": {"totalCount": 3},
                        "contributionsCollection": {"totalCommitContributions": 9, "contributionCalendar": {
                            "weeks": [{"contributionDays": [{"date": "2026-01-01", "contributionCount": 4}]}]}},
                        "repositories": {"nodes": [{"languages": {"edges": [lang("Rust", 1), lang("Go", 5)]}},
                                                   {"languages": {"edges": [lang("Rust", 9)]}}]}})
        self.assertEqual(got["languages"], [("Rust", 10), ("Go", 5)])
        self.assertEqual(got["weeks"], [[["2026-01-01", 4]]])


if __name__ == "__main__":
    unittest.main()
