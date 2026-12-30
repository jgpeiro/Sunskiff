"""fig_gpu.py - figures of chapters 4 to 6: command stream, geometry, tiles. Timing comes from traces."""
import math
from svglib import *
from vcd import Trace

G = COL["gpu"]


def pipeline(p):
    s = Svg(600, 300)
    s.zone(8, 8, 584, 128, "geometry: once per picture, while the CPU sends commands", "bus")
    s.zone(8, 160, 584, 130, "tiles: 300 times per picture, after END", "gpu", "bl")
    top = [("gpu_cmd", ["FIFO 1024 words", "decoder, state"], "cpu"), ("gpu_mesh_fetch", ["AXI4 bursts", "64-word FIFO"], "bus"), ("gpu_vertex", ["matrix, project", "28 clocks/vertex"], "gpu"), ("gpu_primitive", ["light, reject, clip", "6 clocks/triangle"], "gpu"), ("gpu_setup", ["edges, planes", "50 clocks/triangle"], "gpu"), ("gpu_binner", ["store + 300 lists", "2 clocks/tile"], "mem")]
    for i, (t, l, c) in enumerate(top):
        x = 20 + i * 95; s.box(x, 32, 84, 50, t, l, c, 7.8, 6.2)
        if i: s.arrow([(x - 11, 57), (x, 57)], G[1])
    s.box(210, 100, 84, 26, "vertex memory", ["256 x 153 bit"], "mem", 7, 6); s.arrow([(252, 82), (252, 100)]); s.arrow([(294, 113), (340, 113), (340, 82)])
    s.box(115, 100, 84, 26, "external memory", (), "ext", 7); s.arrow([(157, 100), (157, 82)], BLUE)
    s.box(400, 100, 84, 26, "materials", ["256 x 39 bit"], "mem", 7, 6); s.arrow([(400, 113), (376, 113), (376, 82)])
    bot = [("gpu_raster", ["loader, walker", "jumps"], "gpu"), ("gpu_pixel", ["depth, fog, blend", "4 samples/clock"], "gpu"), ("gpu_tilebuf x 2", ["64 x 64 samples", "depth + colour"], "mem"), ("gpu_resolve", ["2 x 2 filter", "dither, RGB565"], "gpu"), ("external memory", ["picture"], "ext")]
    for i, (t, l, c) in enumerate(bot):
        x = 478 - i * 114; s.box(x, 180, 98, 50, t, l, c, 7.8, 6.2)
        if i: s.arrow([(x + 114, 205), (x + 98, 205)], G[1], both=t.startswith("gpu_tilebuf"))
    s.arrow([(537, 82), (537, 180)], G[1], sw=1.6, label="after END", at=(541, 150), anchor="start")
    s.box(478, 244, 98, 26, "gpu_sky", ["clears the bank"], "gpu", 7.4, 6); s.arrow([(478, 257), (299, 257), (299, 230)], G[1])
    s.save(p)


def states(p):
    s = Svg(600, 150)
    s.box(20, 50, 92, 44, "S_HEAD", ["wait for a packet"], "cpu", 8.6, 6.6); s.box(212, 50, 92, 44, "S_PAY", ["take payload words"], "cpu", 8.6, 6.6)
    s.arrow([(112, 62), (212, 62)], label="header taken (clear)", at=(162, 58)); s.arrow([(212, 84), (112, 84)], label="last word: pulse", at=(162, 95))
    s.arrow([(40, 50), (40, 32), (84, 32), (84, 50)], label="END, NOP, unknown", at=(62, 28))
    s.text(334, 26, "clear = the old state is no longer needed", 7.6, INK, weight=700)
    for i, (a, b) in enumerate((("every packet", "no draw in progress: fetch, vertex and primitive unit idle"), ("BEGIN", "+ setup, binner, raster and resolve idle"), ("SKYLUT", "+ raster and resolve idle (the table is in use)"), ("END", "+ setup, binner, raster and resolve idle"))):
        s.text(334, 46 + i * 19, a, 7, RED, font=MONO); s.text(398, 46 + i * 19, b, 6.9, "#444")
    s.note(300, 140, "MATRIX, LIGHT and MATERIAL overwrite registers and memory in place, therefore they wait for the previous draw")
    s.save(p)


def words(d):
    bitfield(d("w_header"), [(31, [("opcode", 8, 0), ("argument", 24, 3)], None)])
    bitfield(d("w_draw"), [(31, [("5", 8, 0), ("-", 15, None), ("flat", 1, 1), ("material offset", 8, 3)], "word 0"), (31, [("mesh address", 32, 2)], "word 1")])
    bitfield(d("w_begin"), [(31, [("-", 8, None), ("fogmin", 8, 1), ("-", 4, None), ("fogK", 12, 3)], "payload word 5 of BEGIN")])
    bitfield(d("w_material"), [(31, [("opacity", 8, 1), ("red", 8, 0), ("green", 8, 2), ("blue", 8, 4)], "payload word 0"),
                               (31, [("-", 25, None), ("NOZ", 1, 5), ("DECAL", 1, 5), ("NOFOG", 1, 5), ("2SIDE", 1, 5), ("UNLIT", 1, 5), ("blend", 2, 3)], "payload word 1")])
    bitfield(d("w_mesh"), [(63, [("-", 32, None)], None), (31, [("triangle count", 16, 0), ("vertex count (up to 256)", 16, 3)], "mesh header"),
                           (63, [("-", 8, None), ("a", 8, 1), ("z", 16, 4)], None), (31, [("y", 16, 2), ("x", 16, 0)], "vertex: signed 16-bit position; a = brightness or opacity"),
                           (63, [("-", 2, None), ("nz", 10, 4), ("ny", 10, 2), ("nx", 10, 0)], None), (31, [("material", 8, 1), ("i2", 8, 3), ("i1", 8, 3), ("i0", 8, 3)], "triangle: normal with 256 = 1.0, material number, three vertex numbers")])
    bitfield(d("w_status"), [(31, [("-", 29, None), ("empty", 1, 2), ("tiles", 1, 1), ("busy", 1, 0)], "STATUS (offset 0x04)")])
    bitfield(d("w_pad"), [(31, [("-", 19, None)] + [(n, 1, 3 if i else 2) for i, n in enumerate(("pres", "B", "Y", "Sel", "Sta", "Up", "Dn", "Lt", "Rt", "A", "X", "L", "R"))], "PAD (offset 0x00)")])


