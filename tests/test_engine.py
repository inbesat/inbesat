import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "game"))

import engine as e  # noqa: E402


def board_from(rows):
    """Build a board from 6 strings of 7 chars, top row first."""
    return [list(r) for r in rows]


class DropTests(unittest.TestCase):
    def test_disc_falls_to_bottom(self):
        b, row = e.drop(e.new_board(), 3, e.VISITOR)
        self.assertEqual(row, 5)
        self.assertEqual(b[5][3], e.VISITOR)

    def test_discs_stack(self):
        b, _ = e.drop(e.new_board(), 0, e.VISITOR)
        b, row = e.drop(b, 0, e.BOT)
        self.assertEqual(row, 4)

    def test_full_column_rejected(self):
        b = e.new_board()
        for i in range(6):
            b, _ = e.drop(b, 2, e.VISITOR if i % 2 else e.BOT)
        with self.assertRaises(ValueError):
            e.drop(b, 2, e.VISITOR)

    def test_out_of_range_rejected(self):
        for col in (-1, 7, 99):
            with self.assertRaises(ValueError):
                e.drop(e.new_board(), col, e.VISITOR)

    def test_drop_does_not_mutate_input(self):
        original = e.new_board()
        e.drop(original, 1, e.VISITOR)
        self.assertEqual(original, e.new_board())


class WinTests(unittest.TestCase):
    def test_horizontal(self):
        b = e.new_board()
        for c in range(4):
            b, _ = e.drop(b, c, e.VISITOR)
        who, cells = e.find_win(b)
        self.assertEqual(who, e.VISITOR)
        self.assertEqual(len(cells), 4)

    def test_vertical(self):
        b = e.new_board()
        for _ in range(4):
            b, _ = e.drop(b, 5, e.BOT)
        self.assertEqual(e.find_win(b)[0], e.BOT)

    def test_diagonal_both_directions(self):
        rising = board_from([
            ".......", ".......", "...V...",
            "..VB...", ".VBB...", "VBBB...",
        ])
        self.assertEqual(e.find_win(rising)[0], e.VISITOR)
        falling = board_from([
            ".......", ".......", "V......",
            "BV.....", "BBV....", "BBBV...",
        ])
        self.assertEqual(e.find_win(falling)[0], e.VISITOR)

    def test_three_in_a_row_is_not_a_win(self):
        b = e.new_board()
        for c in range(3):
            b, _ = e.drop(b, c, e.VISITOR)
        self.assertIsNone(e.find_win(b))

    def test_full_board_without_win_is_draw_state(self):
        pattern = ["VVBBVVB", "BBVVBBV", "VVBBVVB", "BBVVBBV", "VVBBVVB", "BBVVBBV"]
        b = board_from(pattern)
        self.assertIsNone(e.find_win(b))
        self.assertTrue(e.is_full(b))


class BotTests(unittest.TestCase):
    def test_bot_takes_an_immediate_win(self):
        b = board_from([
            ".......", ".......", ".......",
            "V......", "VV.....", "BBB.V..",
        ])
        self.assertEqual(e.bot_move(b), 3)

    def test_bot_blocks_an_immediate_loss(self):
        b = board_from([
            ".......", ".......", ".......",
            ".......", "B......", "VVV.B..",
        ])
        self.assertEqual(e.bot_move(b), 3)

    def test_bot_blocks_a_three_against_the_wall(self):
        b = board_from([
            ".......", ".......", ".......",
            ".......", ".......", "VVV....",
        ])
        self.assertEqual(e.bot_move(b), 3)

    def test_bot_answers_in_under_a_second(self):
        import time
        b = board_from([
            ".......", ".......", "...V...",
            "..BV...", "..VB...", ".BVVB..",
        ])
        t = time.perf_counter()
        e.bot_move(b)
        self.assertLess(time.perf_counter() - t, 1.0)

    def test_bot_only_picks_legal_columns(self):
        b = e.new_board()
        for _ in range(3):
            b, _ = e.drop(b, 3, e.VISITOR)
            b, _ = e.drop(b, 3, e.BOT)
        self.assertNotEqual(e.bot_move(b), 3)

    def test_bot_opens_in_the_centre(self):
        self.assertEqual(e.bot_move(e.new_board()), 3)


class TitleTests(unittest.TestCase):
    def test_valid_titles(self):
        for n in range(1, 8):
            self.assertEqual(e.parse_title(f"drop|{n}"), n - 1)

    def test_invalid_titles(self):
        bad = ["", "drop|0", "drop|8", "drop|", "drop|1 ", "drop|12", "Drop|1", "drop|-1",
               "drop|1; rm -rf /", "x drop|1", "drop|١", "drop|1\n"]
        for t in bad:
            self.assertIsNone(e.parse_title(t), t)

    def test_login_validation(self):
        self.assertEqual(e.clean_login("inbesat"), "inbesat")
        self.assertEqual(e.clean_login("a-b-1"), "a-b-1")
        for bad in ("", "-x", "a b", "<script>", "x" * 40, "a/b", None):
            self.assertEqual(e.clean_login(bad), "visitor")


class TurnTests(unittest.TestCase):
    def test_turn_adds_visitor_and_bot_disc(self):
        s = e.new_state()
        s, msg = e.play_turn(s, 3, "alice")
        discs = sum(c != e.EMPTY for row in s["board"] for c in row)
        self.assertEqual(discs, 2)
        self.assertEqual(s["status"], "playing")
        self.assertEqual(s["recent"], ["alice"])
        self.assertIn("column 4", msg)

    def test_visitor_win_updates_stats_and_stops_bot(self):
        s = e.new_state()
        s["board"] = board_from([
            ".......", ".......", ".......",
            "V......", "V...B..", "V..BB..",
        ])
        s, _ = e.play_turn(s, 0, "bob")
        self.assertEqual(s["status"], "visitor_won")
        self.assertEqual(s["stats"]["visitor"], 1)
        self.assertEqual(s["stats"]["games"], 1)
        self.assertEqual(len(s["last"]["win"]), 4)
        self.assertIsNone(s["last"]["bot"])

    def test_finished_game_restarts_on_next_move(self):
        s = e.new_state()
        s["status"] = "bot_won"
        s["board"] = board_from(["BBBB...", ".......", ".......", ".......", ".......", "......."])
        s, _ = e.play_turn(s, 6, "cara")
        self.assertEqual(s["status"], "playing")
        self.assertEqual(sum(c != e.EMPTY for row in s["board"] for c in row), 2)

    def test_full_column_is_an_error_message_not_a_crash(self):
        s = e.new_state()
        for i in range(6):
            s["board"][i][0] = e.VISITOR if i % 2 else e.BOT
        before = [r[:] for r in s["board"]]
        s2, msg = e.play_turn(s, 0, "dan")
        self.assertEqual(s2["board"], before)
        self.assertIn("full", msg.lower())

    def test_recent_keeps_last_five_unique_in_order(self):
        s = e.new_state()
        for name in ["a", "b", "a", "c", "d", "e", "f"]:
            s["status"] = "playing"
            s["board"] = e.new_board()
            s, _ = e.play_turn(s, 3, name)
        self.assertEqual(s["recent"], ["a", "c", "d", "e", "f"][-5:])
        self.assertEqual(len(s["recent"]), 5)


if __name__ == "__main__":
    unittest.main()
