"""
models.py - every 3D model of Sunskiff except the road: skiff, city, props, sky, HUD.

Each function returns a Mesh. Ship meshes use material numbers 0..15, which the
firmware shifts to a livery with the draw offset.
"""
import numpy as np
from meshlib import Mesh, V, unit, text, glyph_quads, GLYPHS
from palette import LIVERY_SLOTS, CROWD, HORIZON

S = {n: i for i, n in enumerate(LIVERY_SLOTS)}
UP = V(0, 1, 0)


def ngon(n, r, y, rot=0.0, sx=1.0, sz=1.0):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False) + rot
    return [V(np.sin(t) * r * sx, y, np.cos(t) * r * sz) for t in a]


# ------------------------------------------------------------------ the skiff
ENGINE_Z = -3.1
ENGINES = [(-1.93, .20), (0, .80), (1.93, .20)]            # x, y of the three equal nozzles


def _engine_ring(cx, y, z, w, h):
    """Five-sided cross-section shared by the floats and the engines."""
    return [V(cx, y + h, z), V(cx + w, y + h * .3, z), V(cx + w * .6, y - h * .7, z),
            V(cx - w * .6, y - h * .7, z), V(cx - w, y + h * .3, z)]


def skiff():
    """A twin-hull skiff: two slim floats, an arched wing, a pod and three equal engines."""
    m = Mesh("skiff", 1024)
    for s in (-1, 1):                                       # floats
        secs = []
        for z, w, h, y in ((3.9, .05, .05, .02), (2.3, .34, .30, .02), (-.4, .46, .42, .06), (-2.5, .36, .40, .14), (-3.1, .22, .26, .2)):
            cx = s * (1.95 + (2.3 - abs(z)) * .03)
            secs.append(_engine_ring(cx, y, z, w, h))
        mats = [[S["accent"]] * 5,
                [S["hull"], S["hull2"], S["belly"], S["hull2"], S["hull"]],
                [S["second"], S["hull"], S["belly"], S["hull"], S["second"]],
                [S["hull"], S["accent"], S["belly"], S["accent"], S["hull2"]]]
        m.loft(secs, lambda i, j: mats[i][j], capmat=S["ring"])
        fin = [V(s * 1.95, .45, -1.5), V(s * 2.35, 1.45, -3.2), V(s * 2.3, 1.4, -3.6), V(s * 1.97, .4, -2.9)]
        m.quad(*fin, S["accent"], face=V(s, .2, 0)); m.quad(*fin, S["second"], face=V(-s, -.2, 0))
        # arched wing between float and pod, two facets deep
        a = [V(s * 1.7, .3, .9), V(s * 1.0, .74, 1.25), V(s * .4, .8, 1.5)]
        b = [V(s * 1.7, .38, -1.6), V(s * 1.0, .86, -1.5), V(s * .4, .92, -1.5)]
        for k, (t1, t2) in enumerate((("hull", "second"), ("hull2", "hull"))):
            m.quad(a[k], a[k + 1], b[k + 1], b[k], (S[t1], S[t2]), face=UP)
            m.quad(a[k], a[k + 1], b[k + 1], b[k], S["belly"], face=-UP)
            m.quad(b[k], b[k + 1], b[k + 1] - V(0, .16, 0), b[k] - V(0, .16, 0), S["dark"], face=V(0, 0, -1))
    pod = []                                                # pod with canopy
    for z, w, lo, hi in ((3.0, .06, .60, .68), (1.7, .42, .42, .98), (.3, .56, .40, 1.28), (-1.3, .48, .50, 1.18), (-2.3, .30, .62, 1.0)):
        c = (lo + hi) / 2
        pod.append([V(-w * .5, hi, z), V(w * .5, hi, z), V(w, c, z), V(w * .5, lo, z), V(-w * .5, lo, z), V(-w, c, z)])
    pm = [["second", "hull", "hull2", "belly", "hull2", "hull"], ["glass", "glass", "hull", "belly", "hull", "glass"],
          ["trim", "second", "hull2", "belly", "hull2", "second"], ["accent", "hull", "dark", "belly", "dark", "hull"]]
    m.loft(pod, lambda i, j: S[pm[i][j]], capmat=S["dark"])
    rings = [_engine_ring(0, y, z, w, h) for z, w, h, y in ((-1.7, .36, .40, .80), (-2.5, .36, .40, .80), (ENGINE_Z, .22, .26, .80))]
    m.loft(rings, lambda i, j: S[("second", "hull", "belly", "hull", "second")[j] if i == 0 else ("hull", "accent", "belly", "accent", "hull2")[j]],
           capmat=S["ring"])
    for x, y in ENGINES:                                    # white-hot centre of each nozzle
        m.poly(_engine_ring(x, y, ENGINE_Z - .02, .11, .13), S["core"], face=V(0, 0, -1))
    return m


