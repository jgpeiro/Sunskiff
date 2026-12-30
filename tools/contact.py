#!/usr/bin/env python3
"""contact.py - joins PPM pictures into one contact sheet: contact.py out.png cols files..."""
import sys
from PIL import Image
ims = [Image.open(f) for f in sys.argv[3:]]
c = int(sys.argv[2]); w, h = ims[0].size
s = Image.new("RGB", (c * w, (len(ims) + c - 1) // c * h))
for i, m in enumerate(ims): s.paste(m, (i % c * w, i // c * h))
s.save(sys.argv[1])