def fetch(p):
    s = Svg(600, 170)
    s.box(14, 40, 110, 76, "request side", ["`next, asked", "burst length = words", "to the next 128-byte", "boundary (1 .. 16)"], "bus", 8.2, 6.6)
    s.box(166, 40, 88, 76, "AXI4 read", ["one burst", "at a time", "14 clocks latency", "in simulation"], "ext", 8.2, 6.6)
    s.box(296, 40, 96, 76, "receive side", ["word 0: counts", "surplus words", "of the last burst", "are dropped"], "bus", 8.2, 6.6)
    s.box(434, 40, 64, 76, "FIFO", ["64 words", "asks only", "with 17 free"], "mem", 8.2, 6.6)
    for a, b in ((124, 166), (254, 296), (392, 434)): s.arrow([(a, 78), (b, 78)], BLUE)
    s.arrow([(498, 60), (540, 60)], G[1], label="vertices", at=(544, 62.5), anchor="start"); s.arrow([(498, 96), (540, 96)], G[1], label="triangles", at=(544, 98.5), anchor="start")
    s.arrow([(344, 116), (344, 138), (69, 138), (69, 116)], label="total = 1 + vertices + triangles", at=(206, 134))
    s.note(300, 160, "triangles are held back until the vertex unit has stored the last vertex")
    s.save(p)


def vertex(p):
    s = Svg(600, 252)
    s.zone(8, 8, 270, 236, "stage A: 4 clocks", "bus"); s.zone(290, 8, 302, 236, "stage B: 2 or 27 clocks", "gpu", "tr")
    s.box(18, 40, 66, 60, "vertex word", ["x, y, z 16 b", "a 8 b"], "bus", 7.6, 6.6)
    s.box(108, 34, 76, 72, "3 multipliers", ["18 x 16 bit", "one matrix", "column per", "clock"], "bus", 7.8, 6.6)
    s.box(206, 34, 62, 72, "3 sums", ["`acc", ">>> 10", "+ T"], "bus", 7.8, 6.8)
    s.box(108, 140, 76, 46, "matrix M", ["9 x 18 bit", "14 fraction bits"], "mem", 7.6, 6.4); s.box(206, 140, 62, 46, "T", ["3 x 32 bit", "12 fraction b."], "mem", 7.6, 6.2)
    s.arrow([(84, 70), (108, 70)]); s.arrow([(184, 70), (206, 70)]); s.arrow([(146, 140), (146, 106)]); s.arrow([(237, 140), (237, 106)])
    s.box(300, 34, 84, 72, "outcode", ["z < 0.5 m", "|x| > 2z", "|y| > 2z", "5 bits"], "gpu", 7.8, 6.6)
    s.arrow([(268, 70), (300, 70)], label="x y z", at=(284, 66))
    s.box(410, 34, 92, 72, "gpu_project", ["3 dividers in parallel", "x*10240/z, y*10240/z", "2^34 / z", "24 quotient bits"], "gpu", 7.8, 6.3)
    s.arrow([(384, 70), (410, 70)], G[1], label="inside", at=(397, 66), size=6)
    s.box(526, 34, 58, 72, "vertex", ["memory", "256 x 153"], "mem", 7.8, 6.6); s.arrow([(502, 70), (526, 70)], G[1])
    s.arrow([(342, 106), (342, 130), (555, 130), (555, 106)], label="outside or flat mesh: stored without division", at=(448, 126))
    s.text(300, 158, "stored word", 7.4, INK, weight=700)
    x = 300
    for n, w, c in (("outcode 5", 44, 0), ("zi 24", 44, 1), ("sy 16", 36, 2), ("sx 16", 36, 2), ("a 8", 26, 3), ("z y x 3 x 28", 98, 4)):
        s.rect(x, 164, w, 14, ["#ffe1e1", "#ffefd0", "#e0ffe0", "#dffffb", "#e4e8ff"][c], "#333"); s.text(x + w / 2, 173.6, n, 6.4, INK, "middle", font=COND); x += w
    s.text(300, 198, "flat meshes: sx = view x / 128, sy = view y / 128, zi = 2^23", 6.8, "#555"); s.text(300, 209, "view space: +x right, +y up, +z forward, metres with 12 fraction bits", 6.8, "#555")
    s.save(p)


def divider(p):
    s = Svg(600, 128)
    s.box(20, 36, 104, 56, "load", ["remainder = high bits", "saturate if they are", ">= denominator"], "bus", 8, 6.6)
    s.box(168, 36, 150, 56, "one step per clock", ["`part = {rem, next bit}", "`part >= den: subtract, q = 1", "`else: keep, q = 0"], "bus", 8, 6.6)
    s.box(362, 36, 90, 56, "quotient", ["QW bits after", "QW clocks"], "bus", 8, 6.6)
    s.box(484, 36, 100, 56, "result", ["all ones when", "it does not fit"], "bus", 8, 6.6)
    for a, b in ((124, 168), (318, 362), (452, 484)): s.arrow([(a, 64), (b, 64)], BLUE)
    s.arrow([(290, 36), (290, 20), (196, 20), (196, 36)], label="QW times", at=(243, 16))
    s.note(300, 114, "gpu_div.v: parameters NW, DW, QW (numerator, denominator, quotient bits); eleven instances in the GPU")
    s.save(p)


