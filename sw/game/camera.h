/*
 * camera.h - chase camera behind a ship and the orbit camera of the title.
 */
#ifndef CAMERA_H
#define CAMERA_H
#include "gfx.h"
#include "race.h"

typedef struct { fx x, zoom, roll, back; } chase_t;     /* smoothed values */

void camera_reset(chase_t *k, const ship_t *s);
void camera_chase(camera_t *c, chase_t *k, const ship_t *s);
void camera_orbit(camera_t *c, const ship_t *s, uint32_t angle);
#endif