def skiff_shadow():
    m = Mesh("skiffshadow", 1024)
    for s in (-1, 1):
        m.poly([V(s * 1.95, 0, 4.0), V(s * 2.4, 0, 2.0), V(s * 2.45, 0, -2.4), V(s * 2.2, 0, -3.3), V(s * 1.6, 0, -3.1), V(s * 1.5, 0, 2.0)], S["hull"])
        m.quad(V(0, 0, 3.0), V(s * .45, 0, 1.6), V(s * 1.5, 0, 1.0), V(0, 0, 1.0), S["hull"])
        m.quad(V(0, 0, 1.0), V(s * 1.5, 0, 1.0), V(s * 1.5, 0, -1.6), V(0, 0, -2.9), S["hull"])
    for i, t in enumerate(m.tris):
        m.tris[i] = (*t[:3], 0, t[4])
    return m


def jet():
    """Exhaust of the three engines: crossed blades that fade out, and a soft halo."""
    m = Mesh("jet", 1024)
    for x, y in ENGINES:
        c = V(x, y, ENGINE_Z - .03)
        for r, length, k in ((.20, 3.0, "jet"), (.09, 1.7, "jetcore")):
            for d in (V(r, 0, 0), V(0, r, 0)):
                m.tri(c + d, c - d, c - V(0, 0, length), S[k], alpha=(230, 230, 0))
        ring = [c + V(np.sin(t) * .6, np.cos(t) * .6, 0) for t in np.linspace(0, 2 * np.pi, 8, endpoint=False)]
        m.fan(c, ring, S["jet"], 130, 0)
    return m


def spark():
    m = Mesh("spark", 1024)
    for a in range(5):
        t = a * 1.9
        d, n = V(np.cos(t) * .9, .5 + .5 * np.sin(t * 2), np.sin(t) * .9), V(.05, .05, 0)
        m.tri(d * .2 + n, d * .2 - n, d * 1.6, 0, alpha=(255, 255, 0))
    return m


# ------------------------------------------------------------------- the city
def _plinth(m, M, r, y=9.0):
    m.loft([ngon(8, r, -4), ngon(8, r * .94, y)], M["plinth"], caps=False, shades=[150, 255])
    m.poly(ngon(8, r * .94, y), M["tow8"], face=UP)
    m.fan(V(0, y + 1.5, 0), ngon(8, r * .8, y), lambda i: M["garden"] if i % 2 else M["garden2"], face=UP)


def tower_twist(M):
    """Hexagonal tower that turns as it climbs; alternate facets change colour."""
    m = Mesh("tower_twist", 64)
    _plinth(m, M, 27)
    lv = [(6, 19), (45, 17.5), (84, 16), (120, 13.5), (150, 10)]
    secs = [ngon(6, r, y, i * .26) for i, (y, r) in enumerate(lv)]
    pal = ["tow1", "tow3", "tow2", "tow8", "tow4", "tow2"]
    m.loft(secs, lambda i, j: M[pal[(i + j) % 6]], shades=[150, 210, 240, 255, 255], capmat=M["tow8"])
    m.loft([ngon(6, 4, 150, 1.2), ngon(6, .5, 188, 1.2)], M["tow8"], caps=False)
    for y, r, a in ((64, 17.2, .39), (102, 15.3, .65)):       # light bands
        m.loft([ngon(6, r + .2, y, a), ngon(6, r, y + 2.4, a + .02)], M["window"], caps=False)
    return m


