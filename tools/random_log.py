#!/usr/bin/env python3
"""
random_log.py - stress test input for gpu_bench: random_log.py out.log pictures

Random triangle soups with random materials: every blend mode and flag, tiny and
huge triangles, points behind the camera (near clipping), points far outside the
guard band, screen-space meshes, random sky, fog and light.
"""
import random, struct, sys
R = random.Random(1)
out = open(sys.argv[1], "w")
c = lambda *w: [out.write(f"c {x & 0xFFFFFFFF:08x}\n") for x in w]
def mem(a, words):
    for i, w in enumerate(words): out.write(f"m {a + 4 * i:08x} {w & 0xFFFFFFFF:08x}\n")
for i in range(64): c(6 << 24 | i, R.getrandbits(24))
for pic in range(int(sys.argv[2])):
    for i in range(256): c(4 << 24 | i, R.getrandbits(32), R.choice([0, 1, 2]) | R.getrandbits(5) << 2)
    rnd = lambda n: R.randint(-n, n)
    c(1 << 24, 0x200000, rnd(60 << 16), rnd(4000), rnd(6000), R.getrandbits(24), R.getrandbits(8) << 16 | R.getrandbits(12))
    for m in range(24):
        nv, nt = R.randint(3, 256), R.randint(1, 90)
        a = 0x400000 + m * 8192
        size = R.choice([200, 2000, 30000])
        w = [nt << 16 | nv, 0]
        for _ in range(nv): w += [(rnd(size) & 0xFFFF) | (rnd(size) & 0xFFFF) << 16, (rnd(size) & 0xFFFF) | R.getrandbits(8) << 16]
        for _ in range(nt):
            w += [R.randrange(nv) | R.randrange(nv) << 8 | R.randrange(nv) << 16 | R.getrandbits(8) << 24, R.getrandbits(30)]
        mem(a, w)
        flat = m % 6 == 5
        c(2 << 24)
        if flat: c(*[rnd(40000) if k in (0, 1, 3, 4) else 0 for k in range(9)], R.randint(0, 640) << 12, R.randint(0, 480) << 12, 0)
        else:
            k = 16384 * R.choice([1, 4]) if size < 30000 else 16384
            c(*[rnd(k) for _ in range(9)], rnd(30 << 12), rnd(20 << 12), R.randint(-5 << 12, 90 << 12))
        c(3 << 24, rnd(16384), rnd(16384), rnd(16384), R.getrandbits(24), R.getrandbits(24))
        c(5 << 24 | flat << 8 | R.getrandbits(8), a)
    c(7 << 24)
