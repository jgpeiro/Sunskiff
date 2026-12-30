/*
 * camera.c - camera placement.
 *
 * The chase camera rides on the road behind the ship and looks at a point ahead
 * of it. It lags sideways, leans into bends, drops back and widens with speed.
 */
#include "camera.h"

static void look(camera_t *c, const fx at[3], const int32_t up[3], fx zoom) {
    int k;
    for (k = 0; k < 3; k++) c->fwd[k] = (at[k] - c->pos[k]) >> 4;
    vec_unit(c->fwd);
    vec_cross(c->right, up, c->fwd); vec_unit(c->right);
    vec_cross(c->up, c->fwd, c->right);
    c->zoom = zoom;
    for (k = 0; k < 3; k++) { c->rx[k] = fxmul(c->right[k], zoom); c->uy[k] = fxmul(c->up[k], zoom); }
}

void camera_reset(chase_t *k, const ship_t *s) {
    *k = (chase_t){ s->x, FX(1.22), 0, FX(9.0) };
}

void camera_chase(camera_t *c, chase_t *k, const ship_t *s) {
    frame_t f, g;
    fx at[3], rush = fxmul(s->v, FX(1 / 140.0));
    int32_t up[3];
    int i;
    k->x    = ease(k->x, fxmul(s->x, FX(0.93)), FX(0.20));
    k->roll = ease(k->roll, fxmul(s->steer, FX(0.10)), FX(0.12));
    k->zoom = ease(k->zoom, FX(1.24) - fxmul(rush, FX(0.17)) - fxmul(s->turbo, FX(0.10)), FX(0.10));
    k->back = ease(k->back, FX(9.0) + fxmul(rush, FX(1.2)) + fxmul(s->turbo, FX(1.2)), FX(0.10));

    track_frame(s->dist - k->back, &f);
    track_frame(s->dist + FX(17), &g);
    track_point(&f, k->x, FX(3.9), c->pos);
    track_point(&g, k->x + fxmul(s->x - k->x, FX(0.6)) + fxmul(s->yaw, FX(5)), FX(1.5), at);
    for (i = 0; i < 3; i++) up[i] = f.up[i] + fxmul(f.right[i], k->roll);
    look(c, at, up, k->zoom);
}

void camera_orbit(camera_t *c, const ship_t *s, uint32_t a) {
    static const int32_t up[3] = { 0, ONE14, 0 };
    frame_t f;
    fx at[3], side = fx_sin(a) * 40, along = fx_cos(a) * 40;    /* 10 m radius */
    int i;
    track_frame(s->dist, &f);
    track_point(&f, s->x, FX(1.6), at);
    for (i = 0; i < 3; i++) c->pos[i] = at[i] + mul14(side, f.right[i]) + mul14(along, f.tan[i]);
    c->pos[1] += FX(1.9);
    look(c, at, up, FX(1.15));
}