def tower_sail(M):
    """A tower shaped like a spinnaker: curved blade with ribs."""
    m = Mesh("tower_sail", 64)
    _plinth(m, M, 25)
    n, secs = 6, []
    for k in range(n + 1):
        t = k / n
        w, x, y, d = 20 * np.sqrt(max(0, 1 - t ** 1.8)) + .8, 14 * np.sin(t * np.pi * .9), 6 + 170 * t, 7 * (1 - t) + 1.2
        secs.append([V(-w + x * .2, y, 0), V(0 + x, y, d + x * .5), V(w + x * .2, y, 0), V(0 + x * .6, y, -d * .4)])
    pal = [["tow8", "tow1", "tow6", "tow7"], ["tow1", "tow2", "tow7", "tow6"]]
    m.loft(secs, lambda i, j: M[pal[i % 2][j]], shades=[140, 190, 225, 245, 255, 255, 255], capmat=M["tow8"])
    for k in range(1, n):
        s = secs[k]
        for a, b in ((0, 1), (1, 2)):
            o = V(0, 0, .35)
            m.quad(s[a] + o, s[b] + o, s[b] + o + V(0, 1.3, 0), s[a] + o + V(0, 1.3, 0), M["window"], face=V(b - 1.5, 0, 1))
    return m


def tower_steps(M):
    """Terraced slab: shifted blocks with roof gardens and window rows."""
    m = Mesh("tower_steps", 64)
    m.box((-26, -4, -20), (26, 8, 20), M["plinth"], skip="-y", shade=150)
    blocks = [((-20, 8, -15), (14, 48, 13)), ((-14, 48, -12), (18, 88, 14)), ((-17, 88, -10), (9, 122, 10)), ((-9, 122, -7), (10, 146, 8))]
    pal = [("tow3", "tow8", "tow2"), ("tow2", "tow8", "tow1"), ("tow4", "tow8", "tow3"), ("tow2", "tow8", "tow8")]
    for k, ((lo, hi), p) in enumerate(zip(blocks, pal)):
        m.box(lo, hi, [M[q] for q in p], skip="-y", shade=205)
        m.box((lo[0] + 2, hi[1], lo[2] + 2), (hi[0] - 2, hi[1] + 1.6, hi[2] - 2), M["garden" if k % 2 else "garden2"], skip="-y")
        for y in np.arange(lo[1] + 9, hi[1] - 4, 11):
            w = M["window"] if k % 2 == 0 else M["windowc"]
            for z, f in ((lo[2] - .3, -1), (hi[2] + .3, 1)):
                m.quad(V(lo[0] + 3, y, z), V(hi[0] - 3, y, z), V(hi[0] - 3, y + 2.2, z), V(lo[0] + 3, y + 2.2, z), w, face=V(0, 0, f))
            for x, f in ((lo[0] - .3, -1), (hi[0] + .3, 1)):
                m.quad(V(x, y, lo[2] + 3), V(x, y, hi[2] - 3), V(x, y + 2.2, hi[2] - 3), V(x, y + 2.2, lo[2] + 3), w, face=V(f, 0, 0))
    return m


def tower_discs(M):
    """Stack of broad terraces on a stem, like shelf mushrooms."""
    m = Mesh("tower_discs", 64)
    _plinth(m, M, 20)
    m.loft([ngon(6, 7, 6), ngon(6, 4.5, 128)], lambda i, j: M["tow4" if j % 2 else "tow5"], shades=[150, 255], caps=False)
    for y, r, ox, oz in ((34, 22, 5, 2), (62, 18, -5, 4), (88, 15, 3, -4), (112, 11, -2, 1), (130, 8, 0, 0)):
        o = V(ox, 0, oz)
        R = lambda rr, yy: [p + o for p in ngon(6, rr, yy, .2)]
        m.loft([R(r * .45, y - 6), R(r, y), R(r * .96, y + 3)], lambda i, j: M[("tow2", "tow8")[i] if j % 2 else ("tow3", "tow1")[i]], caps=False)
        m.poly(R(r * .96, y + 3), M["garden" if r % 4 else "tow9"], face=UP)
        m.loft([R(r * .7, y - 2.55), R(r * .84, y - 1.35)], M["window"], caps=False)
    return m


