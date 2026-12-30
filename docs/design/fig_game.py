"""fig_game.py - figures of chapters 8 to 12: assets, circuit, game, verification, FPGA. Charts use measured data."""
import json, math, re, sys
from svglib import *


def circuit(p, T):
    s = Svg(600, 330)
    lo, hi = T.pos.min(0), T.pos.max(0); k = 286 / (hi[2] - lo[2]) / .8; X = lambda q: 26 + (q[0] - lo[0]) * k * .8; Y = lambda q: 308 - (q[2] - lo[2]) * k * .8
    P = [T.pos[i] for i in range(T.n)] + [T.pos[0]]
    order = sorted(range(T.n), key=lambda i: P[i][1])
    for i in order:
        a, b = P[i], P[i + 1]; q = (a[1] - lo[1]) / (hi[1] - lo[1]); col = "#%02x%02x%02x" % tuple(int(u + (v - u) * q) for u, v in zip((120, 148, 190), (201, 79, 97)))
        s.raw(f'<line x1="{num(X(a))}" y1="{num(Y(a))}" x2="{num(X(b))}" y2="{num(Y(b))}" stroke="#fff" stroke-width="12"/><line x1="{num(X(a))}" y1="{num(Y(a))}" x2="{num(X(b))}" y2="{num(Y(b))}" stroke="{col}" stroke-width="9.4" stroke-linecap="round"/>')
    line = " ".join(f"{num(X(T.at(i, T.line[i])))},{num(Y(T.at(i, T.line[i])))}" for i in range(T.n))
    s.raw(f'<polyline points="{line}" fill="none" stroke="#fff" stroke-width=".9" stroke-dasharray="3 2"/>')
    g = T.at(6, -26), T.at(6, 26); s.raw(f'<line x1="{num(X(g[0]))}" y1="{num(Y(g[0]))}" x2="{num(X(g[1]))}" y2="{num(Y(g[1]))}" stroke="{INK}" stroke-width="2"/>'); s.text(X(g[1]) + 6, Y(g[1]) + 3, "start gate", 7.4, INK, weight=700)
    for n, (i, o) in enumerate(T.boost):
        q = T.at(i, o); s.raw(f'<path d="M{num(X(q))},{num(Y(q) - 4.5)} l4.5,4.5 -4.5,4.5 -4.5,-4.5z" fill="#4fd0a5" stroke="#14604a" stroke-width=".7"/>'); r = T.at(i, 46 if n not in (2, 3) else -50); s.text(X(r), Y(r) + 2, f"B{n + 1}", 7, "#14604a", "middle", 700)
    a = T.at(16, 40); s.arrow([(X(a) + 30, Y(a) - 34), (X(P[16]) + 6, Y(P[16]) - 3)], INK); s.text(X(a) + 12, Y(a) - 38, "overpass: 23 m apart", 7, INK)
    d = [T.at(i, 34 if i < 40 else -34) for i in (24, 30)]; s.arrow([(X(d[0]), Y(d[0])), (X(d[1]), Y(d[1]))], INK, sw=1.4)
    x = 448
    for j, (t, v) in enumerate((("length", f"{T.n * T.step:.0f} m"), ("nodes", f"{T.n}, every {T.step:.2f} m"), ("road width", "26 m between the barriers"), ("height", f"{lo[1]:.0f} .. {hi[1]:.0f} m"), ("tightest bend", f"radius {1 / abs(T.curv).max():.0f} m"), ("steepest banking", f"{math.degrees(math.asin(abs(T.right[:, 1]).max())):.0f} degrees"), ("road meshes", f"{T.n // 4} detailed, {T.n // 4} simple"))):
        s.text(x, 26 + j * 13, t, 7.2, RED, weight=700); s.text(x + 66, 26 + j * 13, v, 7.2)
    for j, (c, t) in enumerate((("#7894be", "low road"), ("#c94f61", "high road"))): s.rect(x, 126 + j * 13, 16, 5, c, "none"); s.text(x + 22, 131.5 + j * 13, t, 7)
    s.raw(f'<line x1="{x}" y1="155" x2="{x + 16}" y2="155" stroke="#888" stroke-dasharray="3 2"/>'); s.text(x + 22, 157.5, "racing line (white, dashed)", 7)
    s.raw(f'<path d="M{x + 8},163 l4.5,4.5 -4.5,4.5 -4.5,-4.5z" fill="#4fd0a5" stroke="#14604a" stroke-width=".7"/>'); s.text(x + 22, 170, "boost plate", 7)
    a = 120 / 1; s.raw(f'<path d="M{x},196 v4 h{num(200 * k * .8)} v-4" fill="none" stroke="{INK}"/>'); s.text(x + 100 * k * .8, 193, "200 m", 7, INK, "middle"); s.save(p)


