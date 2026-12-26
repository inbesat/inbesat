"""python -m unittest discover -s tests"""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import spider as sp

WEB = sp.OrbWeb(850, 310, [(700, 0), (1200, 40), (1200, 560), (820, 640), (580, 520), (600, 110)])
STOPS = [(850 + r * math.cos(a), 310 + r * math.sin(a))
         for r, a in zip([200, 130, 210, 150, 200, 120, 210, 150], [i * math.pi / 4 for i in range(8)])]


class Walk(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.walk = sp.simulate(WEB, STOPS)

    def test_loop_closes(self):
        a, b = self.walk.frames[0], self.walk.frames[-1]
        self.assertLess(math.dist(a.body, b.body), 0.5)
        for la, lb in zip(a.legs, b.legs):
            self.assertLess(math.dist(la[2], lb[2]), 2)

    def test_no_leg_is_overstretched(self):
        for f in self.walk.frames:
            for i, (hip, _, foot) in enumerate(f.legs):
                self.assertLessEqual(math.dist(hip, foot), sp.REACH[i // 2] + .01)

    def test_resting_feet_are_on_a_thread(self):
        for f in self.walk.frames:
            for (_, _, foot), planted in zip(f.legs, f.planted):
                if planted:
                    self.assertLess(WEB.distance(foot), 6)

    def test_most_legs_stay_planted(self):
        self.assertTrue(all(sum(f.planted) >= 3 for f in self.walk.frames))

    def test_legs_rarely_cross(self):
        def crosses(a, b, c, d):
            turn = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
            return turn(a, b, c) * turn(a, b, d) < 0 and turn(c, d, a) * turn(c, d, b) < 0
        bad = 0
        for f in self.walk.frames:
            bones = [[(l[0], l[1]), (l[1], l[2])] for l in f.legs]
            bad += any(crosses(*p, *q) for i in range(8) for j in range(i) for p in bones[i] for q in bones[j])
        self.assertLess(bad / len(self.walk.frames), .10)

    def test_visits_every_stop(self):
        for (t0, t1), stop in zip(self.walk.visits, STOPS):
            f = self.walk.frames[round((t0 + t1) / 2 / sp.DT)]
            self.assertLess(math.dist(f.body, stop), 1)


class Swing(unittest.TestCase):
    def test_silk_length_is_constant_while_attached(self):
        for s in sp.swing_frames(1200, 20, 150):
            if s.anchor:
                self.assertAlmostEqual(math.dist(s.anchor, s.body), 150, delta=0.5)


if __name__ == "__main__":
    unittest.main()