def tower_needles(M):
    """Two needles joined by a sky bridge."""
    m = Mesh("tower_needles", 64)
    _plinth(m, M, 24)
    for x, h, c in ((-10, 208, ("tow6", "tow7", "tow9")), (11, 160, ("tow1", "tow2", "tow8"))):
        R = lambda r, y: [p + V(x, 0, 0) for p in ngon(5, r, y, .4)]
        m.loft([R(8, 6), R(7.4, h * .4), R(5, h * .72), R(.4, h)], lambda i, j: M[c[(i + j) % 3]], shades=[140, 215, 250, 255], caps=False)
        m.loft([R(7.0, h * .5), R(6.8, h * .5 + 2.5)], M["windowc"], caps=False)
    m.box((-6, 78, -3), (8, 84, 3), [M["tow8"], M["tow8"], M["tow3"]])
    m.box((-6, 80, -3.3), (8, 82, 3.3), M["window"], skip="-x+x+y-y")
    return m


def houses(M):
    """Low terraced quarter that fills the ground between towers."""
    m = Mesh("houses", 64)
    m.loft([ngon(8, 46, -4), ngon(8, 43, 5)], M["plinth"], caps=False, shades=[150, 255])
    m.poly(ngon(8, 43, 5), M["garden2"], face=UP)
    rng = np.random.default_rng(3)
    for k in range(11):
        a, r = k * 2.4, 6 + 3.0 * k
        x, z, w, d, h = np.sin(a) * r, np.cos(a) * r, rng.uniform(5, 8), rng.uniform(5, 8), rng.uniform(9, 30) * (1.2 - r / 60)
        c = [("tow1", "tow8", "tow2"), ("tow8", "tow3", "tow1"), ("tow2", "tow8", "tow3"), ("tow9", "tow8", "tow6")][k % 4]
        m.box((x - w, 5, z - d), (x + w, 5 + h, z + d), [M[q] for q in c], skip="-y", shade=190)
    return m


def airship(M):
    """Moored float: a faceted lens carrying a garden and a lantern."""
    m = Mesh("airship", 64)
    m.loft([ngon(8, 2, -9), ngon(8, 14, -3, .1), ngon(8, 22, 1), ngon(8, 19, 4)], lambda i, j: M[("tow5", "tow3", "tow8")[i] if j % 2 else ("tow4", "tow2", "tow1")[i]], caps=False)
    m.fan(V(0, 7, 0), ngon(8, 19, 4), lambda i: M["garden" if i % 2 else "garden2"], face=UP)
    m.loft([ngon(8, 18.5, -.3), ngon(8, 20.5, .4)], M["amber"], caps=False)
    m.loft([ngon(5, 3.4, 5), ngon(5, 2.8, 22), ngon(5, .2, 34)], lambda i, j: M["tow8" if j % 2 else "tow6"], caps=False)
    m.loft([ngon(4, .5, -40), ngon(4, .5, -9)], M["tow5"], caps=False)
    m.loft([ngon(5, .4, -48), ngon(5, 2.4, -44), ngon(5, .4, -40)], M["mint"], caps=False)
    return m


# ------------------------------------------------------------- trackside props
def start_gate(M):
    """Leaning masts with a sail-cloth banner across the start line."""
    m = Mesh("start_gate", 256)
    f = V(0, 0, -1)
    for s in (-1, 1):
        R = lambda x, y, z, r: [V(x, y, z) + V(np.sin(a) * r, 0, np.cos(a) * r) for a in np.arange(4) * np.pi / 2 + .5]
        m.loft([R(s * 17, -3, 0, 1.0), R(s * 19.5, 9, .4, .8), R(s * 15, 21, 0, .35)], lambda i, j: M["cream" if (i + j) % 2 else "crimson"], capmat=M["amber"])
        m.loft([R(s * 18.6, 6, 0, 1.15), R(s * 18.75, 6.7, 0, 1.15)], M["amber"], caps=False)
    top = lambda t: V(-17 + 34 * t, 13.6 - 6.0 * t * (1 - t), 0)
    n = 8
    for k in range(n):
        a, b = top(k / n), top((k + 1) / n)
        d = V(0, -3.6, 0)
        m.quad(a, b, b + d, a + d, M["navy"], face=f); m.quad(a, b, b + d, a + d, M["crimson"], face=-f)
        for r in range(2):                                   # pennant row
            x0, x1 = a * (1 - r * .5) + b * r * .5, a * (.5 - r * .5) + b * (.5 + r * .5)
            m.tri(x0 + d, x1 + d, (x0 + x1) / 2 + d * 1.35, M["ochre" if (k * 2 + r) % 2 else "cream"], face=f)
    text(m, "SUNSKIFF", V(0, 10.35, -.12), V(1, 0, 0), V(0, -1, 0), .36, M["amber"], f)
    return m