def profile(p, T):
    L = [(((i - 6) % T.n) * T.step, T.pos[i][1]) for i in range(T.n)]; L.sort()
    marks = [(((i - 6) % T.n) * T.step, ((i - 6) % T.n) * T.step + 14, f"B{n + 1}") for n, (i, _) in enumerate(T.boost)]
    plot(p, [("height of the road, m", RED, L), ("banking, degrees (up = leans into a right bend)", "#4a78b8", sorted((((i - 6) % T.n) * T.step, -math.degrees(math.asin(T.right[i][1]))) for i in range(T.n)))], "distance from the start gate, m", "", 158, x0=0, x1=3000, y0=-20, y1=40, yt=6, xt=10, fx=lambda v: f"{v:.0f}", fy=lambda v: f"{v:.0f}", marks=marks)


def speed(p, D, T):
    R = [d for d in D if d[1] == 2 and d[7] == 2]
    plot(p, [("speed, m/s", RED, [(d[2], d[4]) for d in R]), ("bend x 4 000, 1/m (right > 0)", "#9a9a9a", [(d[2], d[6] * 4000) for d in R])], "distance in lap 2, m", "", 150, x0=0, x1=3000, y0=-40, y1=160, yt=5, xt=10, fx=lambda v: f"{v:.0f}", fy=lambda v: f"{v:.0f}", marks=[(((i - 6) % T.n) * T.step, ((i - 6) % T.n) * T.step + 14, f"B{n + 1}") for n, (i, _) in enumerate(T.boost)])


def lane(p, D, T):
    R = [d for d in D if d[1] == 2 and d[7] == 2]
    plot(p, [("test driver, lateral position, m", RED, [(d[2], d[3]) for d in R]), ("exported racing line, m", "#4a78b8", sorted((((i - 6) % T.n) * T.step, T.line[i]) for i in range(T.n)))], "distance in lap 2, m", "", 130, x0=0, x1=3000, y0=-12, y1=12, yt=4, xt=10, fx=lambda v: f"{v:.0f}", fy=lambda v: f"{v:.0f}", hline=(11, "barrier contact at 11 m"))


def triangles(p, D):
    R = D[60:]
    plot(p, [("triangles sent", "#b9b9b9", [(d[0], d[11]) for d in R[::4]]), ("tile list entries", "#4a78b8", [(d[0], d[13]) for d in R[::4]]), ("triangles stored", RED, [(d[0], d[12]) for d in R[::4]])], "picture number", "", 160, x0=0, x1=2700, y1=20000, yt=5, xt=9, fx=lambda v: f"{v:.0f}", fy=lambda v: f"{v / 1000:.0f} k", hline=(8192, "triangle store: 8 192"))


def clocks_chart(p, log):
    R = [(int(m[1]), int(m[2]) / 1e6, int(m[3]) / 1e6) for m in re.finditer(r"picture +(\d+).*CPU (\d+), all (\d+)", open(log).read())]
    plot(p, [("until the picture is finished", RED, [(a, c) for a, b, c in R]), ("CPU: picture and next game step", "#4a78b8", [(a, b) for a, b, c in R])], "picture number", "million clocks", 146, x0=0, x1=520, y1=4, yt=4, xt=8, fx=lambda v: f"{v:.0f}", fy=lambda v: f"{v:.0f}", hline=(3.36, "budget 3.36 M: two VGA frames"))


