/*
 * scene.c - decides what is visible and submits it to the GPU.
 *
 * Order: sky, opaque world, then everything blended (shadows, trails, jets).
 * Light trails are the only geometry built by the CPU: a ribbon per ship is
 * written to external memory each picture, alternating between two buffers.
 */
#include "scene.h"
#include "hal.h"

#define TRAIL 14                                    /* points per light trail    */
#define NEAR_ROAD (120 << 12)                       /* detailed road up to 120 m */
enum { SHIP_TRAIL_MAT = 11 };

static fx  trail[SHIPS][TRAIL][3];
static int trail_head, trail_len;

static void ship_pose(const ship_t *s, frame_t *f, basis_t *b, fx pos[3]) {
    int32_t sy = mul14(s->yaw, ONE14) >> 2, cy, sr = s->roll >> 2, cr, k;     /* small angles, 2.14 */
    fx h = FX(0.75) + fx_sin((uint32_t)fxmul(s->bob, FX(0.7))) * 4 / 11;
    sy += sy / 3;                                   /* the hull turns further than the path */
    cy = ONE14 - ((sy * sy) >> 15);
    cr = ONE14 - ((sr * sr) >> 15);
    track_frame(s->dist, f);
    track_point(f, s->x, h, pos);
    for (k = 0; k < 3; k++) {
        int32_t r = (f->right[k] * cy - f->tan[k] * sy) >> 14;
        b->fwd[k]   = (f->tan[k] * cy + f->right[k] * sy) >> 14;
        b->right[k] = (r * cr + f->up[k] * sr) >> 14;
        b->up[k]    = (f->up[k] * cr - r * sr) >> 14;
    }
}

void scene_reset(const race_t *r) {
    (void)r;
    trail_head = trail_len = 0;
}

static void draw_sky(const camera_t *c) {
    static const int32_t here[3] = { 0, 0, 0 };
    gfx_light(0);
    gfx_mesh(c, 0, here, MESH_SKY, 0, FX(1));
    gfx_mesh(c, 0, here, MESH_SEA, 0, FX(1));
    gfx_mesh(c, 0, here, MESH_SKYLINE, 0, FX(1));
    gfx_mesh(c, 0, here, MESH_CLOUDS, 0, FX(1));
}

static void draw_road(const camera_t *c) {
    int32_t view[3];
    int k;
    for (k = 0; k < TRACK_NODES / TRACK_CHUNK; k++) {
        const fx *p = track_node[k * TRACK_CHUNK + TRACK_CHUNK / 2].pos;
        if (gfx_visible(c, p, 24, 560, view))
            gfx_mesh(c, 0, view, (view[2] < NEAR_ROAD ? MESH_ROAD : MESH_ROADFAR) + k, 0, FX(1));
    }
}

static void draw_instances(const camera_t *c) {
    basis_t b = { {0, 0, 0}, {0, ONE14, 0}, {0, 0, 0} };
    int32_t view[3];
    int k;
    for (k = 0; k < INSTANCES; k++) {
        const instance_t *i = &instances[k];
        if (!gfx_visible(c, i->pos, mesh_info[i->mesh].radius, i->far, view)) continue;
        b.right[0] = i->cos; b.right[2] = -i->sin;
        b.fwd[0] = i->sin;   b.fwd[2] = i->cos;
        gfx_light(&b);
        gfx_mesh(c, &b, view, i->mesh, 0, i->scale * 4);
    }
}

/* Ribbon mesh for the light trail of one ship, relative to the ship. */
static void draw_trail(const camera_t *c, int ship, const fx pos[3], const frame_t *f, const int32_t view[3], uint32_t tick) {
    static const basis_t *world = 0;
    uint32_t w[2 * (1 + 2 * TRAIL + 2 * (TRAIL - 1))], *p = w;
    uint32_t addr = MEM_DYN + ((tick & 1) * SHIPS + (uint32_t)ship) * 1024;
    int n = trail_len, i, k, s;
    if (n < 2) return;
    *p++ = (uint32_t)((2 * (n - 1)) << 16 | 2 * n); *p++ = 0;
    for (i = 0; i < n; i++) {
        const fx *q = trail[ship][(trail_head - 1 - i + 2 * TRAIL) % TRAIL];
        for (s = -1; s <= 1; s += 2) {
            int32_t v[3];
            for (k = 0; k < 3; k++)                 /* 0.5 m wide, slightly tilted, 1/64 m */
                v[k] = clampi(((q[k] - pos[k]) >> 10) + s * ((f->right[k] * 16 + f->up[k] * 9) >> 14), -32000, 32000);
            *p++ = (v[0] & 0xFFFF) | (uint32_t)v[1] << 16;
            *p++ = (v[2] & 0xFFFF) | (uint32_t)(255 - i * 255 / (n - 1)) << 16;
        }
    }
    for (i = 0; i < n - 1; i++) {
        uint32_t a = (uint32_t)i * 2;
        *p++ = a | (a + 1) << 8 | (a + 2) << 16 | SHIP_TRAIL_MAT << 24; *p++ = 0;
        *p++ = (a + 1) | (a + 3) << 8 | (a + 2) << 16 | SHIP_TRAIL_MAT << 24; *p++ = 0;
    }
    hal_mem(addr, w, (int)(p - w));
    gfx_mesh_at(c, world, view, addr, 64, ship * 16, FX(1));
}

