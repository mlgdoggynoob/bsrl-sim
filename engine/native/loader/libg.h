/* libg.h: reading libg's objects from the host's own C files (env.c, spawnfix.c, superfix*.c, gadget*.c, hyper.c, gear.c,
 * star.c, starfx.c, botfx.c, showdown_mods.c). The field accessors and the small reads each of them had its own copy of.
 * The accessors read plainly; a file that reads through volatile (env.c, gadget.c, gadget_self.c, superfix_moves.c, botfx.c,
 * as they always did) puts `#define LIBG_VOL volatile` before the include. Everything here is static: one copy per file. */
#pragma once
#include "nbhost.h"
#include <math.h>
extern Module *g_libg;

#ifndef LIBG_VOL
#define LIBG_VOL
#endif
#define B(off) ((uint8_t *)g_libg->base + (off))                      /* a libg link address in this process */
#define I32(p, o) (*(LIBG_VOL int32_t *)((uint8_t *)(p) + (o)))
#define U8(p, o) (*(LIBG_VOL uint8_t *)((uint8_t *)(p) + (o)))
#define PTR(p, o) (*(void *LIBG_VOL *)((uint8_t *)(p) + (o)))
#define VTOF(o) ((int)((uint8_t *)PTR(o, 0) - g_libg->base))          /* an object's vtable as a libg offset */
#define VT_CHAR 0x1209020                                              /* the character vtable (env.c's other vtables) */

static inline int battle_on(void) { return I32(g_libg->base, 0x12eefb4) == 3; }   /* the offline battle is running */
static inline int is_char(void *o) { return o && VTOF(o) == VT_CHAR; }
static inline void *sim_of(void *o) { return ((void *(*)(void *))B(0xb6a378))(o); }   /* an object's sim */
static inline int sim_tick(void *o) { uint8_t *sim = sim_of(o); return sim ? I32(sim, 0x10) : -1; }   /* its tick (0xc26bd8 = sim +0x10), -1 = no sim */
static inline void **sim_objs(void *sim, int *n) {   /* the battle's object list (sim +0 -> data +0, count +0xc); NULL / 0 if none */
    void *h = sim ? PTR(sim, 0) : NULL; *n = h ? I32(h, 0xc) : 0; return h ? (void **)PTR(h, 0) : NULL;
}
static inline long pos_d2(void *c, int x, int y) { long dx = I32(c, 0x38) - x, dy = I32(c, 0x3c) - y; return dx * dx + dy * dy; }   /* squared distance of c's position (+0x38, +0x3c) to (x, y) */

static int max_ammo(uint8_t *ch, uint8_t **sk0) {   /* the weapon skill instance (*sk0, its ammo at +0x18) and its full ammo, 0xb7aea4 x 1000 */
    uint8_t **sk = PTR(ch, 0x458); int n = I32(ch, 0x464);
    *sk0 = sk && n >= 1 && n <= 16 ? sk[0] : NULL; if (!*sk0) return 0;
    int m = ((int (*)(void *, void *))B(0xb7aea4))(*sk0, ch) * 1000;
    return m > 1000 ? m : 1000;
}
static int tile_blocks_move(int id) {  /* SF_BLOCK (tiles.csv BlocksMovement rows) */
    static const int rows[] = {1,2,3,4,6,9,10,11,12,13,14,15,16,18,20,21,39,40,41,42,43,44,45,46,53,54,55,56,57,58,59,60,61,62,63,65,66,69,70,71,72,73};
    for (unsigned i = 0; i < sizeof rows / sizeof *rows; i++) if (id == 27000000 + rows[i]) return 1;
    return 0;
}
static int walkable(void *sim, int x, int y) {   /* the 300-unit tile at (x, y) of the sim's map (+0x68) does not block movement */
    void *m = PTR(sim, 0x68); if (!m) return 1;
    int W = I32(m, 0xc4), Hh = I32(m, 0xc8), tx = (int)floor(x / 300.0), ty = (int)floor(y / 300.0);
    if (tx < 0 || ty < 0 || tx >= W || ty >= Hh) return 0;
    void *t = ((void **)PTR(m, 0x20))[tx + W * ty]; if (!t) return 1;
    void *d = PTR(t, 8); return !d || !tile_blocks_move(I32(d, 0x20));
}
