/*
 * gpu_model.h - C reference model of the Sunskiff GPU.
 *
 * The model consumes the same command words as the hardware FIFO and produces
 * the same RGB565 picture, bit for bit. It is used
 *   - as the golden reference for the RTL (sim/),
 *   - to run the game natively on a PC or in a browser (web/).
 */
#ifndef GPU_MODEL_H
#define GPU_MODEL_H
#include <stdint.h>

#define GPU_MEM_SIZE   (8u << 20)      /* modelled external memory            */
#ifndef GPU_MAX_TRIS                   /* tools/render_parts.c raises the limits */
#define GPU_MAX_TRIS   8192            /* triangle store of the hardware      */
#define GPU_MAX_BINS   32768           /* tile list entries of the hardware   */
#endif

typedef struct {
    uint32_t tris_in, tris_out, bins, samples, overflow;
} gpu_stats_t;

extern uint8_t gpu_mem[GPU_MEM_SIZE];  /* assets and pictures live here       */
extern gpu_stats_t gpu_stats;          /* statistics of the last picture      */

void gpu_model_reset(void);
void gpu_model_write(uint32_t word);   /* one write to the command FIFO       */
#endif
