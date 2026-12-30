/*
 * hal.h - hardware abstraction: everything the game needs from its platform.
 *
 * Implementations: platform/hal_soc.c (PicoRV32 SoC), platform/hal_host.c (PC
 * and browser, on top of the GPU reference model).
 */
#ifndef HAL_H
#define HAL_H
#include <stdint.h>

/* Gamepad bits, same order as the Pmod: B Y Select Start Up Down Left Right A X L R */
enum { PAD_R = 1, PAD_L = 2, PAD_X = 4, PAD_A = 8, PAD_RIGHT = 16, PAD_LEFT = 32, PAD_DOWN = 64,
       PAD_UP = 128, PAD_START = 256, PAD_SELECT = 512, PAD_Y = 1024, PAD_B = 2048, PAD_PRESENT = 4096 };

/* External memory layout (byte offsets) */
#define MEM_ASSETS 0x000000
#define MEM_FB0    0x200000
#define MEM_FB1    0x300000
#define MEM_DYN    0x400000                 /* meshes written every frame        */

void     hal_init(void);
void     hal_gpu(uint32_t word);            /* push one word into the command FIFO */
void     hal_mem(uint32_t addr, const uint32_t *w, int n);   /* write external memory */
void     hal_present(uint32_t fb);          /* wait for the GPU, show the picture */
uint32_t hal_pad(void);
void     hal_debug(int slot, int32_t value);   /* telemetry for test benches (0..15) */
void     hal_puts(const char *s);
#endif
