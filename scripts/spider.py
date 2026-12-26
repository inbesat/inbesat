"""Orb webs and a walking spider, computed ahead of time and played back as SMIL.

GitHub shows README SVGs as <img>, so nothing can run in the browser. The walk
is simulated here and exported as keyframes.

The gait (two alternating leg groups, a leg steps once it is strained, feet
land on what is really there) follows the idea of "Spider Crawler" by Jainil
on 21st.dev, https://21st.dev/@Jainil/components/spider-crawler. No code from
it is used.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

Point = tuple[float, float]

DT = 0.1            # seconds per keyframe
REACH = (74.0, 64.0, 64.0, 76.0)   # leg length per pair, front to back; outer pairs are longer
KNEE = .44          # where the knee sits along the leg
SPEED = 64.0        # px per second between stops
PAUSE = 1.3         # seconds spent on each stop
STEP_FRAMES = 2     # keyframes a foot spends in the air
STRAIN = 12.0       # px a foot may lag before its leg steps

# (hip forward, hip side, rest forward, rest side); mirrored for the left legs.
_LEGS = [(12, 4, 60, 22), (5, 7, 22, 50), (-3, 7, -22, 50), (-10, 4, -62, 24)]

_BEND = (-1, -1, 1, 1)   # front legs bow forward, rear legs bow back


def _lerp(a: Point, b: Point, k: float) -> Point:
    return a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k


def _place(body: Point, heading: float, fwd: float, side: float) -> Point:
    c, s = math.cos(heading), math.sin(heading)
    return body[0] + fwd * c - side * s, body[1] + fwd * s + side * c


class OrbWeb:
    """Spokes run from the hub to a frame; spiral turns sag between them."""

    def __init__(self, cx: float, cy: float, frame: list[Point], spokes: int = 18,
                 rings: int = 11, inner: float = 30, seed: int = 8):
        rnd = random.Random(seed)
        self.c = (cx, cy)
        self.frame = frame
        self.angles = [(i + rnd.uniform(-.2, .2)) * math.tau / spokes for i in range(spokes)]
        self.ends = [self._hit_frame(a) for a in self.angles]
        outer = min(math.dist(self.c, e) for e in self.ends) * .97
        self.radii = [inner + (outer - inner) * (i / (rings - 1)) ** 1.12 for i in range(rings)]
        self.ring_segments = []
        for r in self.radii:
            pts = [(cx + r * j * math.cos(a), cy + r * j * math.sin(a))
                   for a in self.angles for j in [1 + rnd.uniform(-.012, .012)]]
            for p, q in zip(pts, pts[1:] + pts[:1]):
                self.ring_segments.append((p, _lerp(_lerp(p, q, .5), self.c, .075), q))
        self.samples = self._sample()

    def _hit_frame(self, a: float) -> Point:
        dx, dy = math.cos(a), math.sin(a)
        best = None
        for (x1, y1), (x2, y2) in zip(self.frame, self.frame[1:] + self.frame[:1]):
            ex, ey = x2 - x1, y2 - y1
            det = ex * dy - ey * dx
            if abs(det) < 1e-9:
                continue
            fx, fy = x1 - self.c[0], y1 - self.c[1]
            t = (ex * fy - ey * fx) / det
            u = (dx * fy - dy * fx) / det
            if t > 0 and 0 <= u <= 1 and (best is None or t < best):
                best = t
        return self.c[0] + dx * best, self.c[1] + dy * best

    def _sample(self) -> list[Point]:
        out = []
        for e in self.ends:
            n = int(math.dist(self.c, e) / 5)
            out += [_lerp(self.c, e, i / n) for i in range(1, n)]
        for p, m, q in self.ring_segments:
            n = max(2, int(math.dist(p, q) / 5))
            out += [_lerp(_lerp(p, m, i / n), _lerp(m, q, i / n), i / n) for i in range(n)]
        return out

    def nearest(self, p: Point, body: Point | None = None) -> Point:
        """Closest spot on a thread. With a body, sideways error costs triple, so legs keep their own sector."""
        if body is None:
            return min(self.samples, key=lambda s: (s[0] - p[0]) ** 2 + (s[1] - p[1]) ** 2)
        n = math.dist(p, body)
        ux, uy = (p[0] - body[0]) / n, (p[1] - body[1]) / n

        def cost(s: Point) -> float:
            dx, dy = s[0] - p[0], s[1] - p[1]
            return (dx * ux + dy * uy) ** 2 + 9 * (dy * ux - dx * uy) ** 2
        return min(self.samples, key=cost)

    def distance(self, p: Point) -> float:
        return math.dist(p, self.nearest(p))

    def spokes_d(self) -> str:
        return "".join(f"M{self.c[0]:.0f} {self.c[1]:.0f}L{x:.1f} {y:.1f}" for x, y in self.ends)

    def rings_d(self) -> list[str]:
        n = len(self.angles)
        out = []
        for r in range(len(self.radii)):
            seg = self.ring_segments[r * n:(r + 1) * n]
            d = f"M{seg[0][0][0]:.1f} {seg[0][0][1]:.1f}"
            out.append(d + "".join(f"Q{m[0]:.1f} {m[1]:.1f} {q[0]:.1f} {q[1]:.1f}" for _, m, q in seg))
        return out


def corner_web(cx: float, cy: float, radius: float, a0: float, a1: float,
               spokes: int = 6, rings: int = 6, seed: int = 1) -> str:
    """Path data for a quarter web spun in a corner. Angles in degrees."""
    rnd = random.Random(seed)
    ang = [math.radians(a0 + (a1 - a0) * i / (spokes - 1)
                        + (rnd.uniform(-3, 3) if 0 < i < spokes - 1 else 0)) for i in range(spokes)]
    reach = [radius * rnd.uniform(.86, 1.08) for _ in ang]
    d = "".join(f"M{cx} {cy}L{cx + r * math.cos(a):.1f} {cy + r * math.sin(a):.1f}" for a, r in zip(ang, reach))
    for k in range(1, rings + 1):
        f = (k / (rings + .6)) ** 1.15
        pts = [(cx + r * f * math.cos(a), cy + r * f * math.sin(a)) for a, r in zip(ang, reach)]
        d += f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
        for p, q in zip(pts, pts[1:]):
            m = _lerp(_lerp(p, q, .5), (cx, cy), .13)
            d += f"Q{m[0]:.1f} {m[1]:.1f} {q[0]:.1f} {q[1]:.1f}"
    return d


# ---------------------------------------------------------------- walk

@dataclass
class Frame:
    body: Point
    heading: float
    legs: list[tuple[Point, Point, Point]]
    planted: list[bool]


@dataclass
class Walk:
    frames: list[Frame]
    visits: list[tuple[float, float]]
    duration: float


def _knee(hip: Point, foot: Point, reach: float, bend_side: int) -> tuple[Point, Point]:
    """Returns (knee, foot); the foot is pulled in if out of reach.

    A spider's knees rise towards the viewer, so from above they stay near the
    hip-foot line and only bow out a little, more when the foot is close.
    """
    d = max(math.dist(hip, foot), 1e-6)
    foot = _lerp(hip, foot, min(1, reach / d))
    d = min(d, reach)
    bow = bend_side * (3 + 7 * (1 - d / reach))
    k = _lerp(hip, foot, KNEE)
    return (k[0] - (foot[1] - hip[1]) / d * bow, k[1] + (foot[0] - hip[0]) / d * bow), foot


def _path(stops: list[Point]) -> tuple[list[tuple[Point, float]], list[tuple[float, float]]]:
    """Closed Catmull-Rom through the stops, easing in and out of each one."""
    n = len(stops)
    out: list[tuple[Point, float]] = []
    visits = []
    for i in range(n):
        p0, p1, p2, p3 = (stops[(i + k) % n] for k in (-1, 0, 1, 2))

        def at(u: float) -> Point:
            return tuple(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u
                               + (3 * b - a - 3 * c + d) * u ** 3)
                         for a, b, c, d in zip(p0, p1, p2, p3))

        def facing(u: float) -> float:
            a, b = at(max(u - .02, 0)), at(min(u + .02, 1))
            return math.atan2(b[1] - a[1], b[0] - a[0])

        rest = round(PAUSE / DT)
        visits.append((len(out) * DT, (len(out) + rest) * DT))
        out += [(p1, facing(0))] * rest
        move = max(8, round(math.dist(p1, p2) / SPEED / DT))
        for k in range(1, move):
            u = k / move
            u = u * u * (3 - 2 * u)
            out.append((at(u), facing(u)))
    return out, visits


def simulate(web: OrbWeb, stops: list[Point]) -> Walk:
    path, visits = _path(stops)
    n = len(path)
    headings, h = [], path[0][1]
    for _ in range(3):                       # turn gradually, settle into the loop
        headings = []
        for _, want in path:
            diff = (want - h + math.pi) % math.tau - math.pi
            h += max(-.09, min(.09, diff * .3))
            headings.append(h)

    legs = [(hf, hs * s, rf, rs * s, s, (i + (s > 0)) % 2)
            for i, (hf, hs, rf, rs) in enumerate(_LEGS) for s in (-1, 1)]
    rest = lambda f, l, lead=0.0: _place(path[f % n][0], headings[f % n], l[2] + lead, l[3])
    feet = [web.nearest(rest(0, l)) for l in legs]
    steps: list = [None] * 8
    turn = 0
    frames: list[Frame] = []
    for f in range(n * 3 + 1):
        body, head = path[f % n][0], headings[f % n]
        if not any(steps):
            strain = [math.dist(feet[i], rest(f, l)) for i, l in enumerate(legs)]
            stretch = [math.dist(feet[i], _place(body, head, l[0], l[1])) for i, l in enumerate(legs)]
            for g in (turn, 1 - turn):
                due = [i for i, l in enumerate(legs) if l[5] == g and (strain[i] > STRAIN or stretch[i] > REACH[i // 2] - 6)]
                if due:
                    for i in due:
                        ahead = rest(f + STEP_FRAMES + 2, legs[i])
                        target = web.nearest(ahead, body=path[(f + STEP_FRAMES) % n][0])
                        if math.dist(target, feet[i]) > 3:
                            steps[i] = (feet[i], target, 0)
                    turn = 1 - g
                    break
        planted = []
        for i in range(8):
            if steps[i]:
                a, b, k = steps[i]
                k += 1
                feet[i] = _lerp(a, b, k / STEP_FRAMES)
                steps[i] = None if k == STEP_FRAMES else (a, b, k)
                planted.append(False)
            else:
                planted.append(True)
        if f >= n * 2:
            solved = []
            for i, l in enumerate(legs):
                hip = _place(body, head, l[0], l[1])
                knee, foot = _knee(hip, feet[i], REACH[i // 2], l[4] * _BEND[i // 2])
                if math.dist(foot, feet[i]) > 1:
                    planted[i] = False
                solved.append((hip, knee, foot))
            frames.append(Frame(body, head, solved, planted))
    base = frames[0].heading
    for a, b in zip(frames, frames[1:]):     # unwrap so playback never spins back
        b.heading = a.heading + (b.heading - a.heading + math.pi) % math.tau - math.pi
    return Walk(frames, visits, n * DT)


# ---------------------------------------------------------------- swing

@dataclass
class SwingFrame:
    body: Point
    anchor: Point | None
    angle: float


def swing_frames(width: float, top: float, length: float, swings: int = 4) -> list[SwingFrame]:
    """Swing on a line, let go, fly a short arc, catch the next line."""
    out: list[SwingFrame] = []
    amp = math.radians(48)
    half = length * math.sin(amp)
    fly = 84.0
    span = 2 * half + fly
    x0 = (width - (swings * span - fly)) / 2 + half
    for i in range(swings):
        ax = x0 + i * span
        for k in range(17):
            a = -amp * math.cos(math.pi * k / 16)
            out.append(SwingFrame((ax + length * math.sin(a), top + length * math.cos(a)), (ax, top), a))
        if i < swings - 1:
            x, y = out[-1].body
            for k in range(1, 6):
                u = k / 6
                out.append(SwingFrame((x + fly * u, y - 34 * 4 * u * (1 - u)), None, amp - 2 * amp * u))
    return out
