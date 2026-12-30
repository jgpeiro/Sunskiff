#!/usr/bin/env python3
"""slice_log.py - keeps every n-th picture of a command log: slice_log.py in out n [start]"""
import sys
n, start = int(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 0
LEN = [0, 6, 12, 5, 2, 1, 1, 0]
pic, need, op, keep, buf = 0, 0, 0, [], []
with open(sys.argv[1]) as f, open(sys.argv[2], "w") as o:
    for line in f:
        head = line[0] == "c" and need == 0
        if head:
            op = int(line[2:4], 16); need = LEN[op] + 1
        if line[0] == "c": need -= 1
        inside = pic >= start and (pic - start) % n == 0
        if inside or op in (4, 6): o.write(line)       # materials and sky table are always needed
        if head and op == 7: pic += 1
