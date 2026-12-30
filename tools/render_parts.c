/*
 * render_parts.c - pictures for the documentation, drawn by the GPU reference model.
 *
 *   render_parts <assets.bin> <out dir>
 *
 * Writes PPM pictures: every model on its own, the circuit from above, the inside
 * of the GPU (depth, triangle edges, tile lists) and the build-up of one picture.
 */
#define GPU_MAX_TRIS 60000
#define GPU_MAX_BINS 900000
struct vert;
static void on_tri(const void *v, int x0, int x1, int y0, int y1);
#define GPU_MODEL_ON_TRIANGLE(v, x0, x1, y0, y1) on_tri(v, x0, x1, y0, y1)
#include "../sw/model/gpu_model.c"
#include "../sw/game/game.h"
#include "../sw/game/gfx.h"
#include "../sw/game/hal.h"
#include "../sw/platform/driver.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const char *dir;
static uint32_t pad, need, op, darg, snap_on;
static int32_t dbg[16];
static int stage, tiles[15][20];
static uint8_t wire[H][W];

/* ------------------------------------------------------------------ output */
static FILE *ppm(const char *name) {
    char n[300]; FILE *f;
    snprintf(n, sizeof n, "%s/%s.ppm", dir, name);
    f = fopen(n, "wb"); if (!f) exit(1);
    fprintf(f, "P6\n640 480\n255\n"); return f;
}
static void save(const char *name) {                 /* colours, averaged 2 x 2 */
    FILE *f = ppm(name); int i, j, k;
    for (j = 0; j < H; j += 2) for (i = 0; i < W; i += 2) for (k = 16; k >= 0; k -= 8)
        fputc((int)(((cbuf[j][i] >> k & 255) + (cbuf[j][i+1] >> k & 255) + (cbuf[j+1][i] >> k & 255) + (cbuf[j+1][i+1] >> k & 255)) / 4), f);
    fclose(f);
}
static void save_one_sample(const char *name) {
    FILE *f = ppm(name); int i, j, k;
    for (j = 0; j < H; j += 2) for (i = 0; i < W; i += 2) for (k = 16; k >= 0; k -= 8) fputc((int)(cbuf[j][i] >> k & 255), f);
    fclose(f);
}
static void save_depth(const char *name) {
    FILE *f = ppm(name); int i, j;
    for (j = 0; j < H; j += 2) for (i = 0; i < W; i += 2) {
        double z = zbuf[j][i], m = z > 0 ? 4194304.0 / z : 1e9, v = m > 900 ? 0 : 1 - log(m / 3) / log(300);
        v = v < 0 ? 0 : v > 1 ? 1 : v;
        fputc((int)(255 * v), f); fputc((int)(200 * v * v + 20), f); fputc((int)(110 * v + 60 * (1 - v)), f);
    }
    fclose(f);
}
static void line(double x0, double y0, double x1, double y1) {
    double n = fmax(fabs(x1 - x0), fabs(y1 - y0)), i;
    if (n > 6000) return;
    for (i = 0; i <= n; i++) { int x = (int)(x0 + (x1 - x0) * i / (n + 1e-9)), y = (int)(y0 + (y1 - y0) * i / (n + 1e-9)); if (x >= 0 && x < W && y >= 0 && y < H) wire[y][x] = 1; }
}
static void on_tri(const void *p, int x0, int x1, int y0, int y1) {
    const vert_t *const *v = p; int i, j;
    if (!snap_on) return;
    for (j = y0 >> 6; j <= y1 >> 6; j++) for (i = x0 >> 6; i <= x1 >> 6; i++) tiles[j][i]++;
    for (i = 0; i < 3; i++) line(v[i]->sx / 16.0, v[i]->sy / 16.0, v[(i+1)%3]->sx / 16.0, v[(i+1)%3]->sy / 16.0);
}
static void save_wire(const char *name) {
    FILE *f = ppm(name); int i, j;
    for (j = 0; j < H; j += 2) for (i = 0; i < W; i += 2) {
        int v = wire[j][i] + wire[j][i+1] + wire[j+1][i] + wire[j+1][i+1];
        fputc(250 - v * 14, f); fputc(248 - v * 44, f); fputc(250 - v * 38, f);
    }
    fclose(f);
}

