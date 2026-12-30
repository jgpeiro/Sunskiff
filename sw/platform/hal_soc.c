/*
 * hal_soc.c - platform layer for the PicoRV32 SoC (memory map: docs/02_architecture.md).
 */
#include "../game/hal.h"
#include "../game/game.h"

#define REG(a)      (*(volatile uint32_t *)(a))
#define GPU_STATUS  REG(0x10000004)
#define GPU_FIFO    REG(0x10000008)
#define VID_ADDR    REG(0x10010000)
#define VID_BLANKS  REG(0x10010004)
#define PAD_DATA    REG(0x10020000)
#define SYS_CLOCKS  REG(0x10030000)
#define SYS_CONSOLE REG(0x10030004)
#define SYS_MAILBOX ((volatile uint32_t *)0x10030040)
#define EXT_MEM     ((volatile uint32_t *)0x80000000)

static uint32_t shown;                              /* vertical blank of the last picture change */
static uint32_t started;                            /* clock count at the start of the picture */

void hal_init(void) { shown = VID_BLANKS; started = SYS_CLOCKS; }
void hal_gpu(uint32_t w) { GPU_FIFO = w; }          /* the bus waits while the FIFO is full */
void hal_mem(uint32_t a, const uint32_t *w, int n) {
    volatile uint32_t *d = EXT_MEM + a / 4;
    while (n--) *d++ = *w++;
}
uint32_t hal_pad(void) { return PAD_DATA; }
void hal_debug(int s, int32_t v) { SYS_MAILBOX[s & 15] = (uint32_t)v; }
void hal_puts(const char *s) { while (*s) SYS_CONSOLE = (uint32_t)*s++; }

void hal_present(uint32_t fb) {
    SYS_MAILBOX[12] = SYS_CLOCKS - started;         /* clocks used by the CPU ... */
    while (GPU_STATUS & 1) ;
    SYS_MAILBOX[13] = SYS_CLOCKS - started;         /* ... and until the GPU was done */
    VID_ADDR = fb;
    while (VID_BLANKS - shown < 2) ;                /* 60 Hz / 2 = 30 pictures per second */
    shown = VID_BLANKS;
    started = SYS_CLOCKS;
    SYS_MAILBOX[14] = fb;
}

/* The compiler may call these for structure copies. */
void *memset(void *d, int c, unsigned n) { char *p = d; while (n--) *p++ = (char)c; return d; }
void *memcpy(void *d, const void *s, unsigned n) {
    char *p = d; const char *q = s;
    if (!(((uint32_t)p | (uint32_t)q) & 3)) for (; n >= 4; n -= 4, p += 4, q += 4) *(uint32_t *)p = *(const uint32_t *)q;
    while (n--) *p++ = *q++;
    return d;
}

int main(void) {
    game_init();
    for (;;) game_frame();
}
