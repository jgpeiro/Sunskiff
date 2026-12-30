"""fig_system.py - figures of chapters 1 to 3 and 7: system, buses, clocks, CPU, video, gamepad."""
from svglib import *


def name_figure(p):
    s = Svg(600, 104, None)
    s.text(26, 34, "Sun", 31, INK); s.text(76, 34, "skiff", 31, RED)
    s.raw(f'<path d="M50,41 V84 H160" fill="none" stroke="{INK}" stroke-width=".9"/><path d="M104,41 V62 H160" fill="none" stroke="{INK}" stroke-width=".9"/>')
    s.text(164, 64.5, "skiff: a light racing boat; the ships are twin-hull skiffs that hover over the road", 7.6)
    s.text(164, 86.5, "Sun: the race takes place at golden hour, with a low sun, long shadows and a warm horizon", 7.6)
    s.save(p)


def system(p):
    s = Svg(600, 392)
    s.zone(6, 6, 588, 380, "Sunskiff console: soc_top.v and its external memory", "ext")
    s.zone(14, 24, 452, 354, "clk 100 MHz", "io", "bl")
    s.zone(474, 232, 112, 146, "clk_pix 25 MHz", "gpu", "br")
    s.box(24, 40, 118, 74, "PicoRV32", ["RV32IM, fast multiply,", "divider, barrel shifter", "runs the whole game"], "cpu", 10)
    s.box(24, 134, 118, 44, "Firmware memory", ["128 KB, tightly coupled", "no wait states"], "mem")
    s.arrow([(83, 114), (83, 134)], both=True)
    s.box(168, 40, 22, 292, "", (), "bus")
    s.text(182, 186, "AXI4-Lite interconnect · one master, five slaves", 7.4, COL["bus"][2], "middle", 700, rot=-90)
    s.arrow([(142, 77), (168, 77)], BLUE, sw=1.8, label="32 b", at=(155, 73))
    s.box(216, 40, 236, 176, "", (), "gpu")
    s.text(334, 53, "3D GPU (gpu_top.v)", 9.4, COL["gpu"][2], "middle", 700)
    g = [("command FIFO + decoder", 224, 60), ("mesh fetch", 340, 60), ("vertex unit", 340, 86), ("primitive unit", 224, 86), ("setup unit", 224, 112), ("binner, 300 tile lists", 340, 112), ("raster", 340, 138), ("pixel pipe, 4 samples", 224, 138), ("2 tile banks", 224, 164), ("resolve 2 x 2", 340, 164)]
    for t, x, y in g: s.box(x, y, 104, 19, t, (), "plain", 7)
    for a in ([(328, 69), (340, 69)], [(392, 79), (392, 86)], [(340, 95), (328, 95)], [(276, 105), (276, 112)], [(328, 121), (340, 121)], [(392, 131), (392, 138)], [(340, 147), (328, 147)], [(276, 157), (276, 164)], [(328, 173), (340, 173)]): s.arrow(a, COL["gpu"][1])
    s.note(334, 200, "transform, light, clip, sort into tiles, draw, filter")
    s.arrow([(190, 69), (224, 69)], BLUE, sw=1.4)
    for y, t, l, c in ((230, "Gamepad registers", "gamepad_pmod_driver", "teal"), (262, "System registers", "clock, console, mailbox", "io"), (294, "AXI-Lite to AXI bridge", "CPU window to memory", "bus")):
        s.box(216, y, 128, 26, t, [l], c, 7.6, 6.2); s.arrow([(190, y + 13), (216, y + 13)], BLUE, sw=1.4)
    s.box(372, 236, 84, 86, "Memory arbiter", ["reads: video,", "meshes, CPU", "writes: tiles,", "CPU"], "bus", 7.8, 6.4)
    s.arrow([(344, 307), (372, 307)], BLUE)
    s.arrow([(392, 216), (392, 236)], COL["gpu"][1], both=True, label="64 b AXI4", at=(396, 229), anchor="start")
    s.box(482, 248, 96, 40, "Video output", ["line buffer,", "hvsync_generator"], "gpu", 7.8, 6.2)
    s.arrow([(456, 268), (482, 268)], BLUE, both=True)
    s.box(482, 306, 96, 38, "VGA", ["640 x 480, 60 Hz", "RGB 888 + 2-bit Pmod"], "ext", 7.8, 6.2)
    s.arrow([(530, 288), (530, 306)], COL["gpu"][1])
    s.box(216, 340, 240, 28, "External memory (DDR), 64-bit AXI4", ["meshes, two pictures, light trails"], "mem", 7.8, 6.4)
    s.arrow([(414, 322), (414, 340)], BLUE, both=True, sw=1.8)
    s.box(24, 230, 118, 30, "Gamepad Pmod", ["latch, clock, data"], "ext", 7.8, 6.4)
    s.arrow([(142, 252), (160, 252), (160, 222), (206, 222), (206, 238), (216, 238)], COL["teal"][1])
    s.box(482, 40, 96, 60, "Test bench view", ["mailbox: 16 words", "console output", "trap"], "ext", 7.8, 6.2)
    s.arrow([(344, 268), (362, 268), (362, 224), (466, 224), (466, 70), (482, 70)], "#888", dash="2 2")
    s.save(p)


