/*
 * gpu_model.c - bit-exact C reference model of the Sunskiff GPU.
 *
 * Stage names match the RTL files: vertex, primitive (light + clip), setup,
 * raster, pixel, resolve. Number formats: docs/02_architecture.md, section 3.
 * Triangles are drawn at once instead of being sorted into tiles; the result is
 * the same because every tile keeps the submission order.
 */
#include "gpu_model.h"

#define W  1280                         /* screen size in samples             */
#define H  960
#define ZNEAR 2048                      /* 0.5 m                              */
#ifndef GPU_MODEL_ON_TRIANGLE           /* hook for tools that want to look inside */
#define GPU_MODEL_ON_TRIANGLE(v, x0, x1, y0, y1)
#endif
#define FR 10                           /* fraction bits of plane gradients   */

uint8_t gpu_mem[GPU_MEM_SIZE];
gpu_stats_t gpu_stats;

typedef struct { int32_t x, y, z, a, sx, sy, zi; uint32_t oc; } vert_t;

static struct {
    /* command decoder */
    uint32_t op, arg, n, need, pay[16];
    /* state */
    uint32_t fb, fogk, fogmin, fogc;
    int32_t  sky0, skydx, skydy;
    int32_t  m[9], t[3];
    int32_t  l[3];
    uint32_t amb, sun;
    uint32_t mat[256], matf[256], sky[64];
    vert_t   v[256];
} g;

static uint32_t cbuf[H][W];             /* sample colours, 0x00RRGGBB         */
static uint32_t zbuf[H][W];

/* ---------------------------------------------------------------- helpers */
static int64_t sext(int64_t v, int bits) {
    return (int64_t)((uint64_t)v << (64 - bits)) >> (64 - bits);
}
static uint32_t rd32(uint32_t a) {
    a &= GPU_MEM_SIZE - 1;
    return gpu_mem[a] | gpu_mem[a+1] << 8 | gpu_mem[a+2] << 16 | (uint32_t)gpu_mem[a+3] << 24;
}
#define CH(rgb, i) (((rgb) >> (16 - 8 * (i))) & 255)

/* Sign-magnitude division, saturating to `bits` (gpu_div.v). */
static int64_t sdiv(int64_t num, int64_t den, int bits) {
    uint64_t n = num < 0 ? -(uint64_t)num : (uint64_t)num, q;
    if ((n >> bits) >= (uint64_t)den) q = ((uint64_t)1 << bits) - 1;
    else q = n / (uint64_t)den;
    return num < 0 ? -(int64_t)q : (int64_t)q;
}

/* ----------------------------------------------------------------- vertex */
static uint32_t outcode(const vert_t *v) {
    int32_t g2 = v->z * 2;
    return (v->z < ZNEAR) | (v->x + g2 < 0) << 1 | (g2 - v->x < 0) << 2
         | (v->y + g2 < 0) << 3 | (g2 - v->y < 0) << 4;
}
static void project(vert_t *v) {
    v->sx = (int16_t)(640 * 16 + sdiv((int64_t)v->x * 10240, v->z, 17));
    v->sy = (int16_t)(480 * 16 - sdiv((int64_t)v->y * 10240, v->z, 17));
    v->zi = (int32_t)sdiv((int64_t)1 << 34, v->z, 24);
}

/* ------------------------------------------------------------------ pixel */
typedef struct { uint32_t c; uint32_t alpha, flags; } shade_t;

/* Mix two packed colours: (x*wx + y*wy) >> 8 per channel, wx + wy <= 256. */
static inline uint32_t mix(uint32_t x, uint32_t wx, uint32_t y, uint32_t wy) {
    uint32_t rb = ((x & 0xFF00FF) * wx + (y & 0xFF00FF) * wy) >> 8 & 0xFF00FF;
    uint32_t g  = ((x & 0x00FF00) * wx + (y & 0x00FF00) * wy) >> 8 & 0x00FF00;
    return rb | g;
}

