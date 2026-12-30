/*
 * hud.c - head-up display.
 *
 *   top centre    race clock and best lap        top right     circuit map
 *   top left      laps as bars, standings ladder
 *   bottom left   place                          bottom right  speed fan, turbo charge
 */
#include "hud.h"
#include "gfx.h"

#define PX(n)  ((fx)(n) * 65536)
#define SLANT  FX(0.16)
#define GAUGE  20

static const char *const team[SHIPS] = { "YOU", "OKA", "JUN", "SAF", "COB", "MAD" };
static const char *const ordinal[SHIPS] = { "ST", "ND", "RD", "TH", "TH", "TH" };

static fx advance(char c) {                         /* letter widths in grid steps */
    return c == 'I' ? FX(1.7) : c == ':' || c == '.' || c == '1' ? FX(4.4) : FX(5.6);
}
static void text(const char *s, int x, int y, fx size, int mat) {   /* y = top of the letters */
    fx cx = PX(x);
    for (; *s; s++) {
        int g = glyph_of[(*s - 32) & 127];
        if (*s != ' ' && g >= 0) gfx_flat(MESH_GLYPHS + g, mat, cx, PX(y), size, size, SLANT);
        cx += fxmul(size, advance(*s));
    }
}
static void centred(const char *s, int x, int y, fx size, int mat) {
    fx w = -FX(1.6);
    const char *p;
    for (p = s; *p; p++) w += advance(*p);
    text(s, x - (fxmul(size, w) >> 17), y, size, mat);
}
static void box(int x, int y, int w, int h, int mat) {
    gfx_flat(MESH_H_BOX, mat, PX(x), PX(y), PX(w) / 16, PX(h) / 16, SLANT);
}

static char *number(char *p, int v, int digits) {
    int i;
    for (i = digits - 1; i >= 0; i--) { p[i] = (char)('0' + v % 10); v /= 10; }
    return p + digits;
}
static void clock_text(char *p, int32_t ticks) {     /* m:ss.cc */
    int32_t cs = ticks * 10 / 3;
    p = number(p, cs / 6000, 1); *p++ = ':';
    p = number(p, cs / 100 % 60, 2); *p++ = '.';
    p = number(p, cs % 100, 2); *p = 0;
}

static void draw_clock(const ship_t *s) {
    char t[12];
    box(238, 12, 172, 46, MAT_H_PANEL);
    box(238, 58, 172, 2, MAT_H_EDGE);
    clock_text(t, s->total_ticks);
    text(t, 256, 20, FX(4.6), MAT_H_TEXT);
    box(236, 60, 172, 20, MAT_H_PANEL);
    text("BEST", 252, 65, FX(1.8), MAT_H_DIM);
    if (s->best_ticks) { clock_text(t, s->best_ticks); text(t, 306, 64, FX(2.0), MAT_H_MINT); }
    else text("-:--.--", 306, 64, FX(2.0), MAT_H_DIM);
}

static void draw_laps(const ship_t *s) {
    int lap = s->lap < 1 ? 1 : s->lap, k;
    char t[2] = { (char)('0' + lap), 0 };
    box(28, 12, 176, 30, MAT_H_PANEL);
    text("LAP", 38, 20, FX(2.3), MAT_H_DIM);
    text(t, 80, 17, FX(3.3), MAT_H_TEXT);
    for (k = 0; k < LAPS; k++) {
        box(108 + k * 30, 24, 25, 9, k < lap ? MAT_H_EDGE : MAT_H_SHADOW);
        if (k == lap - 1 && s->lap > 0) {              /* part of this lap still to go */
            int w = 25 - (s->dist >> 16) * 25 / (TRACK_LEN >> 16);
            if (w > 0) box(108 + k * 30 + 25 - w, 24, w, 9, MAT_H_SHADOW);
        }
    }
}

static void draw_ladder(const race_t *r) {
    int i;
    for (i = 0; i < SHIPS; i++) {
        int y = 52 + (r->ship[i].rank - 1) * 19, me = i == 0;
        char t[2] = { (char)('0' + r->ship[i].rank), 0 };
        box(28, y, me ? 74 : 62, 16, MAT_H_PANEL);
        box(28, y, 5, 16, MAT_H_MARK0 + i);
        text(t, 39, y + 3, FX(1.7), MAT_H_DIM);
        text(team[i], 53, y + 3, FX(1.7), me ? MAT_H_TEXT : MAT_H_DIM);
    }
}