def area(p, A):
    I = [("gpu_setup", "gpu_setup"), ("gpu_primitive", "gpu_primitive"), ("gpu_raster + sky", "gpu_raster"), ("CPU subsystem", "cpu_subsystem"), ("gpu_pixel", "gpu_pixel"), ("gpu_binner", "gpu_binner"), ("gpu_vertex", "gpu_vertex"), ("system registers", "sys_regs"), ("gpu_resolve", "gpu_resolve"), ("gpu_mesh_fetch", "gpu_mesh_fetch"), ("arbiter + buses", None), ("video output", "video_out"), ("gpu_cmd", "gpu_cmd")]
    own = {k: v for k, v in A.items()}
    own[None] = {q: A["axi_arbiter"][q] + A["axil_interconnect"][q] + A["axil_to_axi"][q] for q in A["axi_arbiter"]}
    s = Svg(600, 20 + 17 * len(I) + 18); m = max(own[k]["lut"] for _, k in I)
    for t, x in (("LUT", 116), ("flip-flops", 382), ("DSP", 486), ("block RAM", 545)): s.text(x, 12, t, 7.2, INK, "start" if x < 380 else "middle", 700)
    for i, (n, k) in enumerate(I):
        y = 19 + i * 17; v = own[k]; c = G if n.startswith("gpu") else B if "CPU" in n else O; s.text(110, y + 9.5, n, 7.2, INK, "end")
        s.raw(f'<rect x="116" y="{y + 1}" width="{num(210 * v["lut"] / m)}" height="11" fill="{c}"/>'); s.text(120 + 210 * v["lut"] / m, y + 9.5, v["lut"], 7, "#444")
        s.text(382, y + 9.5, v["ff"], 7, "#444", "middle"); s.text(486, y + 9.5, v["dsp"], 7, "#444", "middle"); s.text(545, y + 9.5, num(v["b36"] + v["b18"] / 2), 7, "#444", "middle")
    s.note(300, 20 + 17 * len(I) + 11, "Yosys, synth_xilinx, hierarchy kept, before place and route; block RAMs of 36 kbit"); s.save(p)


G, B, O = "#dc8b40", "#c4506f", "#6f90c4"


def firmware_map(p):
    s = Svg(600, 82, None)
    parts = [("code", "18.3 KB", 0, .22, "cpu"), ("tables: circuit, scenery, materials, sky", "22.2 KB", .22, .52, "mem"), (".bss", "2.1 KB", .52, .60, "buf"), ("free", "84 KB", .60, .88, "plain"), ("stack", "from 0x2_0000 down", .88, 1, "io")]
    for t, n, a, b, c in parts: s.box(10 + 580 * a, 22, 580 * (b - a), 34, t, [n], c, 7.4, 6.2)
    s.text(10, 17, "0x0000_0000", 6.4, font=MONO); s.text(590, 17, "0x0001_FFFF", 6.4, INK, "end", font=MONO); s.note(300, 72, "not to scale; sizes from firmware.elf"); s.save(p)


def asset_flow(p):
    s = Svg(600, 232)
    for i, (t, l, c) in enumerate((("palette.py", ["colours, materials,", "sky table, light"], "gpu"), ("circuit.py", ["spline, banking,", "racing line, road"], "gpu"), ("models.py", ["skiff, city, props,", "sky, HUD parts"], "gpu"), ("meshlib.py", ["loft, box, quad, fan,", "vector font"], "bus"))): s.box(12, 14 + i * 52, 112, 42, t, l, c, 8, 6.4); s.arrow([(124, 35 + i * 52), (152, 35 + i * 52)], G)
    s.box(152, 14, 116, 198, "build_assets.py", ["", "places 88 buildings,", "ribs, stands, boards,", "flags and pillars", "", "checks: 256 vertices,", "16-bit range", "", "253 meshes", "21 344 triangles"], "cpu", 9, 6.8)
    for i, (t, l, c, u) in enumerate((("assets.hex", "memory image for $readmemh", "mem", "simulation, FPGA"), ("assets.bin", "the same image", "mem", "PC and browser version"), ("assets.h, assets_data.c", "addresses, tables", "bus", "firmware"), ("world.obj, world.mtl", "whole world", "ext", "any 3D program"))):
        s.box(312, 14 + i * 52, 140, 42, t, [l], c, 8, 6.6); s.arrow([(268, 35 + i * 52), (312, 35 + i * 52)], BLUE); s.arrow([(452, 35 + i * 52), (482, 35 + i * 52)]); s.text(488, 37.5 + i * 52, u, 7.2, "#444")
    s.save(p)