static inline void pixel(uint32_t *cp, uint32_t *zb, int64_t zp, int64_t ap, const shade_t *s, uint32_t blend) {
    int64_t zf = zp >> FR, af = ap >> FR;
    uint32_t zi = zf < 0 ? 0 : zf > 0xFFFFFF ? 0xFFFFFF : (uint32_t)zf, a, c, t = 256;
    if (s->flags & 32) { zi += zi >> 9; if (zi > 0xFFFFFF) zi = 0xFFFFFF; }
    if (!(s->flags & 64) && zi < *zb) return;
    a = af < 0 ? 0 : af > 255 ? 255 : (uint32_t)af;
    a += a >> 7;                                         /* 0..256            */
    if (!(s->flags & 16)) {
        uint64_t f = ((uint64_t)zi * g.fogk) >> 16;
        t = f > 256 ? 256 : (uint32_t)f;
        if (t < g.fogmin) t = g.fogmin;
    }
    if (blend == 0) {
        c = a == 256 ? s->c : mix(s->c, a, 0, 0);
        *cp = t == 256 ? c : mix(c, t, g.fogc, 256 - t);
        *zb = zi;
    } else {
        uint32_t al = (s->alpha * a) >> 8;
        al += al >> 7;
        if (blend == 1) {
            c = t == 256 ? s->c : mix(s->c, t, g.fogc, 256 - t);
            *cp = mix(*cp, 256 - al, c, al);
        } else {                                         /* add, saturate each channel */
            uint32_t d = *cp, rb, gr;
            c = mix(t == 256 ? s->c : mix(s->c, t, 0, 0), al, 0, 0);
            rb = (d & 0xFF00FF) + (c & 0xFF00FF); gr = (d & 0xFF00) + (c & 0xFF00);
            rb |= ((rb & 0x1000100) >> 8) * 255; gr |= ((gr & 0x10000) >> 8) * 255;
            *cp = (rb & 0xFF00FF) | (gr & 0xFF00);
        }
    }
}

