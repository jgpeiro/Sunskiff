#!/usr/bin/env python3
"""make_figs.py - draws all SVG figures of the design document into docs/design/figures/."""
import os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fig_system as fs
F = lambda n: f"{ROOT}/docs/design/figures/{n}.svg"
L = [l.split() for l in open(f"{ROOT}/build/trace/events.txt")]
begin = [int(l[0]) for l in L if l[1] == "begin"]; end = [int(l[0]) for l in L if l[1] == "end"]
blank = [(int(l[0]), l[4]) for l in L if l[1] == "vblank"]
done = [max(int(l[0]) for l in L if l[1] == "full" and int(l[0]) > e and int(l[0]) < (begin + [10**9])[i + 1]) if i + 1 < len(begin) else 12_600_000 for i, e in enumerate(end)]
fs.name_figure(F("name")); fs.system(F("system")); fs.bus(F("bus")); fs.memory_map(F("memory_map")); fs.ddr_map(F("ddr_map")); fs.clocks(F("clocks"))
fs.cpu(F("cpu")); fs.arbiter(F("arbiter")); fs.video_timing(F("video_timing")); fs.gamepad(F("gamepad")); fs.gamepad_timing(F("gamepad_timing"))
fs.lifecycle(F("lifecycle"), (begin, end, blank, done))
print("picture 0: begin %d end %d done %d" % (begin[0], end[0], done[0]), "picture 1 done", done[1])
if os.path.exists(f"{ROOT}/docs/design/fig_gpu.py"):
    import fig_gpu; fig_gpu.build(F, ROOT)
if os.path.exists(f"{ROOT}/docs/design/fig_game.py"):
    import fig_game; fig_game.build(F, ROOT)
