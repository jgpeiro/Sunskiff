/*
 * soc_bench.cpp - runs the real firmware on the complete console.
 *
 *   soc_bench <out dir> <pictures> <save every n> [race] [check assets.bin]
 *
 * A model of the gamepad Pmod shifts button states into the three Pmod pins; with
 * "race" the buttons come from driver.h. Pictures are captured at the VGA pins.
 * Every captured VGA frame must equal the picture in memory that is on display.
 * With "check" the same game runs on the reference model (demo mode only) and
 * every picture must be identical to it.
 */
#include "Vsoc_bench_top.h"
#include "Vsoc_bench_top___024root.h"
#include "verilated.h"
#include "../sw/platform/driver.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>
extern "C" {
#include "../sw/model/gpu_model.h"
#include "../sw/game/game.h"
extern uint32_t host_pad, host_fb;
}
static Vsoc_bench_top *t;
static uint64_t now;

struct Pad {                                        // gamepad Pmod: 24 bits every 4 ms, 2 us per bit
    uint32_t word = 0xFFFFFF, phase = 0;
    void step(uint32_t buttons, bool present) {
        uint32_t c = phase % 400000, bit = c / 200;
        if (c == 0) word = 0xFFF000 | (present ? buttons & 0xFFF : 0xFFF);
        t->pmod_clk = bit < 24 && c % 200 >= 100;
        if (bit < 24) t->pmod_data = word >> (23 - bit) & 1;
        t->pmod_latch = c >= 5000 && c < 5100;
        phase++;
    }
};
int main(int argc, char **argv) {
    std::string dir = argc > 1 ? argv[1] : ".";
    int pictures = argc > 2 ? atoi(argv[2]) : 10, every = argc > 3 ? atoi(argv[3]) : 1;
    bool race = argc > 4 && !strcmp(argv[4], "race"), check = argc > 5 && !strcmp(argv[4], "check");
    t = new Vsoc_bench_top;
    auto &mem = t->rootp->soc_bench_top__DOT__ram__DOT__mem;
    if (check) {
        FILE *f = fopen(argv[5], "rb");
        if (!f || !fread(gpu_mem, 1, GPU_MEM_SIZE, f)) return 2;
        fclose(f);
        game_init();
    }
    Pad pad;
    std::vector<uint8_t> img(640 * 480 * 3);
    size_t px = 0;
    int vga = 0, shown = 0, bad = 0, underrun = 0, pins = 0, compared = 0;
    uint32_t on_air = 0;
    uint32_t last_fb = ~0u, buttons = 0, cpu_max = 0, all_max = 0;
    uint64_t cpu_sum = 0, all_sum = 0;
    bool vs_old = true, pix_old = false, fresh = false;
    t->rst_n = 0; t->pmod_data = 1;
    while (shown < pictures) {
        if (now == 20) t->rst_n = 1;
        pad.step(buttons, race);
        t->clk_pix = (now >> 1) & 1;
        t->clk = 1; t->eval();
        t->clk = 0; t->eval();
        now++;
        if (t->con_valid) putchar(t->con_data);
        if (t->trap) { printf("CPU trap\n"); return 1; }
        if (t->clk_pix && !pix_old) {               // a monitor samples the pins with the pixel clock
            if (t->de) on_air = t->rootp->soc_bench_top__DOT__soc__DOT__video__DOT__fb_now;
            if (t->de && px < img.size()) { img[px++] = t->r; img[px++] = t->g; img[px++] = t->b; }
            if (!t->vsync && vs_old) {
                if (px == img.size() && fresh && shown % every == 0) {
                    char n[300]; snprintf(n, sizeof n, "%s/v%05d.ppm", dir.c_str(), shown);
                    FILE *f = fopen(n, "wb"); fprintf(f, "P6\n640 480\n255\n"); fwrite(img.data(), 1, img.size(), f); fclose(f);
                }
                if (px != img.size() && vga > 1) underrun++;
                if (px == img.size() && on_air && shown) {     // pins against memory
                    int d = 0;
                    for (int i = 0; i < 640 * 480; i++) {
                        uint16_t c; uint32_t a = on_air + 2 * i; memcpy(&c, (uint8_t *)&mem[a / 8] + (a & 7), 2);
                        uint8_t e[3] = {(uint8_t)((c >> 11) << 3 | c >> 13), (uint8_t)((c >> 5 & 63) << 2 | (c >> 9 & 3)), (uint8_t)((c & 31) << 3 | (c >> 2 & 7))};
                        d += memcmp(e, &img[3 * i], 3) != 0;
                    }
                    compared++; pins += d != 0;
                    if (d) printf("VGA frame %d: %d pixels differ from memory\n", vga, d);
                }
                fresh = false; px = 0; vga++;
            }
            vs_old = t->vsync;
        }
        pix_old = t->clk_pix;
        const uint32_t *box = &t->mbox[0];
        if (box[14] != last_fb && (box[14] == 0x200000 || box[14] == 0x300000)) {   // the CPU presented a picture
            last_fb = box[14]; fresh = true;
            int32_t tele[16]; memcpy(tele, box, 64);
            if (race) buttons = driver_buttons(tele, shown);
            cpu_sum += box[12]; all_sum += box[13];
            if (shown) { if (box[12] > cpu_max) cpu_max = box[12]; if (box[13] > all_max) all_max = box[13]; }
            int diff = 0;
            if (check) {
                game_frame();
                for (int i = 0; i < 640 * 480; i++) {
                    uint32_t a = last_fb + 2 * i;
                    if (memcmp((uint8_t *)&mem[a / 8] + (a & 7), gpu_mem + a, 2)) diff++;
                }
                bad += diff != 0;
            }
            if (shown % 10 == 0 || diff)
                printf("picture %4d  state %d  lap %d  place %d  speed %3d  clocks CPU %u, all %u  %s\n", shown, tele[0], tele[7] >> 8, tele[7] & 255,
                       tele[4] >> 16, box[12], box[13], check ? diff ? "DIFFERENT" : "identical" : "");
            fflush(stdout);
            shown++;
        }
    }
    printf("%d pictures, %d VGA frames, %llu clocks (%.2f VGA frames per picture)\n", shown, vga, (unsigned long long)now, (double)vga / shown);
    printf("clocks per picture: CPU mean %llu max %u, complete mean %llu max %u, budget 3360000\n",
           (unsigned long long)(cpu_sum / shown), cpu_max, (unsigned long long)(all_sum / shown), all_max);
    if (check) printf(bad ? "FAILED: %d pictures differ from the model\n" : "PASSED: %d pictures differ from the model\n", bad);
    printf("%s: %d of %d VGA frames differ from the picture in memory\n", pins ? "FAILED" : "PASSED", pins, compared);
    if (underrun) printf("FAILED: %d broken VGA frames\n", underrun);
    delete t;
    return bad || underrun || pins;
}