def rib(M):
    """A single asymmetric rib that leans over the road, with a lamp line."""
    m = Mesh("rib", 256)
    pts = [(-17.5, -4), (-20, 6), (-17, 15), (-8, 20.5), (4, 21), (13, 16), (18.5, 7), (17.5, -4)]
    wid = [1.6, 1.5, 1.3, 1.1, 1.0, 1.1, 1.3, 1.5]
    cen = V(0, 5, 0)
    def ring(p, w):
        o = unit(V(p[0], p[1] - 5, 0)); c = V(p[0], p[1], 0)
        return [c + o * w + V(0, 0, w * 1.6), c + o * w - V(0, 0, w * 1.6), c - o * w * .5 - V(0, 0, w), c - o * w * .5 + V(0, 0, w)]
    pal = ["tow8", "tow1", "tow3", "tow2"]
    secs = [ring(p, w) for p, w in zip(pts, wid)]
    m.loft(secs, lambda i, j: M[pal[(j + i) % 4]], caps=False)
    for a, b in zip(secs, secs[1:]):
        q = lambda s: ((s[2] * .6 + s[3] * .4), (s[2] * .4 + s[3] * .6))
        (a0, a1), (b0, b1) = q(a), q(b)
        e = (cen - (a0 + b0) / 2); e = unit(e) * .06
        m.quad(a0 + e, a1 + e, b1 + e, b0 + e, M["amber"], face=e)
    return m


def grandstand(M):
    """Half of a stand: stepped seating with crowd. The road is on the -x side."""
    m = Mesh("grandstand", 256)
    rng = np.random.default_rng(11)
    L, n = 11, 5
    for r in range(n):
        x, y = r * 2.4, 1 + r * 1.7
        m.quad(V(x, y - 1.7, -L), V(x, y - 1.7, L), V(x, y, L), V(x, y, -L), M["wall2" if r % 2 else "wall1"], face=V(-1, 0, 0))
        m.quad(V(x, y, -L), V(x, y, L), V(x + 2.4, y, L), V(x + 2.4, y, -L), M["wall3"], face=UP)
        for z in np.arange(-L + 1, L - .8, 1.55):
            z = z + rng.uniform(-.4, .4); w, h = rng.uniform(.6, .8), rng.uniform(.9, 1.5)
            m.tri(V(x + .9, y, z - w), V(x + .9, y, z + w), V(x + 1.0, y + h * 1.5, z), M[f"crowd{rng.integers(len(CROWD))}"], face=V(-1, .3, 0))
    return m


def grandroof(M):
    m = Mesh("grandroof", 256)
    L = 22
    for s in (-1, 1):
        z = s * L
        m.quad(V(12, -5, z), V(12, 13, z), V(0, 1, z), V(0, -5, z), M["wall3"], face=V(0, 0, s))
        m.quad(V(12.5, -5, z * .96), V(13.6, -5, z * .96), V(13, 17, z * .96), V(12.5, 17, z * .96), M["cream"], face=V(0, 0, -1))
        m.quad(V(12.5, -5, z * .96), V(13.6, -5, z * .96), V(13, 17, z * .96), V(12.5, 17, z * .96), M["cream"], face=V(0, 0, 1))
    m.quad(V(12, -5, -L), V(12, -5, L), V(12, 13, L), V(12, 13, -L), M["deck1"], face=V(1, 0, 0))
    for k in range(4):
        z0, z1 = -L - 1 + k * 11.5, -L - 1 + (k + 1) * 11.5
        zc = (z0 + z1) / 2
        for f in (1, -1):
            c = ("crimson", "cream") if k % 2 else ("cream", "ochre")
            m.tri(V(13, 17, z0), V(13, 17, z1), V(-2, 12.6, zc), M[c[0]], face=UP * f)
            m.tri(V(13, 17, z0), V(-2, 12.6, zc), V(-1, 14.5, z0), M[c[1]], face=UP * f)
            m.tri(V(13, 17, z1), V(-2, 12.6, zc), V(-1, 14.5, z1), M[c[1]], face=UP * f)
    return m


