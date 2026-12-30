/*
 * trace_bench.cpp - records waveforms of the running console for the design document.
 *
 *   trace_bench events <clocks>                     list of draw calls, tiles, pictures
 *   trace_bench window <first> <last> <file.vcd>    waveform of these clocks
 *
 * The console runs the real firmware in demo mode; nothing in the RTL is changed.
 */
#include "Vsoc_bench_top.h"
#include "Vsoc_bench_top___024root.h"
#include "verilated.h"
#include "verilated_vcd_c.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#define G(n) t->rootp->soc_bench_top__DOT__soc__DOT__gpu__DOT__##n
int main(int argc, char **argv) {
    bool events = !strcmp(argv[1], "events");
    uint64_t first = events ? 0 : atoll(argv[2]), last = events ? atoll(argv[2]) : atoll(argv[3]);
    Verilated::traceEverOn(true);
    auto *t = new Vsoc_bench_top;
    VerilatedVcdC *v = events ? nullptr : new VerilatedVcdC;
    if (v) { t->trace(v, 99); v->open(argv[4]); }
    uint32_t word = 0xFFFFFF, blanks = 0; int bs = -1;
    t->rst_n = 0; t->pmod_data = 1;
    for (uint64_t n = 0; n <= last; n++) {
        if (n == 20) t->rst_n = 1;
        uint32_t c = n % 400000, bit = c / 200;                 // gamepad: right + A pressed
        word = 0xFFF018;
        t->pmod_clk = bit < 24 && c % 200 >= 100;
        if (bit < 24) t->pmod_data = word >> (23 - bit) & 1;
        t->pmod_latch = c >= 5000 && c < 5100;
        t->clk_pix = (n >> 1) & 1;
        t->clk = 1; t->eval();
        if (v && n >= first) v->dump(2 * n);
        t->clk = 0; t->eval();
        if (v && n >= first) v->dump(2 * n + 1);
        if (events) {
            if (G(begin_frame)) printf("%lu begin\n", n);
            if (G(end_frame)) printf("%lu end tris %u entries %u\n", n, (unsigned)G(st_tris), (unsigned)G(st_bins));
            if (G(draw)) printf("%lu draw %06x flat %d\n", n, (unsigned)G(word0), (int)(G(arg) >> 8 & 1));
            if (G(bank_done)) printf("%lu tile %u,%u bank %d\n", n, (unsigned)G(tx), (unsigned)G(ty), (int)G(dbank));
            int full = G(bank_full);
            if (full != bs) { printf("%lu full %d\n", n, full); bs = full; }
            uint32_t b = t->rootp->soc_bench_top__DOT__soc__DOT__video__DOT__blanks;
            if (b != blanks) { printf("%lu vblank %u fb %06x\n", n, b, (unsigned)t->rootp->soc_bench_top__DOT__soc__DOT__video__DOT__fb_now); blanks = b; }
        }
    }
    if (v) v->close();
    delete t;
}
