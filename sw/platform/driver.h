/*
 * driver.h - a simple "human": looks at the telemetry and presses buttons.
 *
 * It only uses what a player can see (place on the road, heading, next bend) and
 * only on/off buttons, so it proves that the game can be played with the pad.
 * Shared by the PC build and the Verilator test bench.
 */
#ifndef DRIVER_H
#define DRIVER_H
#include <stdint.h>

static uint32_t driver_buttons(const int32_t *t, int frame) {
    enum { R = 1, L = 2, A = 8, RIGHT = 16, LEFT = 32, START = 256, B = 2048, PRESENT = 4096 };
    static double err;                              /* rounding error of the on/off steering */
    uint32_t p = PRESENT;
    double x = t[3] / 65536.0, v = t[4] / 65536.0, yaw = t[5] / 65536.0;
    double curv = t[6] / 16777216.0, line = t[9] / 65536.0, s;
    if (t[0] == 0) return frame > 30 && frame % 20 < 10 ? p | START : p;
    if (t[0] != 2) return p;
    p |= A;
    s = v * curv * 0.55 / 1.2 + (line - x) * 0.11 - yaw * 2.6;
    if (s > 1.05) p |= R;
    if (s < -1.05) p |= L;
    s = s > 1 ? 1 : s < -1 ? -1 : s;
    err += s;
    if (err > 0.5) { p |= RIGHT; err -= 1; }
    else if (err < -0.5) { p |= LEFT; err += 1; }
    if (t[8] > 20000 && curv < 0.003 && curv > -0.003) p |= B;
    return p;
}
#endif