BRANDS = [("TERNWORKS", "teal", "cream", "ochre"), ("OKAPI AIR", "tow5", "ochre", "cream"),
          ("CALA SORREL", "crimson", "cream", "navy"), ("JUNIPER+", "cream", "teal", "crimson")]


def billboard(M, k):
    """Panel facing -z with an invented brand and an abstract emblem."""
    name, bg, fg, ac = BRANDS[k]
    m = Mesh(f"billboard{k}", 256)
    f, W, y0, y1 = V(0, 0, -1), 9.5, 4.5, 12.0
    m.quad(V(-W, y0, 0), V(W, y0, 0), V(W + .8, y1, 0), V(-W + .8, y1, 0), M[bg], face=f)
    m.quad(V(-W, y0, .5), V(W, y0, .5), V(W + .8, y1, .5), V(-W + .8, y1, .5), M["deck1"], face=-f)
    m.quad(V(-W - .3, y0 - .5, -.1), V(W - .1, y0 - .5, -.1), V(W, y0, -.1), V(-W, y0, -.1), M["amber"], face=f)
    m.quad(V(-W + .8, y1, 0), V(W + .8, y1, 0), V(W + .8, y1, .5), V(-W + .8, y1, .5), M["cream"], face=UP)
    for x in (-6, 6):
        m.box((x - .4, -6, .1), (x + .4, y0, .9), M["wall3"], skip="+y-y")
    e = V(-7.2, 8.3, -.08)                                   # emblem
    if k == 0:                                               # two gull strokes
        for d in (0, 1.5):
            m.tri(e + V(-1.7, 1 - d, 0), e + V(0, -.1 - d, 0), e + V(0, .6 - d, 0), M[fg], face=f)
            m.tri(e + V(1.7, 1.4 - d, 0), e + V(0, -.1 - d, 0), e + V(0, .6 - d, 0), M[ac], face=f)
    elif k == 1:                                             # stripes
        for q in range(4):
            m.quad(*[e + V(-1.6 + q * .9 + a, b, 0) for a, b in ((0, -1.6), (.45, -1.6), (1.0, 1.6), (.55, 1.6))], M[fg if q % 2 else ac], face=f)
    elif k == 2:                                             # sun over waves
        m.poly([e + V(1.5 * np.cos(t), 1.5 * np.sin(t), 0) for t in np.linspace(0, np.pi, 6)], M[fg], face=f)
        for q in range(2):
            m.quad(*[e + V(a, b - q * .7, 0) for a, b in ((-1.7, -.6), (1.7, -.4), (1.7, -.05), (-1.7, -.25))], M[ac], face=f)
    else:                                                    # sprig
        for q in range(5):
            t = q * 1.26
            m.tri(e, e + V(1.7 * np.cos(t), 1.7 * np.sin(t), 0), e + V(1.3 * np.cos(t + .6), 1.3 * np.sin(t + .6), 0), M[fg if q % 2 else ac], face=f)
    text(m, name, V(1.9, 8.3, -.08), V(1, 0, 0), V(.1, -1, 0), .235 if len(name) > 8 else .27, M[fg], f)
    return m


def pennant(M):
    """Tall feather flag with a bold pattern, seen from both sides."""
    m = Mesh("pennant", 256)
    m.box((-.18, -3, -.18), (.18, 13, .18), M["wall3"], skip="-y")
    P = lambda t, w: V(.2 + w * (2.9 - 1.2 * t * t), 2.5 + 10.3 * t, .5 * w * np.sin(t * 5))
    pal = ["crimson", "crimson", "cream", "ochre", "crimson", "navy"]
    for k in range(6):
        for f in (-1, 1):
            m.quad(P(k / 6, 0), P(k / 6, 1), P((k + 1) / 6, 1), P((k + 1) / 6, 0), M[pal[k]], face=V(0, 0, f))
    return m


