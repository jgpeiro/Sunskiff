"""
circuit.py - the race track "Cala Sorrel": centre line, frames and road chunks.

The centre line is a closed spline sampled every STEP metres. Each node gets a
frame (tangent, right, up) that includes banking. The road is exported in
chunks of CHUNK nodes, in a detailed and a simplified version.
"""
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d
from meshlib import Mesh, V, unit

STEP, CHUNK, HALF = 8.0, 4, 13.0        # metres, nodes, half road width
CTRL = np.array([                        # x, height, z
    (0, 13, -40), (0, 13, 60), (0, 13, 190), (50, 15, 340), (190, 22, 440), (340, 30, 390), (400, 35, 240),
    (330, 38, 120), (190, 38, 78), (0, 36, 92), (-150, 32, 120), (-270, 26, 220), (-400, 20, 230),
    (-480, 16, 100), (-430, 13, -70), (-300, 12, -130), (-250, 12, -250), (-140, 12, -310), (-30, 13, -220)], float)


class Circuit:
    def __init__(self):
        p = np.vstack([CTRL, CTRL[:1]])
        u = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1) ** 0.75)])
        s = CubicSpline(u, p, bc_type="periodic")
        fine = s(np.linspace(0, u[-1], 20001))
        d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(fine, axis=0), axis=1))])
        self.n = int(d[-1] // (STEP * CHUNK)) * CHUNK
        self.step = d[-1] / self.n
        q = np.linspace(0, d[-1], self.n, endpoint=False)
        self.pos = np.stack([np.interp(q, d, fine[:, i]) for i in range(3)], 1)
        nxt, prv = np.roll(self.pos, -1, 0), np.roll(self.pos, 1, 0)
        self.tan = np.array([unit(v) for v in nxt - prv])
        head = np.unwrap(np.arctan2(self.tan[:, 0], self.tan[:, 2]))
        turn = np.gradient(np.concatenate([[head[-1] - 2 * np.pi * round((head[-1] - head[0]) / (2 * np.pi))], head,
                                           [head[0] + 2 * np.pi * round((head[-1] - head[0]) / (2 * np.pi))]]))[1:-1]
        self.curv = gaussian_filter1d(turn / self.step, 1.5, mode="wrap")     # > 0: right bend
        bank = np.clip(gaussian_filter1d(self.curv, 3, mode="wrap") * 28, -0.42, 0.42)
        self.right, self.up = np.zeros((self.n, 3)), np.zeros((self.n, 3))
        for i, t in enumerate(self.tan):
            r = unit(np.cross(V(0, 1, 0), t)); w = np.cross(t, r)
            c, k = np.cos(bank[i]), np.sin(bank[i])
            self.right[i], self.up[i] = r * c - w * k, w * c + r * k
        # racing line: towards the inside of the bend, wide before it
        near = gaussian_filter1d(self.curv, 4, mode="wrap")
        ahead = np.roll(gaussian_filter1d(self.curv, 5, mode="wrap"), -10)
        self.line = np.clip(near * 900 - ahead * 350, -8, 8)
        self.boost = [(int(self.n * f), o) for f, o in ((.055, -5), (.215, 5), (.36, 0), (.50, -5), (.66, 5), (.80, -4))]

    def at(self, i, x=0.0, h=0.0):
        i %= self.n
        return self.pos[i] + self.right[i] * x + self.up[i] * h

    def clearance(self, p):
        """Horizontal distance from p to the centre line."""
        return np.min(np.hypot(self.pos[:, 0] - p[0], self.pos[:, 2] - p[2]))

    def chunks(self, M, shadows):
        rng = np.random.default_rng(7)
        cuts = [-HALF, -7.5, -2.2, 3.4, 8.4, HALF]
        road = [M[k] for k in ("road1", "road2", "road3", "road4", "road5")]
        prob = [.34, .26, .18, .16, .06]
        near, far = [], []
        for c in range(0, self.n, CHUNK):
            o = self.at(c + CHUNK // 2)
            m, l = Mesh(f"road{c // CHUNK}", 256), Mesh(f"roadfar{c // CHUNK}", 256)
            P = lambda i, x, h=0.0: self.at(i, x, h) - o
            for i in range(c, c + CHUNK):
                j, up = i + 1, self.up[i % self.n]
                for k in range(5):                                    # surface patches
                    a, b = P(i, cuts[k]), P(i, cuts[k + 1])
                    d, e = P(j, cuts[k + 1]), P(j, cuts[k])
                    t1, t2 = rng.choice(road, 2, p=prob)
                    m.quad(a, b, d, e, (t1, t2 if rng.random() < .35 else t1), face=up)
                f = lambda t, x, h=0.0: P(i, x, h) * (1 - t) + P(j, x, h) * t
                m.quad(f(.1, -.16), f(.1, .16), f(.55, .16), f(.55, -.16), M["line"], face=up)
                for s in (-1, 1):
                    m.quad(P(i, s * 12.2), P(i, s * 12.5), P(j, s * 12.5), P(j, s * 12.2), M["line"], face=up)
                    inn = -self.right[i % self.n] * s + up
                    w = M["wall1"] if (i // 3) % 2 else M["wall2"]
                    if (i // 2) % 9 == 4:
                        w = M["crimson"] if s < 0 else M["teal"]
                    m.quad(P(i, s * 13), P(j, s * 13), P(j, s * 13.7, .75), P(i, s * 13.7, .75), M["wall3"], face=inn)
                    lamp = M["amber"] if s < 0 else M["mint"]
                    glow = M["amberglow"] if s < 0 else M["mintglow"]
                    m.quad(P(i, s * 13.7, .75), P(j, s * 13.7, .75), P(j, s * 13.9, 1.05), P(i, s * 13.9, 1.05),
                           lamp if i % 2 else M["wall3"], face=inn)
                    m.quad(P(i, s * 13.9, 1.05), P(j, s * 13.9, 1.05), P(j, s * 14.7, 2.5), P(i, s * 14.7, 2.5), w, face=inn)
                    m.quad(P(i, s * 14.7, 2.5), P(j, s * 14.7, 2.5), P(j, s * 15.6, 2.4), P(i, s * 15.6, 2.4), M["walltop"], face=up)
                    m.quad(P(i, s * 15.6, 2.4), P(j, s * 15.6, 2.4), P(j, s * 14.6, -1.8), P(i, s * 14.6, -1.8), M["deck1"], face=-inn)
                    if i % 2:                                         # light spilling on the road
                        m.quad(P(i, s * 13), P(j, s * 13), P(j, s * 9.6), P(i, s * 9.6), glow, alpha=(255, 255, 0, 0))
                m.quad(P(i, -14.6, -1.8), P(i, 14.6, -1.8), P(j, 14.6, -1.8), P(j, -14.6, -1.8), M["deck2"], face=-up)
            for (i, x) in self.boost:                                 # boost plates: three rhombs
                if c <= i < c + CHUNK:
                    i, up = c, self.up[c]
                    for q in range(3):
                        a = lambda t, dx: P(i, x + dx) * (1 - t) + P(i + 1, x + dx) * t
                        t = q * .62
                        m.quad(a(t, 0), a(t + .26, 2.3), a(t + .52, 0), a(t + .26, -2.3), M["boost"], face=up)
                    m.quad(a(-.2, -3.2), a(-.2, 3.2), a(2.1, 3.2), a(2.1, -3.2), M["boostglow"])
            for (i, t0, t1, slant) in shadows:                        # long evening shadows
                if c <= i < c + CHUNK:
                    i = min(i, c + CHUNK - 2)
                    a = lambda t, x: (P(i, x) * (1 - t) + P(i + 1, x) * t)
                    m.quad(a(t0, -13), a(t1, -13), a(t1 + slant, 13), a(t0 + slant, 13), M["shadow"])
            i, j = c, c + CHUNK                                       # simplified version
            mid = c + CHUNK // 2
            for i, j in ((c, mid), (mid, c + CHUNK)):
                up = self.up[i % self.n]
                for a, b, t in ((-13, -2, road[0]), (-2, 5, road[1]), (5, 13, road[2])):
                    l.quad(P(i, a), P(i, b), P(j, b), P(j, a), t, face=up)
                for s in (-1, 1):
                    inn = -self.right[i % self.n] * s + up
                    l.quad(P(i, s * 13), P(j, s * 13), P(j, s * 13.8, .8), P(i, s * 13.8, .8), M["amber"] if s < 0 else M["mint"], face=inn)
                    l.quad(P(i, s * 13.8, .8), P(j, s * 13.8, .8), P(j, s * 14.9, 2.5), P(i, s * 14.9, 2.5), M["wall1"], face=inn)
                    l.quad(P(i, s * 14.9, 2.5), P(j, s * 14.9, 2.5), P(j, s * 14.6, -1.8), P(i, s * 14.6, -1.8), M["deck1"], face=-inn)
                l.quad(P(i, -14.6, -1.8), P(i, 14.6, -1.8), P(j, 14.6, -1.8), P(j, -14.6, -1.8), M["deck2"], face=-up)
            near.append(m); far.append(l)
        return near, far
