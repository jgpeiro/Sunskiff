#!/usr/bin/env python3
"""make_images.py - crops the pictures of tools/render_parts.c for document and README."""
import os
from PIL import Image
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."); I = R + "/docs/design/images/"
CROP = {"liveries": (0, 120, 640, 390), "towers": (0, 60, 640, 400), "props": (0, 110, 640, 440), "jets": (20, 140, 560, 440), "stand": (30, 120, 560, 430)}
for n in "build0 build1 build2 build3 final final_1sample depth edges skiff0 skiff1 skiff2 skiff3 liveries jets towers props stand airship world".split():
    m = Image.open(f"{R}/build/parts/{n}.ppm").convert("RGB"); c = CROP.get(n) or ((0, 90, 640, 430) if n.startswith("skiff") else None)
    (m.crop(c) if c else m).save(I + n + ".png", optimize=True)
a, b = (Image.open(I + n + ".png").crop((330, 150, 430, 210)).resize((600, 360), 0) for n in ("final_1sample", "final"))
s = Image.new("RGB", (1210, 360), "white"); s.paste(a, (0, 0)); s.paste(b, (610, 0)); s.save(I + "antialias.png", optimize=True)
