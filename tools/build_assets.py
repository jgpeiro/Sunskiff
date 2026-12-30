#!/usr/bin/env python3
"""
build_assets.py - builds all 3D assets and exports them for hardware and firmware.

Outputs (in assets/ and sw/game/):
  assets.hex     64-bit words for $readmemh (external memory image in Verilog)
  assets.bin     the same image for the PC / web build
  assets.h       mesh addresses, sizes, material numbers
  assets_data.c  materials, sky table, circuit nodes, scenery placement, HUD font
  world.obj/mtl  the whole world for viewing in any 3D program
"""
import os, sys
import numpy as np
import models as mo
import palette as pal
from circuit import Circuit, STEP, CHUNK
from meshlib import V, unit, GLYPHS

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
M = pal.materials()
track = Circuit()
N = track.n

# ---- scenery placement ----------------------------------------------------
inst = []           # (mesh name, position, yaw, scale, far limit)
yaw_of = lambda i: np.arctan2(track.tan[i % N][0], track.tan[i % N][2])


def on_track(name, i, x=0, h=0, turn=0.0, far=420, scale=1.0):
    inst.append((name, track.at(i, x, h), yaw_of(i) + turn, scale, far))


GATE = 6
on_track("start_gate", GATE, far=600)
for i in (44, 47, 50, 53, 118, 121, 124, 206, 210, 214, 305, 308):
    on_track("rib", i, far=480)
for i, s in ((10, 1), (16, 1), (28, -1), (225, 1), (330, -1)):
    on_track("grandroof", i, s * 19, 2.0, 0 if s > 0 else np.pi, far=420)
    for half in (-11, 11):                                   # two crowd halves below one roof
        on_track("grandstand", i, s * 19, 2.0, 0 if s > 0 else np.pi, far=300)
        n, q, *rest = inst.pop()
        inst.append((n, q + track.tan[i] * half, *rest))
for k, i in enumerate((3, 22, 36, 62, 74, 98, 112, 136, 158, 190, 200, 238, 256, 272, 318, 344)):
    s = 1 if track.curv[i] < 0 else -1
    if i in (22, 3): s = -1
    on_track(f"billboard{k % 4}", i, s * 25, 0, s * .45, far=460)
for i in list(range(1, 30, 4)) + [66, 69, 72, 140, 143, 146, 242, 245, 248, 334, 338, 342]:
    for s in (-1, 1):
        on_track("pennant", i, s * 16.6, 0, 0 if s > 0 else np.pi, far=300)
for i in range(0, N, 9):
    p = track.at(i)
    others = [j for j in range(N) if min((j - i) % N, (i - j) % N) > 12 and np.hypot(*(track.pos[j] - p)[[0, 2]]) < 24 and track.pos[j][1] < p[1]]
    if not others:
        on_track("pillar", i, far=420)

rng = np.random.default_rng(21)
SIZES = {"tower_twist": 28, "tower_sail": 26, "tower_steps": 33, "tower_discs": 25, "tower_needles": 25, "houses": 47}
placed = []


def try_place(name, p, sc):
    r = SIZES[name] * sc
    if track.clearance(p) < r + 21: return False
    if any(np.hypot(p[0] - q[0], p[2] - q[2]) < r + qr + 4 for q, qr in placed): return False
    placed.append((p, r))
    inst.append((name, V(p[0], 0, p[2]), rng.uniform(0, 6.28), sc, 280 if name == "houses" else 520))
    return True


names = list(SIZES)
for i in range(0, N, 7):                                     # avenue close to the road
    for s in (-1, 1):
        for d in (62, 82, 110):
            n = names[rng.integers(len(names))]
            if try_place(n, track.at(i, s * d) * V(1, 0, 1), rng.uniform(.75, 1.25)): break
for _ in range(1500):
    if len(placed) >= 88: break
    try_place(names[rng.integers(6)], V(rng.uniform(-680, 600), 0, rng.uniform(-520, 640)), rng.uniform(.8, 1.35))
for p in ((90, 95, 300), (-90, 80, 330), (260, 110, 250), (-260, 85, 60), (-350, 100, -230), (150, 90, -120), (40, 120, 560)):
    inst.append(("airship", V(*p), rng.uniform(0, 6), 1.0, 600))