def bus(p):
    s = Svg(600, 250)
    s.box(14, 60, 92, 64, "PicoRV32", ["one access", "at a time"], "cpu", 9.4)
    s.box(150, 20, 126, 170, "axil_interconnect", ["", "select:", "`(addr & MASK) == BASE", "", "AW and W travel together:", "the address steers the data", "", "responses are merged:", "only one is in flight", "", "unmapped address:", "answered here, reads 0"], "bus", 8.4, 6.7)
    s.arrow([(106, 84), (150, 84)], BLUE, sw=1.8, label="AW W AR", at=(128, 80)); s.arrow([(150, 104), (106, 104)], BLUE, sw=1.2, label="B R", at=(128, 114))
    rows = [("GPU registers + FIFO", "0x1000_0000", "gpu", "write waits while the FIFO is full"), ("Video registers", "0x1001_0000", "gpu", "picture address, blank counter"), ("Gamepad registers", "0x1002_0000", "teal", "read only"), ("System registers", "0x1003_0000", "io", "clock, console, mailbox"), ("AXI-Lite to AXI bridge", "0x8000_0000", "bus", "external memory window")]
    for i, (t, a, c, n) in enumerate(rows):
        y = 14 + i * 36
        s.box(312, y, 124, 28, t, ["`" + a], c, 7.8, 6.8); s.arrow([(276, y + 14), (312, y + 14)], BLUE)
        s.text(444, y + 16.5, n, 6.8, "#555")
    s.box(14, 150, 92, 40, "Firmware memory", ["`0x0000_0000", "beside the bus"], "mem", 7.8, 6.6); s.arrow([(60, 124), (60, 150)], both=True)
    s.box(150, 210, 286, 26, "axi_arbiter: one AXI4 port to the external memory", ["fixed priority, one burst per grant"], "bus", 7.8, 6.6)
    s.arrow([(374, 186), (374, 210)], BLUE, label="port 2 (read), port 1 (write)", at=(379, 201), anchor="start")
    s.save(p)


def memory_map(p):
    s = Svg(600, 222, None)
    rows = [("External memory window", "0xFFFF_FFFF", "0x8000_0000", "bus", "8 MB used, repeated: assets +0x000000 · picture 0 +0x200000 · picture 1 +0x300000 · trails +0x400000"),
            ("System registers", "0x1003_FFFF", "0x1003_0000", "io", "CLOCKS +00 · CONSOLE +04 · SWITCHES +08 · MAILBOX +40 .. +7C"), ("Gamepad", "0x1002_FFFF", "0x1002_0000", "teal", "PAD +00"),
            ("Video", "0x1001_FFFF", "0x1001_0000", "gpu", "PICTURE +00 · BLANKS +04"), ("GPU", "0x1000_FFFF", "0x1000_0000", "gpu", "ID +00 · STATUS +04 · FIFO +08 · counters +10 .. +24"),
            ("Firmware memory 128 KB", "0x0001_FFFF", "0x0000_0000", "mem", ".init, .text, .rodata, .bss, stack (initial SP 0x0002_0000)")]
    for i, (t, hi, lo, c, n) in enumerate(rows):
        y = 6 + i * 36
        s.box(104, y, 128, 28, t, (), c, 7.8)
        s.text(98, y + 8, hi, 6.2, "#777", "end", font=MONO); s.text(98, y + 26, lo, 6.2, INK, "end", 700, MONO)
        s.text(240, y + 16.5, n, 6.9, "#444")
    s.save(p)