def primitive(p):
    s = Svg(600, 262)
    st = [("IDLE", "take triangle"), ("R1", "vertex 0, material"), ("R2", "vertex 1, n . l"), ("R3", "vertex 2, reject"), ("R4", "lit colour"), ("SEND", "to setup")]
    for i, (a, b) in enumerate(st):
        s.box(14 + i * 98, 24, 82, 36, a, [b], "gpu", 8.2, 6.4)
        if i: s.arrow([(14 + i * 98 - 16, 42), (14 + i * 98, 42)], G[1])
    s.arrow([(349, 60), (349, 76), (55, 76), (55, 60)], "#888", label="all three vertices outside the same plane", at=(200, 72), dash="3 2")
    s.zone(8, 92, 584, 122, "clipper: only for triangles that cross a plane", "buf", "tr")
    cl = [("C_LOAD", "copy triangle"), ("C_PLANE", "next plane"), ("C_DIST", "two distances"), ("C_EMIT", "keep inside point"), ("C_DIV", "17 clocks"), ("C_LERP", "cut point"), ("C_PUSH", "next edge")]
    for i, (a, b) in enumerate(cl):
        s.box(16 + i * 82, 112, 72, 34, a, [b], "buf", 7.6, 6)
        if i: s.arrow([(16 + i * 82 - 10, 129), (16 + i * 82, 129)], COL["buf"][1])
    s.arrow([(447, 60), (447, 84), (52, 84), (52, 112)], COL["buf"][1], label="crosses a plane", at=(420, 81))
    s.arrow([(544, 146), (544, 156), (216, 156), (216, 146)], COL["buf"][1], label="next edge", at=(400, 153)); s.arrow([(560, 146), (560, 166), (134, 166), (134, 146)], COL["buf"][1], label="plane done", at=(400, 174))
    for i, (a, b) in enumerate((("C_PROJ / C_PWAIT", "project each corner"), ("C_FAN", "n - 2 triangles"))): s.box(16 + i * 116, 178, 102, 30, a, [b], "buf", 7.6, 6)
    s.arrow([(110, 146), (110, 178)], COL["buf"][1]); s.arrow([(118, 193), (132, 193)], COL["buf"][1]); s.arrow([(234, 193), (580, 193), (580, 60)], COL["buf"][1], label="to setup", at=(420, 189))
    s.text(300, 232, "lit = material x (ambient + sun x max(n . l, 0));  facing away: material x ambient x (1 - |n . l| / 2)", 7.4, INK, "middle"); s.text(300, 246, "n . l uses the light direction in object space, computed by the CPU once per draw call", 7, "#666", "middle", italic=True)
    s.save(p)


def clipping(p):
    s = Svg(600, 214)
    # side view: near plane; top view: guard band
    s.text(150, 14, "near plane (seen from above)", 7.8, INK, "middle", 700); s.text(448, 14, "guard band on the screen", 7.8, INK, "middle", 700)
    ox, oy = 150, 190
    s.raw(f'<polygon points="{ox},{oy} {ox - 130},{oy - 130} {ox + 130},{oy - 130}" fill="#eef3fb" stroke="none"/>')
    s.arrow([(ox, oy), (ox - 135, oy - 135)], "#8aa6d0"); s.arrow([(ox, oy), (ox + 135, oy - 135)], "#8aa6d0"); s.raw(f'<line x1="20" y1="{oy - 34}" x2="280" y2="{oy - 34}" stroke="{RED}" stroke-width="1.1" stroke-dasharray="4 2"/>')
    s.text(22, oy - 38, "z = 0.5 m", 6.8, RED); s.raw(f'<circle cx="{ox}" cy="{oy}" r="3" fill="{INK}"/>'); s.text(ox + 6, oy + 4, "camera", 6.8)
    A, B, C = (100, 60), (215, 88), (165, 184)
    cut = lambda P, Q: (P[0] + (Q[0] - P[0]) * (156 - P[1]) / (Q[1] - P[1]), 156)
    D, E = cut(B, C), cut(A, C)
    s.raw(f'<polygon points="{A[0]},{A[1]} {B[0]},{B[1]} {num(D[0])},156 {num(E[0])},156" fill="#f4c89a" stroke="{G[1]}"/><polygon points="{num(D[0])},156 {num(E[0])},156 {C[0]},{C[1]}" fill="none" stroke="#999" stroke-dasharray="2 2"/>')
    for (x, y), t, dx in ((A, "0", -8), (B, "1", 5), (C, "2", 5), (D, "a", 5), (E, "b", -8)): s.raw(f'<circle cx="{num(x)}" cy="{num(y)}" r="2" fill="{INK}"/>'); s.text(x + dx, y + 1, t, 7.2, INK, weight=700)
    s.text(150, 206, "0 1 2 becomes 0 1 a b: two triangles 0 1 a and 0 a b", 6.8, "#555", "middle")
    X, Y = lambda v: 448 + v * 5.6, lambda v: 106 + v * 5.6
    s.rect(X(-20), Y(-15), 224, 168, "#f1ecf8", COL["buf"][1], dash="4 2"); s.rect(X(-10), Y(-7.5), 112, 84, "#fff", INK, sw=1.2)
    s.text(X(0), Y(0) + 3, "screen", 8, INK, "middle"); s.text(X(-19.4), Y(-13.2), "guard band |x| <= 2z, |y| <= 2z", 6.6, COL["buf"][1])
    s.raw(f'<polygon points="{X(-14)},{Y(4)} {X(-6)},{Y(-10)} {X(2)},{Y(6)}" fill="#f4c89a" fill-opacity=".7" stroke="{G[1]}"/>')
    s.text(X(-13.5), Y(9.5), "crosses the screen edge only: not clipped,", 6.6, "#555"); s.text(X(-13.5), Y(11), "the raster unit skips what is outside", 6.6, "#555")
    s.save(p)