/* --------------------------------------------------------- setup + raster */
static void triangle(const vert_t *v0, const vert_t *v1, const vert_t *v2, const shade_t *s) {
    const vert_t *v[3] = { v0, v1, v2 };
    int64_t area = (int64_t)(v1->sx - v0->sx) * (v2->sy - v0->sy)
                 - (int64_t)(v2->sx - v0->sx) * (v1->sy - v0->sy);
    if (area == 0) return;
    if (area < 0) {
        if (!(s->flags & 8)) return;
        v[1] = v2; v[2] = v1; area = -area;
    }
    /* bounding box in samples; sample centres are at 16*i + 8 */
    int minx = v[0]->sx, maxx = minx, miny = v[0]->sy, maxy = miny, k, i, j;
    for (k = 1; k < 3; k++) {
        if (v[k]->sx < minx) minx = v[k]->sx;
        if (v[k]->sx > maxx) maxx = v[k]->sx;
        if (v[k]->sy < miny) miny = v[k]->sy;
        if (v[k]->sy > maxy) maxy = v[k]->sy;
    }
    minx = (minx + 7) >> 4; maxx = (maxx - 8) >> 4;
    miny = (miny + 7) >> 4; maxy = (maxy - 8) >> 4;
    if (minx < 0) minx = 0;
    if (miny < 0) miny = 0;
    if (maxx > W - 1) maxx = W - 1;
    if (maxy > H - 1) maxy = H - 1;
    if (minx > maxx || miny > maxy) return;

    int bins = ((maxx >> 6) - (minx >> 6) + 1) * ((maxy >> 6) - (miny >> 6) + 1);
    if (gpu_stats.tris_out >= GPU_MAX_TRIS || gpu_stats.bins + bins > GPU_MAX_BINS) {
        gpu_stats.overflow++;
        return;
    }
    gpu_stats.tris_out++;
    gpu_stats.bins += bins;
    GPU_MODEL_ON_TRIANGLE(v, minx, maxx, miny, maxy);

    int64_t A[3], B[3], C[3];
    for (k = 0; k < 3; k++) {
        const vert_t *p = v[k], *q = v[(k + 1) % 3];
        A[k] = p->sy - q->sy;
        B[k] = q->sx - p->sx;
        C[k] = (int64_t)p->sx * q->sy - (int64_t)q->sx * p->sy;
        if (!(A[k] > 0 || (A[k] == 0 && B[k] > 0))) C[k] -= 1;     /* fill rule */
        C[k] += 8 * (A[k] + B[k]);
    }
    int64_t dx1 = v[1]->sx - v[0]->sx, dx2 = v[2]->sx - v[0]->sx;
    int64_t dy1 = v[1]->sy - v[0]->sy, dy2 = v[2]->sy - v[0]->sy;
    int64_t dz1 = v[1]->zi - v[0]->zi, dz2 = v[2]->zi - v[0]->zi;
    int64_t da1 = v[1]->a  - v[0]->a,  da2 = v[2]->a  - v[0]->a;
    int64_t zx = sdiv((dz1 * dy2 - dz2 * dy1) << (4 + FR), area, 34);
    int64_t zy = sdiv((dz2 * dx1 - dz1 * dx2) << (4 + FR), area, 34);
    int64_t ax = sdiv((da1 * dy2 - da2 * dy1) << (4 + FR), area, 20);
    int64_t ay = sdiv((da2 * dx1 - da1 * dx2) << (4 + FR), area, 20);
    int64_t X0 = v[0]->sx - 8, Y0 = v[0]->sy - 8;
    int64_t z0 = sext(((int64_t)v[0]->zi << FR) - ((zx * X0 + zy * Y0) >> 4), 40);
    int64_t a0 = sext(((int64_t)v[0]->a  << FR) - ((ax * X0 + ay * Y0) >> 4), 28);

    uint32_t blend = s->flags & 3;
    for (j = miny; j <= maxy; j++) {
        /* The covered samples of a row are one span: solve the three edges for i. */
        int64_t lo = minx, hi = maxx, zp, ap;
        for (k = 0; k < 3; k++) {
            int64_t e = 16 * (A[k] * minx + B[k] * j) + C[k], st = 16 * A[k];
            if (e >= 0) { if (st < 0) { int64_t n = minx + e / -st; if (n < hi) hi = n; } }
            else if (st > 0) { int64_t n = minx + (-e + st - 1) / st; if (n > lo) lo = n; }
            else { hi = -1; break; }
        }
        if (lo > hi) continue;
        zp = sext(z0 + zx * lo + zy * j, 40); ap = sext(a0 + ax * lo + ay * j, 28);
        gpu_stats.samples += (uint32_t)(hi - lo + 1);
        uint32_t *cp = &cbuf[j][lo], *zb = &zbuf[j][lo];
#define SPAN(mode) for (i = (int)lo; i <= hi; i++) { pixel(cp++, zb++, zp, ap, s, mode); zp = sext(zp + zx, 40); ap = sext(ap + ax, 28); }
        if (blend == 0) SPAN(0)
        else if (blend == 1) SPAN(1)
        else SPAN(2)
#undef SPAN
    }
}

/* ------------------------------------------------- primitive: light + clip */
static int32_t plane_dist(const vert_t *v, int p) {
    switch (p) {
    case 0:  return v->z - ZNEAR;
    case 1:  return v->x + 2 * v->z;
    case 2:  return 2 * v->z - v->x;
    case 3:  return v->y + 2 * v->z;
    default: return 2 * v->z - v->y;
    }
}
static void lerp(vert_t *o, const vert_t *in, const vert_t *out, int32_t di, int32_t dn) {
    int64_t t = sdiv((int64_t)di << 16, (int64_t)di - dn, 17);
    o->x = in->x + (int32_t)(((int64_t)(out->x - in->x) * t) >> 16);
    o->y = in->y + (int32_t)(((int64_t)(out->y - in->y) * t) >> 16);
    o->z = in->z + (int32_t)(((int64_t)(out->z - in->z) * t) >> 16);
    o->a = in->a + (int32_t)(((int64_t)(out->a - in->a) * t) >> 16);
}