def ddr_map(p):
    s = Svg(600, 96, None)
    parts = [("assets.hex", "310 KB", 0, .19, "mem"), ("free", "", .19, .33, "plain"), ("picture 0", "614 400 B", .33, .47, "gpu"), ("free", "", .47, .52, "plain"), ("picture 1", "614 400 B", .52, .66, "gpu"), ("free", "", .66, .72, "plain"), ("light trails", "2 x 6 KB", .72, .84, "buf"), ("free", "", .84, 1, "plain")]
    for t, n, a, b, c in parts: s.box(10 + 580 * a, 24, 580 * (b - a), 34, t, [n] if n else (), c, 7.6, 6.4)
    for a, t in ((0, "0x000000"), (.33, "0x200000"), (.52, "0x300000"), (.72, "0x400000")): s.text(10 + 580 * a, 19, t, 6.4, INK, font=MONO)
    s.note(300, 76, "not to scale; offsets from the start of the external memory. A picture is 640 x 480 pixels of RGB565, 1280 bytes per line.")
    s.save(p)


def clocks(p):
    s = Svg(600, 236)
    s.zone(12, 12, 330, 212, "clk 100 MHz: CPU, GPU, buses, memory port", "io"); s.zone(362, 12, 226, 212, "clk_pix 25 MHz: beam", "gpu", "tr")
    s.box(24, 34, 118, 40, "fb_next, fb_now", ["picture address, taken", "over at blanking"], "io", 7.8, 6.4)
    s.box(24, 100, 118, 40, "line fetch", ["10 bursts of 16 beats"], "bus", 7.8, 6.4)
    s.box(286, 92, 132, 56, "line buffer", ["512 x 64 bit, dual clock", "written with clk,", "read with clk_pix"], "buf", 8.2, 6.4)
    s.box(462, 34, 112, 46, "hvsync_generator", ["hpos 0 .. 799", "vpos 0 .. 524"], "gpu", 7.8, 6.6)
    s.box(462, 98, 112, 44, "pixel output", ["RGB 888, dithered 2-bit"], "gpu", 7.8, 6.4)
    s.arrow([(142, 120), (286, 120)], BLUE, label="half want[0]", at=(214, 116)); s.arrow([(418, 120), (462, 120)], COL["gpu"][1], label="half vpos[0]", at=(440, 116))
    for y, a, b, n in ((172, "line_go (edge)", "line_tgl", "ls[2:0]"), (202, "blank_go (edge)", "blank_tgl", "bs[2:0]")):
        s.text(150, y + 2.5, a, 7, anchor="end", font=MONO); s.text(462, y + 2.5, b, 7, font=MONO)
        s.arrow([(458, y), (248, y)]); s.arrow([(212, y), (154, y)])
        for k in range(3): s.rect(213 + k * 12, y - 5, 10, 10, "#fff", "#555")
        s.text(230, y + 13, n, 6, "#666", "middle")
    s.arrow([(518, 80), (518, 98)], COL["gpu"][1])
    s.text(462, 157, "want[8:0]: stable long before", 6.4, "#666"); s.text(462, 165, "line_tgl has crossed", 6.4, "#666")
    s.save(p)


def cpu(p):
    s = Svg(600, 232)
    s.box(20, 50, 150, 120, "picorv32", ["RV32IM, no interrupts", "ENABLE_FAST_MUL", "ENABLE_DIV", "BARREL_SHIFTER", "stops on illegal", "instructions (trap)"], "cpu", 9.6, 7)
    s.box(252, 24, 150, 62, "firmware memory", ["32 768 x 32 bit, 32 block RAMs", "four byte enables", "initialised from firmware.hex"], "mem", 8.6, 6.7)
    s.box(252, 140, 150, 48, "picorv32_axi_adapter", ["one AXI4-Lite access", "per memory access"], "bus", 8.2, 6.7)
    s.arrow([(170, 62), (252, 62)], label="look-ahead address", at=(211, 58)); s.arrow([(252, 78), (170, 78)], label="ram_q", at=(211, 88), mono=True)
    s.arrow([(170, 152), (252, 152)], label="mem_valid & !in_tcm", at=(211, 148), size=6); s.arrow([(252, 172), (170, 172)] , label="mem_ready", at=(211, 182), mono=True, size=6)
    s.box(446, 140, 134, 48, "AXI4-Lite master", ["to the interconnect"], "ext", 8.2, 6.7); s.arrow([(402, 164), (446, 164)], BLUE, sw=1.6, both=True)
    s.text(446, 44, "in_tcm = mem_addr[31:17] == 0", 7, font=MONO); s.text(446, 58, "the RAM is addressed one clock early,", 6.8, "#555"); s.text(446, 67, "so data and mem_valid meet: no wait state", 6.8, "#555")
    s.note(300, 218, "cpu_subsystem.v: 1 570 LUT, 776 flip-flops, 4 DSP, 32 block RAMs")
    s.save(p)


