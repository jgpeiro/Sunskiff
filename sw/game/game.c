/*
 * game.c - frame loop and state machine: title -> countdown -> race -> results.
 *
 * Without a gamepad the game runs in demo mode: the title shows a race that is
 * driven by the computer. Controls: D-pad steer, A thrust, B turbo, L/R air
 * brakes, Start begins or restarts.
 */
#include "game.h"
#include "camera.h"
#include "hal.h"
#include "hud.h"
#include "scene.h"

#define COUNTDOWN 105                               /* 3.5 s                     */
#define DEMO_SWITCH 300                             /* change the demo camera every 10 s */

typedef enum { TITLE, READY, RACING, RESULTS } state_t;

static race_t   race;
static chase_t  chase;
static camera_t camera;
static state_t  state;
static uint32_t tick, state_tick, old_pad;

static void enter(state_t s) {
    state = s;
    state_tick = 0;
    if (s == TITLE || s == READY) {
        race_start(&race);
        camera_reset(&chase, &race.ship[0]);
        scene_reset(&race);
    }
}

static void read_controls(uint32_t pad, controls_t *c) {
    c->steer   = pad & PAD_LEFT ? FX(-1) : pad & PAD_RIGHT ? FX(1) : 0;
    c->thrust  = pad & (PAD_A | PAD_UP) ? FX(1) : 0;
    c->turbo   = !!(pad & PAD_B);
    c->brake_l = !!(pad & (PAD_L | PAD_DOWN));
    c->brake_r = !!(pad & (PAD_R | PAD_DOWN));
}

/* Values that test benches and tools can watch. */
static void telemetry(void) {
    const ship_t *s = &race.ship[0];
    frame_t f;
    track_frame(s->dist + fxmul(s->v, FX(0.3)), &f);
    hal_debug(0, state);
    hal_debug(1, (int32_t)tick);
    hal_debug(2, s->dist);
    hal_debug(3, s->x);
    hal_debug(4, s->v);
    hal_debug(5, s->yaw);
    hal_debug(6, f.curv);
    hal_debug(7, s->lap << 8 | s->rank);
    hal_debug(8, s->charge);
    hal_debug(9, f.line);
}

static void update(uint32_t pad) {
    uint32_t pressed = pad & ~old_pad;
    controls_t c;
    read_controls(pad, &c);
    switch (state) {
    case TITLE:
        race_step(&race, 0);
        if (race.ship[0].finished) enter(TITLE);
        if (pressed & PAD_START) enter(READY);
        break;
    case READY:
        if (state_tick >= COUNTDOWN) enter(RACING);
        break;
    case RACING:
        race_step(&race, &c);
        if (race.ship[0].finished) enter(RESULTS);
        break;
    case RESULTS:
        race_step(&race, 0);
        if (pressed & PAD_START) enter(READY);
        break;
    }
    old_pad = pad;
}

static void draw(uint32_t fb, uint32_t pad) {
    if (state == TITLE && state_tick / DEMO_SWITCH % 2 == 0) camera_orbit(&camera, &race.ship[0], state_tick * 200 + 30000);
    else camera_chase(&camera, &chase, &race.ship[0]);
    gfx_begin(fb, &camera);
    scene_draw(&camera, &race, tick);
    switch (state) {
    case TITLE:   hud_title(state_tick, !!(pad & PAD_PRESENT)); break;
    case READY:   hud_race(&race, tick); hud_countdown(COUNTDOWN - (int)state_tick); break;
    case RACING:  hud_race(&race, tick); if (state_tick < 25) hud_countdown(0); break;
    case RESULTS: hud_results(&race, tick); break;
    }
    gfx_end();
}

void game_init(void) {
    hal_init();
    gfx_init();
    tick = 0;
    old_pad = ~0u;
    enter(TITLE);
    hal_puts("Sunskiff ready\n");
}

void game_frame(void) {
    static uint32_t pad;
    uint32_t fb = tick & 1 ? MEM_FB1 : MEM_FB0;
    draw(fb, pad);                                  /* the GPU starts at once ... */
    telemetry();
    pad = hal_pad();
    update(pad);                                    /* ... while the CPU plans the next picture */
    hal_present(fb);
    tick++;
    state_tick++;
}