def setup(p):
    s = Svg(600, 218)
    a = [("DIFF", "differences to v0"), ("MUL", "area, bounding box"), ("AREA", "p1 - p2"), ("CULL", "drop or swap"), ("NUM x 5", "8 products"), ("WAIT", "4 dividers, 34 b"), ("PZ PZ2 PA PA2", "plane constants"), ("OUT", "record")]
    for i, (t, b) in enumerate(a):
        x = 10 + i * 73.5; s.box(x, 26, 65, 38, t, [b], "gpu", 7.4 if len(t) < 10 else 6.2, 5.7)
        if i: s.arrow([(x - 8.5, 45), (x, 45)], G[1])
    s.arrow([(263, 64), (263, 80), (26, 80), (26, 64)], "#888", dash="3 2", label="back face, no area, no sample centre inside: dropped after 4 clocks", at=(146, 90))
    s.zone(290, 72, 214, 34, "", "bus"); s.text(397, 84, "beside the dividers: A, B, C of the three edges,", 6.8, COL["bus"][2], "middle"); s.text(397, 95, "one edge per two clocks, two multipliers", 6.8, COL["bus"][2], "middle")
    s.text(16, 122, "edge a to b", 7.4, RED, weight=700); s.text(80, 122, "A = ya - yb    B = xb - xa    C = xa yb - xb ya + 8 (A + B) - (0 or 1: fill rule)", 7, font=MONO)
    s.text(16, 138, "inside", 7.4, RED, weight=700); s.text(80, 138, "16 (A i + B j) + C >= 0  for sample (i, j)", 7, font=MONO)
    s.text(16, 154, "gradient", 7.4, RED, weight=700); s.text(80, 154, "Px = ((p1-p0)(y2-y0) - (p2-p0)(y1-y0)) 2^14 / area      Py likewise", 7, font=MONO)
    s.text(16, 170, "plane", 7.4, RED, weight=700); s.text(80, 170, "P(i,j) = P0 + Px i + Py j,  10 fraction bits,  for depth zi and vertex value a", 7, font=MONO)
    x = 16
    for n, w, c in (("3 x {A 17, B 17, C 35}", 170, 0), ("Zx 35  Zy 35  Z0 40", 128, 1), ("Ax 21  Ay 21  A0 28", 98, 2), ("rgb 24", 40, 3), ("opacity 8", 38, 3), ("flags 5", 30, 5), ("box 42", 62, 4)):
        s.rect(x, 184, w, 14, ["#ffe1e1", "#ffefd0", "#e0ffe0", "#dffffb", "#e4e8ff", "#f7e0ff"][c], "#333"); s.text(x + w / 2, 193.6, n, 6.4, INK, "middle", font=COND); x += w
    s.text(300, 211, "triangle record: 466 bits", 6.8, "#666", "middle", italic=True)
    s.save(p)


def binner(p):
    s = Svg(600, 226)
    s.text(76, 16, "screen: 20 x 15 tiles", 7.6, INK, "middle", 700)
    for j in range(5):
        for i in range(6): s.rect(16 + i * 20, 24 + j * 20, 20, 20, "#fff", "#aaa", sw=.6)
    for i, j in ((1, 1), (2, 1), (3, 1), (1, 2), (2, 2), (3, 2)): s.rect(16 + i * 20, 24 + j * 20, 20, 20, "#f8dcc0", "#aaa", sw=.6)
    s.raw(f'<polygon points="40,50 92,60 50,82" fill="{G[1]}" fill-opacity=".55" stroke="{G[1]}"/>'); s.rect(40, 50, 52, 32, "none", RED, dash="2 2"); s.text(76, 140, "the bounding box selects", 6.8, "#555", "middle"); s.text(76, 149, "the tiles: 6 list entries", 6.8, "#555", "middle")
    s.box(170, 24, 92, 104, "", (), "mem"); s.text(216, 36, "per tile (300)", 7.6, COL["mem"][2], "middle", 700)
    for k, (t, b) in enumerate((("used", "1 bit"), ("head", "15 bit"), ("tail", "15 bit"))): s.rect(180, 44 + k * 26, 72, 20, "#fff", "#aaa"); s.text(216, 57 + k * 26, f"{t}: {b}", 7, INK, "middle")
    s.text(440, 16, "list memory: 32 768 entries {triangle, next}", 7.6, INK, "middle", 700)
    for k, (t, x) in enumerate((("#12", 300), ("#57", 380), ("#58", 460), ("#301", 540))):
        s.rect(x, 40, 28, 20, "#fff4dc", COL["mem"][1]); s.rect(x + 28, 40, 14, 20, "#fff", COL["mem"][1]); s.text(x + 14, 53, t, 7, INK, "middle")
        if k: s.arrow([(x - 45, 50), (x, 50)])
    s.arrow([(252, 80), (280, 80), (280, 50), (300, 50)], RED, label="head", at=(268, 76), size=6.4); s.arrow([(252, 106), (561, 106), (561, 60)], RED, label="tail: end of the list", at=(400, 102), size=6.4)
    s.box(300, 134, 282, 30, "triangle memory: 8 192 records of 466 bits", (), "mem", 8); s.arrow([(314, 60), (314, 134)], "#888", dash="2 2"); s.arrow([(394, 60), (394, 134)], "#888", dash="2 2"); s.arrow([(474, 60), (474, 134)], "#888", dash="2 2")
    for i, (t, b, w) in enumerate((("IDLE", "take record", 70), ("CHECK", "room? store it", 80), ("LOOK", "read tail of the tile", 98), ("LINK", "append, next tile", 90))):
        x = (16, 110, 214, 336)[i]; s.box(x, 180, w, 32, t, [b], "gpu", 7.8, 6.2)
        if i: s.arrow([((86, 190, 312)[i - 1], 196), (x, 196)], G[1])
    s.arrow([(380, 180), (380, 172), (262, 172), (262, 180)], G[1], label="next tile", at=(321, 169.5), size=6.2); s.text(436, 192, "a triangle that does not fit completely", 6.8, "#555"); s.text(436, 202, "is dropped and counted (DROPPED)", 6.8, "#555")
    s.save(p)


def heat(p, root):
    t = [list(map(int, l.split())) for l in open(f"{root}/build/parts/tiles.txt")]
    s = Svg(600, 262, None); m = max(max(r) for r in t); c = 21.4; X0, Y0 = 8, 6
    for j, r in enumerate(t):
        for i, v in enumerate(r):
            q = (v / m) ** .6
            col = "#%02x%02x%02x" % tuple(int(a + (b - a) * q) for a, b in zip((253, 246, 240), (178, 34, 70)))
            s.rect(X0 + i * c, Y0 + j * c * .75, c, c * .75, col, "#fff", sw=.7); s.text(X0 + (i + .5) * c, Y0 + (j + .5) * c * .75 + 2.3, v, 6, "#fff" if q > .55 else "#555", "middle", font=COND)
    tot = sum(map(sum, t))
    s.text(446, 26, "list entries per tile", 8.4, INK, weight=700)
    for k, l in enumerate((f"{tot} entries in total", f"{tot / 300:.0f} per tile on average", f"{m} in the fullest tile", f"{min(min(r) for r in t)} in the emptiest", "", "the horizon and the distant city", "collect most of the triangles")): s.text(446, 42 + k * 11, l, 7.2, "#444")
    s.save(p)
    return tot, m