def pillar(M):
    m = Mesh("pillar", 64)                                    # 1 m tall unit pillar is stretched by the firmware
    m.loft([ngon(6, 3.2, -40), ngon(6, 2.2, -6), ngon(6, 6, -1.9)], lambda i, j: M["deck1" if j % 2 else "deck2"], caps=False, shades=[120, 230, 255])
    return m


# ------------------------------------------------------------------------ sky
def _plate(m, az, el, pts, mat, al=None, R=380.0):
    """Flat shape in the sky. pts: (dx, dy) in units of the distance, facing the viewer."""
    c = V(np.sin(az) * np.cos(el), np.sin(el), np.cos(az) * np.cos(el))
    r = unit(np.cross(UP, c)); u = np.cross(c, r)
    p = [(c + r * x + u * y) * R for x, y in pts]
    for i in range(1, len(p) - 1):
        a = (255,) * 3 if al is None else (al[0], al[i], al[i + 1])
        m.tri(p[0], p[i], p[i + 1], mat, alpha=a)


def sky(M):
    """Sun with halo and the ringed moon. Drawn around the camera, without translation."""
    from palette import SUN_DIR
    m = Mesh("sky", 64)
    plate = lambda *a: _plate(m, *a)
    az, el = np.arctan2(SUN_DIR[0], SUN_DIR[2]), .17
    disc = lambda r, n=14: [(0, 0)] + [(np.sin(t) * r, np.cos(t) * r) for t in np.linspace(0, 2 * np.pi, n + 1)]
    plate(az, el, disc(.62), M["sunhalo"], [255] + [0] * 15)
    plate(az, el, disc(.24), M["sunglow"], [255] + [0] * 15)
    plate(az, el, disc(.055), M["sun"])
    a2, e2 = .62, .42                                         # ringed moon
    moon = [(np.sin(t) * .115, np.cos(t) * .115) for t in np.linspace(0, 2 * np.pi, 15)[:-1]]
    ring = lambda r, t: (np.cos(t) * r, np.sin(t) * r * .22 + np.cos(t) * r * .3)
    half = lambda t0, t1: [plate(a2, e2, [ring(.16, t), ring(.215, t), ring(.215, t + .33), ring(.16, t + .33)], M["moonring"]) for t in np.arange(t0, t1 - .01, .3307)]
    half(0, np.pi)
    plate(a2, e2, moon, M["moon1"])
    plate(a2, e2, [moon[k] for k in (2, 3, 4, 5, 6, 7, 8)] + [(.02, -.03)], M["moon2"])
    half(np.pi, 2 * np.pi)
    return m


def clouds(M):
    m = Mesh("clouds", 64)
    plate = lambda *a: _plate(m, *a)
    rng = np.random.default_rng(5)
    for k in range(13):                                       # clouds: stacked slabs
        a, e, w = k * 2 * np.pi / 13 + rng.uniform(-.15, .15), rng.uniform(.10, .46), rng.uniform(.13, .3)
        for q, c in enumerate(("cloud3", "cloud2", "cloud1")):
            x, y, ww, h = rng.uniform(-.05, .05) - q * .03, q * .016, w * (1 - q * .24), .012 + .009 * q
            plate(a, e, [(x - ww, y), (x - ww * .7, y - h), (x + ww * .75, y - h * .8), (x + ww, y + .004), (x + ww * .45, y + h * 1.4), (x - ww * .35, y + h)], M[c])
    return m


def skyline(M):
    """Distant city around the horizon."""
    m = Mesh("skyline", 64)
    R = 380.0
    rng = np.random.default_rng(9)
    P = lambda a, h: V(np.sin(a) * R, h * R, np.cos(a) * R)
    for k in range(46):
        a = k * 2 * np.pi / 46 + rng.uniform(-.05, .05)
        dense = .5 + .5 * np.cos(a * 2 - .6)
        w, h = rng.uniform(.008, .02), rng.uniform(.03, .07) + .10 * dense * rng.random()
        c = M[("far1", "far2", "far3")[k % 3]]
        tip = rng.uniform(-.6, .6) * w
        m.poly([P(a - w, -.006), P(a - w * .8, h * .8), P(a + tip, h), P(a + w * .8, h * .7), P(a + w, -.006)], c)
    return m


