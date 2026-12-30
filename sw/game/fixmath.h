/*
 * fixmath.h - fixed-point arithmetic for a CPU without a floating point unit.
 *
 * fx   : 16.16 (metres, metres per second, seconds, ratios)
 * 2.14 : directions and matrix elements, 16384 = 1.0
 * angle: 65536 = one turn
 */
#ifndef FIXMATH_H
#define FIXMATH_H
#include <stdint.h>

typedef int32_t fx;
#define FX(x)    ((fx)((x) * 65536.0 + ((x) < 0 ? -0.5 : 0.5)))   /* constants only */
#define ONE14    16384

static inline fx      fxmul(fx a, fx b)            { return (fx)(((int64_t)a * b) >> 16); }
static inline int32_t mul14(int32_t a, int32_t b)  { return (int32_t)(((int64_t)a * b) >> 14); }
static inline int32_t iabs(int32_t v)              { return v < 0 ? -v : v; }
static inline int32_t clampi(int32_t v, int32_t lo, int32_t hi) { return v < lo ? lo : v > hi ? hi : v; }
/* Move v towards target by the fraction k (16.16). */
static inline fx      ease(fx v, fx target, fx k)  { return v + fxmul(target - v, k); }

int32_t  fx_sin(uint32_t angle);                     /* 2.14 */
static inline int32_t fx_cos(uint32_t angle)       { return fx_sin(angle + 16384); }
uint32_t isqrt(uint32_t v);
void     vec_unit(int32_t v[3]);                     /* any scale -> unit length 2.14 */
void     vec_cross(int32_t o[3], const int32_t a[3], const int32_t b[3]);   /* 2.14 */
#endif
