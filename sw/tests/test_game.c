/*
 * test_game.c - unit tests of the game rules. Runs on a PC, no graphics.
 */
#include "../game/race.h"
#include "../platform/driver.h"
#include <math.h>
#include <stdio.h>
#include <string.h>

static int checks, failed;
#define CHECK(c, ...) do { checks++; if (!(c)) { failed++; printf("  FAILED %s:%d: ", __func__, __LINE__); printf(__VA_ARGS__); printf("\n"); } } while (0)

static void test_fixmath(void) {
    int i;
    for (i = 0; i < 65536; i += 97)
        CHECK(fabs(fx_sin((uint32_t)i) / 16384.0 - sin(i * 2 * M_PI / 65536)) < 0.0005, "sin(%d)", i);
    for (i = 0; i < 100000; i += 13) CHECK(isqrt((uint32_t)i * 7919u) == (uint32_t)sqrt((double)(uint32_t)(i * 7919u)), "sqrt %d", i);
    for (i = 1; i < 2000; i += 7) {
        int32_t v[3] = { i * 131, -i * 77, i * i };
        vec_unit(v);
        CHECK(fabs(sqrt((double)v[0] * v[0] + (double)v[1] * v[1] + (double)v[2] * v[2]) - 16384) < 40, "unit vector %d", i);
    }
}

static void test_track(void) {
    frame_t f, g;
    fx d;
    int k;
    for (d = 0; d < TRACK_LEN; d += FX(3.7)) {
        double tt = 0, tr = 0, gap = 0;
        track_frame(d, &f); track_frame(d + FX(1), &g);
        for (k = 0; k < 3; k++) { tt += (double)f.tan[k] * f.tan[k]; tr += (double)f.tan[k] * f.right[k]; gap += pow((g.pos[k] - f.pos[k]) / 65536.0, 2); }
        CHECK(fabs(sqrt(tt) - 16384) < 300, "tangent length at %d", d >> 16);
        CHECK(fabs(tr) / 16384 < 400, "axes not square at %d", d >> 16);
        CHECK(fabs(sqrt(gap) - 1) < 0.08, "jump of the centre line at %d: %f m", d >> 16, sqrt(gap));
    }
    CHECK(track_wrap(-FX(1)) == TRACK_LEN - FX(1), "wrap");
    CHECK(track_delta(FX(5), TRACK_LEN - FX(5)) == FX(10), "distance over the start line");
}

static void test_ship(void) {
    controls_t c = { 0, FX(1), 0, 0, 0 };
    ship_t s = { 0 }, t;
    int i;
    s.dist = FX(5);
    for (i = 0; i < 60; i++) ship_step(&s, &c);
    CHECK(s.v > FX(55) && s.v < FX(125), "speed after 2 s: %d m/s", s.v >> 16);
    t = s; c.steer = FX(1);
    for (i = 0; i < 10; i++) ship_step(&t, &c);
    CHECK(t.x > s.x, "steering right moves right");
    for (i = 0; i < 200; i++) { ship_step(&t, &c); CHECK(iabs(t.x) <= TRACK_HALF, "left the road"); }
    t = s; c.steer = 0;
    { ship_t u = s; controls_t b = c; b.brake_l = b.brake_r = 1; for (i = 0; i < 20; i++) { ship_step(&t, &c); ship_step(&u, &b); } CHECK(u.v < t.v - FX(10), "air brakes slow down"); }
    memset(&t, 0, sizeof t);                         /* boost plate */
    t.dist = track_wrap((boost_pads[0][0] - TRACK_GATE) * TRACK_STEP - FX(30)); t.x = boost_pads[0][1] * FX(1); t.v = FX(90);
    for (i = 0; i < 15; i++) ship_step(&t, &(controls_t){ 0, FX(1), 0, 0, 0 });
    CHECK(t.charge > FX(0.3) && t.v > FX(95), "boost plate: charge %d, speed %d", t.charge, t.v >> 16);
    { fx v = t.v, ch = t.charge; for (i = 0; i < 20; i++) ship_step(&t, &(controls_t){ 0, FX(1), 0, 0, 1 }); CHECK(t.charge < ch && t.v > v, "turbo uses charge and accelerates"); }
}

/* A whole race: returns the player's place. mode 0: driver.h, 1: only thrust, 2: autopilot */
static int run_race(int mode, race_t *r) {
    int n, i, seen;
    race_start(r);
    CHECK(r->ship[0].rank == SHIPS, "player starts last");
    for (n = 0; n < 9000 && !r->ship[0].finished; n++) {
        controls_t c = { 0, FX(1), 0, 0, 0 };
        if (mode == 0) {
            frame_t f;
            int32_t t[16] = { 2, n, r->ship[0].dist, r->ship[0].x, r->ship[0].v, r->ship[0].yaw };
            uint32_t p;
            track_frame(r->ship[0].dist + fxmul(r->ship[0].v, FX(0.3)), &f);
            t[6] = f.curv; t[8] = r->ship[0].charge; t[9] = f.line;
            p = driver_buttons(t, n);
            c.steer = p & 32 ? FX(-1) : p & 16 ? FX(1) : 0; c.brake_l = !!(p & 2); c.brake_r = !!(p & 1); c.turbo = !!(p & 2048);
        }
        race_step(r, mode == 2 ? 0 : &c);
        for (i = 0, seen = 0; i < SHIPS; i++) {
            const ship_t *s = &r->ship[i];
            seen |= 1 << s->rank;
            CHECK(s->x > -FX(14) && s->x < FX(14) && s->v >= 0 && s->dist >= 0 && s->dist < TRACK_LEN, "ship %d out of range", i);
        }
        if (n > 0 && seen != 126) { CHECK(0, "places are not 1..6 (mask %d)", seen); break; }
    }
    CHECK(r->ship[0].finished > 0, "race does not end");
    CHECK(r->ship[0].best_ticks > 0 && r->ship[0].best_ticks * LAPS <= r->ship[0].total_ticks + 90, "best lap");
    return r->ship[0].finished;
}

static void test_race(void) {
    static race_t a, b;
    static const char *const who[3] = { "button driver", "only thrust, no steering", "autopilot" };
    int place[3], m, i;
    for (m = 0; m < 3; m++) {
        int32_t lead = 0;
        place[m] = run_race(m, &a);
        for (i = 1; i < SHIPS; i++) { fx d = track_delta(a.ship[0].dist, a.ship[i].dist); if (iabs(d) > iabs(lead)) lead = d; }
        printf("  %-26s place %d, time %d.%02d s, best lap %d.%02d s\n", who[m], place[m], a.ship[0].total_ticks / 30, a.ship[0].total_ticks % 30 * 100 / 30,
               a.ship[0].best_ticks / 30, a.ship[0].best_ticks % 30 * 100 / 30);
    }
    CHECK(place[0] <= 3, "a careful driver should reach the podium");
    CHECK(place[1] == SHIPS, "driving without steering should lose");
    run_race(2, &a); run_race(2, &b);
    CHECK(!memcmp(&a, &b, sizeof a), "the race must be repeatable");
}

int main(void) {
    static const struct { const char *name; void (*fn)(void); } t[] = { {"fixmath", test_fixmath}, {"track", test_track}, {"ship", test_ship}, {"race", test_race} };
    unsigned i;
    for (i = 0; i < 4; i++) { int f = failed; t[i].fn(); printf("%s: %s\n", t[i].name, failed == f ? "PASSED" : "FAILED"); }
    printf("%d checks, %d failed\n", checks, failed);
    return failed != 0;
}
