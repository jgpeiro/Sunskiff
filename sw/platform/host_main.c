/*
 * host_main.c - runs the game on a PC without a window and saves pictures.
 *
 *   sunskiff_host <assets.bin> <out dir> <first> <last> <step> [race]
 *
 * Saves pictures first..last (every step-th) as PPM. With "race" a simple
 * driver presses gamepad buttons; otherwise the demo mode runs.
 */
#include "../game/game.h"
#include "../game/hal.h"
#include "../model/gpu_model.h"
#include "driver.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

extern uint32_t host_pad, host_fb;
extern int32_t host_debug[16];
extern FILE *host_log;

static void save(const char *dir, int n) {
    char name[256];
    FILE *f;
    int i;
    snprintf(name, sizeof name, "%s/f%05d.ppm", dir, n);
    f = fopen(name, "wb");
    if (!f) { perror(name); exit(1); }
    fprintf(f, "P6\n640 480\n255\n");
    for (i = 0; i < 640 * 480; i++) {
        unsigned c = gpu_mem[host_fb + 2 * i] | gpu_mem[host_fb + 2 * i + 1] << 8, r = c >> 11, g = c >> 5 & 63, b = c & 31;
        fputc((int)(r << 3 | r >> 2), f); fputc((int)(g << 2 | g >> 4), f); fputc((int)(b << 3 | b >> 2), f);
    }
    fclose(f);
}

int main(int argc, char **argv) {
    FILE *f = argc > 5 ? fopen(argv[1], "rb") : 0;
    int first, last, step, n, race;
    uint32_t tmax = 0, bmax = 0, over = 0, vmax = 0;
    if (!f) { fprintf(stderr, "usage: %s assets.bin outdir first last step [race] [log]\n", argv[0]); return 1; }
    if (!fread(gpu_mem, 1, GPU_MEM_SIZE, f)) return 1;
    fclose(f);
    first = atoi(argv[3]); last = atoi(argv[4]); step = atoi(argv[5]);
    race = argc > 6 && !strcmp(argv[6], "race");
    if (argc > 7) host_log = fopen(argv[7], "w");
    game_init();
    for (n = 0; n <= last; n++) {
        if (race) host_pad = driver_buttons(host_debug, n);
        game_frame();
        if (gpu_stats.tris_out > tmax) tmax = gpu_stats.tris_out;
        if (gpu_stats.bins > bmax) bmax = gpu_stats.bins;
        if (gpu_stats.samples > vmax) vmax = gpu_stats.samples;
        over += gpu_stats.overflow;
        if (n >= first && (n - first) % step == 0) save(argv[2], n);
        if (n % 300 == 0) fprintf(stderr, "frame %d state %d lap %d rank %d speed %d tris %u/%u bins %u samples %u\n", n, host_debug[0],
            host_debug[7] >> 8, host_debug[7] & 255, host_debug[4] >> 16, gpu_stats.tris_out, gpu_stats.tris_in, gpu_stats.bins, gpu_stats.samples);
    }
    fprintf(stderr, "max: tris %u bins %u samples %u, overflow %u\n", tmax, bmax, vmax, over);
    if (host_log) fclose(host_log);
    return 0;
}