def road_section(p):
    s = Svg(600, 172); X = lambda m: 300 + m * 16; Y = lambda m: 96 - m * 16
    pts = [(-13, 0), (-13.7, .75), (-13.9, 1.05), (-14.7, 2.5), (-15.6, 2.4), (-14.6, -1.8), (14.6, -1.8), (15.6, 2.4), (14.7, 2.5), (13.9, 1.05), (13.7, .75), (13, 0)]
    s.raw(f'<polygon points="{" ".join(f"{num(X(a))},{num(Y(b))}" for a, b in pts)}" fill="#cfc3cb" stroke="#6b5870"/>')
    for a, b, c in ((-13, -7.5, "#5C5366"), (-7.5, -2.2, "#4A4256"), (-2.2, 3.4, "#6E6272"), (3.4, 8.4, "#5C5366"), (8.4, 13, "#3C3548")): s.raw(f'<line x1="{X(a)}" y1="{Y(0)}" x2="{X(b)}" y2="{Y(0)}" stroke="{c}" stroke-width="4"/>')
    for q, c in ((-1, "#FFC060"), (1, "#5fd9b0")): s.raw(f'<line x1="{num(X(q * 13.7))}" y1="{num(Y(.75))}" x2="{num(X(q * 13.9))}" y2="{num(Y(1.05))}" stroke="{c}" stroke-width="5"/>')
    s.arrow([(X(0), Y(0)), (X(0), Y(3.6))], RED); s.text(X(0) + 4, Y(3.3), "up", 7.4, RED); s.arrow([(X(0), Y(0)), (X(3.6), Y(0))], RED); s.text(X(3.7), Y(0) - 5, "right (x > 0)", 7.4, RED)
    s.text(X(-13.2), Y(3.4), "barrier with light strip: amber left", 6.8, "#555"); s.text(X(13.2), Y(3.4), "mint right", 6.8, "#555", "end"); s.text(X(0), Y(-2.9), "deck, visible from below at the overpass", 6.8, "#555", "middle")
    s.raw(f'<path d="M{X(-13)},{Y(-3.4)} h{26 * 16}" stroke="{INK}" stroke-width=".8"/>'); s.text(X(0), Y(-3.4) - 3 + 12, "26 m: five strips of road, patches in five greys", 7, INK, "middle")
    s.save(p)


def layers(p):
    s = Svg(600, 214)
    s.zone(10, 8, 440, 132, "sw/game: the game, no hardware access", "cpu")
    for t, l, x, y, w in (("game.c", "states, frame loop", 20, 26, 90), ("race.c", "physics, pilots, laps", 120, 26, 96), ("track.c", "circuit queries", 226, 26, 84), ("camera.c", "chase, orbit", 320, 26, 76), ("scene.c", "what is visible", 20, 78, 90), ("hud.c", "vector display", 120, 78, 96), ("gfx.c", "matrices, commands", 226, 78, 104), ("fixmath.c", "16.16, sine, root", 340, 78, 100)): s.box(x, y, w, 40, t, [l], "cpu" if y < 50 else "gpu" if t != "fixmath.c" else "ext", 8, 6.4)
    s.box(10, 150, 440, 20, "hal.h: 7 functions, the only door to the hardware", (), "bus", 7.8)
    for x, t, l, c in ((10, "hal_soc.c", "registers of the console", "io"), (160, "hal_host.c", "PC: C model of the GPU", "mem"), (310, "hal_web.c", "browser: C model, WebAssembly", "teal")): s.box(x, 180, 140, 28, t, [l], c, 7.8, 6.4)
    s.box(470, 26, 118, 66, "assets_data.c", ["circuit nodes, scenery,", "materials, sky, font", "(generated)"], "mem", 8, 6.4); s.box(470, 112, 118, 96, "gpu_model.c", ["reference model", "of the GPU, bit for", "bit like the Verilog", "", "used by PC, browser", "and test benches"], "gpu", 8, 6.4)
    s.save(p)


