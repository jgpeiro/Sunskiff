"""
svglib.py - small SVG drawing library for the design document.

  Svg       block diagrams: boxes, zones, arrows, labels
  timing    timing diagrams from a Trace (vcd.py) or from literal values
  bitfield  register and word layouts
  bars, lines   charts
"""
from xml.sax.saxutils import escape

SANS, MONO, COND = "Roboto, sans-serif", "'Roboto Mono', monospace", "'Roboto Condensed', Roboto, sans-serif"
#         fill       stroke     title
COL = {"cpu":  ("#f7dce3", "#c4506f", "#6b1b33"), "mem": ("#f8e9bd", "#c9a23c", "#5f4a10"), "io":  ("#dcf0dc", "#63aa70", "#1f5a2b"),
       "buf":  ("#e5dff2", "#8f7bbd", "#3c2b66"), "gpu": ("#fce3c9", "#dc8b40", "#6e3b0c"), "bus": ("#dbe5f4", "#6f90c4", "#1f3d6b"),
       "ext":  ("#e9e9e9", "#9a9a9a", "#333333"), "teal": ("#d7efed", "#57a9a2", "#145a54"), "plain": ("#ffffff", "#8a8a8a", "#333333")}
INK, RED, BLUE, GREY = "#333333", "#c0335a", "#4a6fa5", "#777777"


def num(v): return f"{v:.2f}".rstrip("0").rstrip(".")


class Svg:
    def __init__(self, w, h, bg="#f6f6f6"):
        self.w, self.h, self.o = w, h, []
        if bg: self.o.append(f'<rect width="{w}" height="{h}" fill="{bg}"/>')

    def raw(self, s): self.o.append(s); return self

    def text(self, x, y, s, size=8, color=INK, anchor="start", weight=400, font=SANS, italic=False, rot=None):
        t = f' transform="rotate({rot} {num(x)} {num(y)})"' if rot is not None else ""
        st = ' font-style="italic"' if italic else ""
        self.o.append(f'<text xml:space="preserve" x="{num(x)}" y="{num(y)}" font-family="{font}" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{weight}"{st}{t}>{escape(str(s))}</text>')
        return self

    def rect(self, x, y, w, h, fill="#fff", stroke="#888", r=0, dash=None, sw=.8):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.o.append(f'<rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')
        return self

    def box(self, x, y, w, h, title="", lines=(), c="plain", ts=8.6, ls=6.7, mono=False, top=False):
        f, s, t = COL[c]
        self.rect(x, y, w, h, f, s, 2)
        lines = [lines] if isinstance(lines, str) else list(lines)
        lh = ls * 1.32
        total = (ts if title else 0) + len(lines) * lh + (1.5 if title and lines else 0)
        cy = y + 5 if top else y + (h - total) / 2
        if title:
            self.text(x + w / 2, cy + ts * .86, title, ts, t, "middle", 700); cy += ts + 1.5
        for i, l in enumerate(lines):
            m = l.startswith("`")
            self.text(x + w / 2, cy + lh * (i + .78), l.strip("`"), ls * (.94 if m else 1), "#444", "middle", font=MONO if (m or mono) else SANS)
        return self

    def zone(self, x, y, w, h, label, c="io", side="tl"):
        f, s, t = COL[c]
        self.o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="{f}" fill-opacity=".38" stroke="{s}" stroke-width=".9" stroke-dasharray="4 2.5"/>')
        tx = x + 6 if "l" in side else x + w - 6
        ty = y + 10.5 if "t" in side else y + h - 5
        self.text(tx, ty, label, 7.6, s, "start" if "l" in side else "end", 700)
        return self

    def arrow(self, pts, color=INK, label=None, at=None, dash=None, both=False, sw=1.0, head=True, anchor="middle", size=6.6, mono=False):
        p = " ".join(f"{num(a)},{num(b)}" for a, b in pts)
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.o.append(f'<polyline points="{p}" fill="none" stroke="{color}" stroke-width="{sw}"{d}/>')
        if head: self._head(pts[-2], pts[-1], color)
        if both: self._head(pts[1], pts[0], color)
        if label is not None:
            if at is None:
                i = max(range(len(pts) - 1), key=lambda i: abs(pts[i][0] - pts[i + 1][0]) + abs(pts[i][1] - pts[i + 1][1]))
                (a, b), (c, e) = pts[i], pts[i + 1]
                at = ((a + c) / 2, b - 3) if b == e else (a + 3, (b + e) / 2 + 2)
                if b != e and anchor == "middle": anchor = "start"
            self.text(*at, label, size, color if color != INK else "#444", anchor, font=MONO if mono else SANS)
        return self

    def _head(self, a, b, color, n=4.6):
        dx, dy = b[0] - a[0], b[1] - a[1]
        l = (dx * dx + dy * dy) ** .5 or 1
        dx, dy = dx / l, dy / l
        q = [(b[0], b[1]), (b[0] - dx * n - dy * n * .42, b[1] - dy * n + dx * n * .42), (b[0] - dx * n + dy * n * .42, b[1] - dy * n - dx * n * .42)]
        self.o.append(f'<polygon points="{" ".join(f"{num(x)},{num(y)}" for x, y in q)}" fill="{color}"/>')

    def note(self, x, y, s, anchor="middle", size=6.8): return self.text(x, y, s, size, "#666", anchor, italic=True)

    def save(self, path, scale=1):
        with open(path, "w") as f:
            f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{num(self.w * scale)}" height="{num(self.h * scale)}">\n' + "\n".join(self.o) + "\n</svg>\n")