/* ---------------------------------------------------------------- platform */
void hal_init(void) { gpu_model_reset(); }
void hal_gpu(uint32_t w) {
    if (snap_on) {
        if (!need) { op = w >> 24; darg = w & 0xFFFFFF; need = (uint32_t[]){0,6,12,5,2,1,1,0}[op & 7]; }
        else if (!--need && op == 5) {               /* a draw call: which part of the picture begins? */
            int road = w >= mesh_info[MESH_ROAD].addr && w < ASSET_BYTES, s = stage;
            if (darg & 256) s = 4;
            else if (w == mesh_info[MESH_SKIFF].addr) s = 3;
            else if (road) s = s < 1 ? 1 : s;
            else if (w >= mesh_info[MESH_TOWER_TWIST].addr && w < mesh_info[MESH_SKY].addr) s = s < 2 ? 2 : s;
            if (s != stage) { char n[16]; snprintf(n, 16, "build%d", stage); save(n); stage = s; }
        }
    }
    gpu_model_write(w);
}
void hal_mem(uint32_t a, const uint32_t *w, int n) { memcpy(gpu_mem + a, w, (size_t)n * 4); }
void hal_present(uint32_t fb) { (void)fb; }
uint32_t hal_pad(void) { return pad; }
void hal_debug(int s, int32_t v) { dbg[s & 15] = v; }
void hal_puts(const char *s) { (void)s; }

/* ------------------------------------------------------------ single models */
static camera_t cam;
static fx fxd(double v) { return (fx)lrint(v * 65536); }
static void view(double ex, double ey, double ez, double ax, double ay, double az, double zoom) {
    int32_t up[3] = { 0, ONE14, 0 }; int k;
    double e[3] = { ex, ey, ez }, a[3] = { ax, ay, az }, l = 0;
    for (k = 0; k < 3; k++) l += (a[k] - e[k]) * (a[k] - e[k]);
    for (k = 0; k < 3; k++) { cam.pos[k] = fxd(e[k]); cam.fwd[k] = (int32_t)lrint((a[k] - e[k]) / sqrt(l) * 16384); }
    if (labs(cam.fwd[1]) > 16300) { up[1] = 0; up[2] = ONE14; }
    vec_cross(cam.right, up, cam.fwd); vec_unit(cam.right); vec_cross(cam.up, cam.fwd, cam.right);
    cam.zoom = fxd(zoom);
    for (k = 0; k < 3; k++) { cam.rx[k] = fxmul(cam.right[k], cam.zoom); cam.uy[k] = fxmul(cam.up[k], cam.zoom); }
}
static void plain(uint32_t rgb) {                    /* even background, no fog */
    int i;
    for (i = 0; i < 64; i++) { gpu_model_write(6u << 24 | i); gpu_model_write(rgb); }
    gfx_begin(MEM_FB0, &cam);
    g.fogk = 0xFFF; g.fogmin = 255;
}
static void put(int mesh, double x, double y, double z, double yaw, int mat) {
    basis_t b = { {(int32_t)(16384 * cos(yaw)), 0, (int32_t)(-16384 * sin(yaw))}, {0, ONE14, 0}, {(int32_t)(16384 * sin(yaw)), 0, (int32_t)(16384 * cos(yaw))} };
    fx p[3] = { fxd(x), fxd(y), fxd(z) }; int32_t v[3];
    if (!gfx_visible(&cam, p, 4000, 30000, v)) return;
    gfx_light(&b); gfx_mesh(&cam, &b, v, mesh, mat, FX(1));
}