def arbiter(p):
    s = Svg(600, 214)
    for i, (t, n, c) in enumerate((("0 video output", "10 bursts of 16 per line", "gpu"), ("1 mesh fetch", "bursts of up to 16", "gpu"), ("2 CPU bridge", "single beats", "cpu"))):
        s.box(14, 26 + i * 30, 150, 24, t, [n], c, 7.6, 6.4); s.arrow([(164, 38 + i * 30), (232, 38 + i * 30)], BLUE)
    for i, (t, n, c) in enumerate((("0 resolve unit", "bursts of 8, finished pixels", "gpu"), ("1 CPU bridge", "single beats, light trails", "cpu"))):
        s.box(14, 134 + i * 30, 150, 24, t, [n], c, 7.6, 6.4); s.arrow([(164, 146 + i * 30), (232, 146 + i * 30)], BLUE)
    s.text(14, 19, "readers", 7.4, BLUE, weight=700); s.text(14, 128, "writers", 7.4, BLUE, weight=700)
    s.box(232, 26, 150, 84, "read grant rg", ["lowest port number first", "`x & (~x + 1)", "", "held until RLAST"], "bus", 8.2, 6.8)
    s.box(232, 134, 150, 54, "write grant wg", ["lowest port number first", "held until BVALID"], "bus", 8.2, 6.8)
    s.box(442, 60, 144, 92, "External memory", ["64-bit AXI4", "simulation: axi_ram.v", "one shared data bus,", "14 clocks before the", "first beat"], "mem", 8.6, 6.8)
    s.arrow([(382, 68), (442, 86)], BLUE, sw=1.6, both=True, label="AR R", at=(410, 70)); s.arrow([(382, 160), (442, 128)], BLUE, sw=1.6, both=True, label="AW W B", at=(406, 160))
    s.note(300, 206, "the video output comes first because the beam cannot wait")
    s.save(p)


def video_timing(p):
    s = Svg(600, 218, None)
    X = lambda h: 70 + h * .62; Y = lambda v: 22 + v * .29
    s.rect(X(0), Y(0), 800 * .62, 525 * .29, "#efefef", "#999"); s.rect(X(0), Y(0), 640 * .62, 480 * .29, COL["gpu"][0], COL["gpu"][1])
    s.text(X(320), Y(235), "visible picture 640 x 480", 9, COL["gpu"][2], "middle", 700); s.text(X(320), Y(265), "line v is shown while line v + 1 is fetched", 7, "#555", "middle")
    s.rect(X(656), Y(0), 96 * .62, 525 * .29, "#d9d9d9", "#999"); s.rect(X(0), Y(490), 800 * .62, 2.5 * .4, "#777", "#777")
    s.text(X(704), Y(240), "hsync", 7.4, INK, "middle", rot=-90)
    for h, o in ((0, 0), (640, -6), (656, 6), (752, 0), (799, 0)): s.text(X(h) + o, 17, h, 6.4, "#666", "middle")
    for v in (0, 480, 524): s.text(64, Y(v) + 2.5, v, 6.4, "#666", "end")
    s.text(64, Y(494) + 5, "", 6)
    s.arrow([(X(8), Y(330)), (X(8), Y(296))], RED); s.text(X(12), Y(335), "hpos = 8: request for the next line (line_tgl)", 6.8, RED)
    s.arrow([(X(90), Y(508)), (X(4), Y(484))], RED); s.text(X(94), Y(516), "hpos = 0, vpos = 480: blank_tgl, the new picture address is taken over; vsync low on lines 490 and 491", 6.6, RED)
    s.text(X(400), 199, "one line = 800 pixel clocks = 3 200 clocks of 100 MHz; one VGA frame = 525 lines = 1 680 000 clocks", 7, "#444", "middle")
    s.save(p)


