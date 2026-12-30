"""
vcd.py - reads waveforms written by sim/trace_bench.cpp.

Trace(file)["gpu.setup.st"] is the list of values, one per clock, valid during the
clock period that starts at edge `first + index`. Names are matched from the end.
"""
import re


class Trace:
    def __init__(self, path):
        self.ids, scope, t, cur = {}, [], None, {}
        self.samples, self.first = [], None
        with open(path) as f:
            for line in f:
                s = line.split()
                if not s: continue
                if s[0] == "$scope": scope.append(s[2])
                elif s[0] == "$upscope": scope.pop()
                elif s[0] == "$var": self.ids.setdefault(".".join(scope + [s[4]]), s[3])
                elif s[0] == "$enddefinitions": break
            for line in f:
                c = line[0]
                if c == "#":
                    if t is not None and t & 1: self._keep(t, cur)
                    t = int(line[1:])
                elif c == "b": v, i = line[1:].split(); cur[i] = v
                elif c in "01xz": cur[line[1:].strip()] = c
            if t is not None and t & 1: self._keep(t, cur)
        self.names = list(self.ids)

    def _keep(self, t, cur):
        if self.first is None: self.first = t >> 1
        self.samples.append(dict(cur))

    def find(self, name):
        m = [n for n in self.names if n == name or n.endswith("." + name)]
        assert m, "no signal " + name
        return self.ids[min(m, key=len)]

    def get(self, name, a, b, lo=0, width=None):
        i, out = self.find(name), []
        for n in range(a, b):
            v = self.samples[n - self.first].get(i, "0")
            v = int(v.replace("x", "0").replace("z", "0"), 2) >> lo
            out.append(v & ((1 << width) - 1) if width else v)
        return out