def raster(p):
    s = Svg(600, 250)
    s.box(12, 18, 128, 150, "tile machine", ["", "T_BANK  wait for a free bank", "T_READ  first sky level", "T_CLEAR  1 027 clocks: sky", "T_DRAW  until all is idle", "T_NEXT  hand the bank over", "T_WAIT  next tile"], "gpu", 8.8, 6.4)
    s.box(178, 18, 186, 150, "loader", ["", "L_NODE L_TRI  first list entry, record", "L_STEP  record, fetch the next ahead", "L_BOX  part of the box in this tile", "L_CALC  3 clocks: edges and planes", "at the corner", "L_TEST  can any sample be inside?", "L_GIVE  to the walker"], "bus", 8.8, 6.4)
    s.box(402, 18, 186, 150, "walker", ["", "one block of 4 samples per clock", "12 coverage tests in parallel", "", "empty block: jump 1, 4 or 8 blocks", "right of the triangle: next row", "", "stops when the pixel pipe", "still holds the same word"], "gpu", 8.8, 6.4)
    s.arrow([(140, 90), (178, 90)], G[1], label="load_go", at=(159, 86), size=6.2); s.arrow([(364, 90), (402, 90)], G[1], label="give", at=(383, 86), size=6.2)
    s.box(178, 196, 186, 34, "binner memories", ["heads, lists, triangle records"], "mem", 8, 6.6); s.arrow([(271, 196), (271, 168)]); s.box(402, 196, 186, 34, "gpu_pixel", ["address, mask, planes at the block"], "gpu", 8, 6.6); s.arrow([(495, 168), (495, 196)], G[1])
    s.box(12, 196, 128, 34, "gpu_sky", ["level to colour, 3 clocks"], "gpu", 8, 6.6); s.arrow([(76, 168), (76, 196)], G[1])
    s.save(p)


def walker(p):
    """Simulates the walking rule of gpu_raster.v on one triangle and draws the visited blocks."""
    s = Svg(600, 262, None); c, X0, Y0 = 4.0, 8, 4
    tri = [(23, 4), (60, 30), (9, 58)]
    E = []
    for k in range(3):
        (xa, ya), (xb, yb) = tri[k], tri[(k + 1) % 3]
        E.append((ya - yb, xb - xa, xa * yb - xb * ya))
    f = lambda k, i, j: E[k][0] * (i + .5) + E[k][1] * (j + .5) + E[k][2]
    s.rect(X0, Y0, 256, 256, "#fff", "#999")
    v = {"jump": 0, "empty": 0, "draw": 0}
    for j in range(4, 59):
        b, seen = 0, False
        while b < 16:
            i = b * 4; cov = [all(f(k, i + q, j) >= 0 for k in range(3)) for q in range(4)]
            A = [e[0] for e in E]
            rise = [k for k in range(3) if A[k] > 0]
            j8 = any(f(k, i + 32, j) < 0 for k in rise); j4 = any(f(k, i + 16, j) < 0 for k in rise)
            over = any(A[k] <= 0 and f(k, i, j) < 0 for k in range(3))
            if any(cov): col, n = G[1], 1; v["draw"] += 1; seen = True
            else:
                n = 8 if j8 else 4 if j4 else 1; col = "#7fa3d6" if n > 1 else "#cfcfcf"; v["jump" if n > 1 else "empty"] += 1
            s.raw(f'<rect x="{X0 + i * c + .4}" y="{num(Y0 + j * c + .4)}" width="{4 * c - .8}" height="{c - .8}" fill="{col}" fill-opacity=".8"/>')
            if not any(cov) and (seen or over): break
            b += n
    s.raw(f'<polygon points="{" ".join(f"{X0 + x * c},{Y0 + y * c}" for x, y in tri)}" fill="none" stroke="{INK}" stroke-width="1.1"/>')
    for q in range(1, 16): s.raw(f'<line x1="{X0 + q * 16}" y1="{Y0}" x2="{X0 + q * 16}" y2="{Y0 + 256}" stroke="#ddd" stroke-width=".4"/>')
    x = 290
    s.text(x, 22, "one tile: 64 x 64 samples, 16 blocks per row", 8.2, INK, weight=700)
    for k, (col, t) in enumerate(((G[1], f"{v['draw']} blocks with covered samples: sent to the pixel pipe"), ("#7fa3d6", f"{v['jump']} empty blocks that end in a jump of 4 or 8 blocks"), ("#cfcfcf", f"{v['empty']} other empty blocks"))):
        s.rect(x, 34 + k * 15, 9, 9, col, "none"); s.text(x + 14, 41.5 + k * 15, t, 7.2, "#444")
    box = 55 * 14
    s.text(x, 92, f"without the rules: {box} blocks (whole bounding box)", 7.2, "#444"); s.text(x, 103, f"with the rules: {sum(v.values())} blocks", 7.2, "#444")
    for k, l in enumerate(("Rules for an empty block, evaluated in the same clock:", "1. an edge that rises to the right (A > 0) and is still negative", "    16 samples ahead: skip 4 blocks; 32 samples ahead: skip 8", "2. an edge that does not rise and is negative: nothing follows", "    in this row, go to the next one", "3. covered samples were seen before: the row is finished,", "    because a triangle is convex")): s.text(x, 128 + k * 12, l, 7, INK if k == 0 else "#444", weight=700 if k == 0 else 400)
    s.save(p)
    return v, box


