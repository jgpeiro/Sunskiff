/*
 * hal_host.c - platform layer for a PC: the GPU is the C reference model.
 *
 * host_pad is set by the caller; host_fb tells which picture was finished last.
 * When host_log is set, every command word is stored so that a test bench can
 * replay it on the RTL.
 */
#include "../game/hal.h"
#include "../model/gpu_model.h"
#include <stdio.h>
#include <string.h>

uint32_t host_pad, host_fb;
int32_t  host_debug[16];
FILE    *host_log;                                  /* "c <word>" and "m <addr> <word>" */

void hal_init(void) { gpu_model_reset(); }
void hal_gpu(uint32_t w) {
    if (host_log) fprintf(host_log, "c %08x\n", w);
    gpu_model_write(w);
}
void hal_mem(uint32_t a, const uint32_t *w, int n) {
    int i;
    if (host_log) for (i = 0; i < n; i++) fprintf(host_log, "m %08x %08x\n", a + 4 * i, w[i]);
    memcpy(gpu_mem + a, w, (size_t)n * 4);
}
void hal_present(uint32_t fb) { host_fb = fb; }
uint32_t hal_pad(void) { return host_pad; }
void hal_debug(int s, int32_t v) { host_debug[s & 15] = v; }
void hal_puts(const char *s) { fputs(s, stderr); }
