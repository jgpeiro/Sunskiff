/*
 * race.h - the rules of the race: ship physics, rivals, laps, ranking.
 * Pure logic, no hardware access, so it can be unit-tested on a PC.
 */
#ifndef RACE_H
#define RACE_H
#include "track.h"

#define SHIPS     6
#define LAPS      3
#define DT        FX(1.0 / 30.0)                    /* one picture               */
#define VMAX      FX(105.0)                         /* m/s with full throttle    */
#define VTURBO    FX(140.0)

typedef struct {                                    /* what a pilot can do       */
    fx  steer;                                      /* -1 left .. +1 right       */
    fx  thrust;                                     /* 0..1                      */
    int brake_l, brake_r, turbo;
} controls_t;

typedef struct {
    fx  dist, x;                                    /* along / across the road, m */
    fx  v, vx;                                      /* speed, lateral speed      */
    fx  yaw;                                        /* heading against the road, rad */
    fx  steer;                                      /* smoothed steering         */
    fx  roll, bob;                                  /* only for looks            */
    fx  charge;                                     /* turbo energy 0..1         */
    fx  turbo;                                      /* turbo strength 0..1       */
    fx  kick;                                       /* seconds of boost plate effect left */
    fx  spark;                                      /* seconds of wall contact effect */
    int lap;                                        /* 0 before the first crossing */
    int rank;                                       /* 1..SHIPS                  */
    int finished;                                   /* final place, 0 = racing   */
    int32_t lap_ticks, best_ticks, total_ticks;     /* in pictures (1/30 s)      */
} ship_t;

typedef struct {
    ship_t  ship[SHIPS];                            /* ship[0] is the player     */
    int32_t ticks;                                  /* since GO                  */
    int     done;                                   /* ships that have finished  */
} race_t;

void race_start(race_t *r);                         /* line up on the grid       */
void race_step(race_t *r, const controls_t *player);   /* NULL: player on autopilot */
void race_pilot(const race_t *r, int i, controls_t *c);   /* computer pilot      */
void ship_step(ship_t *s, const controls_t *c);
#endif
