/*
 * gfx.c - GPU command encoder: matrices, lights, materials, draw calls.
 */
#include "gfx.h"
#include "hal.h"

enum { OP_BEGIN = 1, OP_MATRIX, OP_LIGHT, OP_MATERIAL, OP_DRAW, OP_SKY, OP_END };
#define CMD(op, arg) hal_gpu((uint32_t)(op) << 24 | (uint32_t)(arg))
#define FLAT_SPACE 256                              /* DRAW: screen coordinates  */

void gfx_material(int i, uint32_t argb, uint32_t flags) {
    CMD(OP_MATERIAL, i); hal_gpu(argb); hal_gpu(flags);
}

void gfx_init(void) {
    int i;
    for (i = 0; i < 256; i++) gfx_material(i, materials[i].rgba, materials[i].flags);
    for (i = 0; i < 64; i++) { CMD(OP_SKY, i); hal_gpu(sky_table[i]); }
}

void gfx_begin(uint32_t fb, const camera_t *c) {
    /* The sky level grows linearly over the screen: SKY_HORIZON on the horizon,
     * 0 at 40 degrees above it. It follows from the view ray's slope. */
    int32_t k = 52 * 65536 / 640;                   /* level per sample when level */
    int32_t dy = mul14(k, c->up[1]), dx = -mul14(k, c->right[1]);
    int32_t mid = (SKY_HORIZON << 16) - mul14(k * 640, c->fwd[1]);
    dx = (int32_t)(((int64_t)dx << 16) / c->zoom);
    dy = (int32_t)(((int64_t)dy << 16) / c->zoom);
    CMD(OP_BEGIN, 0);
    hal_gpu(fb);
    hal_gpu((uint32_t)(mid - dx * 640 - dy * 480));
    hal_gpu((uint32_t)dx);
    hal_gpu((uint32_t)dy);
    hal_gpu(FOG_RGB);
    hal_gpu(40u << 16 | 640);                       /* clear up to 160 m, then fade */
}

void gfx_end(void) { CMD(OP_END, 0); }

int gfx_visible(const camera_t *c, const fx pos[3], int radius, int far, int32_t view[3]) {
    int32_t d[3], r = radius << 12, k;
    for (k = 0; k < 3; k++) d[k] = (pos[k] - c->pos[k]) >> 4;                 /* 20.12 */
    view[2] = mul14(d[0], c->fwd[0]) + mul14(d[1], c->fwd[1]) + mul14(d[2], c->fwd[2]);
    if (view[2] < -r || view[2] - r > far << 12) return 0;
    view[0] = mul14(d[0], c->rx[0]) + mul14(d[1], c->rx[1]) + mul14(d[2], c->rx[2]);
    if (iabs(view[0]) - r - r / 2 > view[2]) return 0;
    view[1] = mul14(d[0], c->uy[0]) + mul14(d[1], c->uy[1]) + mul14(d[2], c->uy[2]);
    if (iabs(view[1]) - r - r / 2 > view[2]) return 0;
    return 1;
}

void gfx_light(const basis_t *b) {
    static const int32_t sun[3] = { SUN_X, SUN_Y, SUN_Z };
    const int32_t *ax[3];
    int i;
    CMD(OP_LIGHT, 0);
    if (!b) for (i = 0; i < 3; i++) hal_gpu((uint32_t)sun[i]);
    else {
        ax[0] = b->right; ax[1] = b->up; ax[2] = b->fwd;
        for (i = 0; i < 3; i++) hal_gpu((uint32_t)((ax[i][0] * sun[0] + ax[i][1] * sun[1] + ax[i][2] * sun[2]) >> 14));
    }
    hal_gpu(AMBIENT_RGB);
    hal_gpu(SUN_RGB);
}

static int32_t dot14(const int32_t a[3], const int32_t b[3]) {
    return (a[0] * b[0] + a[1] * b[1] + a[2] * b[2]) >> 14;
}

void gfx_mesh_at(const camera_t *c, const basis_t *b, const int32_t view[3], uint32_t addr, int units, int matbase, fx scale) {
    const int32_t *row[3] = { c->rx, c->uy, c->fwd };
    int i;
    /* Vertices have `units` steps per metre; 256 gives a matrix scale of 1. */
    fx s = units == 256 ? scale : units == 64 ? scale * 4 : scale / 4;
    CMD(OP_MATRIX, 0);
    for (i = 0; i < 3; i++) {
        const int32_t *r = row[i];
        int32_t m0 = r[0], m1 = r[1], m2 = r[2];
        if (b) { m0 = dot14(r, b->right); m1 = dot14(r, b->up); m2 = dot14(r, b->fwd); }
        if (s != FX(1)) { m0 = fxmul(m0, s); m1 = fxmul(m1, s); m2 = fxmul(m2, s); }
        hal_gpu((uint32_t)m0); hal_gpu((uint32_t)m1); hal_gpu((uint32_t)m2);
    }
    for (i = 0; i < 3; i++) hal_gpu((uint32_t)view[i]);
    CMD(OP_DRAW, matbase & 255);
    hal_gpu(addr);
}

void gfx_mesh(const camera_t *c, const basis_t *b, const int32_t view[3], int mesh, int matbase, fx scale) {
    gfx_mesh_at(c, b, view, MEM_ASSETS + mesh_info[mesh].addr, mesh_info[mesh].scale, matbase, scale);
}

void gfx_flat(int mesh, int mat, fx x, fx y, fx sx, fx sy, fx slant) {
    int q = mesh_info[mesh].scale == 1024 ? 4 : 2;  /* 16.16 pixels -> matrix scale */
    CMD(OP_MATRIX, 0);
    hal_gpu((uint32_t)(sx >> q)); hal_gpu((uint32_t)(-fxmul(sy, slant) >> q)); hal_gpu(0);
    hal_gpu(0); hal_gpu((uint32_t)(sy >> q)); hal_gpu(0);
    hal_gpu(0); hal_gpu(0); hal_gpu(0);
    hal_gpu((uint32_t)(x >> 4)); hal_gpu((uint32_t)(y >> 4)); hal_gpu(0);
    CMD(OP_DRAW, FLAT_SPACE | (mat & 255));
    hal_gpu(MEM_ASSETS + mesh_info[mesh].addr);
}
