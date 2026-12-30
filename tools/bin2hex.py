#!/usr/bin/env python3
"""bin2hex.py - firmware image as 32-bit words for $readmemh: bin2hex.py in.bin out.hex"""
import sys
b = open(sys.argv[1], "rb").read()
b += bytes(-len(b) % 4)
open(sys.argv[2], "w").write("\n".join(f"{int.from_bytes(b[i:i+4], 'little'):08x}" for i in range(0, len(b), 4)) + "\n")
print(f"firmware: {len(b)} bytes")