int main(int argc, char **argv) {
    FILE *f = argc > 2 ? fopen(argv[1], "rb") : 0; int i, n;
    const uint32_t paper = 0xF6F2F4;
    if (!f || !fread(gpu_mem, 1, GPU_MEM_SIZE, f)) return 1;
    dir = argv[2]; game_init();

    /* one race picture from the inside */
    for (n = 0; n < 262; n++) { pad = driver_buttons(dbg, n); game_frame(); }
    snap_on = 1; game_frame(); snap_on = 0;
    save("final"); save_one_sample("final_1sample"); save_depth("depth"); save_wire("edges");
    { char p[300]; snprintf(p, 300, "%s/tiles.txt", dir); f = fopen(p, "w"); for (n = 0; n < 15; n++) { for (i = 0; i < 20; i++) fprintf(f, "%d ", tiles[n][i]); fprintf(f, "\n"); } fclose(f); }

    /* The sun stands at +z: models are turned by half a turn (yaw PI) and seen from +z. */
    { const double e[4][3] = { {-3.6, 2.8, 7.4}, {-8.4, 1.5, .4}, {-3.6, 2.4, 7.4}, {0, 13.5, .01} }, yaw[4] = { M_PI, 0, 0, 0 };
      for (i = 0; i < 4; i++) { char nm[16]; snprintf(nm, 16, "skiff%d", i); view(e[i][0], e[i][1], e[i][2], 0, .5, i == 3 ? 0 : .2, 1.55); plain(paper); put(MESH_SKIFF, 0, 0, 0, yaw[i], 0); save(nm); } }
    view(-2.2, 9.5, 23, -2.2, 0, 0, 1.9); plain(paper);
    for (i = 0; i < 6; i++) put(MESH_SKIFF, (i % 3 - 1) * 6.3, 0, i < 3 ? 4.4 : -4.6, M_PI + .45, i * 16);
    save("liveries");
    view(-3.4, 2.8, 9.4, 0, .4, 1.6, 1.5); plain(0x2A2236); put(MESH_SKIFF, 0, 0, 0, M_PI, 0); put(MESH_JET, 0, 0, 0, M_PI, 0); save("jets");
    /* city */
    view(0, 150, 400, 0, 88, 0, 1.55); plain(paper);
    for (i = 0; i < 6; i++) put(MESH_TOWER_TWIST + i, (i - 2.5) * 84 + (i == 5 ? 8 : 0), 0, 0, .5, 0);
    save("towers");
    view(0, 17, 84, 0, 6.0, 0, 1.5); plain(paper);
    put(MESH_START_GATE, -24, 0, -14, M_PI + .1, 0); put(MESH_RIB, 27, 0, -14, M_PI - .2, 0);
    put(MESH_BILLBOARD0, -30, -5, 20, M_PI, 0); put(MESH_BILLBOARD2, -9, -5, 24, M_PI, 0); put(MESH_BILLBOARD1, 12, -5, 24, M_PI, 0); put(MESH_BILLBOARD3, 32, -5, 20, M_PI, 0);
    put(MESH_PENNANT, 0, -2, 4, M_PI, 0); put(MESH_PENNANT, 4, -2, 4, M_PI, 0);
    save("props");
    view(-34, 17, 30, 6, 6, 0, 1.5); plain(paper);
    put(MESH_GRANDROOF, 0, 0, 0, .2, 0); put(MESH_GRANDSTAND, 2.2, 0, 10.8, .2, 0); put(MESH_GRANDSTAND, -2.2, 0, -10.8, .2, 0); save("stand");
    view(-4, 18, 92, 0, 2, 0, 1.4); plain(paper);
    put(MESH_AIRSHIP, 0, 4, 0, .3, 0); save("airship");
    /* circuit from above */
    for (n = 0; n < 2; n++) {
        if (n == 0) view(-40, 1080, 66, -40, 0, 66.5, 1.45); else view(-420, 420, 760, -50, 20, 60, 1.75);
        plain(n ? 0x3F6478 : paper);
        for (i = 0; i < TRACK_NODES / TRACK_CHUNK; i++) { const fx *p = track_node[i * 4 + 2].pos; put(MESH_ROAD + i, p[0] / 65536., p[1] / 65536., p[2] / 65536., 0, 0); }
        if (n) for (i = 0; i < INSTANCES; i++) { const instance_t *t = &instances[i]; put(t->mesh, t->pos[0] / 65536., t->pos[1] / 65536., t->pos[2] / 65536., atan2(t->sin, t->cos), 0); }
        save(n ? "world" : "circuit");
    }
    return 0;
}
