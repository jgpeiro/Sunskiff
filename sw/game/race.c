/*
 * race.c - ship physics, computer pilots, contacts, laps and ranking.
 *
 * Ships live in road coordinates: distance along the centre line, lateral
 * offset and heading relative to the road. The bend of the road turns the road
 * away below the ship, so the pilot has to steer to stay on it.
 */
#include "race.h"

#define PER_S(k)   FX((k) / 30.0)                   /* rate per second -> per picture */
#define YAW_RATE   FX(1.20)                         /* rad/s at full steering    */
#define BRAKE_YAW  FX(0.75)                         /* extra from one air brake  */
#define BEND       FX(0.55)                         /* share of the bend the pilot must steer */

static const fx  skill[SHIPS]  = { FX(1.00), FX(0.99), FX(0.98), FX(0.97), FX(0.955), FX(0.94) };
static const int8_t habit[SHIPS] = { 0, 2, -2, 4, -4, 1 };      /* preferred offset from the line, m */

static fx bend_rate(fx v, int32_t curv) {           /* v * curvature, rad/s 16.16 */
    return (fx)(((int64_t)v * curv) >> 24);
}

void ship_step(ship_t *s, const controls_t *c) {
    frame_t f;
    fx yaw_rate, top, dv, step;
    int k;

    track_frame(s->dist, &f);

    /* --- heading --- */
    s->steer = ease(s->steer, c->steer, PER_S(9));
    yaw_rate = fxmul(s->steer, YAW_RATE);
    if (c->brake_r) yaw_rate += BRAKE_YAW;
    if (c->brake_l) yaw_rate -= BRAKE_YAW;
    s->yaw += fxmul(yaw_rate - fxmul(bend_rate(s->v, f.curv), BEND), DT);
    s->yaw -= fxmul(s->yaw, PER_S(1.1));                       /* weathervane     */
    s->yaw = clampi(s->yaw, FX(-0.55), FX(0.55));

    /* --- speed --- */
    if (c->turbo && s->charge > 0) {
        s->charge -= PER_S(0.30);
        if (s->charge < 0) s->charge = 0;
        s->turbo = ease(s->turbo, FX(1), PER_S(5));
    } else s->turbo = ease(s->turbo, 0, PER_S(3));
    if (s->kick > 0) s->kick -= DT;
    top = fxmul(VMAX, c->thrust) + fxmul(VTURBO - VMAX, s->turbo);
    if (s->kick > 0) top += FX(25);
    dv = top - s->v;
    s->v += fxmul(dv, dv > 0 ? PER_S(0.62) : PER_S(0.35));
    if (s->turbo > FX(0.2) || s->kick > 0) s->v += PER_S(18);
    s->v -= fxmul(fxmul(s->v, iabs(s->yaw)), PER_S(0.40));     /* sliding costs speed */
    if (c->brake_l || c->brake_r) s->v -= fxmul(s->v, c->brake_l && c->brake_r ? PER_S(0.9) : PER_S(0.22));
    s->v = clampi(s->v, 0, FX(165));

    /* --- position: the ship slides, the hull points where the pilot wants --- */
    s->vx = ease(s->vx, fxmul(s->v, s->yaw), PER_S(4.5));
    s->x += fxmul(s->vx, DT);
    step = fxmul(s->v, DT);
    step += fxmul(step, bend_rate(s->x, f.curv));               /* the inside is shorter */
    s->dist += step;

    /* --- barriers --- */
    if (s->spark > 0) s->spark -= DT;
    if (iabs(s->x) > TRACK_HALF) {
        fx hit = iabs(s->vx);
        s->x = s->x > 0 ? TRACK_HALF : -TRACK_HALF;
        s->v -= fxmul(hit, FX(0.55)) + fxmul(s->v, PER_S(0.35));
        if (s->v < 0) s->v = 0;
        s->vx = -fxmul(s->vx, FX(0.45));
        s->yaw = -fxmul(s->yaw, FX(0.30));
        if (hit > FX(1.5)) s->spark = FX(0.35);
    }

    /* --- boost plates --- */
    for (k = 0; k < BOOSTS; k++) {
        fx pad = track_wrap((boost_pads[k][0] - TRACK_GATE) * TRACK_STEP + FX(6));
        fx d = track_delta(s->dist, pad);
        if (iabs(d) < FX(8) && iabs(s->x - boost_pads[k][1] * FX(1)) < FX(3.4) && s->kick < FX(0.5)) {
            s->kick = FX(0.8);
            s->charge = clampi(s->charge + FX(0.35), 0, FX(1));
        }
    }

    /* --- looks --- */
    s->roll = ease(s->roll, -fxmul(s->steer, FX(0.42)) - fxmul(s->yaw, FX(0.35))
                   + (c->brake_l ? FX(0.12) : 0) - (c->brake_r ? FX(0.12) : 0), PER_S(8));
}