def sea(M):
    """Islands on the horizon and sun glitter on the water."""
    from palette import SUN_DIR
    m = Mesh("sea", 64)
    R = 380.0
    rng = np.random.default_rng(4)
    P = lambda a, h: V(np.sin(a) * R, h * R, np.cos(a) * R)
    for k in range(9):                                        # islands
        a, w, h = k * .7 + rng.uniform(-.2, .2), rng.uniform(.12, .3), rng.uniform(.015, .04)
        m.poly([P(a - w, -.004), P(a - w * .4, h), P(a + w * .1, h * .7), P(a + w * .5, h * 1.1), P(a + w, -.004)], M["isle"])
    az = np.arctan2(SUN_DIR[0], SUN_DIR[2])
    for k in range(22):
        y = -.008 - .012 * k * (1 + k * .06); w = .012 + .004 * k * rng.uniform(.5, 1.4); x = az + rng.uniform(-.03, .03) * (1 + k * .12)
        m.quad(P(x - w, y), P(x, y + .002 + k * .0004), P(x + w, y), P(x, y - .002 - k * .0004), M["glitter"], alpha=(0, 255, 0, 255))
    return m


# ------------------------------------------------------------------- HUD parts
HU = 1024                                                     # units per HUD grid step


def hud_glyph(ch, mat):
    m = Mesh(f"glyph_{ord(ch):02x}", HU)
    for q in glyph_quads(ch):
        m.quad(*[V(x, y, 0) for x, y in q], mat)
    return m


def hud_quad(mat):
    m = Mesh("h_box", HU)                                     # 16 steps wide, so that 512 pixels fit the matrix
    m.quad(V(0, 0, 0), V(16, 0, 0), V(16, 16, 0), V(0, 16, 0), mat)
    return m


def hud_arc(M):
    """Speed gauge: 20 blades on a quarter circle around the lower right corner."""
    m = Mesh("h_arc", 256)
    for k in range(20):
        a0, a1 = np.pi * (1.02 + k * .0245), np.pi * (1.02 + k * .0245 + .019)
        r0, r1 = 88, 100 + k * .9
        P = lambda a, r: V(np.cos(a) * r, np.sin(a) * r, 0)
        m.quad(P(a0, r0), P(a0, r1), P(a1, r1), P(a1, r0), M[f"h_arc{k}"])
    return m


def hud_map(M, track):
    m = Mesh("h_map", 256)
    p = track.pos[::6]
    lo, hi = track.pos.min(0), track.pos.max(0)
    mid, k = (lo + hi) / 2, 100 / max(hi[0] - lo[0], hi[2] - lo[2])
    q = [V((a[0] - mid[0]) * k, -(a[2] - mid[2]) * k, 0) for a in p]
    n = len(q)
    nrm = [unit(np.cross(q[(i + 1) % n] - q[i - 1], V(0, 0, 1))) for i in range(n)]
    for w, mat in ((2.3, "h_shadow"), (1.0, "h_track")):
        for i in range(n):
            j = (i + 1) % n
            m.quad(q[i] + nrm[i] * w, q[j] + nrm[j] * w, q[j] - nrm[j] * w, q[i] - nrm[i] * w, M[mat])
    a, d = q[0], nrm[0]
    m.quad(a + d * 4, a + d * 4 + V(0, 1.6, 0), a - d * 4 + V(0, 1.6, 0), a - d * 4, M["h_edge"])
    return m, mid, k


def hud_marker(mat):
    m = Mesh("h_marker", HU)
    m.quad(V(0, -1, 0), V(1, 0, 0), V(0, 1, 0), V(-1, 0, 0), mat)
    return m


def streaks(M):
    """Speed streaks that rush past the camera (repeats every 40 m)."""
    m = Mesh("streaks", 256)
    rng = np.random.default_rng(2)
    for k in range(26):
        a, r, z = rng.uniform(-.25, np.pi + .25), rng.uniform(8, 17), rng.uniform(0, 40)
        c = V(np.cos(a) * r * 1.2, 3 + np.sin(a) * r * .8, z); L = rng.uniform(5, 11)
        d = V(.055, .055, 0)
        m.quad(c - d, c + V(0, 0, L * .5) + d, c + V(0, 0, L), c + V(0, 0, L * .5) - d, M["streak"], alpha=(0, 255, 0, 255))
    return m