def loop(p):
    s = Svg(600, 176)
    s.box(12, 20, 110, 52, "game_init()", ["materials, sky table", "to the GPU, title state"], "cpu", 8.4, 6.4)
    for i, (t, l, c) in enumerate((("draw(fb, pad)", ["camera, sky, world,", "ships, HUD, END"], "gpu"), ("telemetry()", ["10 values to", "the mailbox"], "io"), ("hal_pad()", ["read the", "gamepad"], "teal"), ("update(pad)", ["physics of", "the next picture"], "cpu"))):
        x = 156 + i * 110; s.box(x, 20, 98, 52, t, l, c, 8.2, 6.4); s.arrow([(122 if i == 0 else x - 12, 46), (x, 46)])
    s.box(156, 112, 428, 40, "hal_present(fb)", ["wait until the GPU is idle · write the picture address · wait for the second vertical blank (30 pictures per second)"], "bus", 8.2, 6.6)
    s.arrow([(535, 72), (535, 112)]); s.arrow([(170, 112), (170, 72)], label="next picture, other buffer", at=(174, 96), anchor="start"); s.note(370, 168, "update() runs on the CPU while the GPU draws the tiles of the current picture"); s.save(p)


def statem(p):
    s = Svg(600, 122)
    for i, (t, l) in enumerate((("TITLE", ["demo race,", "two cameras"]), ("READY", ["on the grid,", "3 2 1"]), ("RACING", ["the pad drives", "ship 0"]), ("RESULTS", ["table; the autopilot", "drives on"]))):
        x = 30 + i * 146; s.box(x, 44, 100, 42, t, l, "cpu", 8.6, 6.6)
        if i: s.arrow([(x - 46, 65), (x, 65)], label=("", "Start", "3.5 s", "3 laps")[i], at=(x - 23, 61))
    s.arrow([(500, 86), (500, 106), (226, 106), (226, 86)], label="Start: race again", at=(363, 102)); s.arrow([(50, 44), (50, 26), (110, 26), (110, 44)], label="demo race over", at=(80, 22)); s.save(p)


