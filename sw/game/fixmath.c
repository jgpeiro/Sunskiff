/*
 * fixmath.c - sine table and square root for fixmath.h.
 */
#include "fixmath.h"

/* sin(0..90 degrees) in 64 steps, 2.14 */
static const int16_t quarter[65] = {
    0, 402, 804, 1205, 1606, 2006, 2404, 2801, 3196, 3590, 3981, 4370, 4756, 5139, 5520, 5897,
    6270, 6639, 7005, 7366, 7723, 8076, 8423, 8765, 9102, 9434, 9760, 10080, 10394, 10702,
    11003, 11297, 11585, 11866, 12140, 12406, 12665, 12916, 13160, 13395, 13623, 13842, 14053,
    14256, 14449, 14635, 14811, 14978, 15137, 15286, 15426, 15557, 15679, 15791, 15893, 15986,
    16069, 16143, 16207, 16261, 16305, 16340, 16364, 16379, 16384
};

int32_t fx_sin(uint32_t a) {
    uint32_t i = (a >> 8) & 63, f = a & 255, q = (a >> 14) & 3;
    int32_t v;
    if (q & 1) v = quarter[64 - i] + (((quarter[63 - i] - quarter[64 - i]) * (int32_t)f) >> 8);
    else       v = quarter[i] + (((quarter[i + 1] - quarter[i]) * (int32_t)f) >> 8);
    return q & 2 ? -v : v;
}

uint32_t isqrt(uint32_t v) {
    uint32_t r = 0, b = 1u << 30;
    while (b > v) b >>= 2;
    for (; b; b >>= 2) {
        if (v >= r + b) { v -= r + b; r = (r >> 1) + b; }
        else r >>= 1;
    }
    return r;
}

void vec_unit(int32_t v[3]) {
    int32_t m = iabs(v[0]) | iabs(v[1]) | iabs(v[2]);
    int i;
    uint32_t len;
    if (!m) return;
    while (m > 16383) { for (i = 0; i < 3; i++) v[i] >>= 1; m >>= 1; }    /* squares stay below 2^30 */
    while (m < 8192)  { for (i = 0; i < 3; i++) v[i] *= 2;  m *= 2; }     /* short vectors keep their precision */
    len = isqrt((uint32_t)(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]));
    if (!len) len = 1;
    for (i = 0; i < 3; i++) v[i] = (v[i] * 16384) / (int32_t)len;
}

void vec_cross(int32_t o[3], const int32_t a[3], const int32_t b[3]) {
    o[0] = (a[1] * b[2] - a[2] * b[1]) >> 14;
    o[1] = (a[2] * b[0] - a[0] * b[2]) >> 14;
    o[2] = (a[0] * b[1] - a[1] * b[0]) >> 14;
}
