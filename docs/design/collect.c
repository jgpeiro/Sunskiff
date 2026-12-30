/*
 * collect.c - numbers for the charts: runs a race on the reference model and prints
 * one line per picture: tick state dist x v yaw curv lap rank charge line tris_in tris bins samples
 */
#include "../../sw/game/game.h"
#include "../../sw/model/gpu_model.h"
#include "../../sw/platform/driver.h"
#include <stdio.h>
extern uint32_t host_pad;
extern int32_t host_debug[16];
int main(int argc, char **argv) {
    FILE *f = fopen(argv[1], "rb"); int n, *d = host_debug;
    if (argc < 2 || !f || !fread(gpu_mem, 1, GPU_MEM_SIZE, f)) return 1;
    game_init();
    for (n = 0; n < 2700; n++) {
        host_pad = driver_buttons(host_debug, n); game_frame();
        printf("%d %d %.3f %.3f %.3f %.4f %.6f %d %d %.3f %.3f %u %u %u %u\n", n, d[0], d[2] / 65536., d[3] / 65536., d[4] / 65536., d[5] / 65536., d[6] / 16777216., d[7] >> 8, d[7] & 255, d[8] / 65536., d[9] / 65536.,
               gpu_stats.tris_in, gpu_stats.tris_out, gpu_stats.bins, gpu_stats.samples);
    }
    return 0;
}