def pixel(p):
    s = Svg(600, 232)
    st = [("P1", ["interpolate", "`z = Z + k Zx", "`a = A + k Ax"], "bus"), ("P2", ["clamp to range", "decal: z + z/512", "read tile word"], "bus"), ("P3", ["depth test", "`z >= stored z", "`fog = z fogK"], "gpu"), ("P4", ["fog limit", "shade: c x a", "opacity x a"], "gpu"), ("P5", ["mix with fog", "colour"], "gpu"), ("P6", ["source x weight", "stored x weight"], "gpu"), ("P7", ["add, saturate", "write back"], "gpu")]
    for i, (t, l, c) in enumerate(st):
        x = 12 + i * 83; s.box(x, 44, 74, 66, t, l, c, 9, 6.1)
        if i: s.arrow([(x - 9, 77), (x, 77)], G[1])
    s.text(12, 22, "4 lanes, each with its own copy of the stages", 7.8, INK, weight=700); s.text(12, 34, "control, address and flags travel along in ad[1:7], fl[1:7], v[7:1]", 7, "#555")
    s.box(178, 150, 338, 34, "tile bank: 1 024 words of 4 x {depth 24, rgb 24}", ["one read port, one write port, write enable per sample"], "mem", 8, 6.6)
    s.arrow([(132, 110), (132, 167), (178, 167)], label="address", at=(136, 140), anchor="start"); s.arrow([(215, 150), (215, 110)], label="data", at=(219, 133), anchor="start"); s.arrow([(547, 110), (547, 167), (516, 167)], label="4 samples", at=(551, 140), anchor="start", size=6)
    s.box(12, 150, 96, 34, "hazard check", ["address in P1 .. P7?"], "cpu", 7.6, 6.2); s.arrow([(49, 150), (49, 110)], RED, label="wait", at=(53, 133), anchor="start")
    s.note(300, 208, "latency 7 clocks, throughput one word per clock; opaque triangles write depth, blended ones only colour")
    s.save(p)


def blend(p):
    s = Svg(600, 96, None)
    for i, (t, a, b, c) in enumerate((("0 opaque", "result = shaded colour, depth written", "shade = rgb x a", "road, city, ships"), ("1 alpha", "result = stored x (1 - o) + colour x o", "o = opacity x a", "shadows, clouds, HUD"), ("2 additive", "result = min(stored + colour x o, 255)", "o = opacity x a, fog fades to black", "jets, trails, light spill"))):
        x = 8 + i * 198; s.box(x, 8, 188, 78, "", (), ("gpu", "buf", "teal")[i]); s.text(x + 10, 24, t, 9, COL[("gpu", "buf", "teal")[i]][2], weight=700)
        s.text(x + 10, 42, a, 7.2); s.text(x + 10, 55, b, 7.2, "#555"); s.text(x + 10, 73, c, 7.2, "#777", italic=True)
    s.save(p)


def fog(p):
    K, Z = 640, lambda m: 2 ** 22 / m
    f = lambda m, k, lo: max(min(256, int(Z(m) * k) >> 16), lo) / 256 * 100
    plot(p, [("fogK = 640, fogmin = 40 (the game)", RED, [(m, f(m, K, 40)) for m in range(5, 601, 5)]), ("fogK = 320", "#7fa3d6", [(m, f(m, 320, 0)) for m in range(5, 601, 5)])], "distance in metres", "own colour, %", 140, x0=0, x1=600, y1=100, yt=5, fx=lambda v: f"{v:.0f}", fy=lambda v: f"{v:.0f}", xt=6)


def sky(p, table, horizon):
    s = Svg(600, 206)
    s.box(12, 20, 150, 118, "level at a sample", ["`l = sky0 + dx i + dy j", "", "sky0, dx, dy from the camera:", "a tilted plane that follows", "pitch, roll and zoom", "", "16.16 fixed point"], "bus", 8.4, 6.8)
    s.arrow([(162, 79), (196, 79)], BLUE, label="0 .. 63", at=(179, 75), size=6.2)
    for i, c in enumerate(table): s.raw(f'<rect x="{num(200 + i * 5.9)}" y="40" width="6" height="66" fill="#{c:06x}"/>')
    s.rect(200, 40, 377.6, 66, "none", "#555"); hx = 200 + horizon * 5.9
    s.raw(f'<line x1="{num(hx)}" y1="34" x2="{num(hx)}" y2="112" stroke="{RED}" stroke-width="1.2"/>'); s.text(hx, 30, f"horizon: level {horizon}", 7, RED, "middle"); s.text(202, 118, "0: high in the sky", 6.8, "#555"); s.text(577, 118, "63: far below the horizon", 6.8, "#555", "end")
    s.text(200, 142, "table entry l >> 16, mixed with the next entry by bits 15..8; one colour for four samples", 7, "#444"); s.text(200, 153, "written by SKYLUT (opcode 6), read by gpu_sky.v while a tile bank is cleared", 7, "#444")
    s.raw('<defs><clipPath id="c"><rect x="12" y="160" width="566" height="40"/></clipPath></defs>'); s.o.append('<g clip-path="url(#c)" transform="translate(0,0)">')
    for i in range(0, 64):
        y0 = 160 + (i - 30) * 1.7; s.raw(f'<polygon points="12,{num(y0 + 9)} 578,{num(y0 - 7)} 578,{num(y0 - 4)} 12,{num(y0 + 12)}" fill="#{table[i]:06x}"/>')
    s.o.append("</g>"); s.rect(12, 160, 566, 40, "none", "#555"); s.save(p)


def banks(p, L, end):
    """Ping-pong of the two tile banks for some tiles of picture 0, from the event list."""
    ev = [(int(l[0]), l) for l in L if l[1] in ("tile", "full") and int(l[0]) > end]
    tiles = [(t, l[2], int(l[4])) for t, l in ev if l[1] == "tile"][:9]
    s = Svg(600, 118); t0, t1 = end, tiles[7][0] + 2600; X = lambda t: 62 + (t - t0) / (t1 - t0) * 528
    for n in range(0, int((t1 - t0) / 5000) + 1): s.raw(f'<line x1="{num(X(t0 + n * 5000))}" y1="16" x2="{num(X(t0 + n * 5000))}" y2="86" stroke="#ccc" stroke-width=".6"/>'); s.text(X(t0 + n * 5000), 12, f"+{n * 5} k", 6.2, "#888", "middle")
    for b in (0, 1): s.text(56, 37 + b * 30, f"bank {b}", 7.2, INK, "end")
    prev = t0
    for t, xy, b in tiles[:8]:
        y = 24 + b * 30
        s.raw(f'<rect x="{num(X(prev))}" y="{y}" width="{num(X(prev + 1030) - X(prev))}" height="20" fill="#f9d9a8"/><rect x="{num(X(prev + 1030))}" y="{y}" width="{num(X(t) - X(prev + 1030))}" height="20" fill="{G[1]}" fill-opacity=".75"/>')
        s.text((X(prev + 1030) + X(t)) / 2, y + 13, xy, 6.6, "#fff", "middle", 700)
        off = next(u for u, l in ev if l[1] == "full" and u > t + 1 and not int(l[2]) >> b & 1)
        s.raw(f'<rect x="{num(X(t))}" y="{y}" width="{num(X(min(off, t1)) - X(t))}" height="20" fill="#7fa3d6"/>'); prev = t + 2
    x = 62
    for c, t in (("#f9d9a8", "clear with the sky"), (G[1], "draw triangles (tile x, y)"), ("#7fa3d6", "resolve: filter and write out")): s.rect(x, 96, 9, 9, c, "none"); s.text(x + 13, 104, t, 7); x += 34 + len(t) * 4
    s.text(590, 104, "clocks after END", 6.6, "#666", "end", italic=True); s.save(p)


