/*
 * gfx.h - builds GPU command packets (docs/02_architecture.md, section 5).
 */
#ifndef GFX_H
#define GFX_H
#include "assets.h"
#include "fixmath.h"

typedef struct {
    fx      pos[3];
    int32_t right[3], up[3], fwd[3];                /* 2.14                      */
    fx      zoom;                                   /* 1.0 = 90 degrees wide     */
    int32_t rx[3], uy[3];                           /* right and up times zoom   */
} camera_t;

typedef struct { int32_t right[3], up[3], fwd[3]; } basis_t;     /* object axes, 2.14 */

void gfx_init(void);                                /* materials and sky table   */
void gfx_begin(uint32_t fb, const camera_t *c);     /* sky + fog                 */
void gfx_end(void);
void gfx_material(int index, uint32_t argb, uint32_t flags);
/* Position in view space, 20.12; returns 0 when a sphere is out of view. */
int  gfx_visible(const camera_t *c, const fx pos[3], int radius, int far, int32_t view[3]);
void gfx_light(const basis_t *b);                   /* NULL = world axes         */
void gfx_mesh(const camera_t *c, const basis_t *b, const int32_t view[3], int mesh, int matbase, fx scale);
void gfx_mesh_at(const camera_t *c, const basis_t *b, const int32_t view[3], uint32_t addr, int units, int matbase, fx scale);
/* Screen space, pixels in 16.16; one mesh unit step = size pixels; slant leans it. */
void gfx_flat(int mesh, int mat, fx x, fx y, fx sx, fx sy, fx slant);
#endif