# ------------------------------------------------------------------ timing
PASTEL = ["#ffffb8", "#ffdfb8", "#b8dfff", "#b8ffff", "#c8ffb8", "#f3c0ff", "#ffc6c6", "#d9d4ff"]


def timing(path, cols, rows, first=None, cw=None, labels=62, group=16, step=None, breaks=()):
    """cols: number of clocks. rows: (name, kind, data[, opts]) with kind
         clk | bit (0/1 list) | bus (list of str or None = not valid) | gap | group (name, count of rows below)
       breaks: columns drawn as a break in time."""
    H, G = 15.2, 7
    left = labels + group
    cw = cw or (600 - left - 14) / cols
    hrows = [G if r[1] == "gap" else 0 if r[1] == "group" else H for r in rows]
    h = 13 + sum(hrows) + 4
    s = Svg(600, h, None)
    X = lambda i: left + i * cw
    if first is not None:
        for i in range(0, cols + 1, step or (1 if cw > 22 else 2 if cw > 12 else 5)):
            s.text(X(i), 7.5, first(i) if callable(first) else first + i, 6.4, "#a8a8a8", "middle")
    for i in range(cols + 1): s.raw(f'<line x1="{num(X(i))}" y1="11" x2="{num(X(i))}" y2="{num(h - 3)}" stroke="#cccccc" stroke-width=".5" stroke-dasharray="1 2"/>')
    y = 13
    for r, hr in zip(rows, hrows):
        name, kind = r[0], r[1]
        if kind == "gap": y += hr; continue
        if kind == "group":
            n, k = r[2], rows.index(r) + 1
            gh = sum(hrows[k:k + n])
            s.raw(f'<path d="M{group - 2},{num(y + 2)} q-4,0 -4,4 V{num(y + gh - 7)} q0,4 4,4" fill="none" stroke="#2a56b0" stroke-width=".9"/>')
            s.text(group - 9, y + gh / 2, name, 6.8, "#2a56b0", "middle", rot=-90)
            continue
        s.text(left - 5, y + 9.6, name, 7.2, "#2a56b0", "end")
        hi, lo, mid = y + 2, y + 12, y + 7
        if kind == "clk":
            p = []
            for i in range(cols): p += [(X(i), lo), (X(i), hi), (X(i + .5), hi), (X(i + .5), lo)]
            p.append((X(cols), lo)); s.raw(_poly(p))
        elif kind == "bit":
            v = r[2]; e = min(2.2, cw * .22); p = [(X(0), hi if v[0] else lo)]
            for i in range(1, cols):
                if v[i] != v[i - 1]: p += [(X(i), hi if v[i - 1] else lo), (X(i) + e, hi if v[i] else lo)]
            p.append((X(cols), hi if v[-1] else lo)); s.raw(_poly(p))
        else:
            v, i, k, tint = r[2], 0, 0, {}
            fixed = r[3] if len(r) > 3 else None
            while i < cols:
                j = i
                while j < cols and v[j] == v[i]: j += 1
                x0, x1, e = X(i), X(j), min(2.2, cw * .25)
                pts = f"{num(x0)},{mid} {num(x0 + e)},{hi} {num(x1 - e)},{hi} {num(x1)},{mid} {num(x1 - e)},{lo} {num(x0 + e)},{lo}"
                if v[i] is None:
                    s.raw(f'<polygon points="{pts}" fill="url(#h)" stroke="#333" stroke-width=".7"/>')
                else:
                    if v[i] not in tint: tint[v[i]] = PASTEL[len(tint) % len(PASTEL)]
                    fill = fixed if isinstance(fixed, str) else (fixed or {}).get(v[i], tint[v[i]])
                    s.raw(f'<polygon points="{pts}" fill="{fill}" stroke="#333" stroke-width=".7"/>')
                    lab, size = str(v[i]), 6.6
                    room = (x1 - x0 - 2) / (size * .47)
                    if len(lab) > room: lab = lab[:max(0, int(room) - 1)] + "…" if room > 2.4 else ""
                    s.text((x0 + x1) / 2, y + 9.3, lab, size, "#222", "middle", font=COND)
                i = j
        y += hr
    for b in breaks:
        s.raw(f'<path d="M{num(X(b) - 3)},{num(h - 3)} L{num(X(b) + 3)},11" stroke="#fff" stroke-width="4"/><path d="M{num(X(b) - 5)},{num(h - 3)} L{num(X(b) + 1)},11 M{num(X(b) - 1)},{num(h - 3)} L{num(X(b) + 5)},11" stroke="#555" stroke-width=".7" fill="none"/>')
    s.o.insert(0, '<defs><pattern id="h" width="3" height="3" patternUnits="userSpaceOnUse" patternTransform="rotate(-55)"><rect width="3" height="3" fill="#fff"/><line x1="0" y1="0" x2="0" y2="3" stroke="#555" stroke-width=".7"/></pattern></defs>')
    s.save(path)