def physics(p):
    s = Svg(600, 262)
    s.text(140, 16, "road coordinates (seen from above)", 7.8, INK, "middle", 700)
    s.raw('<path d="M60,250 C60,150 110,70 220,30 L262,92 C190,120 158,170 158,250 Z" fill="#e4dde6" stroke="#8b7f90"/><path d="M109,250 C109,160 150,95 241,61" fill="none" stroke="#fff" stroke-width="1.6" stroke-dasharray="7 5"/>')
    s.raw('<g transform="translate(128,176) rotate(38)"><polygon points="0,-17 5,2 10,-12 12,10 4,9 0,14 -4,9 -12,10 -10,-12 -5,2" fill="#c94f61" stroke="#5b1b2b" stroke-width=".7"/></g>')
    s.arrow([(128, 176), (153, 122)], "#888", dash="3 2", label="along the road", at=(150, 114), anchor="end"); s.arrow([(128, 176), (173, 119)], RED, sw=1.6, label="v: where the hull points", at=(172, 112), anchor="start")
    s.text(162, 146, "yaw", 7, RED); s.raw(f'<path d="M112,190 L128,176" stroke="{INK}" stroke-width="1"/>'); s.text(86, 200, "x from the", 6.8); s.text(86, 208, "centre line", 6.8); s.arrow([(109, 250), (111, 214)], INK, label="dist", at=(115, 236), anchor="start")
    x = 300
    s.text(x, 26, "one step of ship_step(), 30 times per second", 8.2, INK, weight=700)
    for i, (a, b) in enumerate((("steer", "follows the pad within about 0.1 s"), ("yaw", "+ 1.20 rad/s x steer, + 0.75 rad/s per air brake"), ("", "- 0.55 x v x bend: the road turns away below the ship"), ("", "- 1.1 x yaw per second: weathervane"), ("v", "towards 105 m/s x thrust; turbo 140 m/s, plate + 25 m/s"), ("", "sliding and air brakes cost speed"), ("vx", "follows v x yaw: the ship slides before it turns"), ("dist", "+ v (1 + x bend) dt: the inside of a bend is shorter"), ("barrier", "|x| > 11 m: bounce, speed loss, sparks"), ("plate", "within 8 m and 3.4 m: + 35 % turbo charge, 0.8 s boost"))):
        s.text(x, 46 + i * 17.5, a, 7.4, RED, font=MONO); s.text(x + 46, 46 + i * 17.5, b, 7.1, "#444")
    s.note(445, 236, "all values are 16.16 fixed point; race.c has no hardware access"); s.save(p)


def pilot(p):
    s = Svg(600, 176)
    s.box(12, 20, 126, 60, "look ahead", ["bend 0.22 s ahead", "line and bend 0.65 s ahead"], "io", 8.2, 6.6); s.box(12, 100, 126, 56, "ships in front", ["within 22 m and 5 m:", "aim 6.5 m beside them"], "io", 8.2, 6.6)
    s.box(178, 52, 116, 72, "wanted lane", ["racing line + habit", "(each pilot has its own)", "limited to 9.5 m"], "bus", 8.2, 6.6); s.arrow([(138, 50), (158, 50), (158, 76), (178, 76)]); s.arrow([(138, 128), (158, 128), (158, 100), (178, 100)])
    s.box(334, 12, 252, 42, "steer", ["bend feed-forward + 0.13 x lane error - 2.4 x yaw - 0.03 x vx"], "cpu", 8.2, 6.6); s.box(334, 66, 252, 42, "thrust", ["skill - 9 x bend; ahead of the player: less, behind: more"], "cpu", 8.2, 6.6); s.box(334, 120, 252, 42, "turbo", ["charge above 30 % and an almost straight road"], "cpu", 8.2, 6.6)
    for y in (33, 87, 141): s.arrow([(294, 88), (314, 88), (314, y), (334, y)])
    s.save(p)


def camera(p):
    s = Svg(600, 168)
    s.raw('<path d="M20,132 H580" stroke="#8b7f90" stroke-width="3"/>'); C, S, A = (70, 80), (232, 118), (520, 108)
    s.raw(f'<polygon points="{C[0]},{C[1]} 560,20 560,160" fill="#dbe5f4" fill-opacity=".55"/>'); s.arrow([C, A], BLUE, dash="4 2"); s.raw(f'<circle cx="{C[0]}" cy="{C[1]}" r="4.5" fill="{BLUE}"/>'); s.text(C[0] - 8, C[1] - 9, "camera", 7.6, BLUE, weight=700)
    s.raw(f'<polygon points="{S[0] - 30},{S[1]} {S[0] + 34},{S[1] + 3} {S[0] - 6},{S[1] - 9}" fill="#c94f61" stroke="#5b1b2b" stroke-width=".7"/>'); s.raw(f'<circle cx="{A[0]}" cy="{A[1]}" r="3.5" fill="none" stroke="{BLUE}"/>'); s.text(A[0] + 30, A[1] - 26, "look-at point: 17 m ahead, 1.5 m high", 7, BLUE, "end")
    s.raw(f'<path d="M{C[0]},150 v-6 M{C[0]},147 H{S[0]} M{S[0]},150 v-6 M{S[0]},147 H{A[0]} M{A[0]},150 v-6 M{C[0] - 26},80 V130" stroke="{INK}" stroke-width=".7" fill="none"/>'); s.text((C[0] + S[0]) / 2, 157, "9 .. 11.4 m: grows with speed and turbo", 6.8, INK, "middle"); s.text((S[0] + A[0]) / 2, 157, "17 m", 6.8, INK, "middle"); s.text(40, 108, "3.9 m", 6.8, INK, "end")
    s.text(590, 16, "zoom 1.24 (78 degrees wide) .. 0.97 (92 degrees) at full turbo", 7, "#555", "end"); s.save(p)


