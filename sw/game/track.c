/*
 * track.c - geometry queries on the circuit nodes exported by the asset tools.
 *
 * "dist" runs along the centre line and is 0 at the start gate.
 */
#include "track.h"

#define INV_STEP ((uint32_t)((1ull << 48) / TRACK_STEP))

fx track_wrap(fx d) {
    while (d < 0) d += TRACK_LEN;
    while (d >= TRACK_LEN) d -= TRACK_LEN;
    return d;
}

fx track_delta(fx a, fx b) {
    fx d = a - b;
    if (d > TRACK_LEN / 2) d -= TRACK_LEN;
    if (d < -TRACK_LEN / 2) d += TRACK_LEN;
    return d;
}

void track_frame(fx dist, frame_t *f) {
    uint32_t d = (uint32_t)track_wrap(dist), i = d / TRACK_STEP, r = d - i * TRACK_STEP;
    int32_t t = (int32_t)(((uint64_t)r * INV_STEP) >> 34);          /* 0..16383 */
    const node_t *a, *b;
    int k;
    i += TRACK_GATE;
    if (i >= TRACK_NODES) i -= TRACK_NODES;
    a = &track_node[i];
    b = &track_node[i + 1 == TRACK_NODES ? 0 : i + 1];
    for (k = 0; k < 3; k++) {
        f->pos[k]   = a->pos[k]   + mul14(b->pos[k] - a->pos[k], t);
        f->tan[k]   = a->tan[k]   + (((b->tan[k] - a->tan[k]) * t) >> 14);
        f->right[k] = a->right[k] + (((b->right[k] - a->right[k]) * t) >> 14);
        f->up[k]    = a->up[k]    + (((b->up[k] - a->up[k]) * t) >> 14);
    }
    f->curv = a->curv + mul14(b->curv - a->curv, t);
    f->line = (a->line + (((b->line - a->line) * t) >> 14)) * 256;
}

void track_point(const frame_t *f, fx x, fx h, fx out[3]) {
    int k;
    for (k = 0; k < 3; k++) out[k] = f->pos[k] + mul14(x, f->right[k]) + mul14(h, f->up[k]);
}
