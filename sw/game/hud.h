/*
 * hud.h - everything drawn flat on the screen, as slanted vector shapes.
 */
#ifndef HUD_H
#define HUD_H
#include "race.h"

void hud_race(const race_t *r, uint32_t tick);      /* clock, laps, ladder, map, gauge */
void hud_title(uint32_t tick, int pad_present);
void hud_countdown(int ticks_left);
void hud_results(const race_t *r, uint32_t tick);
#endif