def _poly(p): return '<polyline points="' + " ".join(f"{num(a)},{num(b)}" for a, b in p) + '" fill="none" stroke="#111" stroke-width=".9" stroke-linejoin="round"/>'


# ---------------------------------------------------------------- bit fields
def bitfield(path, rows, width=520, bits=32):
    """rows: list of (msb, [(name, nbits, colour index or None)], note below)"""
    s = Svg(600, 33 * len(rows) + 6, None)
    cell = (width - 4) / bits
    for r, (msb, fields, below) in enumerate(rows):
        y, x, b = 11 + r * 33, 2, msb
        for name, n, c in fields:
            w = n * cell
            fill = "#fff" if c is None else ["#ffe1e1", "#ffefd0", "#e0ffe0", "#dffffb", "#e4e8ff", "#f7e0ff", "#ffffd0"][c % 7]
            s.rect(x, y, w, 13, fill, "#222", sw=.9)
            for k in range(1, n):
                for yy in (y, y + 11.4): s.raw(f'<line x1="{num(x + k * cell)}" y1="{num(yy)}" x2="{num(x + k * cell)}" y2="{num(yy + 1.6)}" stroke="#222" stroke-width=".8"/>')
            size = 6.6
            if len(name) * size * .5 > w - 1: size = max(4.2, (w - 1) / (len(name) * .5))
            s.text(x + w / 2, y + 9, name, num(size), "#222", "middle", font=COND)
            s.text(x + cell / 2, y - 2.5, b, 6, "#222", "middle", font=COND)
            if n > 1: s.text(x + w - cell / 2, y - 2.5, b - n + 1, 6, "#222", "middle", font=COND)
            x += w; b -= n
        if below: s.text(2 + (width - 4) / 2, y + 21, below, 6.2, "#666", "middle", italic=True)
    s.save(path)


