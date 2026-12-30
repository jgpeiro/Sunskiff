/*
 * hal_web.c - platform layer for the browser (WebAssembly, no C library).
 * web/index.html calls web_init once and web_frame 30 times per second.
 */
#include "../sw/game/hal.h"
#include "../sw/game/game.h"
#include "../sw/model/gpu_model.h"

static uint32_t pad, shown;
static uint32_t rgba[640 * 480];

void hal_init(void) { gpu_model_reset(); }
void hal_gpu(uint32_t w) { gpu_model_write(w); }
void hal_mem(uint32_t a, const uint32_t *w, int n) { uint32_t *d = (uint32_t *)(gpu_mem + a); while (n--) *d++ = *w++; }
void hal_present(uint32_t fb) { shown = fb; }
uint32_t hal_pad(void) { return pad; }
void hal_debug(int s, int32_t v) { (void)s; (void)v; }
void hal_puts(const char *s) { (void)s; }

#define EXPORT(n) __attribute__((export_name(#n)))
EXPORT(web_memory) uint8_t *web_memory(void) { return gpu_mem; }
EXPORT(web_init) void web_init(void) { game_init(); }
EXPORT(web_frame) uint32_t *web_frame(uint32_t buttons) {
    int i;
    const uint16_t *p;
    pad = buttons;
    game_frame();
    p = (const uint16_t *)(gpu_mem + shown);
    for (i = 0; i < 640 * 480; i++) {
        uint32_t c = p[i], r = c >> 11, g = c >> 5 & 63, b = c & 31;
        rgba[i] = 0xFF000000u | (b << 3 | b >> 2) << 16 | (g << 2 | g >> 4) << 8 | (r << 3 | r >> 2);
    }
    return rgba;
}
void *memset(void *d, int c, unsigned long n) { char *p = d; while (n--) *p++ = (char)c; return d; }
void *memcpy(void *d, const void *s, unsigned long n) { char *p = d; const char *q = s; while (n--) *p++ = *q++; return d; }