shadows = [(4, 0, .5, .3), (17, -.2, 1.0, .1), (15, 0, .8, .1)] + [(i, .1, .5, .5) for i in (44, 47, 50, 53, 118, 121, 124, 206, 210, 214, 305, 308)]
shadows += [(i, 0, float(rng.uniform(.5, 1.0)), float(rng.uniform(-.6, .8))) for i in range(24, N, 11)]

# ---- meshes -----------------------------------------------------------------
near, far = track.chunks(M, shadows)
hmap, map_mid, map_k = mo.hud_map(M, track)
meshes = [mo.skiff(), mo.skiff_shadow(), mo.jet(), mo.spark(), mo.tower_twist(M), mo.tower_sail(M), mo.tower_steps(M),
          mo.tower_discs(M), mo.tower_needles(M), mo.houses(M), mo.airship(M), mo.start_gate(M), mo.rib(M), mo.grandstand(M),
          mo.grandroof(M), *[mo.billboard(M, k) for k in range(4)], mo.pennant(M), mo.pillar(M), mo.sky(M), mo.clouds(M), mo.sea(M), mo.skyline(M),
          mo.hud_quad(0), mo.hud_arc(M), hmap, mo.hud_marker(0), mo.streaks(M),
          *[mo.hud_glyph(c, 0) for c in GLYPHS], *near, *far]
image, addr = [], {}
for m in meshes:
    addr[m.name] = len(image) * 8
    image += m.words()
index = {m.name: k for k, m in enumerate(meshes)}

# ---- files --------------------------------------------------------------------
os.makedirs(f"{ROOT}/assets", exist_ok=True)
with open(f"{ROOT}/assets/assets.hex", "w") as f:
    f.write("\n".join(f"{w:016x}" for w in image) + "\n")
np.array(image, dtype="<u8").tofile(f"{ROOT}/assets/assets.bin")

fx = lambda v, b=16: int(round(float(v) * (1 << b)))
with open(f"{ROOT}/sw/game/assets.h", "w") as f:
    p = lambda *a: print(*a, file=f)
    p("/* assets.h - generated by tools/build_assets.py, do not edit. */")
    p("#ifndef ASSETS_H\n#define ASSETS_H\n#include <stdint.h>\n")
    p("typedef struct { uint32_t addr; uint16_t radius; uint16_t scale; } mesh_info_t;   /* radius in m, scale in units per m */")
    p("typedef struct { uint32_t rgba; uint32_t flags; } material_t;")
    p("typedef struct { int32_t pos[3]; int16_t tan[3], right[3], up[3]; int16_t line; int32_t curv; } node_t; /* 16.16 m, 2.14, line 8.8 m, curv 1/m 0.24 */")
    p("typedef struct { int32_t pos[3]; int16_t sin, cos, scale; uint8_t mesh; uint8_t node; int16_t far; } instance_t; /* 2.14 */\n")
    p(f"#define TRACK_NODES {N}\n#define TRACK_CHUNK {CHUNK}\n#define TRACK_STEP {fx(track.step)}   /* 16.16 m */")
    p(f"#define TRACK_GATE {GATE}\n#define INSTANCES {len(inst)}\n#define MESHES {len(meshes)}\n#define SKY_HORIZON {pal.HORIZON}")
    p(f"#define FOG_RGB 0x{pal.FOG:06X}\n#define AMBIENT_RGB 0x{pal.AMBIENT:06X}\n#define SUN_RGB 0x{pal.SUN:06X}")
    s = unit(pal.SUN_DIR)
    p("#define SUN_X (%d)\n#define SUN_Y (%d)\n#define SUN_Z (%d)" % tuple(fx(c, 14) for c in s))
    p(f"#define MAP_X {fx(map_mid[0])}\n#define MAP_Z {fx(map_mid[2])}\n#define MAP_K {fx(map_k)}")
    p(f"#define BOOSTS {len(track.boost)}\n#define ASSET_BYTES {len(image) * 8}\n")
    p("enum {")
    for m in meshes[:meshes.index(near[0])]:
        if not m.name.startswith("glyph"): p(f"    MESH_{m.name.upper()} = {index[m.name]},")
    p(f"    MESH_GLYPHS = {index[f'glyph_{ord(GLYPHS[0]):02x}']},\n    MESH_ROAD = {index['road0']},\n    MESH_ROADFAR = {index['roadfar0']}\n}};\n")
    p("enum {")
    for n, i in M.names.items():
        if i >= 96: p(f"    MAT_{n.upper()} = {i},")
    p("};\n")
    p("extern const mesh_info_t mesh_info[MESHES];\nextern const material_t materials[256];\nextern const uint32_t sky_table[64];")
    p("extern const node_t track_node[TRACK_NODES];\nextern const instance_t instances[INSTANCES];")
    p("extern const int16_t boost_pads[BOOSTS][2];      /* node, lateral offset in m */\nextern const int8_t glyph_of[96];                /* ASCII 32.. -> glyph or -1 */\n#endif")