def resolve(p):
    s = Svg(600, 200)
    s.box(12, 40, 84, 64, "tile bank", ["upper row, then", "lower row:", "2 x 4 samples"], "mem", 7.8, 6.3); s.box(122, 40, 84, 64, "average", ["2 x 2 samples", "10-bit sums", "per channel"], "gpu", 7.8, 6.3)
    s.box(232, 40, 84, 64, "dither", ["4 x 4 matrix", "+ 2d for red, blue", "+ d for green"], "gpu", 7.8, 6.3); s.box(342, 40, 104, 64, "2 row buffers", ["32 pixels each", "one is filled while", "the other is sent"], "buf", 7.8, 6.3); s.box(472, 40, 116, 64, "AXI4 write", ["bursts of 8 beats", "4 pixels per beat", "`fb + 1280 y + 2 x"], "ext", 7.8, 6.3)
    for a, b in ((96, 122), (206, 232), (316, 342), (446, 472)): s.arrow([(a, 72), (b, 72)], G[1])
    s.text(12, 24, "one pixel row of a tile: 32 clocks to read, 8 beats to write; a whole tile takes about 1 200 clocks", 7.2, "#555")
    B = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
    for j in range(4):
        for i in range(4):
            v = B[j][i]; g = 255 - v * 9; s.rect(238 + i * 18, 118 + j * 18, 18, 18, f"rgb({g},{g},{g})", "#888", sw=.5); s.text(247 + i * 18, 130 + j * 18, v, 7, INK, "middle")
    s.text(330, 140, "the matrix d is fixed to the screen, so the pattern does not crawl;", 7, "#555"); s.text(330, 151, "it hides the steps of the 5-6-5 colours in the sky gradient", 7, "#555"); s.save(p)