def hud(p):
    s = Svg(600, 246, None); x0, y0, k = 6, 4, .496
    s.raw(f'<rect x="{x0}" y="{y0}" width="{640 * k}" height="{480 * k}" fill="#f4f0f5" stroke="#555"/>')
    for i, (x, y, w, h, t) in enumerate(((28, 12, 176, 30, "laps"), (28, 52, 74, 112, "ladder"), (238, 12, 172, 68, "clock, best"), (505, 10, 110, 112, "map"), (36, 376, 122, 84, "place"), (546, 350, 88, 116, "speed fan"))):
        s.rect(x0 + x * k, y0 + y * k, w * k, h * k, "#e2dcf0", "#8f7bbd"); s.raw(f'<circle cx="{num(x0 + (x + w / 2) * k)}" cy="{num(y0 + (y + h / 2) * k)}" r="7" fill="#8f7bbd"/>'); s.text(x0 + (x + w / 2) * k, y0 + (y + h / 2) * k + 2.8, i + 1, 8, "#fff", "middle", 700)
    for i, (a, b) in enumerate((("Laps", "three bars; the current one empties towards the line"), ("Standings ladder", "all six ships in order, in team colours"), ("Race clock and best lap", "m:ss.cc, from pictures of 1/30 s"), ("Circuit map", "mesh with 60 segments, a marker per ship"), ("Place", "large figure, amber when first"), ("Speed fan and turbo charge", "20 blades recoloured through their materials; the figure is m/s x 5"))):
        y = 22 + i * 36; s.raw(f'<circle cx="348" cy="{y - 3}" r="7" fill="#8f7bbd"/>'); s.text(348, y - .2, i + 1, 8, "#fff", "middle", 700); s.text(362, y, a, 8, INK, weight=700); s.text(362, y + 11, b, 7, "#555")
    s.save(p)


def trail(p):
    s = Svg(600, 132); P = [(60 + i * 36, 74 - 18 * math.sin(i * .42)) for i in range(12)]
    for i in range(11):
        (a, b), (c, d) = P[i], P[i + 1]; o = (i + 1) / 12
        s.raw(f'<polygon points="{num(a)},{num(b - 7)} {num(c)},{num(d - 7)} {num(c)},{num(d + 7)} {num(a)},{num(b + 7)}" fill="#c880ff" fill-opacity="{num(o * .8)}" stroke="#8f7bbd" stroke-width=".5"/><line x1="{num(a)}" y1="{num(b - 7)}" x2="{num(c)}" y2="{num(d + 7)}" stroke="#8f7bbd" stroke-width=".5"/>')
    x, y = P[-1]; s.raw(f'<polygon points="{x},{num(y - 8)} {x + 40},{num(y + 1)} {x},{num(y + 9)}" fill="#5B3A6E"/>'); s.text(x + 46, y + 4, "ship", 7.6, INK)
    s.text(60, 24, "14 places of the engine, one per picture: about 45 m at full speed", 7.2, "#444"); s.text(60, 116, "a = 0", 7, "#666", "middle"); s.text(x - 2, 116, "a = 255", 7, "#666", "middle"); s.text(256, 116, "28 vertices, 26 triangles: 220 words per ship written through the AXI bridge", 7, "#666", "middle"); s.save(p)


