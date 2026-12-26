import sys
import unittest
from pathlib import Path
from xml.dom import minidom

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import stats
from build_assets import DARK, LIGHT

USER = {
    "pullRequests": {"totalCount": 4},
    "contributionsCollection": {"totalCommitContributions": 1234,
                                "contributionCalendar": {"totalContributions": 1500}},
    "repositories": {"totalCount": 9, "nodes": [
        {"languages": {"edges": [{"size": 600, "node": {"name": "Python"}}, {"size": 100, "node": {"name": "C++"}}]}},
        {"languages": {"edges": [{"size": 300, "node": {"name": "TypeScript"}}]}}]},
}


class StatsTest(unittest.TestCase):
    def test_parse_sums_languages_over_repos(self):
        data = stats.parse(USER)
        self.assertEqual(data["languages"], [("Python", 600), ("TypeScript", 300), ("C++", 100)])
        self.assertEqual([v for _, v in data["numbers"]], [1500, 1234, 4, 9])

    def test_shares_fold_the_tail_and_add_up(self):
        got = stats.shares([("a", 50), ("b", 30), ("c", 15), ("d", 5)], top=2)
        self.assertEqual(got, [("a", 50), ("b", 30), ("Other", 20)])

    def test_shares_of_nothing(self):
        self.assertEqual(stats.shares([]), [])

    def test_cards_are_valid_svg_in_both_themes(self):
        for user in (USER, {**USER, "repositories": {"totalCount": 0, "nodes": []}}):
            data = stats.parse(user)
            for theme in (DARK, LIGHT):
                for svg in stats.cards(theme, data).values():
                    minidom.parseString(svg)

    def test_rejects_a_bad_login(self):
        with self.assertRaises(SystemExit):
            stats.main("not a login")


if __name__ == "__main__":
    unittest.main()