static void primitive(uint32_t lo, uint32_t hi, uint32_t matbase) {
    const vert_t *v[3] = { &g.v[lo & 255], &g.v[lo >> 8 & 255], &g.v[lo >> 16 & 255] };
    uint32_t mi = ((lo >> 24) + matbase) & 255, k;
    uint32_t any = v[0]->oc | v[1]->oc | v[2]->oc;
    shade_t s = { 0, 0, 0 };
    gpu_stats.tris_in++;
    if (v[0]->oc & v[1]->oc & v[2]->oc) return;
    s.flags = g.matf[mi];
    s.alpha = g.mat[mi] >> 24;
    int32_t nx = (int32_t)(hi << 22) >> 22, ny = (int32_t)(hi << 12) >> 22, nz = (int32_t)(hi << 2) >> 22;
    int32_t d = (nx * g.l[0] + ny * g.l[1] + nz * g.l[2]) >> 14;
    for (k = 0; k < 3; k++) {
        uint32_t c = CH(g.mat[mi], k);
        if (!(s.flags & 4)) {
            int32_t am = CH(g.amb, k), su = CH(g.sun, k);
            int32_t i = d >= 0 ? am + ((su * d) >> 8) : am + ((am * d) >> 9);
            if (i < 0) i = 0;
            if (i > 511) i = 511;
            c = (c * i) >> 7;
            if (c > 255) c = 255;
        }
        s.c = s.c << 8 | c;
    }
    if (!any) { triangle(v[0], v[1], v[2], &s); return; }

    vert_t p[2][10];
    int n = 3, cur = 0, i, pl;
    for (i = 0; i < 3; i++) p[0][i] = *v[i];
    for (pl = 0; pl < 5; pl++) {
        int m = 0;
        if (!(any >> pl & 1)) continue;
        for (i = 0; i < n; i++) {
            const vert_t *a = &p[cur][i], *b = &p[cur][i + 1 == n ? 0 : i + 1];
            int32_t da = plane_dist(a, pl), db = plane_dist(b, pl);
            if (da >= 0) p[!cur][m++] = *a;
            if (da >= 0 && db < 0) lerp(&p[!cur][m++], a, b, da, db);
            if (da < 0 && db >= 0) lerp(&p[!cur][m++], b, a, db, da);
        }
        n = m; cur = !cur;
        if (n < 3) return;
    }
    for (i = 0; i < n; i++) project(&p[cur][i]);
    for (i = 1; i < n - 1; i++) triangle(&p[cur][0], &p[cur][i], &p[cur][i + 1], &s);
}

static void draw(uint32_t arg, uint32_t addr) {
    uint32_t hdr = rd32(addr), nv = hdr & 0xFFFF, nt = hdr >> 16, i;
    addr += 8;
    for (i = 0; i < nv; i++, addr += 8) {
        uint32_t w0 = rd32(addr), w1 = rd32(addr + 4);
        int32_t x = (int16_t)w0, y = (int16_t)(w0 >> 16), z = (int16_t)w1;
        vert_t *v = &g.v[i & 255];
        int32_t *o[3] = { &v->x, &v->y, &v->z };
        int r;
        for (r = 0; r < 3; r++) {
            int64_t acc = (int64_t)g.m[3*r] * x + (int64_t)g.m[3*r+1] * y + (int64_t)g.m[3*r+2] * z;
            *o[r] = (int32_t)(acc >> 10) + g.t[r];
        }
        v->a = w1 >> 16 & 255;
        if (arg & 256) {
            v->sx = (int16_t)(v->x >> 7); v->sy = (int16_t)(v->y >> 7); v->zi = 1 << 23; v->oc = 0;
        } else {
            v->oc = outcode(v);
            if (!v->oc) project(v);
        }
    }
    for (i = 0; i < nt; i++, addr += 8) primitive(rd32(addr), rd32(addr + 4), arg & 255);
}

