"""
meshlib.py - small 3D modelling library used by build_assets.py.

A Mesh collects flat-coloured triangles. Every triangle gets one material and
one normal; every vertex can carry an extra value `a` (0..255) that the GPU
interpolates: brightness for opaque materials, opacity for blended ones.

Axes: +x right, +y up, +z forward (left-handed). A triangle is visible from the
side its normal (v1-v0) x (v2-v0) points to.
"""
import numpy as np

OPAQUE, ALPHA, ADD = 0, 1, 2
UNLIT, TWOSIDE, NOFOG, DECAL, NOZ = 4, 8, 16, 32, 64


def V(*p):
    return np.array(p, dtype=float)


def unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n else v


class Materials:
    """Global material table: name -> index, colour, opacity, flags."""

    def __init__(self):
        self.names, self.table = {}, [(0xFF00FF, 255, UNLIT)] * 256

    def put(self, index, name, rgb, flags=0, alpha=255):
        self.names[name] = index
        self.table[index] = (rgb, alpha, flags)

    def __getitem__(self, name):
        return self.names[name]


class Mesh:
    def __init__(self, name, scale):
        self.name, self.scale = name, scale     # scale = units per metre
        self.verts, self.index, self.tris = [], {}, []

    # -- primitives --------------------------------------------------------
    def _vertex(self, p, a):
        q = tuple(int(round(c * self.scale)) for c in p) + (int(a),)
        assert all(-32768 <= c <= 32767 for c in q[:3]), (self.name, p)
        if q not in self.index:
            self.index[q] = len(self.verts)
            self.verts.append(q)
        return self.index[q]

    def tri(self, a, b, c, mat, face=None, away=None, alpha=(255, 255, 255)):
        """face: wanted direction of the normal; away: point behind the face."""
        a, b, c = (np.asarray(p, float) for p in (a, b, c))
        n = np.cross(b - a, c - a)
        if np.linalg.norm(n) < 1e-9:
            return
        if away is not None:
            face = (a + b + c) / 3 - np.asarray(away, float)
        al = list(alpha)
        if face is not None and np.dot(n, face) < 0:
            b, c, n = c, b, -n
            al[1], al[2] = al[2], al[1]
        i = [self._vertex(p, k) for p, k in zip((a, b, c), al)]
        if len(set(i)) == 3:
            self.tris.append((*i, mat, unit(n)))

    def quad(self, a, b, c, d, mat, alpha=(255,) * 4, **kw):
        """Corners in order around the edge. `mat` may be a pair: one per half."""
        m = mat if isinstance(mat, tuple) else (mat, mat)
        self.tri(a, b, c, m[0], alpha=(alpha[0], alpha[1], alpha[2]), **kw)
        self.tri(a, c, d, m[1], alpha=(alpha[0], alpha[2], alpha[3]), **kw)

    def fan(self, centre, ring, mat, ac=255, ar=255, **kw):
        n = len(ring)
        for i in range(n):
            m = mat(i) if callable(mat) else mat
            self.tri(centre, ring[i], ring[(i + 1) % n], m, alpha=(ac, ar, ar), **kw)

    def poly(self, pts, mat, **kw):
        for i in range(1, len(pts) - 1):
            self.tri(pts[0], pts[i], pts[i + 1], mat, **kw)

    def box(self, lo, hi, mat, skip="", shade=None):
        """Axis-aligned box. skip: faces to leave out, from '+x-x+y-y+z-z'."""
        lo, hi = np.asarray(lo, float), np.asarray(hi, float)
        mid = (lo + hi) / 2
        for ax in range(3):
            for s, w in (("-", lo), ("+", hi)):
                if s + "xyz"[ax] in skip:
                    continue
                u, v = (ax + 1) % 3, (ax + 2) % 3
                p = []
                for iu, iv in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    q = np.zeros(3)
                    q[ax], q[u], q[v] = w[ax], (lo, hi)[iu][u], (lo, hi)[iv][v]
                    p.append(q)
                m = mat[ax] if isinstance(mat, (list, tuple)) else mat
                al = [shade if shade is not None and q[1] == lo[1] else 255 for q in p]
                self.quad(*p, m, away=mid, alpha=al)

    def loft(self, sections, mat, caps=True, capmat=None, shades=None):
        """Skin a list of rings (same point count). mat(i, j) or a constant."""
        f = mat if callable(mat) else (lambda i, j: mat)
        n = len(sections[0])
        for i in range(len(sections) - 1):
            s, t = sections[i], sections[i + 1]
            mid = (np.mean(s, 0) + np.mean(t, 0)) / 2
            sa, ta = (shades[i], shades[i + 1]) if shades else (255, 255)
            for j in range(n):
                k = (j + 1) % n
                self.quad(s[j], s[k], t[k], t[j], f(i, j), away=mid, alpha=(sa, sa, ta, ta))
        if caps:
            m = capmat if capmat is not None else f(0, 0)
            whole = np.mean([np.mean(s, 0) for s in sections], 0)
            self.poly(sections[0], m, away=whole)
            self.poly(sections[-1], m, away=whole)

    def merge(self, other, fn=lambda p: p):
        for i, j, k, m, _ in other.tris:
            p = [fn(V(*other.verts[q][:3]) / other.scale) for q in (i, j, k)]
            al = [other.verts[q][3] for q in (i, j, k)]
            n0 = np.cross(p[1] - p[0], p[2] - p[0])
            self.tri(*p, m, face=n0, alpha=al)

    # -- output ------------------------------------------------------------
    def radius(self):
        return max(np.linalg.norm(v[:3]) for v in self.verts) / self.scale

    def words(self):
        """64-bit words in the GPU mesh format (docs/02_architecture.md, 4)."""
        assert 0 < len(self.verts) <= 256, f"{self.name}: {len(self.verts)} vertices"
        out = [len(self.tris) << 16 | len(self.verts)]
        for x, y, z, a in self.verts:
            out.append((x & 0xFFFF) | (y & 0xFFFF) << 16 | (z & 0xFFFF) << 32 | a << 48)
        for i, j, k, m, n in self.tris:
            q = [int(round(c * 256)) & 0x3FF for c in n]
            out.append(i | j << 8 | k << 16 | m << 24 | q[0] << 32 | q[1] << 42 | q[2] << 52)
        return out