def gamepad(p):
    s = Svg(600, 116)
    s.zone(128, 18, 364, 76, "gamepad_pmod_driver (BIT_WIDTH = 12)", "teal")
    s.box(12, 34, 96, 50, "Pmod pins", ["data, clock,", "latch"], "ext", 8, 6.7)
    s.box(136, 34, 100, 50, "2-flop synchroniser", ["one per pin"], "teal", 7.6, 6.7)
    s.box(264, 34, 104, 50, "shift register", ["12 bits, rising edge", "of the clock"], "teal", 7.8, 6.7)
    s.box(396, 34, 88, 50, "data_reg", ["loaded by the", "rising latch"], "teal", 7.8, 6.7)
    s.box(512, 34, 78, 50, "PAD register", ["present +", "12 buttons"], "io", 7.8, 6.7)
    for a, b in ((108, 136), (236, 264), (368, 396), (484, 512)): s.arrow([(a, 59), (b, 59)], COL["teal"][1])
    s.note(300, 104, "all ones means that no gamepad is connected: present = 0 and all buttons read 0")
    s.save(p)


def gamepad_timing(p):
    bits = ["B", "Y", "Sel", "Start", "Up", "Down", "Left", "Right", "A", "X", "L", "R"]
    n = 34; clk = [0] * n; dat = [None] * n; lat = [0] * n; reg = ["old value"] * n
    for i in range(12): clk[2 * i + 2] = 1; dat[2 * i + 1] = dat[2 * i + 2] = bits[i]
    for i in (28, 29): lat[i] = 1
    for i in range(29, n): reg[i] = "12 buttons"
    timing(p, n, [("pmod_data", "bus", dat), ("pmod_clk", "bit", clk), ("pmod_latch", "bit", lat), ("data_reg", "bus", reg)])


def lifecycle(p, ev):
    """Frame timeline from real event times (trace_bench events)."""
    s = Svg(600, 176)
    t0, t1 = 0, 10_200_000
    X = lambda t: 74 + (t - t0) / (t1 - t0) * 516
    for n in range(0, 11, 1): s.raw(f'<line x1="{num(X(n * 1e6))}" y1="18" x2="{num(X(n * 1e6))}" y2="150" stroke="#ddd" stroke-width=".6"/>'); s.text(X(n * 1e6), 14, f"{n} M", 6.4, "#888", "middle")
    for y, t in ((22, "CPU builds"), (48, "GPU geometry"), (74, "GPU tiles"), (100, "vertical blank"), (126, "on the screen")): s.text(68, y + 12, t, 7, INK, "end")
    be, en, vb, done = ev
    cols = ["#c4506f", "#4a78b8", "#4f9a63"]
    for i, (b, e, d) in enumerate(zip(be, en, done)):
        c = cols[i % 3]
        for y, a, z in ((22, b, e), (48, b, e), (74, e, d)):
            if a < t1: s.raw(f'<rect x="{num(X(a))}" y="{y}" width="{num(X(min(z, t1)) - X(a))}" height="18" rx="2" fill="{c}" fill-opacity=".78"/>'); s.text((X(a) + X(min(z, t1))) / 2, y + 12, f"{i}", 7.4, "#fff", "middle", 700)
    for i, (t, a) in enumerate(vb):
        if t < t1: s.raw(f'<line x1="{num(X(t))}" y1="100" x2="{num(X(t))}" y2="118" stroke="{INK}" stroke-width="1.6"/>')
    sw = [(t, a) for t, a in vb]
    show, last = [], None
    for t, a in sw:
        if a != last: show.append(t); last = a
    show = show[1:] + [t1]
    for i in range(len(show) - 1):
        s.raw(f'<rect x="{num(X(show[i]))}" y="126" width="{num(X(show[i + 1]) - X(show[i]))}" height="18" rx="2" fill="{cols[i % 3]}" fill-opacity=".78"/>'); s.text((X(show[i]) + X(show[i + 1])) / 2, 138, f"{i}", 7.4, "#fff", "middle", 700)
    s.text(332, 164, "clocks since reset (100 MHz). Numbers: picture 0, 1, 2 ...", 7, "#666", "middle", italic=True)
    s.save(p)