# ------------------------------------------------------------------- charts
def bars(path, items, unit="", colors=("#7fa3d6",), title=None, legend=(), label=lambda v: str(sum(v)), left=110, note=None, w=600, room=70):
    """Horizontal stacked bars. items: (name, [values])"""
    h = 18 * len(items) + (16 if title else 4) + (16 if legend else 0) + (12 if note else 4)
    s = Svg(w, h); y = 16 if title else 5
    if title: s.text(8, 11, title, 7.6, INK, weight=700)
    m = max(sum(v) for _, v in items)
    for name, v in items:
        s.text(left - 6, y + 10, name, 7, INK, "end"); x = left
        for q, c in zip(v, colors):
            bw = (w - left - room) * q / m
            s.raw(f'<rect x="{num(x)}" y="{y + 2}" width="{num(bw)}" height="11" fill="{c}"/>'); x += bw
        s.text(x + 5, y + 10, label(v) + unit, 7, "#444"); y += 18
    if legend:
        x = left
        for t, c in zip(legend, colors):
            s.raw(f'<rect x="{x}" y="{y + 4}" width="8" height="8" fill="{c}"/>'); s.text(x + 11, y + 11, t, 6.8); x += 20 + len(t) * 3.9
        y += 16
    if note: s.note(w / 2, y + 7, note)
    s.save(path)


def plot(path, series, xlabel="", ylabel="", h=150, x0=None, x1=None, y0=0, y1=None, yt=5, xt=8, marks=(), hline=None, fx=str, fy=str, w=600):
    """Line chart. series: (name, colour, [(x, y)])"""
    s = Svg(w, h); L, R, T, B = 44, w - 14, 12, h - 26
    xs = [p[0] for q in series for p in q[2]]; ys = [p[1] for q in series for p in q[2]]
    x0 = min(xs) if x0 is None else x0; x1 = max(xs) if x1 is None else x1; y1 = max(ys) * 1.05 if y1 is None else y1
    X = lambda v: L + (R - L) * (v - x0) / (x1 - x0); Y = lambda v: B - (B - T) * (v - y0) / (y1 - y0)
    for i in range(yt + 1):
        v = y0 + (y1 - y0) * i / yt
        s.raw(f'<line x1="{L}" y1="{num(Y(v))}" x2="{R}" y2="{num(Y(v))}" stroke="#ddd" stroke-width=".6"/>'); s.text(L - 4, Y(v) + 2.4, fy(v), 6.4, "#666", "end")
    for i in range(xt + 1):
        v = x0 + (x1 - x0) * i / xt; s.text(X(v), B + 9, fx(v), 6.4, "#666", "middle")
    for a, b, t in marks:
        s.raw(f'<rect x="{num(X(a))}" y="{T}" width="{num(max(.8, X(b) - X(a)))}" height="{B - T}" fill="#7bd0b0" opacity=".35"/>'); s.text((X(a) + X(b)) / 2, T + 7, t, 5.8, "#2b7a5c", "middle")
    if hline: s.raw(f'<line x1="{L}" y1="{num(Y(hline[0]))}" x2="{R}" y2="{num(Y(hline[0]))}" stroke="{RED}" stroke-width=".9" stroke-dasharray="4 2"/>'); s.raw(f'<text x="{R - 3}" y="{num(Y(hline[0]) - 3)}" font-family="{SANS}" font-size="6.6" fill="{RED}" text-anchor="end" stroke="#f6f6f6" stroke-width="2.4" paint-order="stroke">{hline[1]}</text>')
    x = L + 6
    for n, c, p in series:
        s.raw('<polyline points="' + " ".join(f"{num(X(a))},{num(Y(b))}" for a, b in p) + f'" fill="none" stroke="{c}" stroke-width="1.2"/>')
        if n: s.raw(f'<rect x="{x}" y="{h - 9}" width="9" height="3" fill="{c}"/>'); s.text(x + 12, h - 5, n, 6.6); x += 22 + len(n) * 3.8
    s.text(R, h - 5, xlabel, 6.6, "#666", "end"); s.text(10, (T + B) / 2, ylabel, 6.6, "#666", "middle", rot=-90)
    s.save(path)