# ---------------------------------------------------------------- timing from traces
def timings(F, root):
    b, d, t, v = (Trace(f"{root}/build/trace/{n}.vcd") for n in ("boot", "draw", "tiles", "video"))
    hx = lambda n: (lambda x: f"{x:0{n}X}")
    def bus(T, n, a, z, valid=None, f=None, **k):
        q = T.get(n, a, z, **k); w = T.get(valid, a, z) if valid else [1] * len(q)
        return [(f or (lambda x: f"{x:X}"))(x) if y else None for x, y in zip(q, w)]
    # CPU
    a, z = 35, 56
    timing(F("t_boot"), z - a, [("clk", "clk", 0), ("mem_la_read", "bit", b.get("core.mem_la_read", a, z)), ("mem_la_addr", "bus", bus(b, "core.mem_la_addr", a, z, "core.mem_la_read", hx(3), width=20)), ("ram_q", "bus", bus(b, "cpu.ram_q", a, z, "core.mem_instr", hx(8))),
        ("mem_valid", "bit", b.get("core.mem_valid", a, z)), ("mem_ready", "bit", b.get("core.mem_ready", a, z)), ("access", "bus", [("store" if w else "fetch") if q else None for q, w in zip(b.get("core.mem_valid", a, z), b.get("core.mem_wstrb", a, z))])], a)
    a, z = 45444, 45462
    timing(F("t_fifo"), z - a, [("clk", "clk", 0), ("mem_valid", "bit", d.get("core.mem_valid", a, z)), ("mem_ready", "bit", d.get("core.mem_ready", a, z)), ("", "gap"), ("AXI", "group", 4), ("awvalid", "bit", d.get("cpu.m_awvalid", a, z)), ("awready", "bit", d.get("cpu.m_awready", a, z)), ("awaddr", "bus", bus(d, "cpu.m_awaddr", a, z, "cpu.m_awvalid", hx(8))), ("bvalid", "bit", d.get("cpu.m_bvalid", a, z)), ("", "gap"),
        ("fifo push", "bit", d.get("gpu.cmd.push", a, z)), ("q_valid", "bit", d.get("gpu.cmd.q_valid", a, z)), ("pop", "bit", d.get("gpu.cmd.pop", a, z))], a)
    a, z = 45572, 45608
    st = d.get("gpu.fetch.got", a, z)
    timing(F("t_fetch"), z - a, [("clk", "clk", 0), ("draw", "bit", d.get("gpu.draw", a, z)), ("arvalid", "bit", d.get("gpu.fetch.arvalid", a, z)), ("arready", "bit", d.get("gpu.fetch.arready", a, z)), ("araddr", "bus", bus(d, "gpu.fetch.araddr", a, z, "gpu.fetch.arvalid", hx(5))), ("rvalid", "bit", d.get("gpu.fetch.rvalid", a, z)), ("rlast", "bit", d.get("gpu.fetch.rlast", a, z)),
        ("word", "bus", ["hdr" if g == 0 and r else f"v{g - 1}" if r else None for g, r in zip(st, d.get("gpu.fetch.rvalid", a, z))]), ("vertex taken", "bit", [x & y for x, y in zip(d.get("gpu.v_valid", a, z), d.get("gpu.v_ready", a, z))])], a)
    a, z = 45593, 45629
    A, c, B = d.get("vertex.a_busy", a, z), d.get("vertex.col", a, z), d.get("vertex.bs", a, z)
    timing(F("t_vertex"), z - a, [("clk", "clk", 0), ("vertex taken", "bit", [x & y for x, y in zip(d.get("gpu.v_valid", a, z), d.get("gpu.v_ready", a, z))]), ("stage A", "bus", [("c0", "c1", "c2", "waits")[q] if x else None for x, q in zip(A, c)]), ("stage B", "bus", [("idle", "oc", "project")[q] for q in B], {"idle": "#fff"}), ("x, y divider", "bit", d.get("vertex.project.dx.busy", a, z)), ("z divider", "bit", d.get("vertex.project.dz.busy", a, z)), ("done", "bit", d.get("vertex.p_done", a, z)), ("store", "bit", d.get("vertex.we", a, z))], a)
    a, z = 48664, 48726
    PS = ["IDLE", "R1", "R2", "R3", "R4", "SEND"]; SS = ["IDLE", "DIFF", "MUL", "AREA", "CULL", "NUM", "WAIT: 34-bit dividers", "PZ", "PZ2", "PA", "PA2", "OUT"]; BS = ["idle", "check", "look", "link"]
    timing(F("t_setup"), z - a, [("primitive", "bus", [PS[q] for q in d.get("gpu.prims.st", a, z)], {"IDLE": "#fff"}), ("setup", "bus", [SS[q] for q in d.get("gpu.setup.st", a, z)], {"IDLE": "#fff"}), ("edge step", "bus", [str(q) if q < 6 else None for q in d.get("gpu.setup.e", a, z)]), ("record valid", "bit", d.get("gpu.setup.o_valid", a, z)), ("binner", "bus", [BS[q] for q in d.get("gpu.binner.st", a, z)], {"idle": "#fff"})], a)
    # raster
    a, z = 1580502, 1580534
    LS = ["idle", "NODE", "TRI", "BOX", "CALC", "TEST", "GIVE", "STEP"]
    w = t.get("raster.walking", a, z); pm = t.get("raster.p_mask", a, z); jm = t.get("raster.jump", a, z)
    timing(F("t_raster"), z - a, [("clk", "clk", 0), ("loader", "bus", [LS[q] for q in t.get("raster.ls", a, z)]), ("give", "bit", t.get("raster.give", a, z)), ("", "gap"), ("walker", "group", 5), ("row", "bus", [str(q) if x else None for q, x in zip(t.get("raster.wy", a, z), w)]), ("block", "bus", [str(q) if x else None for q, x in zip(t.get("raster.wx", a, z), w)]),
        ("mask", "bus", [f"{q:04b}" if x and q else "0" if x else None for q, x in zip(pm, w)], {"0": "#fff"}), ("jump", "bus", [("1", "4", "8")[q] if x and not m else None for q, x, m in zip(jm, w, pm)], {"1": "#fff"}), ("to pixel pipe", "bit", t.get("raster.p_valid", a, z))], lambda i: f"{(a + i) % 10000}")
    a = next(1580542 + i for i, x in enumerate(t.get("raster.p_valid", 1580542, 1581000)) if x) - 1; z = a + 18
    rows = [("clk", "clk", 0), ("p_valid", "bit", t.get("raster.p_valid", a, z)), ("address", "bus", bus(t, "raster.p_addr", a, z, "raster.p_valid", str))]
    vv = t.get("gpu.pixel.v", a, z)
    for k in range(1, 8): rows.append((f"P{k}", "bit", [x >> (k - 1) & 1 for x in vv]))
    rows.append(("write enable", "bit", [1 if x else 0 for x in t.get("gpu.pixel.we_c", a, z)]))
    timing(F("t_pixel"), z - a, rows, lambda i: f"{(a + i) % 10000}")
    a, z = 1587512, 1587586
    lf = t.get("resolve.line_full", a, z)
    timing(F("t_resolve"), z - a, [("tile_done", "bit", t.get("resolve.tile_done", a, z)), ("bank_full", "bus", [f"{q:02b}" for q in t.get("resolve.bank_full", a, z)], {"00": "#fff"}), ("reading row", "bus", [str(r) if x else None for r, x in zip(t.get("resolve.row", a, z), t.get("resolve.reading", a, z))]), ("row buffers", "bus", [f"{q:02b}" for q in lf], {"00": "#fff"}), ("awvalid", "bit", t.get("resolve.awvalid", a, z)), ("awready", "bit", t.get("resolve.awready", a, z)), ("wvalid", "bit", t.get("resolve.wvalid", a, z)), ("wready", "bit", t.get("resolve.wready", a, z)), ("bvalid", "bit", t.get("resolve.bvalid", a, z))], lambda i: f"{(a + i) % 10000}", step=5)
    # video: one line, 8 clocks per column
    lg = v.get("video.line_go", v.first, v.first + len(v.samples)); s0 = v.first + lg.index(1) - 8; N, Q = 52, 8
    def coarse(n, any_=True):
        q = v.get(n, s0, s0 + N * Q); return [int(max(q[i * Q:(i + 1) * Q])) if any_ else q[i * Q] for i in range(N)]
    rb = v.get("video.m_rvalid", s0, min(s0 + 3000, v.first + len(v.samples))); end = max(i for i, x in enumerate(rb) if x)
    timing(F("t_line"), N, [("line_go", "bit", coarse("video.line_go")), ("fetching", "bit", coarse("video.fetching")), ("burst", "bus", [str(q) if f else None for q, f in zip(coarse("video.burst", False), coarse("video.fetching", False))]), ("video arvalid", "bit", coarse("video.m_arvalid")), ("video data", "bit", coarse("video.m_rvalid"))], lambda i: f"+{i * Q}", step=4)
    return s0, "last beat after", end


def build(F, root):
    import json, re, sys
    pipeline(F("pipeline")); states(F("cmd_states")); words(F); fetch(F("fetch")); vertex(F("vertex")); divider(F("divider")); primitive(F("primitive")); clipping(F("clipping")); setup(F("setup")); binner(F("binner"))
    print("heat", heat(F("heat"), root)); raster(F("raster")); print("walker", walker(F("walker"))); pixel(F("pixel")); blend(F("blend")); fog(F("fog")); resolve(F("resolve"))
    sys.path.insert(0, root + "/tools"); import palette
    sky(F("sky"), palette.sky_table(), palette.HORIZON)
    L = [l.split() for l in open(f"{root}/build/trace/events.txt")]; end = next(int(l[0]) for l in L if l[1] == "end"); banks(F("banks"), L, end)
    print("line_go at", timings(F, root))