# ---------------------------------------------------------------- vector font
# Strokes on a 4 x 6 grid, y down. Own angular design with one cut corner.
_F = {
    "A": "0601 0110 1040 4046 0343", "B": "0006 0030 3041 4132 3202 3243 4345 4536 3606",
    "C": "4010 1001 0106 0646", "D": "0006 0030 3042 4246 4606", "E": "4000 0006 0646 0333",
    "F": "4000 0006 0333", "G": "4010 1001 0106 0646 4643 4323", "H": "0006 4046 0343",
    "I": "0006", "J": "4045 4536 3606 0604", "K": "0006 4003 0346", "L": "0006 0646",
    "M": "0600 0023 2340 4046", "N": "0600 0046 4640", "O": "1040 4046 4606 0601 0110",
    "P": "0600 0040 4043 4303", "Q": "1040 4046 4606 0601 0110 2446",
    "R": "0600 0040 4043 4303 1346", "S": "4010 1001 0103 0343 4346 4606",
    "T": "0040 2026", "U": "0006 0636 3645 4540", "V": "0026 2640", "W": "0006 0623 2346 4640",
    "X": "0046 4006", "Y": "0023 4023 2326", "Z": "0040 4006 0646",
    "0": "1040 4045 4536 3606 0601 0110", "1": "1020 2026", "2": "0040 4043 4303 0306 0646",
    "3": "0040 4046 4606 1343", "4": "0004 0444 3036", "5": "4000 0003 0343 4346 4606",
    "6": "4010 1001 0106 0646 4643 4303", "7": "0040 4026", "8": "0040 4046 4606 0600 0343",
    "9": "4303 0300 0040 4045 4536 3606", "-": "1333", ".": "2526", ":": "2122 2425",
    "/": "0640", "+": "1333 2224", "'": "2021", "!": "2023 2526",
}
GLYPHS = "".join(_F)


def glyph_quads(ch, weight=0.9):
    """The strokes of one character as quads in grid units."""
    out = []
    for s in _F.get(ch, "").split():
        p, q = V(int(s[0]), int(s[1])), V(int(s[2]), int(s[3]))
        d = unit(q - p) * weight / 2
        n = V(-d[1], d[0])
        p, q = p - d, q + d
        out.append((p + n, q + n, q - n, p - n))
    return out


def advance_of(ch):
    """Grid steps to the next letter; keep in step with hud.c."""
    return {"I": 1.7, ":": 4.4, ".": 4.4, "1": 4.4}.get(ch, 5.6)


def text(mesh, s, origin, right, down, size, mat, face, weight=0.9):
    """Write a string on a plane in 3D; size = height of a grid unit, centred."""
    w = (sum(map(advance_of, s)) - 1.6) * size
    o = np.asarray(origin, float) - right * w / 2 - down * 3 * size
    x = 0.0
    for ch in s:
        for quad in glyph_quads(ch, weight):
            pts = [o + right * (x + p[0]) * size + down * p[1] * size for p in quad]
            mesh.quad(*pts, mat, face=face)
        x += advance_of(ch)
