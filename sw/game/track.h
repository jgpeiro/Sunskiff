/*
 * track.h - questions about the circuit: where is a point, how does it bend.
 */
#ifndef TRACK_H
#define TRACK_H
#include "assets.h"
#include "fixmath.h"

#define TRACK_LEN  (TRACK_NODES * TRACK_STEP)       /* 16.16 m                   */
#define TRACK_HALF FX(11.0)                         /* reach of the ship centre  */

typedef struct {                                    /* local axes of the road    */
    fx      pos[3];
    int32_t tan[3], right[3], up[3];                /* 2.14                      */
    int32_t curv;                                   /* 1/m, 0.24, > 0 bends right */
    fx      line;                                   /* racing line, lateral m    */
} frame_t;

fx   track_wrap(fx dist);                           /* into 0..TRACK_LEN         */
fx   track_delta(fx a, fx b);                       /* signed a - b, shortest way */
void track_frame(fx dist, frame_t *f);              /* dist from the start line  */
void track_point(const frame_t *f, fx x, fx h, fx out[3]);
#endif