void race_pilot(const race_t *r, int i, controls_t *c) {
    const ship_t *s = &r->ship[i];
    frame_t f, g;
    fx want, corner;
    int k;

    track_frame(s->dist + fxmul(s->v, FX(0.22)), &f);
    track_frame(s->dist + fxmul(s->v, FX(0.65)), &g);
    want = g.line + habit[i] * FX(1);
    for (k = 0; k < SHIPS; k++) {                               /* pass slower ships */
        fx gap = track_delta(r->ship[k].dist, s->dist);
        if (k == i || gap <= 0 || gap > FX(22) || r->ship[k].v > s->v + FX(3)) continue;
        if (iabs(r->ship[k].x - s->x) < FX(5)) want = r->ship[k].x + (r->ship[k].x > 0 ? FX(-6.5) : FX(6.5));
    }
    want = clampi(want, FX(-9.5), FX(9.5));

    /* steer = what the bend needs + correction towards the wanted lane */
    c->steer = fxmul(fxmul(bend_rate(s->v, f.curv), BEND), FX(1 / 1.20))
             + fxmul(want - s->x, FX(0.13)) - fxmul(s->yaw, FX(2.4)) - fxmul(s->vx, FX(0.03));
    c->steer = clampi(c->steer, FX(-1), FX(1));
    corner = fxmul(iabs(g.curv) >> 8, FX(9.0));                 /* lift in tight bends */
    c->thrust = skill[i] - corner;
    if (i) {                                                    /* keep the field together: chase the player harder than they wait */
        fx lead = track_delta(s->dist, r->ship[0].dist);
        c->thrust -= clampi(fxmul(lead, FX(0.0016)), FX(-0.13), FX(0.06));
    }
    c->brake_l = c->brake_r = 0;
    c->turbo = s->charge > FX(0.3) && iabs(g.curv) < 60000 && iabs(s->x) < FX(9);
}

void race_start(race_t *r) {
    int i;
    *r = (race_t){0};
    for (i = 0; i < SHIPS; i++) {
        int slot = i ? i - 1 : SHIPS - 1;                       /* the player starts last */
        ship_t *s = &r->ship[i];
        s->dist = TRACK_LEN - FX(12) - slot * FX(8);
        s->x = slot & 1 ? FX(5) : FX(-5);
        s->charge = FX(0.35);
        s->rank = slot + 1;
        s->bob = i * FX(0.17);
    }
}

static void contacts(race_t *r) {
    int i, j;
    for (i = 0; i < SHIPS; i++)
        for (j = i + 1; j < SHIPS; j++) {
            ship_t *a = &r->ship[i], *b = &r->ship[j];
            fx d = track_delta(a->dist, b->dist), x = a->x - b->x, push;
            if (iabs(d) > FX(6.5) || iabs(x) > FX(4.6)) continue;
            push = (FX(4.6) - iabs(x)) / 4;
            if (x < 0) push = -push;
            a->x += push; b->x -= push;
            a->vx += push * 4; b->vx -= push * 4;
            if (iabs(x) < FX(3)) {                              /* nose to tail: trade speed */
                ship_t *back = d < 0 ? a : b, *front = d < 0 ? b : a;
                fx dv = back->v - front->v;
                if (dv > 0) { back->v -= dv / 2; front->v += dv / 3; }
            }
        }
}

void race_step(race_t *r, const controls_t *player) {
    controls_t c;
    int i, j;
    r->ticks++;
    for (i = 0; i < SHIPS; i++) {
        ship_t *s = &r->ship[i];
        if (i || !player || s->finished) race_pilot(r, i, &c);
        else c = *player;
        if (s->finished) { c.thrust = FX(0.6); c.turbo = 0; }
        ship_step(s, &c);
        s->bob += DT;
        if (!s->finished) { s->lap_ticks++; s->total_ticks++; }
        if (s->dist >= TRACK_LEN) {                             /* crossed the line */
            s->dist -= TRACK_LEN;
            if (s->lap > 0 && !s->finished && (!s->best_ticks || s->lap_ticks < s->best_ticks))
                s->best_ticks = s->lap_ticks;
            if (s->lap == LAPS && !s->finished) s->finished = ++r->done;
            else s->lap++;
            if (!s->finished) s->lap_ticks = 0;
        }
    }
    contacts(r);
    for (i = 0; i < SHIPS; i++) {                               /* ranking */
        ship_t *s = &r->ship[i];
        s->rank = 1;
        if (s->finished) { s->rank = s->finished; continue; }
        for (j = 0; j < SHIPS; j++) {
            const ship_t *o = &r->ship[j];
            if (j != i && (o->finished || o->lap > s->lap || (o->lap == s->lap && o->dist > s->dist))) s->rank++;
        }
    }
}
