/*
 * scene.h - draws the 3D world: sky, circuit, city, ships and their effects.
 */
#ifndef SCENE_H
#define SCENE_H
#include "gfx.h"
#include "race.h"

void scene_reset(const race_t *r);                  /* forget the light trails   */
void scene_draw(const camera_t *c, const race_t *r, uint32_t tick);
#endif
