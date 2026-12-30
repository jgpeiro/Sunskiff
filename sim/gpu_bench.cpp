/*
 * gpu_bench.cpp - compares the RTL GPU with the C reference model, pixel by pixel.
 *
 *   gpu_bench <assets.bin> <log> [max pictures]
 *
 * The log holds the command words and memory writes of real game pictures
 * (written by sunskiff_host). Both sides get the same input; after every END the
 * complete picture in memory must be identical.
 */
#include "Vgpu_bench_top.h"
#include "Vgpu_bench_top___024root.h"
#include "verilated.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
extern "C" {
#include "../sw/model/gpu_model.h"
}
static Vgpu_bench_top *t;
static uint64_t now;
static void tick() { t->clk = 1; t->eval(); t->clk = 0; t->eval(); now++; }
static void write_reg(uint32_t a, uint32_t d) {
    t->awvalid = 1; t->awaddr = a; t->wdata = d;
    for (;;) { t->eval(); bool ok = t->awready; tick(); if (ok) break; }
    t->awvalid = 0;
    while (!t->bvalid) tick();
    tick();
}
static uint32_t read_reg(uint32_t a) {
    t->arvalid = 1; t->araddr = a;
    for (;;) { t->eval(); bool ok = t->arready; tick(); if (ok) break; }
    t->arvalid = 0;
    while (!t->rvalid) tick();
    uint32_t d = t->rdata; tick();
    return d;
}
int main(int argc, char **argv) {
    FILE *f = fopen(argv[1], "rb"), *l = fopen(argv[2], "r");
    int max = argc > 3 ? atoi(argv[3]) : 1 << 30, pics = 0, bad = 0;
    if (!f || !l) return 2;
    t = new Vgpu_bench_top;
    auto &mem = t->rootp->gpu_bench_top__DOT__ram__DOT__mem;
    if (!fread(gpu_mem, 1, GPU_MEM_SIZE, f)) return 2;
    for (uint32_t i = 0; i < GPU_MEM_SIZE / 8; i++) memcpy(&mem[i], gpu_mem + 8 * i, 8);
    t->rst_n = 0; for (int i = 0; i < 5; i++) tick(); t->rst_n = 1; tick();
    if (read_reg(0) != 0x534B4631) { printf("wrong id\n"); return 1; }
    gpu_model_reset();
    char c; uint32_t a, d, fb = 0, need = 0, op = 0, idx = 0;
    static const int len[8] = {0, 6, 12, 5, 2, 1, 1, 0};
    while (pics < max && fscanf(l, " %c", &c) == 1) {
        if (c == 'm') {
            if (fscanf(l, "%x %x", &a, &d) != 2) break;
            memcpy(gpu_mem + a, &d, 4); memcpy((uint8_t *)&mem[a / 8] + (a & 4), &d, 4);
            continue;
        }
        if (fscanf(l, "%x", &d) != 1) break;
        write_reg(8, d); gpu_model_write(d);
        if (need) { if (op == 1 && idx == 0) fb = d; idx++; need--; continue; }
        op = d >> 24; idx = 0; need = len[op & 7];
        if (op != 7) continue;
        uint64_t limit = now + 20000000;
        while (read_reg(4) & 1) if (now > limit) { printf("GPU hangs in picture %d\n", pics); return 1; }
        int diff = 0, first = -1;
        for (int i = 0; i < 640 * 480; i++) {
            uint16_t r, m; memcpy(&r, (uint8_t *)&mem[(fb + 2 * i) / 8] + ((fb + 2 * i) & 7), 2); memcpy(&m, gpu_mem + fb + 2 * i, 2);
            if (r != m) { if (first < 0) first = i; diff++; if (getenv("DIFF")) printf("d %d %d %d %04x %04x\n", pics, i % 640, i / 640, r, m); }
        }
        uint32_t tr = read_reg(0x14), bn = read_reg(0x18);
        printf("picture %3d: %6d pixels differ (first %d,%d)  triangles %u/%u  entries %u/%u  clocks geometry %u tiles %u\n", pics, diff,
               first % 640, first / 640, tr, gpu_stats.tris_out, bn, gpu_stats.bins, read_reg(0x1c), read_reg(0x20));
        bad += diff != 0 || tr != gpu_stats.tris_out || bn != gpu_stats.bins;
        pics++;
    }
    printf(bad ? "FAILED: %d pictures differ\n" : "PASSED: %d pictures differ\n", bad);
    printf("%d pictures compared\n", pics);
    delete t;
    return bad != 0;
}