/* ------------------------------------------------------------ sky, resolve */
static void begin(void) {
    int i, j;
    g.fb = g.pay[0]; g.sky0 = g.pay[1]; g.skydx = g.pay[2]; g.skydy = g.pay[3];
    g.fogc = g.pay[4]; g.fogk = g.pay[5] & 0xFFF; g.fogmin = g.pay[5] >> 16 & 255;
    gpu_stats = (gpu_stats_t){0};
    for (j = 0; j < H; j++)
        for (i = 0; i < W; i += 4) {                    /* one colour per 4 samples */
            int32_t l = (int32_t)((uint32_t)g.sky0 + (uint32_t)g.skydx * i + (uint32_t)g.skydy * j);
            uint32_t idx, f, c0, c1, q;
            if (l < 0) l = 0;
            if (l > (63 << 16) - 1) l = (63 << 16) - 1;
            idx = l >> 16; f = l >> 8 & 255;
            c0 = g.sky[idx]; c1 = g.sky[idx + 1];
            c0 = mix(c0, 256 - f, c1, f);
            for (q = 0; q < 4; q++) { cbuf[j][i + q] = c0; zbuf[j][i + q] = 0; }
        }
}

static const uint8_t bayer[4][4] = { {0,8,2,10}, {12,4,14,6}, {3,11,1,9}, {15,7,13,5} };

static void end(void) {
    int i, j;
    for (j = 0; j < H / 2; j++)
        for (i = 0; i < W / 2; i++) {
            const uint32_t *u = &cbuf[2*j][2*i], *l = &cbuf[2*j+1][2*i], m = 0xFF00FF;
            uint32_t d = bayer[j & 3][i & 3], r, gr, b, a, c;
            uint32_t rb = (u[0] & m) + (u[1] & m) + (l[0] & m) + (l[1] & m);
            uint32_t gs = (u[0] >> 8 & 255) + (u[1] >> 8 & 255) + (l[0] >> 8 & 255) + (l[1] >> 8 & 255);
            r = ((rb >> 16) + 2 * d) >> 5; gr = (gs + d) >> 4; b = ((rb & 0xFFFF) + 2 * d) >> 5;
            if (r > 31) r = 31;
            if (gr > 63) gr = 63;
            if (b > 31) b = 31;
            c = r << 11 | gr << 5 | b;
            a = (g.fb + (uint32_t)(j * 640 + i) * 2) & (GPU_MEM_SIZE - 1);
            gpu_mem[a] = (uint8_t)c; gpu_mem[a + 1] = (uint8_t)(c >> 8);
        }
}

/* --------------------------------------------------------- command decoder */
void gpu_model_reset(void) { g.n = g.need = 0; }

void gpu_model_write(uint32_t w) {
    static const uint8_t len[8] = { 0, 6, 12, 5, 2, 1, 1, 0 };
    int i;
    if (g.need == 0) {
        g.op = w >> 24; g.arg = w & 0xFFFFFF; g.n = 0;
        g.need = g.op < 8 ? len[g.op] : 0;
        if (g.op == 7) end();
        return;
    }
    g.pay[g.n++] = w;
    if (--g.need) return;
    switch (g.op) {
    case 1: begin(); break;
    case 2:
        for (i = 0; i < 9; i++) g.m[i] = (int32_t)sext(g.pay[i], 18);
        for (i = 0; i < 3; i++) g.t[i] = (int32_t)g.pay[9 + i];
        break;
    case 3:
        for (i = 0; i < 3; i++) g.l[i] = (int16_t)g.pay[i];
        g.amb = g.pay[3]; g.sun = g.pay[4];
        break;
    case 4: g.mat[g.arg & 255] = g.pay[0]; g.matf[g.arg & 255] = g.pay[1] & 127; break;
    case 5: draw(g.arg, g.pay[0]); break;
    case 6: g.sky[g.arg & 63] = g.pay[0] & 0xFFFFFF; break;
    }
}