static void draw_ships(const camera_t *c, const race_t *r, uint32_t tick) {
    static basis_t b[SHIPS];
    static frame_t f[SHIPS];
    fx pos[SHIPS][3], q[3];
    int32_t view[SHIPS][3], v2[3];
    int seen[SHIPS], i, k;

    for (i = 0; i < SHIPS; i++) {
        ship_pose(&r->ship[i], &f[i], &b[i], pos[i]);
        for (k = 0; k < 3; k++) trail[i][trail_head][k] = pos[i][k] + mul14(FX(0.8), b[i].up[k]) - mul14(FX(3.1), b[i].fwd[k]);
        seen[i] = gfx_visible(c, pos[i], 50, 500, view[i]);
    }
    trail_head = (trail_head + 1) % TRAIL;
    if (trail_len < TRAIL) trail_len++;

    for (i = 0; i < SHIPS; i++) {
        if (!seen[i]) continue;
        gfx_light(&b[i]);
        gfx_mesh(c, &b[i], view[i], MESH_SKIFF, i * 16, FX(1));
    }
    for (i = 0; i < SHIPS; i++) {                   /* shadow lies flat on the road */
        basis_t flat = b[i];
        if (!seen[i]) continue;
        for (k = 0; k < 3; k++) { flat.up[k] = f[i].up[k]; flat.right[k] = f[i].right[k]; }
        track_point(&f[i], r->ship[i].x, FX(0.03), q);
        if (gfx_visible(c, q, 8, 260, v2)) gfx_mesh(c, &flat, v2, MESH_SKIFFSHADOW, MAT_SHIPSHADOW, FX(1.08));
    }
    for (i = 0; i < SHIPS; i++) {
        const ship_t *s = &r->ship[i];
        basis_t j = b[i];
        fx len = fxmul(s->v, FX(1 / 95.0)) + s->turbo + (s->kick > 0 ? FX(0.6) : 0);
        if (!seen[i]) continue;
        if (i) draw_trail(c, i, pos[i], &f[i], view[i], tick);
        len += fxmul(len, (tick * 13 & 7) * FX(0.02));                  /* flicker */
        if (len > FX(1.9)) len = FX(1.9);
        if (len < FX(0.1)) continue;
        for (k = 0; k < 3; k++) {                   /* stretch along the axis, keep the nozzle in place */
            j.fwd[k] = fxmul(j.fwd[k], len);
            q[k] = pos[i][k] + mul14(fxmul(FX(3.1), len - FX(1)), b[i].fwd[k]);
        }
        gfx_visible(c, q, 50, 500, v2);
        gfx_mesh(c, &j, v2, MESH_JET, i * 16, FX(1));
        if (s->spark > 0) {
            track_point(&f[i], s->x + (s->x > 0 ? FX(2.2) : FX(-2.2)), FX(0.8), q);
            if (gfx_visible(c, q, 3, 200, v2)) gfx_mesh(c, &b[i], v2, MESH_SPARK, MAT_SPARK, FX(1) + (tick & 3) * FX(0.3));
        }
    }
}

/* Streaks rush past in a tunnel around the road; they fade in with speed. */
static void draw_streaks(const camera_t *c, const ship_t *s) {
    int32_t view[3], a = (s->v - FX(70)) >> 16;
    frame_t f;
    basis_t b;
    fx p[3], phase;
    int k;
    if (a <= 0) return;
    a = clampi(a * 4, 0, 200);
    gfx_material(MAT_STREAK, (uint32_t)a << 24 | (materials[MAT_STREAK].rgba & 0xFFFFFF), materials[MAT_STREAK].flags);
    phase = s->dist % FX(40);
    for (k = 0; k < 2; k++) {
        track_frame(s->dist - phase + k * FX(40), &f);
        track_point(&f, 0, 0, p);
        { int i; for (i = 0; i < 3; i++) { b.right[i] = f.right[i]; b.up[i] = f.up[i]; b.fwd[i] = f.tan[i]; } }
        if (gfx_visible(c, p, 60, 200, view)) gfx_mesh(c, &b, view, MESH_STREAKS, 0, FX(1));
    }
}

void scene_draw(const camera_t *c, const race_t *r, uint32_t tick) {
    int32_t pulse = 150 + (fx_sin(tick * 3000) * 100 >> 14);
    gfx_material(MAT_BOOSTGLOW, (uint32_t)pulse << 24 | (materials[MAT_BOOSTGLOW].rgba & 0xFFFFFF), materials[MAT_BOOSTGLOW].flags);
    draw_sky(c);
    draw_road(c);
    draw_instances(c);
    draw_ships(c, r, tick);
    draw_streaks(c, &r->ship[0]);
}