with open(f"{ROOT}/sw/game/assets_data.c", "w") as f:
    p = lambda *a: print(*a, file=f)
    p("/* assets_data.c - generated by tools/build_assets.py, do not edit. */\n#include \"assets.h\"\n")
    p("const mesh_info_t mesh_info[MESHES] = {")
    for m in meshes: p(f"    {{0x{addr[m.name]:06x}, {int(np.ceil(m.radius()))}, {int(m.scale)}}},   /* {m.name} */")
    p("};\nconst material_t materials[256] = {")
    for rgb, a, fl in M.table: p(f"    {{0x{a:02x}{rgb:06x}, {fl}}},")
    p("};\nconst uint32_t sky_table[64] = {\n    " + ", ".join(f"0x{c:06x}" for c in pal.sky_table()) + "\n};")
    p("const node_t track_node[TRACK_NODES] = {")
    tr = lambda v: "{" + ",".join(str(fx(c, 14)) for c in v) + "}"
    for i in range(N):
        p(f"    {{{{{','.join(str(fx(c)) for c in track.pos[i])}}}, {tr(track.tan[i])}, {tr(track.right[i])}, {tr(track.up[i])}, {fx(track.line[i], 8)}, {fx(track.curv[i], 24)}}},")
    p("};\nconst instance_t instances[INSTANCES] = {")
    for n, q, y, s, fr in inst:
        p(f"    {{{{{','.join(str(fx(c)) for c in q)}}}, {fx(np.sin(y), 14)}, {fx(np.cos(y), 14)}, {fx(s, 14)}, {index[n]}, 0, {fr}}},")
    p("};\nconst int16_t boost_pads[BOOSTS][2] = {" + ", ".join(f"{{{i // CHUNK * CHUNK}, {o}}}" for i, o in track.boost) + "};")
    p("const int8_t glyph_of[96] = {" + ", ".join(str(GLYPHS.find(chr(c))) for c in range(32, 128)) + "};")


def export_obj():
    """Whole world as Wavefront OBJ (right-handed: z is negated)."""
    by = {m.name: m for m in meshes}
    todo = [(by[f"road{c}"], track.at(c * CHUNK + CHUNK // 2), 0, 1) for c in range(N // CHUNK)]
    todo += [(by[n], q, y, s) for n, q, y, s, _ in inst] + [(by["skiff"], track.at(2, 0, 1), yaw_of(2), 1)]
    used, vb = set(), 1
    with open(f"{ROOT}/assets/world.obj", "w") as f:
        print("mtllib world.mtl", file=f)
        for m, q, y, s in todo:
            c, k = np.cos(y), np.sin(y)
            print(f"o {m.name}", file=f)
            for v in m.verts:
                x, h, z = (t / m.scale * s for t in v[:3])
                print(f"v {q[0] + x * c + z * k:.3f} {q[1] + h:.3f} {-(q[2] - x * k + z * c):.3f}", file=f)
            cur = None
            for a, b, d, mt, _ in m.tris:
                if mt != cur: print(f"usemtl m{mt}", file=f); cur = mt; used.add(mt)
                print(f"f {vb + a} {vb + d} {vb + b}", file=f)
            vb += len(m.verts)
    with open(f"{ROOT}/assets/world.mtl", "w") as f:
        for i in sorted(used):
            c = M.table[i][0]
            print(f"newmtl m{i}\nKd {(c >> 16) / 255:.3f} {(c >> 8 & 255) / 255:.3f} {(c & 255) / 255:.3f}\nd {M.table[i][1] / 255:.2f}", file=f)


export_obj()
tot = sum(len(m.tris) for m in meshes)
print(f"{len(meshes)} meshes, {tot} triangles, {len(image) * 8 // 1024} KB, {N} nodes, {len(inst)} instances, {len(placed)} buildings")
if "-v" in sys.argv:
    for m in meshes[:30]: print(f"  {m.name:14s} v{len(m.verts):4d} t{len(m.tris):4d} r{m.radius():.0f}")