static void draw_place(int rank) {
    char t[2] = { (char)('0' + rank), 0 };
    box(36, 376, 122, 82, MAT_H_PANEL);
    box(34, 458, 122, 2, MAT_H_EDGE);
    text(t, 48, 388, FX(9.6), rank == 1 ? MAT_H_EDGE : MAT_H_TEXT);
    text(ordinal[rank - 1], 104, 388, FX(3.2), MAT_H_TEXT);
    text("OF 6", 100, 430, FX(2.4), MAT_H_DIM);
}

static void draw_map(const race_t *r) {
    int i;
    gfx_flat(MESH_H_MAP, 0, PX(560), PX(66), PX(1), PX(1), 0);
    for (i = SHIPS - 1; i >= 0; i--) {
        frame_t f;
        fx x, y;
        track_frame(r->ship[i].dist, &f);
        x = PX(560) + fxmul(f.pos[0] - MAP_X, MAP_K);
        y = PX(66) - fxmul(f.pos[2] - MAP_Z, MAP_K);
        gfx_flat(MESH_H_MARKER, MAT_H_MARK0 + i, x, y, i ? FX(3.4) : FX(5), i ? FX(3.4) : FX(5), 0);
    }
}

static void draw_gauge(const ship_t *s) {
    int k, lit = (s->v >> 16) * GAUGE / 150, v = (int)((s->v >> 8) * 5 >> 8), w;
    char t[6];
    for (k = 0; k < GAUGE; k++) {                       /* mint -> amber -> coral */
        uint32_t c = k < 10 ? 0x8CF5D0 : k < 15 ? 0xFFC060 : 0xFF7A4A;
        gfx_material(MAT_H_ARC0 + k, (k <= lit ? 0xF0000000u | c : 0x80000000u | 0x3A2E50), materials[MAT_H_ARC0].flags);
    }
    gfx_flat(MESH_H_ARC, 0, PX(626), PX(462), PX(1), PX(1), 0);
    *number(t, v, 3) = 0;
    box(548, 404, 84, 50, MAT_H_PANEL);
    text(t, 556, 410, FX(4.4), MAT_H_TEXT);
    text("KM/H", 584, 442, FX(1.7), MAT_H_DIM);
    w = fxmul(s->charge, PX(84)) >> 16;
    box(546, 458, 84, 7, MAT_H_PANEL);
    if (w > 0) box(546, 458, w, 7, s->turbo > FX(0.3) ? MAT_H_HOT : MAT_H_MINT);
}

void hud_race(const race_t *r, uint32_t tick) {
    const ship_t *s = &r->ship[0];
    (void)tick;
    draw_clock(s);
    draw_laps(s);
    draw_ladder(r);
    draw_place(s->rank);
    draw_map(r);
    draw_gauge(s);
}

void hud_title(uint32_t tick, int pad) {
    box(70, 54, 510, 92, MAT_H_PANEL);
    box(68, 146, 510, 4, MAT_H_EDGE);
    box(166, 150, 316, 30, MAT_H_PANEL);
    centred("SUNSKIFF", 324, 68, FX(10.8), MAT_H_TEXT);
    centred("CALA SORREL CIRCUIT", 324, 157, FX(2.5), MAT_H_EDGE);
    if (!pad) centred("DEMO", 320, 440, FX(2.8), MAT_H_DIM);
    else if (tick & 16) centred("PRESS START", 320, 436, FX(3.4), MAT_H_TEXT);
}

void hud_countdown(int left) {
    char t[2] = { (char)('0' + (left + 29) / 30), 0 };
    int f = left % 30;
    if (left > 0 && left <= 90) centred(t, 320, 150, FX(12) + f * FX(0.25), MAT_H_EDGE);
    else if (left <= 0) centred("GO!", 320, 150, FX(12), MAT_H_MINT);
}

void hud_results(const race_t *r, uint32_t tick) {
    int i;
    char t[12];
    box(150, 100, 350, 232, MAT_H_PANEL);
    box(150, 100, 350, 3, MAT_H_EDGE);
    centred(r->ship[0].rank == 1 ? "YOU WIN!" : "FINISH", 326, 114, FX(5), MAT_H_TEXT);
    for (i = 0; i < SHIPS; i++) {
        const ship_t *s = &r->ship[i];
        int y = 162 + (s->rank - 1) * 26, m = i ? MAT_H_DIM : MAT_H_TEXT;
        t[0] = (char)('0' + s->rank); t[1] = 0;
        box(166, y - 2, 6, 20, MAT_H_MARK0 + i);
        text(t, 186, y, FX(2.6), m);
        text(team[i], 214, y, FX(2.6), m);
        if (s->finished) { clock_text(t, s->total_ticks); text(t, 340, y, FX(2.6), m); }
        else text("RACING", 340, y, FX(2.6), MAT_H_DIM);
    }
    if (tick & 16) centred("PRESS START", 320, 436, FX(3), MAT_H_TEXT);
}