def verification(p):
    s = Svg(600, 246)
    s.box(12, 24, 118, 60, "real pictures", ["sunskiff_host logs all", "commands and memory", "writes of a race"], "io", 8.2, 6.4); s.box(12, 104, 118, 60, "random pictures", ["random_log.py: every", "blend mode and flag, huge", "and tiny triangles"], "io", 8.2, 6.4)
    s.box(178, 24, 136, 62, "Verilog GPU", ["gpu_top + axi_ram,", "compiled with Verilator"], "gpu", 8.8, 6.6); s.box(178, 104, 136, 62, "C reference model", ["gpu_model.c"], "mem", 8.8, 6.6)
    for a in ((130, 54, 178, 44), (130, 54, 178, 124), (130, 134, 178, 66), (130, 134, 178, 146)): s.arrow([(a[0], a[1]), (154, a[1]), (154, a[3]), (a[2], a[3])])
    s.box(356, 60, 104, 70, "compare", ["307 200 pixels,", "triangle and list", "counts, for every", "picture"], "cpu", 8.6, 6.6); s.arrow([(314, 55), (335, 55), (335, 82), (356, 82)]); s.arrow([(314, 135), (335, 135), (335, 108), (356, 108)])
    s.box(490, 60, 98, 70, "result", ["60 pictures,", "0 differ"], "io", 8.6, 7); s.arrow([(460, 95), (490, 95)])
    s.zone(12, 180, 576, 58, "complete console (soc_bench.cpp)", "bus")
    for i, (t, l) in enumerate((("firmware on PicoRV32", "real machine code"), ("gamepad model", "serial signals on the pins"), ("VGA pins", "sampled by a virtual monitor"), ("two comparisons", "memory = model, pins = memory"))):
        s.box(22 + i * 142, 198, 132, 32, t, [l], "plain", 7.6, 6.2)
        if i: s.arrow([(22 + i * 142 - 10, 214), (22 + i * 142, 214)], BLUE)
    s.save(p)


def flow(p):
    s = Svg(600, 250)
    s.zone(8, 8, 584, 70, "make assets, make firmware", "mem"); s.zone(8, 88, 584, 70, "make test, gpu, soc, web", "io"); s.zone(8, 168, 584, 74, "FPGA", "gpu")
    r = (((("tools/*.py", "3D models"), ("build_assets.py", "meshes, tables"), ("riscv64 gcc", "rv32im, -O2"), ("firmware.hex", "41 KB")), 26), ((("Icarus Verilog", "unit benches"), ("Verilator", "GPU and console"), ("gcc", "game rules, PC build"), ("clang wasm32", "browser version")), 106), ((("Yosys", "size estimate: done"), ("place and route", "still to do"), ("board top level", "clock, DDR controller"), ("bitstream", "")), 186))
    for row, y in r:
        for i, (a, b) in enumerate(row):
            later = y > 180 and i > 0; x = 20 + i * 144; s.box(x, y, 126, 42, a, [b] if b else (), "ext" if later else "plain", 8.2, 6.6)
            if i and y != 106: s.arrow([(x - 18, y + 21), (x, y + 21)], "#999" if later else INK, dash="3 2" if later else None)
    s.save(p)


def build(F, root):
    sys.path.insert(0, root + "/tools"); from circuit import Circuit
    T = Circuit(); D = [list(map(float, l.split())) for l in open(f"{root}/build/race_data.txt")]; A = json.load(open(f"{root}/build/area.json"))
    circuit(F("circuit"), T); profile(F("profile"), T); speed(F("speed"), D, T); lane(F("lane"), D, T); triangles(F("triangles"), D); clocks_chart(F("clocks_chart"), f"{root}/build/race2.log"); area(F("area"), A)
    firmware_map(F("firmware_map")); asset_flow(F("asset_flow")); road_section(F("road_section")); layers(F("layers")); loop(F("loop")); statem(F("statem")); physics(F("physics")); pilot(F("pilot")); camera(F("camera")); hud(F("hud")); trail(F("trail")); verification(F("verification")); flow(F("flow"))
