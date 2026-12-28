/* nbenv: the RL environment inside nbhost (one battle per process), driven over shared memory (nbenv_proto.h).
 * C port of what the phone's Frida agent (inputs/agent/v68-rl-candidate.js) does for the RL env:
 *   - snap2 state dump (byte-identical layout, state2.py parses it unchanged) + map dump (snap_map)
 *   - env_step: actions applied as the sim's own ClientInputs through the native apply function 0xc2cef4 (the
 *     function the per-frame input drain 0xc2ce28 calls; it ends in the controller calls move 0xb4790c, fire
 *     0xb487c4 via 0xb465c8, stop 0xb4103c) at the step boundary = right before the step's first tick, i.e. where
 *     the phone's drain applied them; k ticks per step, several steps per client frame; any player index.
 *   - Showdown rules: storm damage (20 %/s of max HP, +5 %/s after 5 s, applied before the snapshot of the tick after
 *     the check, through the damage root 0xb422d0), no regen in gas, elimination tracker / Brawlers left / native
 *     end at <= 1 alive or one team left (duo / trio), power cubes (+400 HP, +10 % damage incl. the popup), damage model (P11 x2 + travel curve; heal areas x2, #22),
 *     super-charge fix, Piper's leap re-implementation + BoxOfBombs + bomb damage (hypercharged: OverchargedBomb too),
 *     skill block in the air, client guard, alive guard, bot 'hold'/native control, local_ai.
 *   - soft reset: StartLoading clone re-injected through 0x816ff8 with the seed (+ the B3 determinism patch).
 * Every agent mechanism keeps the agent's numbers; differences are listed in work/NOTES.md. */
#include "nbhost.h"
#include "nbenv_proto.h"
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <time.h>
#include <math.h>
#include <sched.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <malloc.h>

extern Module *g_libg;
void *hook_replace(Module *m, uint64_t off, void *repl);
void hook_bl(Module *m, uint64_t off, void *fn);
void hook_enter(Module *m, uint64_t off, void (*fn)(uint64_t *ctx));
int hook_null_skip(Module *m, uint64_t off, uint32_t expect, int reg, uint64_t skip_to);
#include <poll.h>
/* bell pipes (--cmd-fd N --resp-fd M, inherited from the Python side): one byte per new command / per published response,
 * so both sides can block instead of spinning (the shared-memory protocol itself is unchanged) */
int g_cmd_fd = -1, g_resp_fd = -1, g_bell_spin_us = 200;
static long g_acc694_calls, g_ax_hits;   /* registry lookups (f_acc694) and the ones answered by the build index */
static void bell_ring(void) { if (g_resp_fd >= 0) { char b = 1; if (write(g_resp_fd, &b, 1) < 0) { } } }
int hook_flag_skip(Module *m, uint64_t off, uint32_t expect, volatile int *flag, uint64_t skip_to);
void patch_u32(Module *m, uint64_t off, uint32_t v);
#define B(off) ((uint8_t *)g_libg->base + (off))
#define I32(p, o) (*(volatile int32_t *)((uint8_t *)(p) + (o)))
#define U8(p, o) (*(volatile uint8_t *)((uint8_t *)(p) + (o)))
#define PTR(p, o) (*(void *volatile *)((uint8_t *)(p) + (o)))
#define NIL ((int32_t)0x80000000)
enum { VT_CHAR = 0x1209020, VT_CHAR2 = 0x1208d58, VT_ITEM = 0x1209240, VT_ITEM2 = 0x1208ca8, VT_PROJ = 0x1209318 };
#define VTOF(o) ((int)((uint8_t *)PTR(o, 0) - g_libg->base))
#define BOX_ID 16000120
#define CUBE_ITEM 18000009
#define BOMB_ITEM 18000035      /* PiperdefBomb (items.csv row 35): what BoxOfBombs drops for the default skin */
#define OC_BOMB_ITEM 18000146   /* OverchargedBomb (row 146): what the hypercharged super's OverchargedBoxOfBombs drops */
/* a leap bomb: libg's own item code (0xb6c1c8 / 0xb6c498) drops box Value bombs (BoxOfBombs 4, OverchargedBoxOfBombs 6)
 * of the skin's item (skin_confs Items / OverchargedSpawnedItem) or else "Bomb" / "OverchargedBomb"; env.c explodes each */
#define LEAP_BOMB(id) ((id) == BOMB_ITEM || (id) == OC_BOMB_ITEM)

int g_env_on;                 /* --env PATH given */
int g_env_spf = 4;            /* --steps-per-frame (client mode: state-only steps run per client frame) */
int g_env_simonly = 1;        /* default: state-only episodes on a simulation built per reset (no client); --env-client */
int g_build_list[64], g_build_nlist;
static void *g_real_battle; static int g_play_ready, g_in_loop;
static uint64_t g_joy_args[4]; static long g_joy_calls;
void prof_set_thread(int), prof_begin(void), prof_dump(const char *);
static NbeHdr *H; static NbeCmd *CMD; static NbeResp *R; static int32_t *ST, *MAPB, *RECB; static uint8_t *PIXB; static float *OBSB;
static uint32_t g_served;     /* last cmd_seq served */
static double tnow(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec * 1e-9; }
extern double g_t0;
extern void *g_sim; extern int g_battles;

/* ------------------------------------------------------------------ native functions */
typedef uint64_t (*fn_b422d0)(void *, int, int, int, int, void *, void *, int, int, int, void *, int, int, int, int, int, int, int);
typedef void (*fn_cef4)(void *, void *, int, int);
static fn_b422d0 o_root;                          /* trampoline: calls the original damage root (no env bookkeeping) */
#define RAYCAST(fx, fy, tx, ty, map, out, fl) ((int (*)(int, int, int, int, void *, int *, int, int, int, int))B(0xc6a91c))(fx, fy, tx, ty, map, out, fl, 0, 0, 1)
#define ISQRT(v) ((int (*)(int))B(0xd00730))(v)
#define SKILL_ATTACK(ch) ((void *(*)(void *))B(0xb35c00))(ch)
#define SKILL_SUPER(ch) ((void *(*)(void *))B(0xb38fe8))(ch)
#define SKILL_ABS(sd) (((int (*)(void *))B(0xb0dfc8))(sd) & 1)
#define CAN_STOP(ch) (((int (*)(void *))B(0xb50ac8))(ch) & 1)
#define MOVING(ch) (((int (*)(void *))B(0xb393f0))(ch) & 1)
#define STOP(ch) ((void (*)(void *))B(0xb4103c))(ch)
#define LERP(a, b, t) ((int (*)(int, int, int))B(0xc70afc))(a, b, t)
#define CHAR_FLAG31E20(ch) (((int (*)(void *))B(0xb31e20))(ch) & 1)

/* ------------------------------------------------------------------ battle / episode state */
#define MAXOBJ 4096
typedef struct { int id, data, owner, x, y; } ItemRow;
typedef struct { int id; void *ch; int x0, y0, x1, y1, T, t, start, oc; } Leap;   /* oc: hypercharged leap */
typedef struct { int id, x, y, owner; } Bomb;
typedef struct { int x, y, owner, tick; } PendBox;
typedef struct { int kind; int a, b, c, d; void *p; } TickJob;   /* 1 spawn box, 2 explode */
typedef struct { int id, dmg, pct, secs10, maxhp; int px, py; } GasHit;

static struct {
    void *battle, *sim; int gen;
    int depth, presnap_tick;
    /* episode control */
    int active, intro, act_tick, reset_req, reset_seed, have_reset, gas_on;
    int step_left, cur_flags, publish_frame, steps_in_frame, frame, started_tick;
    NbeCmd cur;                         /* the command being executed */
    double t_step0, t_inject, t_build0, t_build1, t_tick1, t_del;
    /* per-player move state (the agent's IT/CN joystick bookkeeping) */
    int moving[NBE_MAXP], last_dir[NBE_MAXP], sent_valid[NBE_MAXP], sent_x[NBE_MAXP], sent_y[NBE_MAXP];
    int hx[NBE_MAXP][8], hy[NBE_MAXP][8], hid[NBE_MAXP], hn[NBE_MAXP];   /* per-tick positions (client-lag model) */
    /* step accumulators */
    int dealt[NBE_MAXP], taken[NBE_MAXP], gasd[NBE_MAXP], kills[NBE_MAXP], hits[NBE_MAXP], boxd[NBE_MAXP], bombd[NBE_MAXP], gast[NBE_MAXP], ingas[NBE_MAXP], cubes0[NBE_MAXP];
    /* elimination tracker (EliminationTracker) */
    int step_start;   /* tick at the start of the current step (frame) */
    int gas_j, gas_phase, gas_latched, gas_latches;   /* storm clock (phone fog-renderer latch, see gas_test_step) */
    struct { int n; int super[2]; double deg[2], dist[2]; } pf[NBE_MAXP];   /* attack commands of the last step (g_fire_delay) */
    long cl_moves, cl_attacks;
    int resp_at[NBE_MAXP], resp_ai[NBE_MAXP], resp_n, resp_done, resp_wipe, resp_gas_noprot, resp_land;   /* rl round: teammate respawn (tick it comes back, 0 = no) */
    int life_id[NBE_MAXP], life_until[NBE_MAXP], life_pct[NBE_MAXP], life_rv[NBE_MAXP], life_x[NBE_MAXP], life_y[NBE_MAXP];   /* Doug's revive (life_mark) */
    long life_marks, life_revives, area_heals; int heal_level;   /* heal_level: env_area_tick's heal is at this power scale */
    int seen[NBE_MAXP], elim[NBE_MAXP], erank[NBE_MAXP], etick[NBE_MAXP], egas[NBE_MAXP], eptr_n, total, order_n, end_req, winner, local_rank, alive;
    void *elim_ptr[NBE_MAXP];
    /* cubes: by character id */
    int cube_id[64], cube_n[64], ncube;
    int consumed[1024], nconsumed;
    ItemRow items[512]; int nitems;
    /* gas */
    int gas_count, gas_since_valid[NBE_MAXP], gas_since[NBE_MAXP]; GasHit gq[NBE_MAXP]; int ngq;
    int gas_lethal_id[NBE_MAXP], gas_lethal_tick[NBE_MAXP];
    int gas_args_ok, ga4, ga5, ga7, gs0;   /* renderer's 0xc69094 arguments (constant per frame except the step) */
    long gas_native_checks, gas_formula_mismatch, gas_heal_cut;
    int gas_hp[NBE_MAXP], gas_mx[NBE_MAXP], gas_hp_valid[NBE_MAXP];   /* last tick's hp / max hp (half healing in the gas) */
    /* leap (SF) */
    Leap jobs[NBE_MAXP]; int njobs; int sf_started, sf_landed, sf_blocked, sf_ignored, sf_boxes, sf_pops;
    int sf_owner_id[NBE_MAXP], sf_owner_dmg[NBE_MAXP];
    PendBox pbox[32]; int npbox; int last_bomb_tick;
    Bomb bombs[64]; int nbombs;
    TickJob tj[64]; int ntj;
    /* damage model / charge */
    int charge_level;   /* >0 while a root call with a level-scaled character attacker is in progress */
    long dm_applied, charge_fixes, guard_hits, alive_forced, root_calls, events;
    long hyper_dmg, hyper_moves;   /* hypercharge round: damage hits scaled, moves sped up */
    long st_moves, st_roots, st_dmg, st_blocked, st_resend;   /* issue #19: moves re-timed / rooted by statuses, hits scaled,
                                                               * inputs refused (stun / silence), moves re-sent on a change */
    long st_taunts, st_taunt_moves;   /* issue #19: policy steps and native moves steered by a taunt / fear */
    int st_key[NBE_MAXP];          /* issue #19: last status speed / stun state per player (a change re-sends the move) */
    int in_own_call;    /* 1 = gas, 2 = bomb, 3 = already scaled, 4 = R-T's linked hit (our own calls to the damage root) */
    int split_hit;      /* R-T's linked hit on his head (split_link) is running: no damage modifiers, his one kill */
    int seed_applied;
} E;

static int32_t g_cube_tbl_dummy;
static uint32_t g_hold_mask, g_native_mask = 0xffffffffu, g_ctl_mask;
static NbeCmd g_setup; static int g_setup_pending;
static float g_cam_zoom_arg = -1.0f;   /* expertbot round: last zoom argument of the battle camera (published in reserved[7]) */

/* ------------------------------------------------------------------ helpers */
static void **objvec(void *sim, int *n) { void *h = PTR(sim, 0); if (!h) { *n = 0; return NULL; } *n = I32(h, 0xc); return (void **)PTR(h, 0); }
static void *obj_by_id(void *sim, int id) {
    int n; void **v = objvec(sim, &n);
    if (n < 0 || n > MAXOBJ || !v) return NULL;
    for (int i = 0; i < n; i++) if (v[i] && I32(v[i], 8) == id) return v[i];
    return NULL;
}
static void **players(void *sim, int *n) { *n = I32(sim, 0x7c); if (*n < 0 || *n > 64) *n = 0; return (void **)PTR(sim, 0x70); }
static int player_char_id(void *p) { int c = I32(p, 0x1e4); return c ? c : I32(p, 0x10); }
/* rl round, teammate respawn (duo / trio = rl team groups, div bit 31): a grouped brawler whose hit would knock it out
 * while a teammate lives is kept (hp back to max), parked off the map at the game's own 'unplaced' spot, invulnerable,
 * inputs and native AI off, dumped with hp 0 (= dead for every observation), and after RESP_TICKS (17 s) put at a living
 * teammate's position. Its team wiped meanwhile: hp 0 -> eliminated as usual. The client libg has no respawn (server code). */
static uint32_t g_div_team, g_div_team_hi;   /* g_div_team_hi: the groups of players 10..15 (3 bits each, player 10 + k at bit 3 * k); Trio's 12 players */
#define VAR_SOLO 6    /* game_mode_variations.csv: Solo Showdown (the PLAY battle) */
#define VAR_TRIO 38   /* TrioShowdown: TeamSize 3, TeamCount 4 = 12 players; libg builds them on the '3' spawn layer, teams of 3 in a row */
#define RESP_TICKS 340     /* game_mode_variations.csv RespawnSeconds 17 (Duo / Trio Showdown) */
#define RESP_PROTECT 60    /* spawn protection after a respawn: +0x4f0 = tick + 60 (3 s; the wiki's Duo / Trio Showdown pages:
                            * "immunity shield for 3 seconds"). Not in the client data; 60 is also the post-intro protection
                            * of the battle start (0xc2806c: intro + 60) */
#define PARK_X (-150)
#define PARK_Y 150
static int resp_on(void) { return (int)(g_div_team >> 31); }
static int waiting(int i) { return i >= 0 && i < NBE_MAXP && E.resp_at[i] > 0; }
static uint8_t *resp_mate(void *sim, int i) {   /* a living, not waiting teammate's brawler (NULL: none) */
    int np; void **ps = players(sim, &np); if (i < 0 || i >= np || !ps[i]) return NULL;
    for (int j = 0; j < np && j < NBE_MAXP; j++) {
        if (j == i || !ps[j] || I32(ps[j], 12) != I32(ps[i], 12) || E.elim[j] || waiting(j)) continue;
        uint8_t *c = obj_by_id(sim, player_char_id(ps[j])); if (c && VTOF(c) == VT_CHAR && I32(c, 0x3c4) > 0) return c;
    }
    return NULL;
}
static int brawler_owner(void *sim, uint8_t *c) {   /* player index whose current brawler c is, else -1 */
    int np, ow = I32(c, 0x80); void **ps = players(sim, &np);
    return ow >= 0 && ow < np && ow < NBE_MAXP && ps[ow] && player_char_id(ps[ow]) == I32(c, 8) ? ow : -1;
}
/* Doug's Second Serving (Reviver, bsrl-sim #113; RE-IMPLEMENTED: the client's setter is a bare ret). The hot dog's hit
 * (ReviverUltiProjectile, UniqueProperty 14) calls 0xb5903c(target, hp %, 100, ticks, owner index, owner) at 0xb7462c:
 * hp % is 100 plus a stat modifier (0xbb33f8 stat 201), ticks the projectile's CustomUniquePropertyValue (40, ticks like
 * the other unique properties' values: Willow's 80 = 4 s, Cordelius's 160 = 8 s) plus a stat modifier (0xbb0d40 stat 311;
 * traits.csv Nano_Doug_Super AddReviveWindowTimePercentage), all from the client code. life_mark keeps it for a teammate
 * of the thrower (the hot dog is "for a target ally or Doug himself", TID_REVIVER_ULTI_DESC). A marked brawler knocked out
 * inside the window is taken like a teammate respawn (my_root: kept, parked, dead for every observation) and comes back
 * REVIVE_TICKS later where it fell with hp % of its max HP (respawn_tick), whether or not a teammate lives; one revive per
 * hot dog. */
#define REVIVE_TICKS 20   /* [?] "they will come back ... after a short delay" (TID_REVIVER_ULTI_DESC); no number in the data */
void life_mark(uint8_t *t, int pct, int base, int ticks, int owner, uint8_t *och) {
    if (!t || !E.sim || VTOF(t) != VT_CHAR || base <= 0) return;
    int i = brawler_owner(E.sim, t), now = I32(E.sim, 0x10);
    if (i < 0 || !och || I32(och, 0x84) != I32(t, 0x84)) return;   /* an enemy: the hot dog is for allies */
    E.life_id[i] = I32(t, 8); E.life_until[i] = now + ticks; E.life_pct[i] = (int)((long)pct * 100 / base); E.life_marks++;
    if (E.life_marks <= 20) LOG("[life] hot dog of player %d on player %d (ch %d) tick %d: %d ticks, %d %% HP\n", owner, i, I32(t, 8), now, ticks, E.life_pct[i]);
}
static int life_due(int i, uint8_t *c) {   /* 1: player i's brawler c holds a hot dog mark at this tick */
    int now = I32(E.sim, 0x10);
    return i >= 0 && i < NBE_MAXP && E.life_id[i] && E.life_id[i] == I32(c, 8) && now <= E.life_until[i] && E.life_until[i] - now <= 1000;
}
/* hypercharge round (bsrl-sim issue #4): hyper.c */
void hyper_clear(void); void hyper_reset_player(int i, void *p); int hyper_active(void *p); int hyper_use(int i, void *p, uint8_t *ch);
int hyper_tick_player(int i, void *p, uint8_t *ch, int alive); int hyper_damage(void *pa, int ai, void *pv, int vi, int d);
int hyper_speed(int i, void *p, uint8_t *ch); void hyper_publish(NbeResp *r, void **ps, int np);
int hyper_pet_damage(void *attacker, int d); int hyper_pet_speed(uint8_t *ch);   /* hyper.c: pets of a hypercharged super */
void hyper_pets_tick(void *sim); void hyper_spirits_tick(void *sim); int hyper_spirit_damage(uint8_t *ch, int d);   /* hyper.c: Colette's spirit (overcharge_pet_charge) */
void hyper_trail_tick(int i, uint8_t *ch);   /* hyper.c: Carl's flame trail (overcharge_whirlwind) */
/* gear round (bsrl-sim issue #51): gear.c */
extern int32_t g_div_gear[NBE_MAXP][2]; void gear_clear(void); void gear_reset_player(int i, void *cfg); void gear_install(void);
int gear_damage(uint8_t *ach, int ai, uint8_t *vch, int vi, int d, int storm); int gear_speed(int i, uint8_t *ch, int base, int bush);
int gear_tick_player(int i, uint8_t *ch, int alive, int bush); void gear_publish(NbeResp *r); int gear_has(int i, int type);
/* star power round (issue #47, starfx.c) */
void starfx_clear(void); void starfx_reset_player(int i, void *cfg); void starfx_install(void); void starfx_publish(NbeResp *r);
int starfx_damage(uint8_t *ach, int ai, uint8_t *vch, int vi, int d, int storm, int tick); void starfx_kill(uint8_t *ach, int ai, int vi, int tick);
int starfx_pierce_bonus(uint8_t *ach, int ai, uint8_t *vch, uint8_t *src);   /* Meeple's Do Not Pass Go */
int starfx_src_bonus(uint8_t *ach, int ai, uint8_t *vch, int vi, uint8_t *src, int d, int tick);   /* round sp5: Thorny Gloves, Handle With Care */
int starfx_pet_taken(uint8_t *vch, uint8_t *ach, int d, int storm); void starfx_dash_end(int i, uint8_t *ch, int tick);   /* Recording's legs, Renegade */
int starfx_shot_damage(uint8_t *ach, int ai, uint8_t *src, int d); void starfx_mech_pop(int i, int tick);   /* Improvise; Force Field */
int starfx_tick_player(int i, uint8_t *ch, uint8_t *pl, int alive, int tick); int starfx_speed(int i, uint8_t *ch, int base);
void starfx_hit(uint8_t *ach, int ai, uint8_t *vch, int vi, uint8_t *src, int removed);
int starfx_proj_bonus(uint8_t *ach, int ai, uint8_t *vch, int vi, uint8_t *src, int d, int tick, int own);   /* Bad Karma, X-Factor, Hype */
void starfx_super_start(int i, uint8_t *ch, int tick); void starfx_super_end(int i, uint8_t *ch);   /* a super's charge (sp2) */
void starfx_super_hit(int i, uint8_t *ch, uint8_t *pl, uint8_t *vch, int killed);
int starfx_pet_share(int vi, int *range); int starfx_reflect(int vi, int lost, int *range);   /* sp3: Larry's Protect, Jacky's Counter Crush */
void starfx_area(uint8_t *a, uint8_t *d, uint8_t *own, int oi, void *sim);   /* sp3: Kaze's Fan Storm ammo card */
int starfx_charge(int i, uint8_t *ch); int env_char_owner(void *ch);   /* sp6: Gaso-Heal */
static int bush_at(void *sim, int x, int y);   /* the live tile map has a bush at world (x, y) (encoder map, below) */
/* harder native bots (botfx.c, notes/native_bot_level.md part 2): every call is skipped while g_bf_on is 0 */
extern int g_bf_on; void botfx_install(void); void botfx_build(void *sim); void botfx_tick(void *sim);
int botfx_move(uint8_t *ch, int i, int *tx, int *ty); int botfx_speed(uint8_t *ch, int i, int base);
int botfx_damage(uint8_t *a, int ai, uint8_t *v, int vi, int dmg, int proj); int botfx_charge(int i, uint8_t *ch, int d);
void botfx_aim(void *sim, uint8_t *ch, int i, int *ax, int *ay);
/* issue #19: status effects (superfix_status.c, mirrors its StMods) */
typedef struct { int spd_bp, spd_ba, spd_rp, spd_ra, dmg_bp, dmg_rp, recv_bp, recv_ba; } StMods;
int superfix_status_speed(uint8_t *ch, int base) __attribute__((weak));
int hyper_shield_absorb(void *victim, int dmg) __attribute__((weak));   /* hyper.c: Poco's overheal shield */
int superfix_status_mods(uint8_t *ch, StMods *m) __attribute__((weak));
int superfix_status_hp_boost(uint8_t *ch) __attribute__((weak)); int hyper_stalk(uint8_t *ch, int idx);
int superfix_status_redirect(uint8_t *ch, uint8_t **src) __attribute__((weak));   /* issue #113: Wendy's dome */
int superfix_status_blocked(uint8_t *ch) __attribute__((weak));
int superfix_status_silenced(uint8_t *ch) __attribute__((weak));
int superfix_status_cc_immune(uint8_t *ch) __attribute__((weak)); int superfix_status_feared(uint8_t *ch) __attribute__((weak));
int superfix_status_stun_left(uint8_t *ch) __attribute__((weak));
int superfix_nori_cast(void *sim, int pidx, uint8_t *ch, double deg, double share) __attribute__((weak));   /* superfix_moves.c: Nori's rod cast */
int superfix_status_taunt(uint8_t *ch, int *x, int *y) __attribute__((weak));   /* issue #19: 1 taunted, 2 feared */
/* issue #19: where a taunted (1) / feared (2) character is made to walk: to its source, or 1000 u straight away from it */
static int taunt_target(uint8_t *ch, int *tx, int *ty) {
    int sx, sy, k = superfix_status_taunt ? superfix_status_taunt(ch, &sx, &sy) : 0;
    if (!k) return 0;
    if (k == 1) { *tx = sx; *ty = sy; return 1; }
    double dx = I32(ch, 0x38) - sx, dy = I32(ch, 0x3c) - sy, d = sqrt(dx * dx + dy * dy);
    if (d < 1) { dx = 1; dy = 0; d = 1; }
    *tx = I32(ch, 0x38) + (int)(dx / d * 1000); *ty = I32(ch, 0x3c) + (int)(dy / d * 1000);
    return 2;
}
void superfix_cc_hit(uint8_t *victim, void *attacker, void *src, uint64_t lr) __attribute__((weak));   /* superfix_cc.c: projectile stuns */
void superfix_cc_crab_hit(uint8_t *ach, uint8_t *vch, void *src) __attribute__((weak));   /* superfix_cc.c: Clancy's tokens (#113) */
void spawnfix_proj_hit(void *src, void *victim) __attribute__((weak));   /* spawnfix.c: chain of a reason-3 hit */
void gadget_root_post(uint8_t *victim, uint8_t *attacker, uint8_t *src, int removed) __attribute__((weak));   /* gadget.c: next-attack hit fields */
int gadget_root_pre(uint8_t *victim, uint8_t *attacker, int *dmg, int *a3) __attribute__((weak));   /* gadget_self.c: last stand, inversion */
int gadget_vision(int li, int x, int y) __attribute__((weak));   /* gadget_self.c: Tara's / Buzz's bush vision */
void hyper_install(void); void *hyper_super_data(int i, uint8_t *ch, void *sd); void hyper_unswap(int i, uint8_t *ch);
void hyper_char_changed(uint8_t *old, uint8_t *nc);
static void *owner_player(void *sim, void *c, int *idx) {   /* the player whose current brawler c is (NULL: none) */
    *idx = -1; if (!sim || !c || VTOF(c) != VT_CHAR) return NULL;
    int np; void **ps = players(sim, &np); *idx = brawler_owner(sim, c); return *idx >= 0 ? ps[*idx] : NULL;
}
static int local_index(void) {
    if (!E.battle) return -1; void *c = PTR(E.battle, 0x28); return c ? I32(c, 0xe0) : -1;
}
static void *client_mgr(void) {
    if (g_env_simonly || !E.battle) return NULL; void *c = PTR(E.battle, 0x28); return c ? PTR(c, 0x28) : NULL;
}
static int jround(double v) { return (int)floor(v + 0.5); }   /* JavaScript Math.round */
static int cubes_of(int id) { for (int i = 0; i < E.ncube; i++) if (E.cube_id[i] == id) return E.cube_n[i]; return 0; }
static void cubes_add(int id) {
    for (int i = 0; i < E.ncube; i++) if (E.cube_id[i] == id) { E.cube_n[i]++; return; }
    if (E.ncube < 64) { E.cube_id[E.ncube] = id; E.cube_n[E.ncube++] = 1; }
}
/* showdown round (issue #21): power cubes dropped on death. libg's own death drop runs inside the damage root 0xb422d0
 * (from 0xb44f20) for a hero with a player whose hp reaches 0: n = min(+0x874 / 3 + 1, MaxPowerCubesToDrop) items of the
 * variation's DroppedItemOnDeath (BattleRoyaleBuff in Showdown), tossed to free spots 300-600 u around the body (spawner
 * 0xb55b74). The offline build never fills +0x874 (the cube count the server keeps), so a death drops 1 cube (static read); env
 * mirrors its own count there (item_tick, respawn knock-out). The battle is Solo Showdown (variation 6, max 5) underneath;
 * Trio Showdown's max is 2 (game_mode_variations.csv): for a player in a group of 3 the mirror is capped at 3 (3 / 3 + 1 = 2).
 * Nothing else in the sim derives stats from +0x874 (pickup +400 HP / +10 % damage are env's); cube84_w shows the larger. */
static int div_group(int j) { return j < 0 || j >= NBE_MAXP ? 0 : j < 10 ? (g_div_team >> (3 * j)) & 7 : (g_div_team_hi >> (3 * (j - 10))) & 7; }   /* RESET's group of player j, 0 = alone */
static int sd_group_size(int i) {
    if (!(g_div_team >> 31) || i < 0 || i >= NBE_MAXP) return 1;
    if (E.sim && I32(E.sim, 0x104) == VAR_TRIO) {   /* Trio: libg's own teams (player +0xc) are the groups, whatever the request says */
        int np, n = 0; void **ps = players(E.sim, &np); if (i >= np || !ps[i]) return 1;
        for (int j = 0; j < np; j++) n += ps[j] && I32(ps[j], 12) == I32(ps[i], 12);
        return n;
    }
    int g = div_group(i), n = 0; if (!g) return 1;
    for (int j = 0; j < NBE_MAXP; j++) n += div_group(j) == g;
    return n;
}
static void sd_mirror_cubes(void *sim, uint8_t *ch);
/* a character change (superfix_change_character: Moe's dive and drill, Bonnie, Meg) builds a new object with a new id: the
 * power cubes (keyed by character id) move to it with their +400 max HP each, so the cube bonus, the pickup HP and the
 * death drop carry over; a running hypercharge follows (hyper_char_changed) */
void env_char_changed(uint8_t *old, uint8_t *nc) {
    if (!old || !nc) return;
    hyper_char_changed(old, nc);
    if (!E.sim) return;
    int oid = I32(old, 8), nid = I32(nc, 8);
    for (int i = 0; i < E.ncube; i++) if (E.cube_id[i] == oid) {
        int k = E.cube_n[i]; E.cube_id[i] = nid;
        I32(nc, 0x3c8) += 400 * k; if (I32(nc, 0x3c4) > 0) I32(nc, 0x3c4) += 400 * k;
        if (I32(g_libg->base, 0x12eefb4) == 3) sd_mirror_cubes(E.sim, nc);
        break;
    }
}
static void sd_mirror_cubes(void *sim, uint8_t *ch) {   /* ch: a player's current brawler */
    int k = cubes_of(I32(ch, 8)), ow = brawler_owner(sim, ch);
    if (ow >= 0 && sd_group_size(ow) >= 3 && k > 3) k = 3;
    I32(ch, 0x874) = k;
}
static int tile_blocks_move(int id) {  /* SF_BLOCK (tiles.csv BlocksMovement rows) */
    static const int rows[] = {1,2,3,4,6,9,10,11,12,13,14,15,16,18,20,21,39,40,41,42,43,44,45,46,53,54,55,56,57,58,59,60,61,62,63,65,66,69,70,71,72,73};
    for (unsigned i = 0; i < sizeof rows / sizeof *rows; i++) if (id == 27000000 + rows[i]) return 1;
    return 0;
}
static int map_wh(void *sim, int *W, int *Hh) { void *m = PTR(sim, 0x68); if (!m) return 0; *W = I32(m, 0xc4); *Hh = I32(m, 0xc8); return 1; }
static int walkable(void *sim, int x, int y) {
    void *m = PTR(sim, 0x68); if (!m) return 1;
    int W = I32(m, 0xc4), Hh = I32(m, 0xc8), tx = (int)floor(x / 300.0), ty = (int)floor(y / 300.0);
    if (tx < 0 || ty < 0 || tx >= W || ty >= Hh) return 0;
    void *t = ((void **)PTR(m, 0x20))[tx + W * ty]; if (!t) return 1;
    void *d = PTR(t, 8); return !d || !tile_blocks_move(I32(d, 0x20));
}

/* ------------------------------------------------------------------ snap2 (the agent's CModule, verbatim logic) */
#define S2HDR 8
#define P2 8
#define C2 23
#define J2 18
#define I2 12
static int s2_skill_word(uint8_t *ch, int idx, int off) {
    uint8_t *arr = PTR(ch, 0x458); int n = I32(ch, 0x464);
    if (!arr || idx >= n || n > 16) return NIL;
    uint8_t *sk = ((uint8_t **)arr)[idx];
    return sk ? I32(sk, off) : NIL;
}
static void *s2_client_obj(void *mgr, int id) {
    if (!mgr) return NULL; void **a = PTR(mgr, 0); int n = I32(mgr, 0xc);
    if (n < 0 || n > 4096 || (n && !a)) return NULL;
    for (int i = 0; i < n; i++) if (a[i] && I32(a[i], 8) == id) return a[i];
    return NULL;
}
static int s2_in_client(void *mgr, int id) {
    if (!mgr) return -1; void **a = PTR(mgr, 0); int n = I32(mgr, 0xc);
    if (n < 0 || n > 4096 || (n && !a)) return -1;
    for (int i = 0; i < n; i++) if (a[i] && I32(a[i], 8) == id) return 1;
    return 0;
}
static void s2_client_pos(void *mgr, int id, int32_t *r) {
    void *o = s2_client_obj(mgr, id);
    if (!o) { r[0] = r[1] = r[2] = NIL; return; }
    r[0] = I32(o, 0x30); r[1] = I32(o, 0x34); r[2] = I32(o, 0x38);
}
int snap2(void *sim, int32_t *out, int cap, void *cmgr) {
    int n, c, np, k, nch = 0, npj = 0, nit = 0;
    if (!sim) return -1;
    out[0] = 0x4e423253; out[2] = I32(sim, 0x10); out[7] = 0;
    k = S2HDR;
    void **p = PTR(sim, 0x70); c = I32(sim, 0x78); n = I32(sim, 0x7c);
    if (n < 0 || c < n || c > 64 || (n && !p)) return -2;
    np = n;
    if (k + np * P2 > cap) return -3;
    for (int i = 0; i < np; i++) {
        uint8_t *pl = p[i]; int32_t *r = out + k; k += P2;
        for (int j = 0; j < P2; j++) r[j] = NIL;
        if (!pl) continue;
        r[0] = I32(pl, 8); r[1] = I32(pl, 12); r[2] = I32(pl, 0x10); r[3] = I32(pl, 0x1e4);
        r[4] = I32(pl, 0x54); r[5] = I32(pl, 0x58); r[6] = U8(pl, 0x48); r[7] = U8(pl, 0x238);
    }
    void *h = PTR(sim, 0); void **o = h ? PTR(h, 0) : NULL; c = h ? I32(h, 8) : 0; n = h ? I32(h, 12) : 0;
    if (!h || n < 0 || c < n || c > 4096 || (n && !o)) return -4;
    for (int i = 0; i < n; i++) {
        uint8_t *ob = o[i]; if (!ob) continue; int vo = VTOF(ob);
        if (vo != VT_CHAR && vo != VT_CHAR2) continue;
        if (k + C2 > cap) return -5;
        int32_t *r = out + k; k += C2; nch++;
        uint8_t *d = PTR(ob, 0x10);
        r[0] = I32(ob, 8); r[1] = d ? I32(d, 0x20) : NIL; r[2] = I32(ob, 0x80);
        r[3] = I32(ob, 0x38); r[4] = I32(ob, 0x3c); r[5] = I32(ob, 0x40);
        if (vo == VT_CHAR) {
            r[6] = I32(ob, 0x3c4); r[7] = I32(ob, 0x3c8);
            if (E.resp_n && waiting(brawler_owner(sim, ob))) r[6] = 0;   /* rl round: respawning = dead in every observation */ r[8] = I32(ob, 0x374); r[9] = I32(ob, 0x328);
            r[10] = I32(ob, 0x7d8); r[11] = U8(ob, 0x431); r[12] = U8(ob, 0x469);
            r[13] = s2_skill_word(ob, 0, 0x18); r[14] = s2_skill_word(ob, 0, 0x10);
            r[15] = s2_skill_word(ob, 1, 0x30) == NIL ? NIL : (s2_skill_word(ob, 1, 0x30) & 0xff);
            r[16] = I32(ob, 0xaa0);
        } else for (int j = 6; j < 17; j++) r[j] = NIL;
        r[17] = d ? I32(d, 0x23c) : NIL; r[18] = vo == VT_CHAR ? 0 : 1; r[19] = s2_in_client(cmgr, r[0]);
        s2_client_pos(cmgr, r[0], r + 20);
    }
    for (int i = 0; i < n; i++) {
        uint8_t *ob = o[i]; if (!ob) continue; int vo = VTOF(ob);
        if (vo != VT_PROJ) continue;
        if (k + J2 > cap) return -6;
        int32_t *r = out + k; k += J2; npj++;
        uint8_t *d = PTR(ob, 0x10);
        r[0] = I32(ob, 8); r[1] = d ? I32(d, 0x20) : NIL; r[2] = I32(ob, 0x80);
        r[3] = I32(ob, 0x38); r[4] = I32(ob, 0x3c); r[5] = I32(ob, 0x40);
        r[6] = I32(ob, 0x9c); r[7] = I32(ob, 0xa0);
        void *src = PTR(ob, 0xe0); r[8] = NIL;
        if (src) for (int j = 0; j < n; j++) if (o[j] == src) { r[8] = I32(src, 8); break; }
        r[9] = I32(ob, 0xd4); r[10] = I32(ob, 0x144); r[11] = I32(ob, 0x148); r[12] = I32(ob, 0x90); r[13] = I32(ob, 0x114);
        r[14] = s2_in_client(cmgr, r[0]); s2_client_pos(cmgr, r[0], r + 15);
    }
    for (int i = 0; i < n; i++) {
        uint8_t *ob = o[i]; if (!ob) continue; int vo = VTOF(ob);
        if (vo != VT_ITEM && vo != VT_ITEM2) continue;
        if (k + I2 > cap) return -7;
        int32_t *r = out + k; k += I2; nit++;
        uint8_t *d = PTR(ob, 0x10);
        r[0] = I32(ob, 8); r[1] = d ? I32(d, 0x20) : NIL; r[2] = I32(ob, 0x80);
        r[3] = I32(ob, 0x38); r[4] = I32(ob, 0x3c); r[5] = I32(ob, 0x40);
        r[6] = d ? I32(d, 0x54) : NIL; r[7] = vo == VT_ITEM ? 0 : 1; r[8] = s2_in_client(cmgr, r[0]); s2_client_pos(cmgr, r[0], r + 9);
    }
    out[1] = k; out[3] = np; out[4] = nch; out[5] = npj; out[6] = nit;
    return k;
}
/* map tile data ids (x + width*y) + FNV-1a hash (the agent's snap_map). area round: the cell's current data (+0: Open once a
 * wall / bush is destroyed) instead of its battle-start data (+8), so F_MAP and the encoder's grid follow the live map */
static uint32_t snap_map(void *sim, int32_t *out, int cap, int *wh) {
    uint32_t hash = 2166136261u; wh[0] = wh[1] = 0;
    void *m = sim ? PTR(sim, 0x68) : NULL; if (!m) return 0;
    int w = I32(m, 0xc4), hh = I32(m, 0xc8);
    if (w < 1 || hh < 1 || w * hh > 16384 || w * hh > cap) return 0;
    void **tiles = PTR(m, 0x20); if (!tiles) return 0;
    for (int i = 0; i < w * hh; i++) {
        void *t = tiles[i], *d = t ? (PTR(t, 0) ? PTR(t, 0) : PTR(t, 8)) : NULL; int id = d ? I32(d, 0x20) : NIL;
        out[i] = id; hash = (hash ^ (uint32_t)id) * 16777619u;
    }
    wh[0] = w; wh[1] = hh;
    return hash ? hash : 1;
}

/* ------------------------------------------------------------------ damage root: damage model, cubes, events */
/* projectiles_logic DamagePercentStart / End (+0x1bc / +0x1c0) over DamageChangeStart / EndPromille (+0x1c4 / +0x1c8) of
 * the flight: before the start promille the damage is unchanged (issue #113: Draco's lance, 200 / 200 from 700 to 1000,
 * "dealing more damage at max range", doubles only in the last 30 %; the other rows with a start promille > 0 and a start
 * percent other than 100 are MegaBoss ones), then from Start to End. */
int newbrawl_proj_pct(uint8_t *src) __attribute__((weak));   /* newbrawl.c: Cosmo's orbiters (their ramp over their life) */
int newbrawl_damage(uint8_t *attacker, uint8_t *victim, void *src, int dmg) __attribute__((weak));   /* newbrawl.c: Vince */
void newbrawl_hit(uint8_t *attacker, uint8_t *victim, void *src, int removed) __attribute__((weak));
void newbrawl_down(uint8_t *ch) __attribute__((weak));
int newbrawl_nov_damage(uint8_t *attacker, uint8_t *victim, void *src, int dmg) __attribute__((weak));   /* newbrawl_nov.c: Rey's marks, Ruby's cards */
int newbrawl_nov_fire(int pidx, uint8_t *ch, int super) __attribute__((weak));   /* newbrawl_nov.c: Rey's super channel */
int newbrawl_nov_grounded(uint8_t *ch) __attribute__((weak));                     /* newbrawl_nov.c: Ruby's zone grounds */
static int proj_pct(uint8_t *src) {
    if (!src || VTOF(src) != VT_PROJ) return -1;
    if (newbrawl_proj_pct) { int p = newbrawl_proj_pct(src); if (p >= 0) return p; }
    uint8_t *d = PTR(src, 0x10); if (!d) return -1;
    int s0 = I32(d, 0x1bc), e0 = I32(d, 0x1c0); if (!s0) s0 = 100; if (!e0) e0 = 100;
    if (s0 == 100 && e0 == 100) return 100;
    int ps = I32(d, 0x1c4), pe = I32(d, 0x1c8), span = pe - ps; if (span < 1) span = 1;
    int tr = I32(src, 0x144) - I32(src, 0x148); if (tr < 0) tr = 0; if (tr > 1000) tr = 1000;
    if (ps > 0 && tr < ps) return 100;
    int t = tr - ps; t = t > 0 ? (int)floor((double)(t < span ? t : span) * 1000 / span) : 0;
    return LERP(s0, e0, t);
}
int superfix_split_legs(uint8_t *c) __attribute__((weak));           /* superfix_moves.c: R-T's legs (split_link below) */
static void record_event(uint8_t *victim, uint8_t *attacker, int before, int after) {
    int removed = before - after; if (removed <= 0) return;
    int vi = I32(victim, 0x80), known = attacker && VTOF(attacker) == VT_CHAR, ai = known ? I32(attacker, 0x80) : -999;
    int lethal = before > 0 && after <= 0;
    E.events++;
    if (E.in_own_call == 2) {   /* leap bombs: the phone applies them from JS (no HP-store listener): not in dealt/taken */
        if (known && ai >= 0 && ai < NBE_MAXP && vi != ai) E.bombd[ai] += removed;
        return;
    }
    if (E.in_own_call == 1) return;   /* storm: accounted from the storm's own records (gas_damage) like the agent */
    if (known && ai >= 0 && ai < NBE_MAXP && vi != ai) {
        if (vi < 0) E.boxd[ai] += removed;
        else if (E.split_hit) { E.dealt[ai] += removed; if (lethal) { E.kills[ai]++; { int kv = vi >= 0 && vi < NBE_MAXP && E.hid[vi] == I32(victim, 8) ? vi : -1; /* E.hid: the player's brawler id as of the last tick (brawler_owner fails once it is dead) */ if (kv >= 0) starfx_kill(attacker, ai, kv, I32(E.sim, 0x10)); }   /* star power round (#47): every damage path ends here */ } }   /* R-T's linked hit: his one kill, no hit */
        else { E.dealt[ai] += removed; E.hits[ai]++; if (lethal && !(superfix_split_legs && superfix_split_legs(victim))) { E.kills[ai]++; { int kv = vi >= 0 && vi < NBE_MAXP && E.hid[vi] == I32(victim, 8) ? vi : -1; /* E.hid: the player's brawler id as of the last tick (brawler_owner fails once it is dead) */ if (kv >= 0) starfx_kill(attacker, ai, kv, I32(E.sim, 0x10)); }   /* star power round (#47): every damage path ends here */ } }
        /* R-T's legs: the kill is counted on the head's linked hit (split_link), so one R-T is one kill even when a spread
         * hits both parts, and none when the head lives on (a full block) */
    }
    if (vi >= 0 && vi < NBE_MAXP && known) E.taken[vi] += removed;
}
/* Alli: the hit's boost from her super's status (DamageBoostTargetCurrentHealthPercent, superfix_status_hp_boost), as libg's
 * own area-hit code computes it (0xb2a314..0xb2a39c, unreachable here: its aggregate +0x96c is network state): 0xc70898(pct,
 * -1, hypercharged, 0xb4b660(attacker) damage boost, 500, damage, target) = the target's HP x pct / 100, at least 500 (power
 * 1: x scale, the agent's x 2) and at most the hit's own damage, both raised by that boost. Hypercharged (hyper_stalk): Value1
 * % of the target's max HP, and *heal = Value2, the % of the HP the hit removed that heals her (stalk_heal_after). From the
 * damage root and the charge contact (her dash). Returns the damage to add. */
static int stalk_boost(void *att, void *vic, int dmg, int scale, int *heal) {
    *heal = 0;
    if (!superfix_status_hp_boost || !E.sim || !att || !vic || VTOF(att) != VT_CHAR || VTOF(vic) != VT_CHAR ||
        I32(vic, 0x84) == I32(att, 0x84)) return 0;
    int pct = superfix_status_hp_boost(att); if (pct <= 0) return 0;
    int hv = hyper_stalk(att, 1), oc = hv > 0, ab = ((int (*)(void *))B(0xb4b660))(att);
    int add = ((int (*)(int, int, int, int, int, int, void *))B(0xc70898))(oc ? hv : pct, -1, oc, ab, 500 * scale, dmg, vic);
    if (oc) *heal = hyper_stalk(att, 2);
    E.st_dmg++;
    static int nlog; if (nlog++ < 20) LOG("[status] hp boost: attacker %d pct %d hyper %d: %d +%d (target hp %d / %d)\n", I32(att, 8),
                                          oc ? hv : pct, oc, dmg, add, I32(vic, 0x3c4), I32(vic, 0x3c8));
    return add > 0 ? add : 0;
}
static void stalk_heal_after(void *att, int pct, int removed) {
    int hp = I32(att, 0x3c4), mx = I32(att, 0x3c8), h = removed * pct / 100;
    if (h <= 0 || hp <= 0 || hp >= mx) return;
    I32(att, 0x3c4) = hp + h < mx ? hp + h : mx;
    static int nlog; if (nlog++ < 20) LOG("[status] hp boost heal: attacker %d +%d (%d %% of %d), hp %d -> %d\n", I32(att, 8), h, pct,
                                          removed, hp, I32(att, 0x3c4));
}
static long g_redirects;   /* issue #113: hits on a character in Wendy's dome whose blocked part her generator took */
static int mech_pop(void *sim, uint8_t *c, int before);   /* Meg's mech at 0 HP: she ejects (below, after dig_ok) */
static int just_popped(uint8_t *c);                       /* ... and takes no other hit in that tick */
static uint8_t *split_link(void *sim, uint8_t *c, int before, void *atk, int a1, int *lost);   /* R-T's legs at 0 HP: the head goes too (below) */
void superfix_surge_super(void *ch) __attribute__((weak));   /* superfix_status.c: Surge's stage ladder (charge start) */
void superfix_surge_down(void *ch) __attribute__((weak));    /* superfix_status.c: Surge knocked out (teammate respawn) */
void superfix_split_drop(uint8_t *head) __attribute__((weak));   /* superfix_moves.c: a knocked-out R-T head's legs go */
void superfix_hit_event(uint8_t *victim, uint8_t *attacker, void *src) __attribute__((weak));   /* superfix_moves.c: Sirius's hit listener */
int superfix_rage_damage(void *attacker, void *victim, void *src, int dmg) __attribute__((weak));   /* superfix_status.c: Ash's Rage */
int superfix_mender_hit(void *victim, void *attacker, void *src) __attribute__((weak));   /* superfix_status.c: Glowy's tethers */
int superfix_storm_contact(uint8_t *src) __attribute__((weak));   /* superfix.c: Ziggy's storm projectile */
uint8_t *superfix_storm_owner(void) __attribute__((weak));   /* superfix.c: the owner of the storm whose apply runs now */
void superfix_rage_hit(void *attacker, void *victim, void *src, int removed, int storm) __attribute__((weak));
static uint64_t my_root(void *victim, int a1, int dmg, int a3, int a4, void *attacker, void *src, int a7,
                        int s0, int s1, void *s2, int s3, int s4, int s5, int s6, int s7, int s8, int s9) {
    int mode3 = I32(g_libg->base, 0x12eefb4) == 3;
    E.root_calls++;
    if (mode3 && superfix_storm_contact && superfix_storm_contact(src)) return 0;   /* Ziggy's storm hits through its area (superfix.c) */
    if (superfix_cc_hit) superfix_cc_hit(victim, attacker, src, (uint64_t)__builtin_return_address(0));
    if (mode3 && superfix_mender_hit && superfix_mender_hit(victim, attacker, src)) return 0;   /* #113: Glowy's beam on a teammate */
    if (spawnfix_proj_hit && dmg > 0) spawnfix_proj_hit(src, victim);
    int saved_level = E.charge_level; E.charge_level = 0;
    if (mode3 && !E.in_own_call && attacker) {   /* agent: entryScale (attackerArg 5) + dmgModelApply */
        int raw = dmg, d = raw, aid = I32(attacker, 8), cubes = cubes_of(aid), lvl = 0;
        if (raw > 0) {
            int pct = proj_pct(src);
            if (pct >= 0 && pct != 100) d = (int)trunc((double)d * pct / 100);
            if (VTOF(attacker) == VT_CHAR) { d = jround(d * 2.0); lvl = 2; }
            if (cubes > 0 || d != raw) {
                int scaled = cubes > 0 ? jround(d * (1 + 0.10 * cubes)) : d;
                if (d != raw && cubes == 0) { if (a3 == raw) a3 = scaled; dmg = scaled; }
                else { dmg = scaled; a3 = scaled; }
                E.dm_applied++;
            }
        }
        E.charge_level = lvl;
    }
    if (dmg > 0 && !E.split_hit && mode3 && newbrawl_damage && victim) {   /* bsrl-sim #31: Vince's moths and debuff, his caterpillars untargetable */
        int nd = newbrawl_damage(attacker, victim, src, dmg); if (nd != dmg) { if (a3 == dmg) a3 = nd; dmg = nd; } }
    if (dmg > 0 && !E.split_hit && mode3 && newbrawl_nov_damage && victim) {   /* #31: Rey's marks, Ruby's cards (newbrawl_nov.c) */
        int nd = newbrawl_nov_damage(attacker, victim, src, dmg); if (nd != dmg) { if (a3 == dmg) a3 = nd; dmg = nd; } }
    if (dmg > 0 && !E.split_hit && E.sim && attacker && victim) {   /* hypercharge round: +damage of a hypercharged attacker, shield of a hypercharged victim */
        int ai, vi; void *pa = owner_player(E.sim, attacker, &ai), *pv = owner_player(E.sim, victim, &vi);
        if ((pa && hyper_active(pa)) || (pv && hyper_active(pv))) {
            int nd = hyper_damage(pa, ai, pv, vi, dmg);
            if (nd != dmg) { if (a3 == dmg) a3 = nd; dmg = nd; E.hyper_dmg++; }
        }
        int pd = hyper_pet_damage(attacker, dmg);   /* a pet of a hypercharged super (overcharge_pet_buff_stats) */
        if (pd != dmg) { if (a3 == dmg) a3 = pd; dmg = pd; E.hyper_dmg++; }
    }
    if (dmg > 0 && !E.split_hit && superfix_status_mods && E.sim && victim) {   /* issue #19: damage boost / reduce of the attacker's statuses,
                                                               * damage received boost of the victim's (superfix_status_mods) */
        StMods ma, mv; int am = attacker && VTOF(attacker) == VT_CHAR && superfix_status_mods(attacker, &ma);
        int vm = VTOF(victim) == VT_CHAR && superfix_status_mods(victim, &mv);
        long nd = dmg;
        if (am && (ma.dmg_bp || ma.dmg_rp)) { int pct = 100 + ma.dmg_bp - ma.dmg_rp; nd = nd * (pct > 0 ? pct : 0) / 100; }
        if (vm && (mv.recv_bp || mv.recv_ba)) nd = nd * (100 + mv.recv_bp) / 100 + mv.recv_ba;
        if (nd != dmg) { if (a3 == dmg) a3 = (int)nd; dmg = (int)nd; E.st_dmg++; }
    }
    if (dmg > 0 && !E.split_hit && mode3 && superfix_rage_damage && victim) {   /* issue #113: Ash's Rage scales his wave (KnightProjectile2 / 3), Pearl's Heat her super */
        int nd = superfix_rage_damage(attacker, victim, src, dmg); if (nd != dmg) { if (a3 == dmg) a3 = nd; dmg = nd; } }
    int stalk_heal = 0;
    if (dmg > 0 && !E.split_hit) { int add = stalk_boost(attacker, victim, dmg, E.charge_level == 2 ? 2 : 1, &stalk_heal); if (add) { if (a3 == dmg) a3 += add; dmg += add; } }
    if (dmg > 0 && !E.split_hit && mode3 && E.sim && victim) {   /* star power round (issue #47): the cards' damage dealt / taken modifiers (before the gear shield) */
        int ai, vi; void *pa = owner_player(E.sim, attacker, &ai), *pv = owner_player(E.sim, victim, &vi);
        int nd = dmg;
        if (pa || pv) {
            nd = starfx_damage(pa ? (uint8_t *)attacker : NULL, pa ? ai : -1, pv ? (uint8_t *)victim : NULL, pv ? vi : -1, dmg, E.in_own_call == 1, I32(E.sim, 0x10));
            if (pa && !E.in_own_call) nd += starfx_pierce_bonus((uint8_t *)attacker, ai, (uint8_t *)victim, (uint8_t *)src);
            if (pa && !E.in_own_call && VTOF(victim) == VT_CHAR) nd += starfx_src_bonus((uint8_t *)attacker, ai, (uint8_t *)victim, pv ? vi : -1, (uint8_t *)src, nd, I32(E.sim, 0x10));
            if (pa && E.in_own_call != 1) nd += starfx_proj_bonus((uint8_t *)attacker, ai, (uint8_t *)victim, pv ? vi : -1, (uint8_t *)src, nd, I32(E.sim, 0x10), E.in_own_call);
            if (pa && !E.in_own_call) nd = starfx_shot_damage((uint8_t *)attacker, ai, (uint8_t *)src, nd);
        }
        if (!pv && VTOF(victim) == VT_CHAR) nd = starfx_pet_taken((uint8_t *)victim, (uint8_t *)attacker, nd, E.in_own_call == 1);   /* R-T's legs */
        if (nd != dmg) { if (a3 == dmg) a3 = nd; dmg = nd; }
    }
    if (dmg > 0 && !E.split_hit && mode3 && E.sim && victim) {   /* gear round (issue #51): LowHealthDamage of the attacker, then the victim's shield */
        int ai, vi; void *pa = owner_player(E.sim, attacker, &ai), *pv = owner_player(E.sim, victim, &vi);
        if (pa || pv) {
            int nd = gear_damage(pa ? (uint8_t *)attacker : NULL, pa ? ai : -1, pv ? (uint8_t *)victim : NULL, pv ? vi : -1, dmg, E.in_own_call == 1);
            if (nd != dmg) { if (a3 == dmg) a3 = nd; dmg = nd; }
        }
    }
    if (dmg > 0 && !E.split_hit && hyper_shield_absorb && victim && VTOF(victim) == VT_CHAR) {   /* hypercharge: Poco's overheal shield (hyper.c) */
        int nd = hyper_shield_absorb(victim, dmg); if (nd != dmg) { if (a3 == dmg) a3 = nd; dmg = nd; } }
    if (g_bf_on && dmg > 0 && !E.split_hit && mode3 && E.sim && victim && !E.in_own_call) {   /* botfx: bots' damage, who hit whom */
        int ai = attacker && VTOF(attacker) == VT_CHAR ? brawler_owner(E.sim, attacker) : -1, vi = VTOF(victim) == VT_CHAR ? brawler_owner(E.sim, victim) : -1;
        int nd = botfx_damage(ai >= 0 ? (uint8_t *)attacker : NULL, ai, vi >= 0 ? (uint8_t *)victim : NULL, vi, dmg, src && VTOF(src) == VT_PROJ);
        if (nd != dmg) { if (a3 == dmg) a3 = nd; dmg = nd; }
    }
    int vchar = victim && VTOF(victim) == VT_CHAR, before = vchar ? I32(victim, 0x3c4) : 0;
    if (vchar && mode3 && just_popped(victim)) { E.charge_level = saved_level; return 0; }
    int ow = vchar && mode3 && E.sim && (resp_on() || E.life_marks) ? brawler_owner(E.sim, victim) : -1;
    /* Wendy's dome (issue #113, superfix_status_redirect): a hit on a character with a DamagePercentRedirectToSource
     * status whose generator stands loses that percent (75), and the generator takes it, through libg's root with the same
     * attacker (no projectile, the env's own-call arguments) and with this hit's charge scale, before the character's own
     * hit; the event counts as dealt damage, not as a second hit (record_event's linked-hit branch). After the status and
     * damage modifiers, before the gadget clamps. [?] the server's order against the gear shield, that the storm's damage
     * (in_own_call 1) is not redirected and that a block larger than the generator's HP is all spent on it. */
    if (dmg > 0 && vchar && mode3 && !E.split_hit && E.in_own_call != 1 && superfix_status_redirect && !waiting(ow)) {
        uint8_t *gen; int pct = superfix_status_redirect(victim, &gen), blk = (int)((long)dmg * pct / 100);
        if (blk > 0 && gen && I32(gen, 0x84) == I32(victim, 0x84)) {
            int g0 = I32(gen, 0x3c4);
            o_root(gen, a1, blk, blk, 0, attacker, NULL, 1, I32(gen, 0x38), I32(gen, 0x3c), NULL, 0, 0, 0, 1, 0, 0, 0);
            E.split_hit = 1; record_event(gen, attacker, g0, I32(gen, 0x3c4)); E.split_hit = 0;
            if (a3 == dmg) a3 -= blk;
            dmg -= blk; g_redirects++;
            static int nlog; if (nlog++ < 20) LOG("[status] redirect %ld: ch %d takes %d, generator %d %d %% = %d (hp %d -> %d)\n",
                                                  g_redirects, I32(victim, 8), dmg, I32(gen, 8), pct, blk, g0, I32(gen, 0x3c4));
        }
    }
    /* Larry's Protect (Twins_unique, starfx_pet_share; sp3): while Lawrie (a living character of Larry's player that is not
     * his brawler, same team) is within the card's range, its % of a hit on Larry goes to Lawrie through libg's root (as
     * Wendy's dome above: the same attacker, no projectile, counted as dealt damage, not a second hit). [?] the storm's
     * damage (in_own_call 1) is not shared and a share larger than Lawrie's hp is all spent on him */
    int pw = vchar && mode3 && E.sim ? brawler_owner(E.sim, victim) : -1;   /* the victim's player (sp3's cards) */
    if (dmg > 0 && pw >= 0 && !E.split_hit && E.in_own_call != 1 && !waiting(pw)) {
        int range = 0, pct = starfx_pet_share(pw, &range), blk = (int)((long)dmg * pct / 100);
        uint8_t *pet = NULL; int n; void **v = blk > 0 ? objvec(E.sim, &n) : NULL;
        for (int k = 0; v && k < n && n <= MAXOBJ && !pet; k++) { uint8_t *c = v[k];
            if (!c || c == victim || VTOF(c) != VT_CHAR || I32(c, 0x3c4) <= 0 || I32(c, 0x80) != pw || I32(c, 0x84) != I32(victim, 0x84)) continue;
            long dx = I32(c, 0x38) - I32(victim, 0x38), dy = I32(c, 0x3c) - I32(victim, 0x3c);
            if (dx * dx + dy * dy <= (long)range * range) pet = c; }
        if (pet) {
            int g0 = I32(pet, 0x3c4);
            o_root(pet, a1, blk, blk, 0, attacker, NULL, 1, I32(pet, 0x38), I32(pet, 0x3c), NULL, 0, 0, 0, 1, 0, 0, 0);
            E.split_hit = 1; record_event(pet, attacker, g0, I32(pet, 0x3c4)); E.split_hit = 0;
            if (a3 == dmg) a3 -= blk;
            dmg -= blk;
            static int nlog; if (nlog++ < 20) LOG("[starfx] Protect: player %d takes %d, Lawrie %d takes %d (hp %d -> %d)\n", pw, dmg, I32(pet, 8), blk, g0, I32(pet, 0x3c4));
        }
    }
    /* gadget round (issue #46): Trunk's inversion heals the hit, Draco's Last Stand clamps it to hp - 1. Not for a hit the
     * game drops anyway (Meg just ejected, a respawning brawler) and not for the storm's damage [?] (the cards speak of
     * damage taken from attacks; a gas tick would spend Trunk's inversion) */
    if (dmg > 0 && vchar && mode3 && gadget_root_pre && !waiting(ow) && E.in_own_call != 1 && gadget_root_pre(victim, attacker, &dmg, &a3)) {
        E.charge_level = saved_level; return 0;
    }
    uint64_t r = o_root(victim, a1, dmg, a3, a4, attacker, src, a7, s0, s1, s2, s3, s4, s5, s6, s7, s8, s9);
    if (waiting(ow)) { I32(victim, 0x3c4) = before; E.charge_level = saved_level; return r; }   /* respawning: invulnerable */
    if (vchar && mode3 && gadget_root_post) gadget_root_post(victim, attacker, src, before - I32(victim, 0x3c4));   /* gadget round */
    { uint8_t *ha = attacker && VTOF(attacker) == VT_CHAR ? (uint8_t *)attacker : superfix_storm_owner ? superfix_storm_owner() : NULL;   /* a storm's hit: its owner (sp6) */
      if (vchar && mode3 && ha && VTOF(ha) == VT_CHAR && before - I32(victim, 0x3c4) > 0)   /* star power round: Snappy Sniping, sp1's hit cards, sp6's */
        starfx_hit(ha, I32(ha, 0x80), (uint8_t *)victim, I32(victim, 0x80), (uint8_t *)src, before - I32(victim, 0x3c4)); }
    {   /* Jacky's Counter Crush (Driller_unique, starfx_reflect; sp3): the card's % of the hp she lost hits every living enemy
         * character within its radius at once, she the attacker, through the hooked root (in_own_call 3, as the charge hits:
         * the status and star modifiers, a respawning brawler's invulnerability and the duo knock-out apply, it records the
         * event). Not for the storm [?] nor for a hit of this reflect itself */
        static int in_reflect; int range = 0, rv = !E.split_hit && E.in_own_call != 1 && !in_reflect && pw >= 0 && !waiting(pw) ? pw : -1;
        int rd = rv >= 0 && I32(victim, 0x3c4) > 0 ? starfx_reflect(rv, before - I32(victim, 0x3c4), &range) : 0;
        if (rd > 0) {
            uint8_t *tg[64]; int nt = 0, n; void **v = objvec(E.sim, &n);
            for (int k = 0; v && k < n && n <= MAXOBJ && nt < 64; k++) { uint8_t *c = v[k];
                if (!c || c == victim || VTOF(c) != VT_CHAR || I32(c, 0x3c4) <= 0 || I32(c, 0x84) == I32(victim, 0x84)) continue;
                long dx = I32(c, 0x38) - I32(victim, 0x38), dy = I32(c, 0x3c) - I32(victim, 0x3c);
                if (dx * dx + dy * dy <= (long)range * range) tg[nt++] = c; }
            int sv = E.in_own_call, lvl = E.charge_level; in_reflect = 1;
            for (int k = 0; k < nt; k++) {
                v = objvec(E.sim, &n); int live = 0; for (int q = 0; v && q < n && n <= MAXOBJ && !live; q++) live = v[q] == tg[k];
                if (!live || I32(tg[k], 0x3c4) <= 0) continue;
                int h0 = I32(tg[k], 0x3c4); E.in_own_call = 3; E.charge_level = 0;
                my_root(tg[k], rv, rd, rd, 0, victim, NULL, 1, I32(victim, 0x38), I32(victim, 0x3c), NULL, 0, 0, 0, 1, 0, 0, 0);
                static int nlog; if (nlog++ < 20) LOG("[starfx] Counter Crush: player %d lost %d, ch %d takes %d (hp %d -> %d)\n", rv, before - I32(victim, 0x3c4), I32(tg[k], 8), rd, h0, I32(tg[k], 0x3c4));
            }
            E.in_own_call = sv; E.charge_level = lvl; in_reflect = 0;
        }
    }
    if (vchar && mode3 && attacker && superfix_cc_crab_hit && before - I32(victim, 0x3c4) > 0)   /* Clancy's tokens (#113) */
        superfix_cc_crab_hit((uint8_t *)attacker, (uint8_t *)victim, src);
    if (vchar && mode3 && attacker && newbrawl_hit) newbrawl_hit((uint8_t *)attacker, (uint8_t *)victim, src, before - I32(victim, 0x3c4));   /* #31: Cosmo's magnet, Vince's super */
    if (vchar && mode3 && newbrawl_down && before > 0 && I32(victim, 0x3c4) <= 0) newbrawl_down((uint8_t *)victim);   /* #31: Vince's moths */
    int pop = vchar && mode3 && mech_pop(E.sim, victim, before);   /* the mech's HP is gone, Meg stands in its place */
    if (vchar && mode3) record_event(victim, attacker, pop ? before + 1 : before, pop ? 1 : I32(victim, 0x3c4));   /* no kill */
    if (stalk_heal > 0 && vchar) stalk_heal_after(attacker, stalk_heal, before - I32(victim, 0x3c4));
    if (vchar && mode3 && superfix_rage_hit && !E.split_hit)   /* issue #113: Ash's Rage from his hits, his rats' and the hits he takes */
        superfix_rage_hit(attacker, victim, src, pop ? 0 : before - I32(victim, 0x3c4), E.in_own_call == 1);
    if (superfix_hit_event && vchar && mode3 && !E.in_own_call && dmg > 0 && before > 0 && attacker && src)   /* his hit event (char +0x280) */
        superfix_hit_event(victim, attacker, src);
    int rv = !pop && ow >= 0 && I32(victim, 0x3c4) <= 0 && life_due(ow, victim);   /* Doug's hot dog: a second life */
    if (rv || (!pop && ow >= 0 && I32(victim, 0x3c4) <= 0 && resp_on() && resp_mate(E.sim, ow))) {   /* knocked out while a teammate lives */
        E.resp_at[ow] = I32(E.sim, 0x10) + (rv ? REVIVE_TICKS : RESP_TICKS); E.resp_ai[ow] = U8(victim, 0x469); E.resp_n++;
        if (rv) { E.life_rv[ow] = 1; E.life_id[ow] = 0; E.life_x[ow] = I32(victim, 0x38); E.life_y[ow] = I32(victim, 0x3c); E.life_revives++;
            LOG("[life] player %d (ch %d) down at %d,%d tick %d: back in %d ticks with %d %% HP\n", ow, I32(victim, 8), E.life_x[ow], E.life_y[ow],
                I32(E.sim, 0x10), REVIVE_TICKS, E.life_pct[ow]); }
        /* area round: it loses its power cubes (Duo Showdown: a respawned brawler starts at 0 cubes) and their +400 max HP
         * each; cubes0 moves with it so NbePlayer.cubes (picked up this step) stays >= 0. showdown round: the root above
         * already ran libg's death drop (hp reached 0 inside it) with +0x874 = the cubes held: those items lie on the map,
         * the rest are lost */
        for (int c = 0; c < E.ncube; c++) if (E.cube_id[c] == I32(victim, 8) && E.cube_n[c] > 0) {
            I32(victim, 0x3c8) -= 400 * E.cube_n[c]; E.cubes0[ow] -= E.cube_n[c]; E.cube_n[c] = 0;
        }
        I32(victim, 0x874) = 0;
        I32(victim, 0x3c4) = I32(victim, 0x3c8); U8(victim, 0x469) = 0; I32(victim, 0x38) = PARK_X; I32(victim, 0x3c) = PARK_Y;
        if (superfix_split_drop) superfix_split_drop(victim);   /* R-T knocked out: his legs go with him */
        if (superfix_surge_down) superfix_surge_down(victim);   /* Surge knocked out: his stages go */
    }
    if (vchar && mode3 && !pop) split_link(E.sim, victim, before, attacker, a1, NULL);
    E.charge_level = saved_level;
    return r;
}
/* heal areas at power 11 (issue #22, heal_scale.patch). The area create 0xb2aefc(data, owner, x, y, z, kind, extra) writes
 * the heal word (+0xe8 / +0xec, negative for a heal) from power-1 numbers: Damage (DamageScaleType none / 0), a percent of
 * the owner's weapon or ulti Damage (1 / 3) or of the extra (4), the level scale (5, the identity), or a percent of the
 * owner's max HP (2), a power-11 number only for a brawler owner (a summon keeps its data HP). Every other heal word is
 * multiplied by P11_SCALE, so libg's Hot body and hyper.c's heal on deploy heal power-11 amounts. Damage words (positive)
 * are left to my_root. NB_HEAL_SCALE=0: off. */
typedef void *(*fn_mkarea)(void *, void *, int, int, int, int, int);
static fn_mkarea o_mkarea;
int g_heal_scale = 1; static long g_heal_areas;
static void *my_mkarea(void *data, void *owner, int x, int y, int z, int kind, int extra) {
    uint8_t *a = o_mkarea(data, owner, x, y, z, kind, extra);
    if (!g_heal_scale || !a || I32(g_libg->base, 0x12eefb4) != 3 || (I32(a, 0xe8) >= 0 && I32(a, 0xec) >= 0)) return a;
    uint8_t *d = PTR(a, 0x10);
    if (d && I32(d, 0x138) == 2 && owner && (((int (*)(void *))B(0xb34de4))(owner) & 1)) return a;   /* % of a brawler's max HP */
    if (I32(a, 0xe8) < 0) I32(a, 0xe8) *= P11_SCALE;
    if (I32(a, 0xec) < 0) I32(a, 0xec) *= P11_SCALE;
    g_heal_areas++;
    return a;
}
/* super charge 0xc420d8(player, damage, ...): the root's calls charge for the level-scaled damage; the real game's
 * charge does not depend on the power level: divide by it (agent: only from the root's call sites). Issue #19 final: the
 * hitter's EnragerOverchargeSuper percent (Edgar, superfix_status_charge_pct) is added to those calls' damage.
 * Issue #113 (Draco): the victim's own charge from damage taken (call at 0xb43494, return 0xb43498: characters.csv
 * ChargeUltiFromDamage, the tanks' 240: 4 x 1000 x damage / (max HP x 240 / 100), a full super from 2.4x max HP) is a share
 * of the victim's max HP, which is level-scaled as the damage is: neither divided nor given the hitter's percent. */
typedef uint64_t (*fn6)(void *, int, int, int, void *, int);
static fn6 o_charge;
int superfix_status_charge_pct(uint8_t *ch) __attribute__((weak));   /* issue #19 final: Edgar's hypercharged super area */
static uint64_t my_charge(void *p, int d, int a2, int a3, void *a4, int a5) {
    uint64_t ra = (uint64_t)__builtin_return_address(0) - (uint64_t)g_libg->base;
    int root = ra == 0xb4328c || ra == 0xb43300, taken = ra == 0xb43498;   /* the hitter's charge; the victim's (above) */
    if (E.charge_level > 0 && root && d > 0) { d = jround((double)d / E.charge_level); E.charge_fixes++; }
    if (E.heal_level > 0 && ra == 0xb41b18 && d > 0) d = jround((double)d / E.heal_level);   /* env_area_tick's heal: as the root's */
    if (root && d > 0 && p && E.sim && superfix_status_charge_pct) {   /* the hitter's charge percent, + CustomValue2 % */
        uint8_t *ch = obj_by_id(E.sim, player_char_id(p));
        int pct = ch && VTOF(ch) == VT_CHAR ? superfix_status_charge_pct(ch) : 0;
        if (pct > 0) d = jround(d * (100 + pct) / 100.0);
    }
    if (g_bf_on && (root || taken) && d > 0 && p && E.sim) {   /* botfx: faster super charge of a bot */
        int np; void **ps = players(E.sim, &np);
        for (int i = 0; i < np && i < NBE_MAXP; i++) if (ps[i] == p) { d = botfx_charge(i, obj_by_id(E.sim, player_char_id(p)), d); break; }
    }
    return o_charge(p, d, a2, a3, a4, a5);
}

/* ------------------------------------------------------------------ storm */
/* [?] ring schedule: first step at tick 440, then one step every 100 ticks (5 s). The phone agent's measured clock; not in
 * the client data (game_mode_variations.csv only has ModeHasFillingPoison) or on the wiki (issue #22). */
static int gas_step(int tick) { int t = tick - 440; return t > 0 ? t / 100 : 0; }
typedef int (*fn_gas)(int, int, int, int, int, int, int *, int, int);
static fn_gas o_gastest;
/* The phone agent's storm test used the arguments of the client's fog renderer (0xc69094 called by 0x86aca4), whose
 * storm step comes from the client's render tick: it lags the simulation (the client draws ~1.7 ticks behind and its
 * fog update of a lockstep frame runs after that frame's ticks), i.e. inside a step that started at tick S the phone's
 * storm step was the one of tick S-2. At the ring changes (ticks 540, 640, ..., which are also storm-check ticks) the
 * phone therefore checked the previous ring once more. g_gas_tick_lag reproduces that (0 = exact sim clock). */
int g_gas_render_lag = 2;
/* T6 (phone episodes with the per-step probe, runs/t6/phone_native_probe): the agent's storm clock was 'render' in every
 * harness episode (its sim-clock switch needs validation samples taken at native speed; 0 were taken), i.e. the storm
 * step was the fog renderer's LATCHED argument: the fog update 0x86aca4 -> 0xc69094 runs only every 8th lockstep frame
 * (= every 8 env steps, 32 ticks), with gas_step(client tick) where the client tick is 1 behind the step start; the phase
 * of the 8-frame cycle differs per episode (it continues from the intro's frames). Model (g_gas_model 1): at the start of
 * env step j (j = 1, 2, ... after the reset observation) with (j - phase) % 8 == 0 the latched step becomes
 * gas_step(S - 1), S = the tick before the step's first tick; phase = RESET reserved[0] - 1, else from the seed.
 * A STEP with gas = k + 1 forces latched step k for that step (exact replay of a recorded phone schedule).
 * g_gas_model 0 = the earlier model (step of S - g_gas_render_lag). */
int g_gas_model = 1;
static int gas_test_step(void *sim) {
    if (g_gas_model == 1) return E.gas_latched;
    return gas_step(E.step_start >= 0 ? E.step_start - g_gas_render_lag : I32(sim, 0x10) - g_gas_render_lag);
}
static void gas_latch_reset(int S) {   /* at the reset observation's step */
    int ph = E.cur.reserved[0];
    E.gas_phase = ph > 0 ? (ph - 1) & 7 : (int)(((uint32_t)E.reset_seed * 2654435761u) >> 29);
    E.gas_j = 0; E.gas_latched = gas_step(S - 1); E.gas_latches = 0;
}
static void gas_latch_step(int S, int override) {   /* at the start of every env step */
    E.gas_j++;
    if (override > 0) { E.gas_latched = override - 1; return; }
    if (((E.gas_j - E.gas_phase) & 7) == 0) { E.gas_latched = gas_step(S - 1); E.gas_latches++; }
}
static int in_gas_tile(void *sim, int tx, int ty) {
    int W, Hh; if (!map_wh(sim, &W, &Hh)) return 0;
    int step = gas_test_step(sim);
    int formula = tx < 0 || ty < 0 || tx >= W || ty >= Hh ? 1 : ((tx < ty ? tx : ty) < step || (W - 1 - tx < Hh - 1 - ty ? W - 1 - tx : Hh - 1 - ty) < step);
    if (!E.gas_args_ok) return formula;
    /* diversity round: a4 / a5 of the captured fog-renderer call are the map's height / width (0xc69094 compares ty with
     * a4 and tx with a5; captured 60 / 60 from the PLAY battle): pass the current map's, so other map sizes work */
    int r = o_gastest(tx, ty, step, step, Hh, W, NULL, E.ga7, E.gs0) & 1;   /* the native per-tile test */
    E.gas_native_checks++; if (r != formula) E.gas_formula_mismatch++;
    return r;
}
/* the fog renderer's call 0x86afe8: bl 0xc69094 -> capture its per-frame arguments once */
static int my_gastest_call(int tx, int ty, int a2, int a3, int a4, int a5, int *a6, int a7, int s0) {
    if (!E.gas_args_ok) { E.ga4 = a4; E.ga5 = a5; E.ga7 = a7; E.gs0 = s0; E.gas_args_ok = 1; LOG("[env] storm test args captured: a4=%d a5=%d a7=%d s0=%d\n", a4, a5, a7, s0); }
    return o_gastest(tx, ty, a2, a3, a4, a5, a6, a7, s0);
}
static void gas_hit(void *sim, uint8_t *victim, GasHit *g) {   /* applyGasDamageNative */
    if (!victim || g->dmg <= 0 || just_popped(victim)) return;
    int tick = I32(sim, 0x10), hp0 = I32(victim, 0x3c4);
    if (g->dmg >= hp0 && I32(victim, 0xaa0) != -1) I32(victim, 0xaa0) = -1;          /* gasNoKillCredit */
    E.in_own_call = 1;
    o_root(victim, -1, g->dmg, 0, 0, NULL, NULL, 1, I32(victim, 0x38), I32(victim, 0x3c), NULL, 0, 0, 0, 1, 0, 0, 0);
    E.in_own_call = 0;
    if (mech_pop(sim, victim, hp0)) { int pi = I32(victim, 0x80); if (pi >= 0 && pi < NBE_MAXP) E.gasd[pi] += hp0; return; }
    int lost = 0; uint8_t *h = split_link(sim, victim, hp0, NULL, -1, &lost);   /* R-T's legs (split_gas): the head's death is a
                                                                                  * storm death too, his HP lost storm damage */
    if (h && I32(h, 0x3c4) <= 0) for (int i = 0; i < NBE_MAXP; i++) if (E.gas_lethal_id[i] == I32(h, 8) || E.gas_lethal_id[i] == 0) {
        E.gas_lethal_id[i] = I32(h, 8); E.gas_lethal_tick[i] = tick; break; }
    int hp1 = I32(victim, 0x3c4);
    if (I32(victim, 0x7d8) != tick && hp1 > 0) I32(victim, 0x7d8) = tick;                /* gasBlockRegen belt and braces */
    int pi = I32(victim, 0x80);
    if (pi >= 0 && pi < NBE_MAXP) E.gasd[pi] += hp0 - hp1 + lost;
    if (superfix_split_legs && superfix_split_legs(victim)) return;   /* legs: not a player's elimination (16 slots a battle) */
    if (hp1 <= 0) for (int i = 0; i < NBE_MAXP; i++) if (E.gas_lethal_id[i] == g->id || E.gas_lethal_id[i] == 0) { E.gas_lethal_id[i] = g->id; E.gas_lethal_tick[i] = tick; break; }
}

/* ------------------------------------------------------------------ Piper's leap (SF) */
static void sf_stop(void *ch) { if (!U8(ch, 0x490) && CAN_STOP(ch) && MOVING(ch)) STOP(ch); }
static void sf_spawn_box(void *sim, void *itemData, int x, int y, int owner) {
    void *it = ((void *(*)(void *))B(0xb5ddd0))(itemData); if (!it) return;
    I32(it, 0x88) = 0; I32(it, 0x80) = owner; I32(it, 0x84) = -1;
    if (E.npbox == 32) { memmove(E.pbox, E.pbox + 1, 31 * sizeof *E.pbox); E.npbox--; }
    E.pbox[E.npbox++] = (PendBox){x, y, owner, I32(sim, 0x10)};
    ((void (*)(void *, int, int, int))B(0xb6a61c))(it, x, y, 0);
    ((void (*)(void *, int, int, int, int, int, int))B(0xb6e310))(it, x, y, 400, x, y, 0);
    ((void (*)(void *, void *))B(0xb63198))(PTR(sim, 0), it);
    E.sf_boxes++; E.last_bomb_tick = I32(sim, 0x10);
}
/* diversity round: native charge start (EXPERIMENT; --native-charge 0 = off). The charge start 0xb475cc is a bare ret in this
 * libg (env.c re-implements only Piper's leap, type 6), but the per-tick charge code exists: while char+0x490 is set the
 * character moves along its path (+0x388 xs, +0x398 ys, +0x394 n, +0x41c length) between ticks +0x28 and +0x2c with the
 * per-type height curve of 0xb4aad0 (type +0x508), and the character tick 0xb3ae74 runs the charge's effects. The start lays
 * the path with the native mover 0xb4790c(char, tx, ty, useSpeed 1, speed u/s, 0, 0) (end tick = start + length*20/speed),
 * then sets the charge flag and type. [?] fields the real start sets beyond these are unknown (NOTES).
 * Start args (live probe, 0xb7c300 call site): x3 = x4 = Damage, x5 = ChargePushback, x6 = ChargeSpeed, stack [0] ChargeType,
 * [1] AreaEffectObject (resolved area data), [2] SpawnedItem, [8] AreaEffectObject2 when not at the end, [9] the end-of-charge
 * area (AreaEffectObject2 with AreaEffect2AtEndOfCharge). */
int g_native_charge = 1; static long g_native_charges;
/* env charge contact (RE-IMPLEMENTED, not the game's code): the native start state for the charge's own hit processing is not
 * known, so env applies the charge skill's Damage once to every living enemy character (brawlers, summons, boxes) the charger
 * passes within CHARGE_HIT_R, through the damage root like the leap bombs (x2 power level, +10 % per cube; a skill with a
 * PercentDamage, Colette's PercenterUlti 22: that % of the enemy's max HP with this Damage as the minimum, and this Damage
 * flat on a special target such as a box, by libg's own percent rule 0xc70898, as her shot's projectile hit 0xb75744 uses
 * it on current HP), then the skill's
 * ChargePushback with the game's knockback (a negative one pulls the hit enemies to the landing point, charge_end) and its
 * OnChargeHitStatusEffect (hypercharged Trunk's ants, DomainOverchargedUltiDamage); Berry (type 21) heals a teammate he passes by the same amount instead; other
 * chargers pass teammates untouched. The
 * charge's areas and Bull's wall breaking are env's too (charge_end, below).
 * Colette's dash (ChargeType 10, a super): the native mover only takes her out (to max range or the first wall); the way back
 * to her start point is server code, so env lays it (charge_back: the same mover and speed, back to where she started) and
 * clears the hit list, so every enemy she passes is hit once on the way out and once on the way back (#113).
 * --native-charge 2 = movement only (no env contact damage, pushback, areas or wall breaking). */
#define CHARGE_HIT_R 250
#define CHARGE_WALL_R 200    /* Bull: tiles within 200 u of his centre break (1 tile wide lane; [?] the server's radius is unknown:
                              * no data column, the wiki only says he breaks what he touches; his CollisionRadius is 145) */
#define CHARGE_LAND_WALL_R 300   /* El Primo: tiles around the landing point ([?] radius unknown: LuchadorUlti has no area, the
                                  * wiki only says "in a radius around him"; one tile ring) */
#define CHARGE_LAND_R 200        /* Bonnie (type 16): her landing hit, CannonGirlExplosion's Radius ([?] the server's rule is compiled out;
                                  * the wiki's 2.33 tiles = 700 u is that row's TimeMs, not a radius in the tables) */
typedef struct { int id, owner, dmg, start_tick, nhit, ulti, type, push, tx, ty; void *area1, *area_end, *old550, *area2; int hit[32]; void *hit_st; int dx, dy;
                 int gad, pct, x0, y0, speed, back; } ChargeJob;   /* gad: a gadget's charge (env_charge_start); pct: the skill's
                                                                   * PercentDamage (0: flat Damage); x0, y0, speed: the start
                                                                   * point and speed (charge_back); back: 1 = on the way back */
#define CHARGE_RETURN 10   /* ChargeType of a dash that comes back to its start (PercenterUlti, MegaBossPercenterUlti) */
static ChargeJob g_cj[NBE_MAXP]; static int g_ncj; static long g_charge_hits, g_charge_pushes, g_charge_areas, g_charge_walls, g_charge_heals;
/* knockback 0xb49834(victim, srcX, srcY, strength, a4..a7, 10 stack slots, the last = pusher's owner index): pushes the victim
 * 6 * strength u away from (srcX, srcY) over 10 ticks (half for CollisionRadius >= 150), the call the game's own charge sweep
 * makes after each hit (0xb5afd4, strength char+0x504) */
typedef uint64_t (*fn_kb)(void *, int, int, int, int, int, int, int, int, int, int, int, int, int, int, int, int, int);
#define KNOCKBACK(v, sx, sy, s, owner) ((fn_kb)B(0xb49834))(v, sx, sy, s, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, owner)
/* circle tile destroy 0xa53b60(tilemap, x, y, radius, normalWeaponOnly, ownerIdx, team, tileDamage, [sp] onlyBushes, [sp+8]
 * objMgr): the call the area apply makes for DestroysEnvironment areas (0xb2a834); sets the cells Open in the sim map */
typedef int (*fn_circ)(void *, int, int, int, int, int, int, int, int, void *);
int g_area_dot = 1;   /* diversity round: --area-dot 0 = the shipped whitelist */
static int charge_ground_ok(void *sim, int x, int y) {   /* Bull's lane: open, or a wall / bush that can be destroyed */
    void *m = PTR(sim, 0x68); if (!m) return 1;
    int W = I32(m, 0xc4), Hh = I32(m, 0xc8), tx = (int)floor(x / 300.0), ty = (int)floor(y / 300.0);
    if (tx < 1 || ty < 1 || tx >= W - 1 || ty >= Hh - 1) return 0;   /* the border ring never breaks */
    void *t = ((void **)PTR(m, 0x20))[tx + W * ty]; if (!t) return 1;
    uint8_t *d = PTR(t, 0); if (!d) return 1;   /* live tile data (+0; +8 is the battle-start one) */
    return !U8(d, 0x56) || U8(d, 0x52);         /* BlocksMovement (0xb20cdc) -> IsDestructible (0xb20cec) */
}
/* env charge zones (RE-IMPLEMENTED, not the game's code): the area apply 0xb29494 leaves area types HotAndDot (35, Berry's
 * paint) and EdgeCrossing (56, Damian's arena) out of its type mask (0xb29600..0xb29624; types >= 53 are cut by the cmp at
 * 0xb29604), and no other client code applies them, so the areas exist (snapshot, timer) but act on nobody. env keeps a zone
 * per such area of a charge, with the values of the area data (+0x118 Type, +0x124 TimeMs, +0x12c Radius, +0x134 Damage,
 * +0x13c CustomValue, +0x154 PushbackStrength, +0x1b8 InnerRadius; live dump):
 *   HotAndDot: once a second (SameAreaEffectCanNotDamageMs 1000, DelayFirstTick), Damage x2 (the power-level scale of the
 *     charge contact; DamageScaleType 4, Berry's paint: Damage % of the owner's main attack Damage first, see zone_add) to
 *     every enemy inside, and CustomValue % of that as a heal to every ally inside (the charger too), at most once a second
 *     per character over all of one owner's zones. [?] the server's heal formula is not in the client. The same zone for
 *     a HotAndDot area no charge spawned (Berry's attack puddle, env_area_tick), whose hits charge the owner's super.
 *   EdgeCrossing (Damian's Mosh Pit): its ring is CustomValue (10) speakers, speaker k centred at k x 360 / CustomValue
 *     degrees from +x [?] (the speakers' placement is client draw code), each covering its share of the ring. An enemy
 *     inside at spawn that reaches the edge is knocked back toward the centre and takes the bounce damage (the owner's
 *     Brawler_Gladiator component, type 20, Values[2] = 800, x2 power level and his cubes: TID_GLADIATOR_ULTI_DESC "Inside
 *     the pit, enemies are knocked back when hitting speakers, dealing <component[0].value[2]> Damage"), one outside is
 *     knocked away from it without damage (PushbackStrength 70 -> 420 u), at most every 10 ticks (the knockback's length).
 *     A speaker that bounced an enemy brawler breaks (release notes, Aug 2026: "speakers break after bouncing an enemy
 *     Brawler") and lets everyone cross there; a character found on the other side of the ring than it was is counted on
 *     that side from then on. The speakers' own HP (CustomValue2, they can be shot) is not modelled.
 * --native-charge 2 = no zones. */
#define ZONE_MAX 64
#define ZONE_EDGE 150   /* EdgeCrossing: the knockback starts this far inside the ring (one knockback tick is ~42 u) */
#define GLADIATOR_COMP 20   /* Brawler_Gladiator's component type (char +0xa60 list; live dump: data Values 8 100 800 1000 50) */
typedef struct { int kind, owner, team, x, y, r, start, until, dmg, heal, push, nside, side_id[16], side[16], next[16], nspk, broken, atk; } Zone;   /* atk: an attack's area */
static Zone g_zone[ZONE_MAX]; static int g_nzone; static long g_zone_hits, g_zone_heals, g_zone_pushes, g_zone_breaks;
typedef struct { int owner, cid, tick; } ZoneHit;   /* HotAndDot: last tick a character was hit / healed by an owner's zones */
static ZoneHit g_zh[64]; static int g_nzh;
static Zone *zone_add(void *sim, uint8_t *ch, void *data, int x, int y) {
    if (!data || !ch || g_native_charge != 1) return NULL;
    int t = I32(data, 0x118); if (t != 35 && t != 56) return NULL;
    if (g_nzone >= ZONE_MAX) memmove(g_zone, g_zone + 1, --g_nzone * sizeof *g_zone);   /* the oldest goes */
    int now = I32(sim, 0x10), base = I32(data, 0x134);
    if (I32(data, 0x138) == 4) {   /* DamageScaleType 4 (Berry's paint): the client's area create 0xb2aefc takes Damage as a
                                    * percent of its extra damage (0xb2b184), for the trail char +0x558, which only the
                                    * compiled-out charge start sets. [?] that extra = the owner's main attack Damage
                                    * (WeaponSkill, CharacterData +0x260): 100 % of 660, 50 % heal = the wiki's 660 / 330 per
                                    * second at power 1 (#22) */
        void *cd = ((void *(*)(void *))B(0xb6a384))(ch), *wd = cd ? PTR(cd, 0x260) : NULL;
        int wdmg = wd ? ((int (*)(void *))B(0xb0dc14))(wd) : 0;
        if (wdmg > 0) base = jround(base * wdmg / 100.0);
    }
    int d = jround(base * 2.0 * (1 + 0.10 * cubes_of(I32(ch, 8))));
    if (t == 56) {   /* EdgeCrossing: the area has no Damage; the bounce damage is his component's Values[2] */
        int nc = I32(ch, 0xa6c), b = 0; void **cc = PTR(ch, 0xa60);
        for (int i = 0; cc && i < nc && i < 64 && !b; i++) {
            uint8_t *cd = cc[i] && I32(cc[i], 0x10) == GLADIATOR_COMP && PTR(cc[i], 8) == ch ? PTR(cc[i], 0x30) : NULL;
            if (cd && I32(cd, 0x64) > 2) b = ((int *)PTR(cd, 0x58))[2];
        }
        d = b > 0 ? jround(b * 2.0 * (1 + 0.10 * cubes_of(I32(ch, 8)))) : 0;
    }
    int nspk = t == 56 ? I32(data, 0x13c) : 0;
    g_zone[g_nzone++] = (Zone){t, I32(ch, 0x80), I32(ch, 0x84), x, y, I32(data, 0x12c), now, now + I32(data, 0x124) / 50,
                               d, t == 56 ? 0 : jround(d * I32(data, 0x13c) / 100.0), I32(data, 0x154), 0, {0}, {0}, {0},
                               nspk > 0 && nspk <= 30 ? nspk : 0, 0, 0};
    return &g_zone[g_nzone - 1];
}
/* a zone's damage to enemy c through the damage root, its owner's character the attacker (none alive: no damage); a super's
 * hits do not recharge that super; an attack's area (z->atk) charges it as the attack's hits do. -> the object list may have changed: the caller re-reads it */
static void zone_damage(void *sim, Zone *z, uint8_t *c, void **v, int n) {
    uint8_t *atk = NULL; for (int q = 0; q < n && !atk; q++) { uint8_t *o = v[q];
        if (o && VTOF(o) == VT_CHAR && I32(o, 0x80) == z->owner && I32(o, 0x3c4) > 0) atk = o; }
    if (!atk || just_popped(c)) return;   /* the owner is gone: no attacker for the damage root */
    int np_; void **ps_ = players(sim, &np_); uint8_t *pl_ = z->owner >= 0 && z->owner < np_ ? ps_[z->owner] : NULL;
    int hp0 = I32(c, 0x3c4), charge0 = pl_ ? I32(pl_, 0x54) : 0, lvl0 = E.charge_level; E.in_own_call = 3;
    if (z->atk) E.charge_level = 2;   /* an attack's area charges as the attack's hits: the root's kind 1 (main attack:
                                       * UltiChargeMul) for the damage without the power scale */
    o_root(c, z->owner, z->dmg, z->dmg, 0, atk, NULL, 1, z->x, z->y, NULL, 0, z->atk, 0, 1, 0, 0, 0);
    E.charge_level = lvl0;
    if (pl_ && !z->atk) I32(pl_, 0x54) = charge0;
    int pz = mech_pop(sim, c, hp0);
    E.in_own_call = 0; record_event(c, atk, pz ? hp0 + 1 : hp0, pz ? 1 : I32(c, 0x3c4)); g_zone_hits++;
    if (!pz) split_link(sim, c, hp0, atk, z->owner, NULL);
}
static int zone_seen(int owner, int cid, int now) {   /* HotAndDot: 1 = this owner's zones already acted on cid this second */
    for (int i = 0; i < g_nzh; i++) if (g_zh[i].owner == owner && g_zh[i].cid == cid) {
        if (now - g_zh[i].tick < 20 && now >= g_zh[i].tick) return 1; g_zh[i].tick = now; return 0; }
    if (g_nzh >= 64) g_nzh = 0;
    g_zh[g_nzh++] = (ZoneHit){owner, cid, now}; return 0;
}
/* gadget.c: Gale's Twister (Blower_Stopper, the WindWall item): this libg has no WindWall rule (ItemData +0x54 = 36 is read only by
 * client draw code), so env repels for it: a Repel zone (kind ZONE_REPEL) knocks every enemy inside `r` away from the centre,
 * at most every 10 ticks (the knockback's length), for `ticks` ticks (RE-IMPLEMENTED, numbers in gadget.c item_fire) */
#define ZONE_REPEL 1
void env_repel_zone(void *sim, uint8_t *ch, int x, int y, int r, int ticks, int push) {
    if (!ch || g_nzone >= ZONE_MAX) return;
    int now = I32(sim, 0x10);
    g_zone[g_nzone++] = (Zone){ZONE_REPEL, I32(ch, 0x80), I32(ch, 0x84), x, y, r, now, now + ticks, 0, 0, push, 0, {0}, {0}, {0}};
}
/* Berry's attack puddle (#113, RE-IMPLEMENTED like the charge zones): the lob's PainterAreaExplosion chains PainterAreaEffect,
 * a HotAndDot area libg spawns by itself, so no charge zones it and it acted on nobody. superfix.c's area tick (0xb28c0c) hands
 * every area here; a HotAndDot area seen for the first time gets a zone (zone_add: the trail's numbers, 100 % of the attack's
 * Damage a second to enemies, 50 % of that as a heal to allies), unless a charge zoned it already: its owner is charging and it
 * is within HOT_NEAR of him (the trail the game spawns under him, zoned by charge_contact_tick), or a zone of its owner started
 * at most HOT_SAME_T ticks ago within HOT_SAME_R of it (charge_area's). Its hits charge the owner's super as the attack's
 * own hits do (zone_tick: kind 1, UltiChargeMul 75 % of the damage without the power scale, 495 per 1320 hit) [?] (the
 * server's rule is not in the client). */
#define HOT_NEAR 300      /* the trail area spawns at the charger (char +0xc98), a tile of slack */
#define HOT_SAME_R 100    /* charge_area zones the point it spawns the area at */
#define HOT_SAME_T 3      /* ticks between an area's spawn and its first area tick, with slack */
#define HOT_SEEN 64
typedef struct { void *a; int id, tick; } HotSeen;
static HotSeen g_hot[HOT_SEEN]; static int g_nhot, g_hot_i; static long g_hot_zones, g_hot_charge;
/* HealAndDamage areas (type 21: Doug's Snack Attack ReviverDamageArea, Berry's impact PainterAreaExplosion; RE-IMPLEMENTED,
 * #113; Byron's SnakeOilUltiExplosion has no CustomValue, so no heal here): the area apply 0xb29494 hurts the enemies inside and heals
 * nobody (measured: a hurt teammate in Doug's ring gained no HP). area_heal heals, once per area (the first area tick),
 * every live teammate of the owner inside Radius (data +0x12c) of it, the owner excepted ("heals allies", the cards; Doug's
 * self heal is his Self Service star power), by CustomValue (data +0x13c) % of the area's damage word (+0xe8, power 1) x
 * P11_SCALE, through libg's heal 0xb41554, which caps it at max HP and charges the owner's super from the HP healed by
 * characters.csv ChargeUltiFromHealing % (Doug 120, Berry 100; client code 0xb41a5c..0xb41b14) as the root charges for
 * damage: at power 1 (heal_level). [?] the kind passed with the heal (1, the main attack's as zone_damage's) and that a
 * Damage-less area's word (Berry: the weapon's Damage) is the one the heal is taken from. */
#define AREA_HEAL_DMG 21   /* area type HealAndDamage (the type parse 0xa968b4) */
static void area_heal(uint8_t *a, uint8_t *d, void *sim) {
    uint8_t *own = PTR(a, 0x108); int n; void **v = objvec(sim, &n), *pl = NULL;
    int amt = (int)((long)I32(a, 0xe8) * I32(d, 0x13c) / 100) * P11_SCALE, r = I32(d, 0x12c), ax = I32(a, 0x38), ay = I32(a, 0x3c), team = -1, pid = -1;
    for (int i = 0; i < n; i++) if (v[i] == own && VTOF(own) == VT_CHAR) { team = I32(own, 0x84); pid = I32(own, 0x80); }
    if (team < 0 || amt <= 0) return;
    { int np; void **ps = players(sim, &np); pl = pid >= 0 && pid < np ? ps[pid] : NULL; }
    for (int i = 0; i < n; i++) {
        uint8_t *c = v[i]; if (!c || c == own || VTOF(c) != VT_CHAR || I32(c, 0x84) != team || I32(c, 0x3c4) <= 0) continue;
        long dx = I32(c, 0x38) - ax, dy = I32(c, 0x3c) - ay; if (dx * dx + dy * dy > (long)r * r) continue;
        int hp0 = I32(c, 0x3c4), ch0 = pl ? I32(pl, 0x54) : 0; E.heal_level = P11_SCALE;
        ((void (*)(void *, int, int, int, void *, int, int, int, long, long))B(0xb41554))(c, pid, amt, 1, NULL, 1, 0, 0, 0, 0);
        E.heal_level = 0; E.area_heals++;
        if (E.area_heals <= 20) LOG("[env] HealAndDamage area (data %d) of player %d heals ch %d: %d -> %d (word %d, %d %%), super %d -> %d\n",
            I32(d, 0x20), pid, I32(c, 8), hp0, I32(c, 0x3c4), I32(a, 0xe8), I32(d, 0x13c), ch0, pl ? I32(pl, 0x54) : 0);
        v = objvec(sim, &n);
    }
}
void env_area_tick(uint8_t *a) {
    if (!a) return;
    uint8_t *d = PTR(a, 0x10), *sim = ((uint8_t *(*)(void *))B(0xb6a378))(a);
    if (d && sim) {   /* sp3: Kaze's Fan Storm ammo card (starfx_area): the owner, if it is a player's brawler */
        uint8_t *o = PTR(a, 0x108), *live = NULL; int n; void **v = objvec(sim, &n);
        for (int i = 0; v && i < n && n <= MAXOBJ && !live; i++) if (v[i] == o) live = o;
        if (live && VTOF(o) == VT_CHAR) { int oi = brawler_owner(sim, o); if (oi >= 0) starfx_area(a, d, o, oi, sim); }
    }
    if (!d || !sim || (I32(d, 0x118) != 35 && I32(d, 0x118) != AREA_HEAL_DMG) || (I32(d, 0x118) == 35 && g_native_charge != 1)) return;
    int id = I32(a, 8), now = I32(sim, 0x10), ax = I32(a, 0x38), ay = I32(a, 0x3c);
    for (int i = 0; i < g_nhot; i++)   /* an entry holds for 300 ticks (the longest puddle lives 120): a new episode reuses ids */
        if (g_hot[i].a == a && g_hot[i].id == id && now >= g_hot[i].tick && now - g_hot[i].tick < 300) return;
    g_hot[g_hot_i] = (HotSeen){a, id, now}; g_hot_i = (g_hot_i + 1) % HOT_SEEN; if (g_nhot < HOT_SEEN) g_nhot++;
    if (I32(d, 0x118) == AREA_HEAL_DMG) { area_heal(a, d, sim); return; }
    uint8_t *ch = PTR(a, 0x108), *own = NULL; int n; void **v = objvec(sim, &n);
    for (int i = 0; i < n && !own; i++) if (v[i] == ch && VTOF(ch) == VT_CHAR && I32(ch, 0x3c4) > 0) own = ch;
    if (!own) return;   /* the owner is gone: no attacker for the damage root */
    int charging = U8(own, 0x490) && hypot(I32(own, 0x38) - ax, I32(own, 0x3c) - ay) <= HOT_NEAR;
    for (int k = 0; k < g_nzone && !charging; k++) {
        Zone *z = &g_zone[k];
        if (z->kind == 35 && z->owner == I32(own, 0x80) && now - z->start <= HOT_SAME_T && now >= z->start &&
            abs(z->x - ax) <= HOT_SAME_R && abs(z->y - ay) <= HOT_SAME_R) charging = 1;
    }
    Zone *z = charging ? NULL : zone_add(sim, own, d, ax, ay);
    if (z) { z->atk = 1; g_hot_zones++; } else g_hot_charge++;
    if (g_hot_zones + g_hot_charge <= 20) LOG("[env] HotAndDot area %d (data %d) of player %d at %d,%d tick %d (area ticks %d..%d): %s (dmg %d heal %d)\n",
        id, I32(d, 0x20), I32(own, 0x80), ax, ay, now, I32(a, 0xd0), I32(a, 0xd8), z ? "a zone" : "a charge's", z ? z->dmg : 0, z ? z->heal : 0);
}
static void zone_tick(void *sim) {   /* pre-snapshot, once per tick */
    int now = I32(sim, 0x10), n; void **v = objvec(sim, &n);
    for (int k = 0; k < g_nzone; k++) {
        Zone *z = &g_zone[k];
        if (now < z->start || now > z->until) { g_zone[k--] = g_zone[--g_nzone]; continue; }   /* over, or a new episode */
        if (z->kind == 35 && ((now - z->start) % 20 || now == z->start)) continue;
        for (int i = 0; i < n; i++) {
            uint8_t *c = v[i]; if (!c || VTOF(c) != VT_CHAR || I32(c, 0x3c4) <= 0) continue;
            int ally = I32(c, 0x84) == z->team, cid = I32(c, 8);
            long dx = I32(c, 0x38) - z->x, dy = I32(c, 0x3c) - z->y; double dist = sqrt((double)(dx * dx + dy * dy));
            if (z->kind == 35) {
                if (dist > z->r || zone_seen(z->owner, cid, now)) continue;
                int hp0 = I32(c, 0x3c4);
                if (ally) { int mx = I32(c, 0x3c8); if (z->heal > 0 && hp0 < mx) { I32(c, 0x3c4) = hp0 + z->heal < mx ? hp0 + z->heal : mx; g_zone_heals++; } }
                else if (z->dmg > 0) { zone_damage(sim, z, c, v, n); v = objvec(sim, &n); }
            } else if (z->kind == ZONE_REPEL) {
                if (ally || dist > z->r) continue;
                int s; for (s = 0; s < z->nside && z->side_id[s] != cid; s++) {}
                if (s == z->nside) { if (s >= 16) continue; z->nside++; z->side_id[s] = cid; z->next[s] = now; }
                if (now < z->next[s]) continue;
                int sx = dist < 1 ? z->x - 1 : z->x, sy = z->y;   /* on the centre: pushed along +x */
                KNOCKBACK(c, sx, sy, z->push, z->owner); z->next[s] = now + 10; g_zone_pushes++;
            } else if (!ally) {   /* EdgeCrossing */
                int s; for (s = 0; s < z->nside && z->side_id[s] != cid; s++) {}
                if (s == z->nside) { if (s >= 16) continue; z->nside++; z->side_id[s] = cid; z->side[s] = dist < z->r; z->next[s] = now; continue; }
                if (z->side[s] ? dist > z->r + ZONE_EDGE : dist < z->r - ZONE_EDGE) z->side[s] = !z->side[s];   /* crossed */
                if (now < z->next[s]) continue;
                int in = z->side[s], hit = in ? dist >= z->r - ZONE_EDGE : dist <= z->r + ZONE_EDGE;
                if (!hit || dist < 1) continue;
                int spk = -1;   /* the speaker at that point of the ring; a broken one lets it cross */
                if (z->nspk) { double a = atan2((double)dy, (double)dx); if (a < 0) a += 2 * M_PI;
                    spk = (int)floor(a * z->nspk / (2 * M_PI) + 0.5) % z->nspk;
                    if (z->broken >> spk & 1) continue; }
                /* knockback pushes away from its source: a point beyond the victim on the ray from the centre pushes it in */
                int sx = in ? jround(z->x + dx * 2.0) : z->x, sy = in ? jround(z->y + dy * 2.0) : z->y;
                KNOCKBACK(c, sx, sy, z->push, z->owner); z->next[s] = now + 10; g_zone_pushes++;
                if (spk >= 0 && ((int (*)(void *))B(0xb34de4))(c) & 1) { z->broken |= 1 << spk; g_zone_breaks++; }   /* a brawler */
                if (in && z->dmg > 0) { zone_damage(sim, z, c, v, n); v = objvec(sim, &n); }
            }
        }
    }
}
/* area create + place 0xb2aefc(areaData, ownerChar, x, y, z, kind 2 = super, extraDmg) -> area (team, owner, skin, damage),
 * then world add 0xb63198 and the area apply 0xb29494 (spawnfix's hook gives a BulletExplosion its child projectiles), the
 * sequence of every client spawn (0xb47360 for the trail) */
static uint8_t *charge_area(void *sim, uint8_t *ch, void *data, int x, int y) {
    if (!data || !ch) return NULL;
    uint8_t *a = ((void *(*)(void *, void *, int, int, int, int, int))B(0xb2aefc))(data, ch, x, y, 0, 2, 0); if (!a) return NULL;
    void *w = PTR(ch, 0x20) ? PTR(ch, 0x20) : PTR(sim, 0);
    ((void (*)(void *, void *))B(0xb63198))(w, a); ((void (*)(void *))B(0xb29494))(a); I32(ch, 0x700) = 0;
    g_charge_areas++; zone_add(sim, ch, data, x, y);
    return a;
}
static void charge_break(void *sim, uint8_t *ch, int x, int y, int r) {
    void *m = PTR(sim, 0x68); if (!m) return;
    ((fn_circ)B(0xa53b60))(m, x, y, r, 0, I32(ch, 0x80), I32(ch, 0x84), 0, 0, PTR(ch, 0x20)); g_charge_walls++;
}
#define SF_BOMB_WALL_R 600      /* Piper's bombs: SniperBombExplosion / SniperOverchargedBombExplosion Radius (DestroysEnvironment) */
#define SF_OC_LAND_WALL_R 900   /* hypercharged Piper's landing: SniperOverchargedLanding Radius (DestroysEnvironment) */
void env_sd_break(void *sim, int x, int y, int r);
/* hypercharged Bolt (Rock): "Bolt's Super will destroy all walls!". His Brawler_Rock component (character_components_logic)
 * lists RockUltiOverchargedWallPass (DurationTicks 80, MoveThroughWalls) for the hypercharged super, but the client libg
 * never adds it (NB_SUPERFIX_DBG: only RockUlti's ActivationSelfStatusEffects RockUltiDamageReduction is added) and its
 * mover has no wall pass. Here (RE-IMPLEMENTED): when RockUltiDamageReduction (also 80 ticks) is added to a hypercharged
 * brawler (superfix_status.c calls env_status_added), the tiles he touches break every tick until it ends, like Bull's
 * charge: the tile under him and, while the joystick moves him, the tile one ahead, so the joystick's raycast
 * (joy_target_at: the target stops 20 u before the first blocking tile) finds it open and he walks on through. Tiles that
 * cannot break (the border ring, IsDestructible false) still stop him. */
#define ROCK_ULTI_SHIELD 117000347   /* RockUltiDamageReduction's data id (logged by NB_SUPERFIX_DBG's "st: add") */
#define WALLPASS_R CHARGE_WALL_R     /* Bull's one-tile lane radius (Bolt's CollisionRadius 120 is smaller than Bull's 145) */
#define WALLPASS_AHEAD 300           /* one tile ahead in the joystick direction */
typedef struct { int id, until; void *ch; } WallPass;
static WallPass g_wp[NBE_MAXP]; static int g_nwp; static long g_wp_starts, g_wp_ticks;
void env_status_added(uint8_t *ch, void *data, int until) {
    if (!E.sim || !ch || !data || I32(data, 0x20) != ROCK_ULTI_SHIELD || VTOF(ch) != VT_CHAR) return;
    int i; void *p = owner_player(E.sim, ch, &i); if (!p || !hyper_active(p)) return;
    int k; for (k = 0; k < g_nwp && g_wp[k].ch != ch; k++) {}
    if (k == g_nwp) { if (g_nwp >= NBE_MAXP) return; g_nwp++; }
    g_wp[k] = (WallPass){I32(ch, 8), until, ch}; g_wp_starts++;
    static int nlog; if (nlog++ < 10) LOG("[env] wall pass: ch %d (player %d) until tick %d\n", I32(ch, 8), i, until);
}
static void wallpass_tick(void *sim) {
    int t = I32(sim, 0x10);
    for (int k = 0; k < g_nwp; k++) {
        WallPass *w = &g_wp[k]; uint8_t *ch = obj_by_id(sim, w->id);
        if (!ch || (void *)ch != w->ch || I32(ch, 0x3c4) <= 0 || t >= w->until || w->until - t > 200) { g_wp[k--] = g_wp[--g_nwp]; continue; }
        int x = I32(ch, 0x38), y = I32(ch, 0x3c), i; charge_break(sim, ch, x, y, WALLPASS_R); g_wp_ticks++;
        if (owner_player(sim, ch, &i) && i >= 0 && i < NBE_MAXP && E.moving[i] && E.last_dir[i] >= 0) {
            double r = E.last_dir[i] * M_PI / 8;
            charge_break(sim, ch, jround(x + WALLPASS_AHEAD * cos(r)), jround(y + WALLPASS_AHEAD * sin(r)), WALLPASS_R);
        }
    }
}
static int charge_walkable(void *sim, int x, int y) {   /* inside the border ring and not a tile that blocks movement */
    void *m = PTR(sim, 0x68); if (!m) return 1;
    int W = I32(m, 0xc4), Hh = I32(m, 0xc8), tx = (int)floor(x / 300.0), ty = (int)floor(y / 300.0);
    if (tx < 1 || ty < 1 || tx >= W - 1 || ty >= Hh - 1) return 0;
    void *t = ((void **)PTR(m, 0x20))[tx + W * ty]; if (!t) return 1;
    uint8_t *d = PTR(t, 0); return !d || !U8(d, 0x56);   /* BlocksMovement (0xb20cdc) */
}
/* Fang's hypercharge (KickerDude_overcharge, card Type overcharge_default: no card code; TID_KICKER_DUDE_OVERCHARGE_DESC
 * "Charge through walls while dropping popcorn on the way"): the skill data's columns carry neither, the server code that does
 * is compiled out. RE-IMPLEMENTED for a charge of type 8 started by the super slot (skill instance 1, running, its +0x31
 * overcharged latch set: only Fang's KickerDudeUlti among the type-8 rows is a super): the lane is straight through walls
 * (the end pulled back onto open ground), and the trail is KickerDudeMineTrail, the area row no other row names
 * (BulletExplosion of one KickerDudeMineOC popcorn item, Radius 800: the character tick lays one each 800 u, as Stu's
 * fire). [?] the server's spacing and the end rule. */
static int fang_oc_super(uint8_t *ch) {
    uint8_t **sk = PTR(ch, 0x458); int n = I32(ch, 0x464);
    if (!sk || n < 2 || !sk[1] || !(U8(sk[1], 0x31) & 1) || !U8(sk[1], 0x30)) return 0;
    uint8_t *d = ((uint8_t *(*)(void *, int))B(0xb7adfc))(sk[1], 0);
    return d && I32(d, 0x1a8) == 2;   /* a Charge skill */
}
static void *fang_trail_area(void) {   /* getAreaEffectByName 0xad2af0(String, referer) with a libg String (ctor 0xe96e10) */
    static void *a; static int done;
    if (!done) { uint64_t s[4] = {0}; ((void (*)(void *, const char *))B(0xe96e10))(s, "KickerDudeMineTrail");
        a = ((void *(*)(void *, void *))B(0xad2af0))(s, NULL); ((void (*)(void *))B(0xe96d00))(s); done = 1;
        LOG("[env] Fang's hypercharged trail area: %p\n", a); }
    return a;
}
static int is_nori(uint8_t *ch) {   /* ch has a Brawler_KatanaKid component (type 27; char +0xa60, count +0xa6c) */
    int nc = I32(ch, 0xa6c); void **c = PTR(ch, 0xa60);
    for (int i = 0; c && i < nc && i < 64; i++) if (c[i] && I32(c[i], 0x10) == 27 && PTR(c[i], 8) == ch) return 1;
    return 0;
}
static int dig_ok(void);
static void native_charge_start(uint8_t *ch, int tx, int ty, int speed, int type, int dmg, int push, void *area1, void *area_end,
                                void *area2) {
    if (!ch || I32(ch, 0x3c4) <= 0 || speed <= 0) return;
    if (newbrawl_nov_grounded && newbrawl_nov_grounded(ch)) return;   /* #31: grounded in Ruby's zone: no charge, jump or dash */
    if (type == 22 && !dig_ok()) return;   /* Moe's dive ends in the change to DiggerDrill: without superfix's character change it would only retire him */
    void *sim = E.sim; int full = g_native_charge == 1, x0 = I32(ch, 0x38), y0 = I32(ch, 0x3c);
    if (full && type == 1) {   /* Bull: a straight lane through walls and bushes, cut before the first tile that cannot break */
        double L = hypot(tx - x0, ty - y0); int lx = x0, ly = y0;
        for (double t = 50; t <= L; t += 50) { int px = jround(x0 + (tx - x0) * t / L), py = jround(y0 + (ty - y0) * t / L);
            if (!charge_ground_ok(sim, px, py)) break; lx = px; ly = py; }
        if (L >= 50 && hypot(tx - lx, ty - ly) < 50) { lx = tx; ly = ty; }
        tx = lx; ty = ly;
    }
    int oc_fang = full && type == 8 && fang_oc_super(ch);
    if (oc_fang) {   /* Fang's hypercharged super through walls: a straight lane, its end pulled back onto open ground */
        double L = hypot(tx - x0, ty - y0);
        for (double t = L; t > 0; t -= 50) { int px = jround(x0 + (tx - x0) * t / L), py = jround(y0 + (ty - y0) * t / L);
            if (charge_walkable(sim, px, py)) { tx = px; ty = py; break; } }
        if (!area1) area1 = fang_trail_area();   /* the popcorn trail (+0x550, below) */
    }
    /* Bonnie's Star Launcher (type 16): Clyde fires her in a straight arc over walls to the aimed point (fandom; live play),
     * so the lane is straight like Fang's hypercharged one and its end is pulled back along the line onto walkable ground
     * (not a wall, water or the border ring). A line with no walkable point keeps the pathfinder. */
    int hop = 0;
    if (full && type == 16) {
        double L = hypot(tx - x0, ty - y0);
        for (double t = L; t > 0; t -= 50) { int px = jround(x0 + (tx - x0) * t / L), py = jround(y0 + (ty - y0) * t / L);
            if (charge_walkable(sim, px, py)) { tx = px; ty = py; hop = 1; break; } }
    }
    /* the mover lays a straight two-point path (0xb512e0, no wall test) when 0xb5110c and 0xb51200 hold (char+0x98d, +0x98e),
     * else it pathfinds around walls (0xb51550): Bull, Fang's hypercharged super and Bonnie's launch set both for the call,
     * everyone else keeps the pathfinder */
    uint8_t s98d = U8(ch, 0x98d), s98e = U8(ch, 0x98e);
    /* Stu (RollerUlti, the only ChargeType 12): no knockback on the enemies he dashes through (game8, Sep 2021: "can't
     * knockback enemies anymore"); the table still has ChargePushback 100 */
    if (type == 12) push = 0;
    if (full && (type == 1 || oc_fang || hop)) { U8(ch, 0x98d) = 1; U8(ch, 0x98e) = 1; }
    ((void (*)(void *, int, int, uint64_t, unsigned, unsigned, int))B(0xb4790c))(ch, tx, ty, 1, (unsigned)speed, 0, 0);
    U8(ch, 0x98d) = s98d; U8(ch, 0x98e) = s98e;
    if (I32(ch, 0x41c) <= 0) return;
    U8(ch, 0x490) = 1; I32(ch, 0x508) = type;
    /* the active skill (+0x6d8: 1 = slot 0, 2 = slot 1): the character tick runs the charge's hit processing 0xb46ca4 ->
     * 0xb4b79c only for the slot whose skill data has +0x1a8 == 2 (as 0xb3ae74 checks it via 0xb7adfc) */
    { uint8_t **sk = PTR(ch, 0x458); int n = I32(ch, 0x464);
      for (int k = 1; k >= 0; k--) if (sk && k < n && sk[k]) { uint8_t *d = ((uint8_t *(*)(void *, int))B(0xb7adfc))(sk[k], 0);
          if (d && I32(d, 0x1a8) == 2) { I32(ch, 0x6d8) = k + 1; break; } } }
    if (I32(ch, 0x6d8) == 2) starfx_charge(env_char_owner(ch), ch);   /* star power round: Stu's Gaso-Heal at his super's dash */
    /* OnChargeHitStatusEffect (SkillData +0x1f0, the resolved StatusEffectData: loader 0xb0b410; no libg reader in this build):
     * the active skill's data as the skill code sees it (+49 = overcharged: Trunk's DomainOverchargedUlti, DomainOverchargedUltiDamage) */
    void *hit_st = NULL; int pct = 0;
    { uint8_t **sk = PTR(ch, 0x458); int n = I32(ch, 0x464), k = I32(ch, 0x6d8) - 1;
      if (sk && k >= 0 && k < n && sk[k]) { uint8_t *d = ((uint8_t *(*)(void *, int))B(0xb7adfc))(sk[k], U8(sk[k], 49) & 1);
          if (d) { hit_st = PTR(d, 0x1f0); pct = ((int (*)(void *))B(0xb0dc24))(d); } } }   /* 0xb0dc24: SkillData PercentDamage */
    if (full && g_ncj < NBE_MAXP) {
        int id = I32(ch, 8), k; for (k = 0; k < g_ncj && g_cj[k].id != id; k++) {}
        if (k == g_ncj) g_ncj++; else if (g_cj[k].type) PTR(ch, 0x550) = g_cj[k].old550;   /* a charge restarted mid-charge */
        /* Bonnie's launch (type 16) changes her into CannonGirlSmall before the start (0xb7bb58): no Charge skill, +0x6d8 stays 0 */
        g_cj[k] = (ChargeJob){id, I32(ch, 0x80), dmg, I32(sim, 0x10), 0, I32(ch, 0x6d8) == 2 || type == 16, type, push, -1000000, -1000000,
                              area1, area_end, PTR(ch, 0x550), area2, {0}, hit_st, tx - x0, ty - y0, 0, pct > 0 ? pct : 0, x0, y0,
                              speed, 0};
        if (g_cj[k].ulti) starfx_super_start(g_cj[k].owner, ch, I32(sim, 0x10));   /* star powers (sp2): Rolling Reload */
        /* trail (Stu's fire, Berry's paint, Trunk's ants): while +0x490 is set and +0x550 holds area data, the character tick
         * spawns it through 0xb47360 each time the charger is farther than the area's Radius (+0x12c) from the last spawn point
         * (+0xc98/+0xc9c); the far point makes the first one land at the start. Only the client constructor writes +0x550. */
        if (area1 && type != 2 && type != 16 && type != 22) { PTR(ch, 0x550) = area1; I32(ch, 0x558) = 0; I32(ch, 0xc98) = -1000000; I32(ch, 0xc9c) = -1000000; }
        if (area1 && type == 2) charge_area(sim, ch, area1, x0, y0);   /* Crow: knives at take-off (and at landing) */
        if (area1 && type == 22) charge_area(sim, ch, area1, x0, y0);  /* Moe: DiggerDrillDive (an Effect area) where he goes under */
    }
    if (g_native_charges++ < 20) LOG("[env] native charge type %d: path %d u (%d points), ticks %d..%d, push %d, areas %p %p\n", type,
        I32(ch, 0x41c), I32(ch, 0x394), I32(ch, 0x28), I32(ch, 0x2c), push, area1, area_end);
}
/* Bonnie's landing (charge type 16, RE-IMPLEMENTED): the start's AreaEffectObject (CannonGirlExplosion, an Effect area the
 * apply's type gate ignores; the hypercharged one is a StatusEffect area) is spawned where she lands, and every living
 * enemy character within CHARGE_LAND_R (the Effect area's own Radius when it is one) is hit once for the skill's Damage,
 * scaled as the charge contact (x2 power level, +10 % per cube); the owner's super charge is kept. A chain of DamageScaleType 4
 * (the hypercharged landing's CannonGirlBulletExplosionOvercharged teeth, Damage 25) takes Damage % of the extra the spawner
 * passes: the landing area's damage word, which superfix_items.c's chain copies, is set to that share of the skill's Damage
 * (25 % of 1000, power 1: my_root scales each tooth's hit). [?] that the extra is the skill's Damage (server code). */
static long g_charge_land_hits;
static void charge_land(void *sim, ChargeJob *j, uint8_t *ch, int x, int y) {
    uint8_t *la = j->area1 ? charge_area(sim, ch, j->area1, x, y) : NULL;
    uint8_t *chain = la && j->dmg > 0 ? ((void *(*)(void *))B(0xa97c04))(PTR(la, 0x10)) : NULL;
    if (chain && I32(chain, 0x138) == 4 && I32(chain, 0x134) > 0) I32(la, 0xe8) = I32(la, 0xec) = j->dmg * I32(chain, 0x134) / 100;
    int r = j->area1 && I32(j->area1, 0x118) == 6 && I32(j->area1, 0x12c) > 0 ? I32(j->area1, 0x12c) : CHARGE_LAND_R;
    if (j->dmg <= 0) return;
    int d = jround(j->dmg * 2.0 * (1 + 0.10 * cubes_of(j->id))), np_, n; void **ps_ = players(sim, &np_);
    uint8_t *pl_ = j->owner >= 0 && j->owner < np_ ? ps_[j->owner] : NULL; int charge0 = pl_ ? I32(pl_, 0x54) : 0;
    void **v = objvec(sim, &n);
    for (int i = 0; i < n; i++) {
        uint8_t *c = v[i]; if (!c || c == ch || VTOF(c) != VT_CHAR || I32(c, 0x3c4) <= 0) continue;
        if ((I32(c, 0x80) == j->owner && j->owner >= 0) || I32(c, 0x84) == I32(ch, 0x84)) continue;
        long dx = I32(c, 0x38) - x, dy = I32(c, 0x3c) - y; if (dx * dx + dy * dy > (long)r * r) continue;
        /* through the hooked root (in_own_call 3: already scaled): hypercharge, status modifiers, a respawning brawler's
         * invulnerability and the duo / trio knock-out apply, and it records the event */
        E.in_own_call = 3;
        my_root(c, j->owner, d, d, 0, ch, NULL, 1, x, y, NULL, 0, 0, 0, 1, 0, 0, 0);
        E.in_own_call = 0; g_charge_hits++; g_charge_land_hits++;
        v = objvec(sim, &n);
    }
    if (pl_) I32(pl_, 0x54) = charge0;
}
/* The character's charge-end event (char +0x2b0, a list of delegates; its argument +0x2a0 = the end area, +0x2a8 = the
 * charging slot +0x6d8): libg fires it at 0xb3f078 (0xb4fef0) right after the end-of-charge area 0xb4fc0c makes from
 * +0x538, a path the native charge does not take, so its subscribers never ran. They are character components, e.g.
 * Damian's (Brawler_Gladiator, registered at 0xb923b0, handler 0xb9344c): while he is hypercharged it spawns his
 * component's AreaEffects[1] (GladiatorOverchargedUltiAreaEffect: Dot 600 / s, Radius 1500, 4 s: "sets the ground on fire
 * when he lands"), else AreaEffects[2] (the arena's vfx area), through the shipped helper 0xb35c40. */
static long g_charge_end_events;
static void charge_end_event(uint8_t *ch, uint8_t *a) {
    PTR(ch, 0x2a0) = a; I32(ch, 0x2a8) = I32(ch, 0x6d8);
    ((void (*)(void *, void *))B(0xb4fef0))(ch + 0x2b0, ch + 0x2a0);
    if (g_charge_end_events++ < 10) LOG("[env] charge-end event: character %d, end area %d\n", I32(ch, 8), I32(PTR(a, 0x10), 0x20));
}
int hyper_card_live(void *ch, int type, int idx);   /* hyper.c: Value<idx> of ch's hypercharge card of that type, -1 if none */
void superfix_status_charge_end(uint8_t *ch) __attribute__((weak));   /* superfix_status.c: CancelOnChargeEnd statuses end */
static void charge_end(void *sim, ChargeJob *j, uint8_t *ch) {   /* the charge flag dropped: landing / end of the dash */
    if (j->area1 && j->type != 2 && j->type != 16 && j->type != 22) PTR(ch, 0x550) = j->old550;
    if (I32(ch, 0x3c4) <= 0) return;
    int x = I32(ch, 0x38), y = I32(ch, 0x3c);
    if (j->type == 3) charge_break(sim, ch, x, y, CHARGE_LAND_WALL_R);
    if (j->area1 && j->type == 2) charge_area(sim, ch, j->area1, x, y);
    if (j->area_end) { uint8_t *ea = charge_area(sim, ch, j->area_end, x, y);   /* AreaEffect2AtEndOfCharge: Bull's slow, Nori, Ollie, Damian */
        /* issue #113: Nori's dive. Its end area KatanaKidUltiWarning (KatanaKidHide on him) chains KatanaKidUltiDamage when it
         * expires (superfix_items.c), which takes the warning's damage pair: charge_area leaves it 0, so the burst dealt
         * nothing (his jump's contact did the damage, on the path). The pair is the skill's Damage (1250, power 1; my_root
         * scales the burst's hits), as Bonnie's landing area gets hers */
        if (ea && j->type == 11 && j->ulti && j->dmg > 0 && is_nori(ch)) I32(ea, 0xe8) = I32(ea, 0xec) = j->dmg;
        if (ea && I32(ch, 0x3c4) > 0 && !j->gad) charge_end_event(ch, ea); }
    if (j->gad) {   /* a gadget's charge: its end area and its CancelOnChargeEnd statuses (Max's shield) only; no super
                     * charge-end listeners, hypercharge refill or pull */
        if (superfix_status_charge_end) superfix_status_charge_end(ch);
        return; }
    if (j->ulti) starfx_super_end(j->owner, ch);   /* star powers (sp2): Steel Hoops, Meteor Rush */
    if (j->ulti) { int pi; if (owner_player(sim, ch, &pi)) starfx_dash_end(pi, ch, I32(sim, 0x10)); }   /* round sp5: Ollie's Renegade */
    if (j->type == 16) charge_land(sim, j, ch, x, y);
    /* Stu's hypercharge (overcharge_ulti_recharge_on_charge 261, Roller_overcharge 4000: "Stu's Super can be used continuously
     * while Hypercharged"; RE-IMPLEMENTED: no card-value reader asks for type 261, the code is the server's): a dash that ends
     * while he is hypercharged gives Value super charge back (4000 = his full super, player +0x54 of max +0x58) */
    { int v = hyper_card_live(ch, 261, 1), pi; uint8_t *pl = v > 0 ? owner_player(sim, ch, &pi) : NULL;
      if (pl) { int sc = I32(pl, 0x54) + v; I32(pl, 0x54) = sc < I32(pl, 0x58) ? sc : I32(pl, 0x58);
                static int nrc; if (nrc++ < 10) LOG("[env] hypercharged dash end: super charge +%d -> %d\n", v, I32(pl, 0x54)); } }
    /* a negative ChargePushback pulls (LuchadorUlti's OverchargedChargePushback -100, the hypercharged super the game passes
     * as the start's x5): every enemy the charge hit is drawn to the landing point by the game's knockback, which for a
     * negative strength moves the victim min(6 * |strength|, its distance) u toward the source (0xb49ba8..0xb49bc8, 0xb49cd0) */
    if (j->push < 0 && g_native_charge == 1)
        for (int h = 0; h < j->nhit; h++) { uint8_t *c = obj_by_id(sim, j->hit[h]);
            if (!c || c == ch || VTOF(c) != VT_CHAR || I32(c, 0x3c4) <= 0 || I32(c, 0x84) == I32(ch, 0x84)) continue;
            static int npl; if (npl++ < 10) LOG("[env] charge pull: %d at %d,%d, %d u from the landing point %d,%d\n", I32(c, 8),
                I32(c, 0x38), I32(c, 0x3c), (int)hypot(I32(c, 0x38) - x, I32(c, 0x3c) - y), x, y);
            KNOCKBACK(c, x, y, j->push, j->owner); g_charge_pushes++; }
    static int nlog; if (nlog++ < 20) LOG("[env] charge end type %d at %d,%d: hits %ld, ally heals %ld, pushes %ld, areas %ld, wall calls %ld, zones %d (zone hits %ld, heals %ld, pushes %ld, speakers broken %ld) (totals)\n",
        j->type, x, y, g_charge_hits, g_charge_heals, g_charge_pushes, g_charge_areas, g_charge_walls, g_nzone, g_zone_hits, g_zone_heals, g_zone_pushes, g_zone_breaks);
}
/* Berry's hypercharge (overcharge_painter, Painter_overcharge 1 / 90 / 400: "Sweet Swirl drops double the scoops of ice
 * cream"; RE-IMPLEMENTED: no libg call site reads this card type): with each trail scoop the game drops, Value more of the
 * same area, the e-th Value3 u from it at e x Value2 degrees from the dash direction (one more scoop 400 u to the dash's left).
 * [?] the server's placement: compiled out; Value2 read as an angle, Value3 as a distance. */
#define CT_PAINTER 273   /* overcharge_painter (the card Type enum) */
static void painter_scoops(void *sim, ChargeJob *j, uint8_t *ch) {
    int n = hyper_card_live(ch, CT_PAINTER, 1), deg = hyper_card_live(ch, CT_PAINTER, 2), off = hyper_card_live(ch, CT_PAINTER, 3);
    double L = hypot(j->dx, j->dy);
    if (n <= 0 || n > 4 || off <= 0 || L < 1) return;
    for (int e = 1; e <= n; e++) {
        double a = e * deg * M_PI / 180.0, ux = j->dx / L, uy = j->dy / L;
        charge_area(sim, ch, j->area1, jround(j->tx + off * (ux * cos(a) - uy * sin(a))), jround(j->ty + off * (ux * sin(a) + uy * cos(a))));
    }
}
/* Colette's way back (ChargeType 10, not a gadget's charge): when the way out ends with her alive, the same mover takes her back
 * to her start point at the same speed, with her charge flag, type and super slot set again and an empty hit list (each enemy
 * is hit again on the way back); charge_end runs when she is back. -> 1 = the way back started */
static long g_charge_backs;
static int charge_back(void *sim, ChargeJob *j, uint8_t *ch) {
    if (j->type != CHARGE_RETURN || j->gad || j->back || g_native_charge != 1 || I32(ch, 0x3c4) <= 0) return 0;
    j->back = 1;
    int x = I32(ch, 0x38), y = I32(ch, 0x3c), slot = I32(ch, 0x6d8);
    if (hypot(x - j->x0, y - j->y0) < 50 || j->speed <= 0) return 0;   /* she never left (a wall in front of her) */
    ((void (*)(void *, int, int, uint64_t, unsigned, unsigned, int))B(0xb4790c))(ch, j->x0, j->y0, 1, (unsigned)j->speed, 0, 0);
    if (I32(ch, 0x41c) <= 0) return 0;
    U8(ch, 0x490) = 1; I32(ch, 0x508) = j->type; if (j->ulti) I32(ch, 0x6d8) = 2;
    j->nhit = 0; j->start_tick = I32(sim, 0x10); g_charge_backs++;
    if (g_charge_backs <= 20) LOG("[env] charge back: character %d from %d,%d to her start %d,%d: path %d u, ticks %d..%d (slot was %d)\n",
        j->id, x, y, j->x0, j->y0, I32(ch, 0x41c), I32(ch, 0x28), I32(ch, 0x2c), slot);
    return 1;
}
static void charge_contact_tick(void *sim) {   /* pre-snapshot, once per tick */
    for (int k = 0; k < g_ncj; k++) {
        ChargeJob *j = &g_cj[k]; uint8_t *ch = obj_by_id(sim, j->id);
        if (!ch) { g_cj[k--] = g_cj[--g_ncj]; continue; }
        if (!U8(ch, 0x490) && charge_back(sim, j, ch)) {}   /* Colette turns at the end of her way out */
        else if (I32(ch, 0x3c4) <= 0 || !U8(ch, 0x490) || I32(sim, 0x10) - j->start_tick > 200) { charge_end(sim, j, ch); g_cj[k--] = g_cj[--g_ncj]; continue; }
        int x = I32(ch, 0x38), y = I32(ch, 0x3c), n; void **v = objvec(sim, &n);
        if (j->type == 1) charge_break(sim, ch, x, y, CHARGE_WALL_R);   /* Bull breaks the walls and bushes of his lane */
        if (j->area1 && PTR(ch, 0x550) == j->area1 && (I32(ch, 0xc98) != j->tx || I32(ch, 0xc9c) != j->ty) && I32(ch, 0xc98) > -1000000) {
            j->tx = I32(ch, 0xc98); j->ty = I32(ch, 0xc9c); zone_add(sim, ch, j->area1, j->tx, j->ty);   /* the game spawned a trail area */
            if (j->type == 21) painter_scoops(sim, j, ch); }
        if (j->dmg <= 0 && j->push <= 0) continue;
        if (j->type == 16) continue;   /* Bonnie is in the air: she hits where she lands (charge_end) */
        if (j->type == 22) continue;   /* Moe is underground (0xb5033c: untouchable while +0x490 and type 22): he hits when he surfaces (dig_change) */
        if (j->type == 11) continue;   /* issue #113: Nori's dive (the one damaging type-11 jump) is in the air: he hits at the burst
                                        * (KatanaKidUltiWarning -> KatanaKidUltiDamage), TID_KATANA_KID_ULTI_DESC */
        for (int i = 0; i < n; i++) {
            uint8_t *c = v[i]; if (!c || c == ch || VTOF(c) != VT_CHAR || I32(c, 0x3c4) <= 0) continue;
            if (I32(c, 0x80) == j->owner && j->owner >= 0) continue;
            long dx = I32(c, 0x38) - x, dy = I32(c, 0x3c) - y; if (dx * dx + dy * dy > (long)CHARGE_HIT_R * CHARGE_HIT_R) continue;
            int cid = I32(c, 8), seen = 0; for (int h = 0; h < j->nhit; h++) if (j->hit[h] == cid) seen = 1;
            if (seen || j->nhit >= 32) continue;
            j->hit[j->nhit++] = cid;
            if (j->type == 21 && I32(c, 0x84) == I32(ch, 0x84)) {   /* Berry heals a teammate he dashes through by the skill's
                                                                      * Damage (#22: the same flat 1520 at power 1), x2 like the
                                                                      * damage and his paint's heal; [?] the server's heal path */
                int mx = I32(c, 0x3c8), hp = I32(c, 0x3c4), hv = jround(j->dmg * 2.0);
                if (hv > 0 && hp < mx) { I32(c, 0x3c4) = hp + hv < mx ? hp + hv : mx; g_charge_heals++; }
                continue;
            }
            if (I32(c, 0x84) == I32(ch, 0x84)) continue;   /* no damage to teammates (Kit's jump onto one, a team mode) */
            int d = jround(j->dmg * 2.0 * (1 + 0.10 * cubes_of(j->id)));
            /* a PercentDamage skill (Colette): libg's percent rule 0xc70898(pct, special-target damage, 1 = of max HP, boost 0,
             * minimum, no cap, target): pct % of a brawler's max HP, at least d; a special target (box) takes d */
            if (j->pct > 0 && j->dmg > 0) d = ((int (*)(int, int, int, int, int, int, void *))B(0xc70898))(j->pct, d, 1, 0, d, -1, c);
            if (just_popped(c)) continue;
            int hp0 = I32(c, 0x3c4), vb = brawler_owner(sim, c) >= 0; E.in_own_call = 3;
            /* a super's hits do not recharge that super (as the leap bombs: sf_explode restores the owner's charge) */
            int np_; void **ps_ = players(sim, &np_); uint8_t *pl_ = j->owner >= 0 && j->owner < np_ ? ps_[j->owner] : NULL;
            int charge0 = pl_ ? I32(pl_, 0x54) : 0;
            int sh = 0; if (j->dmg > 0) d += stalk_boost(ch, c, d, 2, &sh);   /* Alli's dash after her super */
            if (j->dmg > 0) o_root(c, j->owner, d, d, 0, ch, NULL, 1, x, y, NULL, 0, 0, 0, 1, 0, 0, 0);
            if (sh > 0) stalk_heal_after(ch, sh, hp0 - I32(c, 0x3c4));
            /* Colette's hypercharged dash: her spirit's hit follows on the same enemy (hyper.c hyper_spirit_damage) */
            int sp = j->dmg > 0 && j->ulti && I32(c, 0x3c4) > 0 && I32(c, 0x84) != I32(ch, 0x84) ? hyper_spirit_damage(ch, d) : 0;
            if (sp > 0) o_root(c, j->owner, sp, sp, 0, ch, NULL, 1, x, y, NULL, 0, 0, 0, 1, 0, 0, 0);
            if (pl_ && j->ulti) I32(pl_, 0x54) = charge0;
            int pc = mech_pop(sim, c, hp0), dead = I32(c, 0x3c4) <= 0;
            /* the skill's OnChargeHitStatusEffect on the hit enemy, through the status store (superfix_status.c) with the
             * arguments of the area enemy call 0xb2a71c (source player, team, source object, source character, kind 2 = super) */
            if (j->hit_st && !pc && I32(c, 0x3c4) > 0 && I32(c, 0x84) != I32(ch, 0x84))
                ((void (*)(void *, void *, int, int, void *, void *, int, int, int, int, int))B(0xb35dd0))(c, j->hit_st, j->owner,
                    I32(ch, 0x84), ch, ch, 2, 0, -1, -1, 0);
            /* ChargePushback (Bull / El Primo 130 -> 780 u, Darryl 70, Surge / Stu 100), away from the charger as at 0xb5afd4;
             * not after a knock-out (the victim is parked or gone) */
            if (j->push > 0 && I32(c, 0x3c4) > 0) { KNOCKBACK(c, x, y, j->push, j->owner); g_charge_pushes++; }
            /* a negative ChargePushback (El Primo's hypercharged OverchargedChargePushback -100, "brings enemies to the
             * Epicenter") pulls: charge_end draws the hit enemies to the landing point */
            E.in_own_call = 0; record_event(c, ch, pc ? hp0 + 1 : hp0, pc ? 1 : I32(c, 0x3c4)); g_charge_hits++;
            if (j->ulti && j->dmg > 0 && !pc) starfx_super_hit(j->owner, ch, pl_, c, vb && dead);   /* sp2: El Fuego, Fresh Kicks */
            if (!pc) split_link(sim, c, hp0, ch, j->owner, NULL);
            v = objvec(sim, &n);
        }
    }
}
/* diversity round: 0xb29350(owner, x1) stores x1 into owner+0x118 / sets +0x120. Two shipped call sites pass a NULL owner:
 * 0xb5a160 is literally `mov x0, xzr` (the object it stood for is created by removed code) and 0xb786fc gets NULL from
 * 0xb3970c -> SIGSEGV at 0xb29354 (Alternator's attack, Fury's super). NULL owner: skip (nothing to attach to). */
typedef void (*fn_b29350)(void *, void *); static fn_b29350 o_b29350; static long g_null_attach;
static void my_b29350(void *o, void *x1) { if (!o) { g_null_attach++; return; } o_b29350(o, x1); }
/* Moe's dive (charge type 22): the end of the charge in the character tick 0xb3ae74 (type 22 at 0xb3e38c) changes him into the
 * ulti's SummonedCharacters[0] (DiggerDrill) with `bl 0xb4ffec` at 0xb3eae0. The client build knew that stub returns NULL and
 * folded the result: 0xb3eae4 `mov x0, xzr`, then getData(NULL) (0xb6a384, crashes), DiggerDrill's UniquePropertyValue1
 * (0xab404c) scaled by the modifiers (0xbb2514) and stored as the drill timer +0xe14 / +0xe18 of a NULL character. The bl
 * goes to dig_change and 0xb3eae4 branches past the folded stores to 0xb3eb08 (the old character's end-of-charge listeners,
 * the shipped flow). dig_change makes the change (battle_fix's my_die -> superfix_change_character), sets the drill timer
 * of the new character (0xb40e6c counts it down; at 0 the shipped code changes it back to Digger), and spawns the
 * surfacing hit: the start's AreaEffectObject2 (stack [8], DiggerDrillSurface: Damage area r800, PushbackStrength 100) at
 * the surfacing point with the skill's Damage as its extra damage. Underground he is untouchable through libg's own test
 * (0xb5033c: +0x490 and +0x508 == 22). Only with superfix's character change (dig_ok); without it the dive stays off. */
extern int g_superfix __attribute__((weak));
uint64_t superfix_change_character(void *old, void *data) __attribute__((weak));
static int dig_ok(void) { return superfix_change_character && &g_superfix && g_superfix; }
/* Meg (bsrl-sim #32 item 5): she spawns in her mech (MechaDudeBig, UniqueProperty 2; the client's spawner swaps in the
 * pet form). At 0 HP the damage root skips the mech's death block (0xb44990: only with stack arg s7, which no host call
 * passes) and the eject to small Meg is server code, so the mech stayed at 0 HP and the player was out. The client still
 * has the eject: 0xb95364(mech) (the Send It gadget's path) changes it into MechaDude through 0xb4ffec (battle_fix my_die
 * -> superfix_change_character: full HP, the cubes move), hops her to a free spot within 600 u and applies her star
 * powers (Force Field's shield). Called by every damage path after the root: the hit is no kill and no duo / trio
 * knock-out, the retired mech drops nothing (0xb4ffec writes its HP 0 outside the root). Her super charge is reset
 * (player +0x54): she earns the next mech [?]. The ejected Meg takes no other hit in the tick she ejected (just_popped: the
 * explosion, zone or charge that broke the mech is still walking the object list, which now holds her too; on the server
 * the eject follows the resolved hits [?]). Knocked out as small Meg in Duo / Trio, she respawns in her mech, as she
 * spawned (respawn_tick). Only with superfix (dig_ok), else the mech's player is out as before. */
static long g_mech_pops, g_mech_remechs;
static int g_pop_id[NBE_MAXP], g_pop_tick[NBE_MAXP];          /* player i's ejected Meg and the tick */
static void *g_meg_mech[NBE_MAXP], *g_meg_small[NBE_MAXP];    /* player i's mech and small Meg CharacterData */
static void mech_reset(void) {
    memset(g_pop_id, 0, sizeof g_pop_id); memset(g_pop_tick, 0, sizeof g_pop_tick);
    memset(g_meg_mech, 0, sizeof g_meg_mech); memset(g_meg_small, 0, sizeof g_meg_small);
}
static int just_popped(uint8_t *c) {
    if (!c || !E.sim) return 0;
    int id = I32(c, 8), now = I32(E.sim, 0x10);
    for (int i = 0; i < NBE_MAXP; i++) if (g_pop_id[i] == id && g_pop_tick[i] == now) return 1;
    return 0;
}
static int mech_pop(void *sim, uint8_t *c, int before) {
    if (!sim || !c || before <= 0 || I32(c, 0x3c4) > 0 || VTOF(c) != VT_CHAR || I32(g_libg->base, 0x12eefb4) != 3 || !dig_ok()) return 0;
    void *cd = ((void *(*)(void *))B(0xb6a384))(c);
    if (!cd || ((int (*)(void *))B(0xab3d04))(cd) != 2 || !((int (*)(void *))B(0xb34de4))(c)) return 0;   /* the mech, a hero */
    int ow = brawler_owner(sim, c); if (ow < 0) return 0;
    uint8_t *nc = ((uint8_t *(*)(void *))B(0xb95364))(c);
    if (!nc || nc == c) return 0;
    int np; void **ps = players(sim, &np); if (ow < np && ps[ow]) I32(ps[ow], 0x54) = 0;
    g_pop_id[ow] = I32(nc, 8); g_pop_tick[ow] = I32(sim, 0x10);
    g_meg_mech[ow] = cd; g_meg_small[ow] = ((void *(*)(void *))B(0xb6a384))(nc);
    E.sent_valid[ow] = 0; E.moving[ow] = 0; E.pf[ow].n = 0;   /* a new brawler: resend the move */
    g_mech_pops++;
    starfx_mech_pop(ow, I32(sim, 0x10));   /* star power round: Force Field */
    LOG("[env] mech pop: player %d mech %d -> Meg %d hp %d/%d at %d,%d\n", ow, I32(c, 8), I32(nc, 8), I32(nc, 0x3c4), I32(nc, 0x3c8),
        I32(nc, 0x38), I32(nc, 0x3c));
    return 1;
}
/* R-T (Splitter): the server half around his legs that superfix_moves.c (split, rejoin, partner getter) does not do. In the
 * game either part's death defeats him; the client only has the discarded partner lookups in the damage root's death paths
 * (0xb44674 / 0xb44b64). Here:
 *   - linked death (split_link, from every damage path mech_pop covers: my_root, gas_hit, zone_tick, charge_contact_tick,
 *     sf_explode): legs at 0 HP with a living head (not one parked for a respawn) -> a lethal hit on the head through
 *     my_root from the same attacker (or the root's owner index), so the kill credit, the duo / trio knock-out and the
 *     elimination run as for any death. That hit skips the hypercharge, status and gear modifiers (split_hit; only the
 *     root's full block, spawn protection, stops it) and is R-T's one kill: record_event counts no kill on the legs and
 *     a kill but no hit on the head's linked hit (a bomb's stays in_own_call 2: bomb damage). The attacker's super and
 *     hypercharge charge are put back (the legs' hit charged them). Nobody's hit (the storm, a meteor): gasNoKillCredit,
 *     and gas_hit records the head as eliminated by the storm and counts his lost HP as storm damage. A head that a full
 *     block keeps alive is put on land by superfix_moves.c (head_land) when he stands on water. The other way round, a
 *     knocked-out head (parked at full HP) takes his legs with him (my_root -> superfix_split_drop);
 *   - the storm hits the legs too (split_gas): each storm second, living legs on a storm tile get a GasHit of
 *     SPLIT_GAS_PCT of their max HP (gas_hit; their damage counts in the owner's gas damage; legs are no elimination).
 *   - a teammate respawning on a split head's spot on water goes to the nearest land (respawn_tick, superfix_land);
 *   - the split head's joystick target is raycast past water (flag 0, as the client's 1 & ~0xb31e20 gives a split head),
 *     so a move toward water reaches the mover, whose path then crosses it (superfix_moves.c my_wow).
 * superfix_moves.c finds the parts (superfix_split_legs / superfix_split_head / superfix_split_water: its partner lookup). */
#define SPLIT_LINK_X 4     /* [?] the head's hit: 4 x his max HP, past any damage reduction but a full block (the server's
                            * way to defeat him is compiled out) */
#define SPLIT_GAS_PCT 20   /* [?] storm hit on the legs each second, % of their max HP: a brawler's first-second 20 % without the
                            * ramp (the ramp is kept per player); the research only says "in Showdown the gas limits" the split */
uint8_t *superfix_split_head(uint8_t *legs) __attribute__((weak));
int superfix_split_water(uint8_t *ch) __attribute__((weak));         /* ... a split head (joystick raycast past water) */
static long g_split_links, g_split_gas; static int g_split_logs;
static uint8_t *split_link(void *sim, uint8_t *c, int before, void *atk, int a1, int *lost) {   /* -> the head it hit, NULL = none;
                                                          * a1: the root's owner index; *lost: the head's HP lost (knocked out: all) */
    if (!sim || !c || before <= 0 || I32(c, 0x3c4) > 0 || !superfix_split_head || VTOF(c) != VT_CHAR) return NULL;
    uint8_t *h = superfix_split_head(c);
    int how = h ? brawler_owner(sim, h) : -1;
    if (!h || I32(h, 0x3c4) <= 0 || waiting(how)) return NULL;   /* parked while he respawns: not his death again */
    int ao = atk && VTOF(atk) == VT_CHAR ? I32(atk, 0x80) : a1, np; void **ps = players(sim, &np);
    uint8_t *pa = ao >= 0 && ao < np ? ps[ao] : NULL; int c54 = pa ? I32(pa, 0x54) : 0, c98 = pa ? I32(pa, 0x98) : 0;
    int hp0 = I32(h, 0x3c4), d = I32(h, 0x3c8) * SPLIT_LINK_X, own = E.in_own_call;
    E.in_own_call = own == 2 ? 2 : 4; E.split_hit = 1;
    if (!atk && ao < 0 && I32(h, 0xaa0) != -1) I32(h, 0xaa0) = -1;   /* nobody's (the storm, a meteor): no kill credit, as theirs */
    my_root(h, ao, d, d, 0, atk, NULL, 1, I32(c, 0x38), I32(c, 0x3c), NULL, 0, 0, 0, 1, 0, 0, 0);
    E.in_own_call = own; E.split_hit = 0;
    if (pa) { I32(pa, 0x54) = c54; I32(pa, 0x98) = c98; }   /* the hit on the legs charged them already */
    int hp1 = I32(h, 0x3c4);
    if (lost) *lost = waiting(how) ? hp0 : hp0 - (hp1 > 0 ? hp1 : 0);
    g_split_links++;
    if (g_split_logs++ < 100) LOG("[env] rt legs down: player %d legs %d by player %d -> head %d hp %d -> %d%s (linked deaths %ld, storm hits on legs %ld)\n",
        I32(c, 0x80), I32(c, 8), ao, I32(h, 8), hp0, hp1, waiting(how) ? " knocked out" : "", g_split_links, g_split_gas);
    return h;
}
static void split_gas(void *sim) {   /* each storm second: living legs on a storm tile take SPLIT_GAS_PCT (gas_hit, split_link) */
    int n; void **v = objvec(sim, &n); if (!v || n < 0 || n > MAXOBJ) return;
    for (int i = 0; i < n; i++) {
        uint8_t *c = v[i]; if (!c || VTOF(c) != VT_CHAR || I32(c, 0x3c4) <= 0 || !superfix_split_legs(c)) continue;
        if (!in_gas_tile(sim, (int)floor(I32(c, 0x38) / 300.0), (int)floor(I32(c, 0x3c) / 300.0))) continue;
        int mx = I32(c, 0x3c8), dmg = jround(mx * SPLIT_GAS_PCT / 100.0); if (dmg < 1) dmg = 1;
        if (E.ngq < NBE_MAXP) { E.gq[E.ngq++] = (GasHit){I32(c, 8), dmg, SPLIT_GAS_PCT, 0, mx, 0, 0}; g_split_gas++; }
    }
}
static long g_dig_changes, g_dig_surface, g_dig_oc;
static uint64_t dig_change(uint8_t *old, void *nd, uint64_t a2, uint64_t a3) {
    if (!dig_ok() || !old) return 0;
    void *sim = E.sim; int x = I32(old, 0x38), y = I32(old, 0x3c), id = I32(old, 8), dmg = 0; void *surf = NULL;
    for (int k = 0; k < g_ncj; k++) if (g_cj[k].id == id && g_cj[k].type == 22) { dmg = g_cj[k].dmg; surf = g_cj[k].area2; }
    uint8_t *nc = (uint8_t *)((uint64_t (*)(void *, void *, uint64_t, uint64_t))B(0xb4ffec))(old, nd, a2, a3);
    if (!nc || nc == old || VTOF(nc) != VT_CHAR) return (uint64_t)nc;   /* no new form: battle_fix kept the old one */
    g_dig_changes++;
    int v = ((int (*)(void *))B(0xab404c))(PTR(nc, 0x10));           /* DiggerDrill UniquePropertyValue1 */
    v = ((int (*)(int, void *))B(0xbb2514))(v, nc + 0x48);            /* modifiers, as the folded code */
    /* hypercharged (overcharge_digger 307, Digger_overcharge Value2 300, "Driller ... lasts for longer!"; the hypercharge went to
     * the new form with the change, hyper_char_changed): no libg code reads Value2 (the card's readers 0xc6e754 / 0xb7bc04 take
     * Value / Value3). RE-IMPLEMENTED: [?] Value2 % of the timer (100 -> 300 ticks; the unit is a guess) */
    { int hv = hyper_card_live(nc, 307, 2); if (hv > 100) { v = v * hv / 100; g_dig_oc++; } }
    I32(nc, 0xe14) = v; I32(nc, 0xe18) = v;
    if (surf && sim && g_native_charge == 1) {
        /* raw extra damage: env's damage root scales a character's hits (x2, cubes) itself. [?] whether the server adds the
         * area's own Damage (100) to the skill's 600 is unknown: the skill's Damage is the total here */
        int extra = dmg - I32(surf, 0x134); if (extra < 0) extra = 0;
        void *a = ((void *(*)(void *, void *, int, int, int, int, int))B(0xb2aefc))(surf, nc, x, y, 0, 2, extra);
        if (a) {
            int np_; void **ps_ = players(sim, &np_); int o = I32(nc, 0x80);
            uint8_t *pl_ = o >= 0 && o < np_ ? ps_[o] : NULL; int charge0 = pl_ ? I32(pl_, 0x54) : 0;
            ((void (*)(void *, void *))B(0xb63198))(PTR(nc, 0x20) ? PTR(nc, 0x20) : PTR(sim, 0), a); ((void (*)(void *))B(0xb29494))(a);
            if (pl_) I32(pl_, 0x54) = charge0;   /* a super's hits do not recharge that super */
            g_charge_areas++; g_dig_surface++;
        }
    }
    if (g_dig_changes <= 5) LOG("[env] dig: Moe surfaced at %d,%d as %p (drill timer %d, hypercharged %ld), surface area %p extra %d\n", x, y, nc, v, g_dig_oc, surf, dmg);
    return (uint64_t)nc;
}
/* Chuck's dash (RE-IMPLEMENTED, not the game's code; bsrl-sim #113). His super (ConductorUltiSpawn) throws a post
 * (ConductorSign, item type 53, at most MaxSpawns 3); with one of his posts in line of sight it instead dashes him to the
 * nearest one ("Dash to the nearest Post in line of sight, damaging enemies on the way", TID_CONDUCTOR_ULTI_DESC) with a
 * damage shield. In libg that dash is the super's SecondarySkill (SkillData +0x158: ConductorUltiCharge, Charge, ChargeType
 * 17), taken by the super use 0xb487c4 only with the input flag (ClientInput +0x18 -> w4) while the post finder 0xb6e3ec
 * (a `mov x0, xzr` stub here, called each tick at 0xb40dd4) holds a post in char +0xd98 / +0x872; but no skill slot holds the
 * secondary (the setup 0xb34440 makes weapon / super / hypercharged super / gadget slots: the use faults on the null slot at
 * 0xb48ab4), and with a slot appended (ctor 0xb7aa98) the charge start 0xb475cc was never reached. So the host does it at
 * the super input (fire_input_now), without libg's slot and finder: when the super is full and one of his landed posts
 * (owner +0x80 = his player, not destroyed, its start tick +0xd4 reached) is in line of sight (the tile map's line test,
 * water does not block) within the secondary's CastingRange (20 -> 2000 u; any range while hypercharged: overcharge_conductor
 * 308, "unlimited range on his next dash"), the native charge runs to the nearest such post along a straight lane
 * (ChargeSpeed 3700, ChargeType 17) with env's charge contact (the secondary's Damage 1750, x2 power level, once per enemy
 * passed; ChargePushback 0; a super's hits do not recharge it), the super charge is spent (player +0x54 = 0) and he holds a
 * shield of the brawler's UniquePropertyValue2 (50 %) until the charge's end tick (superfix_status_shield). Else the input
 * goes to libg and the post is thrown. Not modelled: the post he stands at stays (RAIL_SKIP_R), the hypercharged steam trail
 * (OverchargedAreaEffectObject ConductorOverchargedArea), Ghost Train (through walls) and the star powers. NB_RAIL=0: off. */
#define SIGN_TYPE 53          /* ConductorSign's ItemData +0x54 (superfix_items.c) */
#define CT_RAIL 17            /* ConductorUltiCharge's ChargeType */
#define OC_CONDUCTOR 308      /* overcharge_conductor (hyper.c card types) */
#define RAIL_SKIP_R 300       /* [?] a post closer than one tile is the one he stands at, not a target: the texts do not say
                               * whether a reached post goes; without this rule every super after a dash would dash 0 u */
#define SDGET(sd, g) ((int (*)(void *))B(g))(sd)
void superfix_status_shield(uint8_t *ch, int pct, int ticks) __attribute__((weak));
static int g_rail = -1; static long g_rail_dashes, g_rail_posts;
static uint8_t *rail_post(void *sim, uint8_t *ch, int range, double *dist_out) {   /* his nearest post in sight, NULL: none */
    void *map = PTR(sim, 0x68); int n, now = I32(sim, 0x10), X = I32(ch, 0x38), Y = I32(ch, 0x3c), own = I32(ch, 0x80);
    void **v = objvec(sim, &n); uint8_t *best = NULL; double bd = 1e18;
    for (int i = 0; i < n; i++) {
        uint8_t *o = v[i]; if (!o || VTOF(o) != VT_ITEM || U8(o, 144)) continue;   /* +144: destroyed (0xb6e0b0) */
        uint8_t *d = PTR(o, 0x10); if (!d || I32(d, 0x54) != SIGN_TYPE || I32(o, 0x80) != own || I32(o, 0xd4) > now) continue;
        int ox = I32(o, 0x38), oy = I32(o, 0x3c); double dd = hypot(ox - X, oy - Y);
        if (dd < RAIL_SKIP_R || (range > 0 && dd > range) || dd >= bd) continue;
        int out[2] = {-1, -1}; if (map && RAYCAST(X, Y, ox, oy, map, out, 0)) continue;   /* flag 0: past water (joy_target_at) */
        best = o; bd = dd;
    }
    if (dist_out) *dist_out = bd;
    return best;
}
/* -> 1: the super became the dash (the caller sends no super input) */
static int rail_dash(void *sim, int pidx, uint8_t *ch, uint8_t *sd) {
    if (g_rail < 0) { const char *e = getenv("NB_RAIL"); g_rail = !e || atoi(e) != 0; }
    uint8_t *cs = sd ? PTR(sd, 0x158) : NULL;   /* SecondarySkill */
    if (!g_rail || g_native_charge != 1 || !cs || I32(cs, 0x1a8) != 2 || SDGET(cs, 0xb0dc34) != CT_RAIL) return 0;
    int np; void **ps = players(sim, &np); uint8_t *pl = pidx >= 0 && pidx < np ? ps[pidx] : NULL;
    if (!pl || I32(pl, 0x58) <= 0 || I32(pl, 0x54) < I32(pl, 0x58) || I32(ch, 0x3c4) <= 0 || U8(ch, 0x490)) return 0;
    int oc = hyper_card_live(ch, OC_CONDUCTOR, 1) >= 0, range = oc ? 0 : SDGET(cs, 0xb0d948) * 100;   /* CastingRange, tiles x 100 */
    double dist; uint8_t *post = rail_post(sim, ch, range, &dist);
    if (!post) { if (g_rail_posts++ < 10) LOG("[env] rail: player %d has no post in sight (range %d): throws one\n", pidx, range); return 0; }
    int x0 = I32(ch, 0x38), y0 = I32(ch, 0x3c), tx = I32(post, 0x38), ty = I32(post, 0x3c);
    double L = hypot(tx - x0, ty - y0);   /* the end on walkable ground (a post on water: the last walkable point before it) */
    for (double t = L; t > 0; t -= 50) { int px = jround(x0 + (tx - x0) * t / L), py = jround(y0 + (ty - y0) * t / L);
        if (charge_walkable(sim, px, py)) { tx = px; ty = py; break; } }
    int dmg = SDGET(cs, 0xb0dc14), speed = SDGET(cs, 0xb0d848), push = SDGET(cs, 0xb0dd3c);   /* Damage, ChargeSpeed, ChargePushback */
    uint8_t s98d = U8(ch, 0x98d), s98e = U8(ch, 0x98e); U8(ch, 0x98d) = 1; U8(ch, 0x98e) = 1;   /* a straight lane (the rail) */
    I32(ch, 0x6d8) = 0;   /* no Charge skill slot: no libg hit processing, env's contact job hits */
    native_charge_start(ch, tx, ty, speed, CT_RAIL, dmg, push, NULL, NULL, NULL);
    U8(ch, 0x98d) = s98d; U8(ch, 0x98e) = s98e;
    if (!U8(ch, 0x490) || I32(ch, 0x41c) <= 0) { LOG("[env] rail: player %d: the mover laid no path to %d,%d\n", pidx, tx, ty); return 0; }
    for (int k = 0; k < g_ncj; k++) if (g_cj[k].id == I32(ch, 8)) g_cj[k].ulti = 1;   /* a super's hits keep the charge spent */
    I32(pl, 0x54) = 0;
    uint8_t *cd = ((void *(*)(void *))B(0xb6a384))(ch);
    int sh = cd ? ((int (*)(void *))B(0xab436c))(cd) : 0, ticks = I32(ch, 0x2c) - I32(sim, 0x10) + 1;   /* UniquePropertyValue2 */
    if (sh > 0 && ticks > 0 && superfix_status_shield) superfix_status_shield(ch, sh, ticks);
    if (g_rail_dashes++ < 20) LOG("[env] rail: player %d dashes %d u to post %d at %d,%d (%.0f u away%s), ticks %d..%d, damage %d, speed %d, shield %d %%\n",
        pidx, I32(ch, 0x41c), I32(post, 8), tx, ty, dist, oc ? ", hypercharged: any range" : "", I32(ch, 0x28), I32(ch, 0x2c), dmg, speed, sh);
    return 1;
}
static void sf_start_hook(uint64_t *ctx) {   /* 0xb475cc (the one-instruction ret stub = charge start) onEnter */
    if (I32(g_libg->base, 0x12eefb4) != 3 || !E.sim) return;
    uint8_t *ch = (uint8_t *)ctx[0]; int tx = (int)ctx[1], ty = (int)ctx[2], dmg = (int)ctx[3], speed = (int)ctx[6];
    if (superfix_surge_super) superfix_surge_super(ch);   /* his super's jump: one stage up */
    uint64_t *sp = (uint64_t *)((uint8_t *)ctx + 160); int type = (int)sp[0]; void *item = (void *)sp[2];
    if (type != 6) {   /* diversity round: every other charge (Bull, Darryl, El Primo, ...) through the native per-tick charge code */
        E.sf_ignored++;
        if (g_native_charge) native_charge_start(ch, tx, ty, speed, type, dmg, (int)ctx[5], (void *)sp[1], (void *)sp[9], (void *)sp[8]);
        return;
    }
    void *sim = E.sim; int W, Hh; if (!map_wh(sim, &W, &Hh)) return; W *= 300; Hh *= 300;
    int id = I32(ch, 8), x0 = I32(ch, 0x38), y0 = I32(ch, 0x3c);
    int cx = tx < 150 ? 150 : tx > W - 150 ? W - 150 : tx, cy = ty < 150 ? 150 : ty > Hh - 150 ? Hh - 150 : ty;
    double L = hypot(cx - x0, cy - y0); int lx = cx, ly = cy; double back = 0;
    while (!walkable(sim, lx, ly) && back < L) { back += 50; double f = (L - back) / (L > 1 ? L : 1); if (f < 0) f = 0;
        lx = jround(x0 + (cx - x0) * f); ly = jround(y0 + (cy - y0) * f); }
    double dist = hypot(lx - x0, ly - y0), per = speed / 20.0 > 1 ? speed / 20.0 : 1; int T = (int)ceil(dist / per); if (T < 1) T = 1;
    int slot = -1; for (int i = 0; i < E.njobs; i++) if (E.jobs[i].id == id) slot = i;
    if (slot < 0) { if (E.njobs >= NBE_MAXP) return; slot = E.njobs++; }
    int pi; void *pp = owner_player(sim, ch, &pi);
    E.jobs[slot] = (Leap){id, ch, x0, y0, lx, ly, T, 0, I32(sim, 0x10), pp && hyper_active(pp)};
    E.sf_started++; sf_stop(ch);
    if (item) {
        int owner = I32(ch, 0x80);
        if (owner >= 0 && owner < NBE_MAXP) { E.sf_owner_id[owner] = id; E.sf_owner_dmg[owner] = dmg; }
        if (E.ntj < 64) E.tj[E.ntj++] = (TickJob){1, x0, y0, owner, 0, item};
    }
}
static void sf_tick(void *sim) {
    for (int i = 0; i < E.njobs; i++) {
        Leap *j = &E.jobs[i]; uint8_t *ch = obj_by_id(sim, j->id);
        if (!ch || (void *)ch != j->ch || I32(ch, 0x3c4) <= 0) { E.jobs[i--] = E.jobs[--E.njobs]; continue; }
        j->t++; double f = (double)j->t / j->T; if (f > 1) f = 1;
        I32(ch, 0x38) = jround(j->x0 + (j->x1 - j->x0) * f); I32(ch, 0x3c) = jround(j->y0 + (j->y1 - j->y0) * f);
        I32(ch, 0x40) = f < 1 ? jround(700 * 4 * f * (1 - f)) : 0;
        if (f >= 1) {
            /* hypercharged: "She also destroys terrain when she lands": SniperOverchargedLanding (Radius 900, DestroysEnvironment;
             * no table names it, the card's code spawns it in the server; its Pushback 200 is not re-implemented) */
            if (j->oc) charge_break(sim, ch, I32(ch, 0x38), I32(ch, 0x3c), SF_OC_LAND_WALL_R);
            E.sf_landed++; sf_stop(ch); E.jobs[i--] = E.jobs[--E.njobs]; }
    }
}
static int leaping(int id) { for (int i = 0; i < E.njobs; i++) if (E.jobs[i].id == id) return 1; return 0; }
static void sf_explode(void *sim, Bomb *b) {
    int o = b->owner; if (o < 0 || o >= NBE_MAXP || !E.sf_owner_id[o]) return;
    uint8_t *atk = obj_by_id(sim, E.sf_owner_id[o]); int alive = atk && I32(atk, 0x3c4) > 0;
    int np; void **ps = players(sim, &np); uint8_t *pl = o < np ? ps[o] : NULL; int charge0 = pl ? I32(pl, 0x54) : 0;
    int dmg = jround(E.sf_owner_dmg[o] * 2.0 * (1 + 0.10 * cubes_of(E.sf_owner_id[o])));
    int n; void **v = objvec(sim, &n);
    for (int i = 0; i < n; i++) {
        uint8_t *c = v[i]; if (!c || VTOF(c) != VT_CHAR) continue;
        if (I32(c, 0x80) == o || I32(c, 0x3c4) <= 0) continue;
        int dx = I32(c, 0x38) - b->x, dy = I32(c, 0x3c) - b->y; if ((long)dx * dx + (long)dy * dy > 600L * 600) continue;
        if (just_popped(c)) continue;
        E.in_own_call = 2;
        int hp0 = I32(c, 0x3c4);
        o_root(c, o, dmg, dmg, 0, alive ? atk : NULL, NULL, 1, b->x, b->y, NULL, 0, 0, 0, 1, 0, 0, 0);
        int pb = mech_pop(sim, c, hp0);
        record_event(c, alive ? atk : NULL, pb ? hp0 + 1 : hp0, pb ? 1 : I32(c, 0x3c4));
        if (!pb) split_link(sim, c, hp0, alive ? atk : NULL, o, NULL);   /* in_own_call 2: the head's hit is a bomb hit too */
        E.in_own_call = 0;
        v = objvec(sim, &n);
    }
    if (pl) I32(pl, 0x54) = charge0;
    /* the bomb's area (SniperBombExplosion / SniperOverchargedBombExplosion, Radius 600) is DestroysEnvironment: env does the
     * explosion (the client removes the bomb without its area, superfix_items.c), so it breaks the tiles too */
    if (alive) charge_break(sim, atk, b->x, b->y, SF_BOMB_WALL_R); else env_sd_break(sim, b->x, b->y, SF_BOMB_WALL_R);
    E.sf_pops++;
}
static void sf_bomb_state(void *sim) {   /* afterState: detect popped bombs (LEAP_BOMB: normal and hypercharged) */
    int tick = I32(sim, 0x10);
    if (tick - E.last_bomb_tick > 200) { E.nbombs = 0; return; }
    Bomb now[64]; int nn = 0, n; void **v = objvec(sim, &n);
    for (int i = 0; i < n && nn < 64; i++) {
        uint8_t *o = v[i]; if (!o) continue; int vo = VTOF(o); if (vo != VT_ITEM) continue;
        uint8_t *d = PTR(o, 0x10); if (!d || !LEAP_BOMB(I32(d, 0x20))) continue;
        int id = I32(o, 8), x = I32(o, 0x38), y = I32(o, 0x3c), owner = -1, known = 0;
        for (int k = 0; k < E.nbombs; k++) if (E.bombs[k].id == id) { owner = E.bombs[k].owner; known = 1; }
        if (!known) {
            if (I32(o, 0x80) >= 0) owner = I32(o, 0x80);
            else { long bd = (long)4e18; int best = -1;
                for (int k = 0; k < E.npbox; k++) { if (tick - E.pbox[k].tick > 8) continue;
                    long dd = (long)(E.pbox[k].x - x) * (E.pbox[k].x - x) + (long)(E.pbox[k].y - y) * (E.pbox[k].y - y);
                    if (dd < bd) { bd = dd; best = k; } }
                if (best >= 0 && bd < 400L * 400) owner = E.pbox[best].owner; }
        }
        if (owner >= 0) now[nn++] = (Bomb){id, x, y, owner};
    }
    for (int k = 0; k < E.nbombs; k++) {
        int still = 0; for (int i = 0; i < nn; i++) if (now[i].id == E.bombs[k].id) still = 1;
        if (!still && E.ntj < 64) { TickJob t = {2, E.bombs[k].x, E.bombs[k].y, E.bombs[k].owner, E.bombs[k].id, NULL}; E.tj[E.ntj++] = t; }
    }
    memcpy(E.bombs, now, nn * sizeof *now); E.nbombs = nn;
}
/* NBE_F_REC: the phone agent's action recorder (demo_record; RECSRC): every controller call of every character,
 * move 0xb4790c(char, x, y, .., x6 flag), fire 0xb487c4(char, skillData, x, y, .., x6 isSuper), stop 0xb4103c(char).
 * Record (8 int32): tick, charId, kind (0 move, 1 fire, 2 stop), a, b, c, d, owner; move: a,b = target, c = flag;
 * fire: a,b = target, c = isSuper, d = 1 if blocked (in the air: x1 = 1 set by the skill block before). */
static int g_rec_n, g_rec_lost;
static void rec_put(int kind, uint8_t *ch, int a, int b, int c, int d) {
    if (!(E.cur_flags & NBE_F_REC) || !ch || !E.sim || !RECB) return;
    if (g_rec_n >= NBE_REC_CAP) { g_rec_lost++; return; }
    int32_t *r = RECB + 8 * g_rec_n++;
    r[0] = I32(E.sim, 0x10); r[1] = I32(ch, 8); r[2] = kind; r[3] = a; r[4] = b; r[5] = c; r[6] = d; r[7] = I32(ch, 0x80);
}
/* mover 0xb4790c(char, x, y, useSpeed, speed, ..): with useSpeed 0 it moves at the CharacterData speed (0xab31e0); hypercharge
 * round: a hypercharged brawler's move gets the +OverchargeSpeedPercent speed instead (moves with their own speed are left) */
/* issue #19: and the brawler's statuses (slows, speed boosts, roots, Draco's mount speed: superfix_status_speed) on top of the
 * hypercharged or the CharacterData speed; a root (speed 0) turns the move into a stop where the character stands (the mover
 * would divide by 0). A stunned character's moves are refused by the mover itself (0xb38b54). */
void env_status_counts(long o[7]) { o[0] = E.st_moves; o[1] = E.st_roots; o[2] = E.st_dmg; o[3] = E.st_blocked; o[4] = E.st_resend;
    o[5] = E.st_taunts; o[6] = E.st_taunt_moves; }
static int base_speed(uint8_t *ch) {   /* the CharacterData speed the mover uses with useSpeed 0 (0xab31e0) */
    void *cd = ((void *(*)(void *))B(0xb6a384))(ch); return cd ? ((int (*)(void *))B(0xab31e0))(cd) : 0;
}
static void rec_move(uint64_t *ctx) {
    rec_put(0, (uint8_t *)ctx[0], (int)ctx[1], (int)ctx[2], (int)ctx[6], 0);
    if ((int)ctx[3] == 0 && E.sim) {
        uint8_t *ch = (uint8_t *)ctx[0];
        int i; void *p = owner_player(E.sim, ch, &i); int sp = p ? hyper_speed(i, p, ch) : hyper_pet_speed(ch);
        if (sp > 0) { ctx[3] = 1; ctx[4] = (uint64_t)(uint32_t)sp; E.hyper_moves++; }
        if (p && VTOF(ch) == VT_CHAR && gear_has(i, 0)) {   /* gear round: ForestSpeed (LogicType 0) on a bush tile */
            int gs = gear_speed(i, ch, sp > 0 ? sp : base_speed(ch), bush_at(E.sim, I32(ch, 0x38), I32(ch, 0x3c)));
            if (gs > 0) { sp = gs; ctx[3] = 1; ctx[4] = (uint64_t)(uint32_t)gs; }
        }
        if (p && VTOF(ch) == VT_CHAR) {   /* star power round (issue #47): a speed that depends on the hp */
            int ts = starfx_speed(i, ch, sp > 0 ? sp : base_speed(ch));
            if (ts > 0) { sp = ts; ctx[3] = 1; ctx[4] = (uint64_t)(uint32_t)ts; }
        }
        if (VTOF(ch) == VT_CHAR) { int tx, ty; if (taunt_target(ch, &tx, &ty)) {   /* issue #19: the native AI's moves too */
            ctx[1] = (uint64_t)(uint32_t)tx; ctx[2] = (uint64_t)(uint32_t)ty; E.st_taunt_moves++; }
            else if (g_bf_on && p) { tx = (int)ctx[1]; ty = (int)ctx[2];   /* botfx: a bot's intent / the safe ring */
                if (botfx_move(ch, i, &tx, &ty)) { ctx[1] = (uint64_t)(uint32_t)tx; ctx[2] = (uint64_t)(uint32_t)ty; } } }
        if (superfix_status_speed && VTOF(ch) == VT_CHAR) {
            int base = sp > 0 ? sp : base_speed(ch), ss = superfix_status_speed(ch, base);
            if (ss == 0) { ctx[1] = (uint64_t)(uint32_t)I32(ch, 0x38); ctx[2] = (uint64_t)(uint32_t)I32(ch, 0x3c); E.st_roots++; }
            else if (ss > 0 && ss != base) { ctx[3] = 1; ctx[4] = (uint64_t)(uint32_t)ss; E.st_moves++; }
        }
        if (g_bf_on && p) { int bs = botfx_speed(ch, i, ctx[3] ? (int)ctx[4] : base_speed(ch)); if (bs > 0) { ctx[3] = 1; ctx[4] = (uint64_t)(uint32_t)bs; } }
    }
}
static void rec_stop(uint64_t *ctx) { rec_put(2, (uint8_t *)ctx[0], 0, 0, 0, 0); }
/* pctrain round: "native + lead" (research B1/B2/D2). The native AI's targeted attack (0xb8d888 -> bl 0xb487c4 at
 * 0xb8dd38, return 0xb8dd3c; w6 = isSuper) passes the target's position + U[-150,150)^2 and never leads. For owners in
 * g_lead_mask the target = the nearest living enemy brawler to the aim point (within 260 units, else a box / nothing:
 * unchanged) and the aim becomes the linear intercept T + v t with |T + v t - S| = speed (t - dt), v = the target's
 * displacement over the last 4 ticks / 4 (record_positions), S = the shooter's position. Supers stay native. Runs before
 * the recorder, so the records (BC labels) carry the corrected target. */
uint32_t g_lead_mask; float g_lead_dt, g_lead_speed = 197.0f, g_lead_frac = 1.0f; static int g_lead_n, g_lead_skip;
static void lead_aim(uint64_t *ctx) {
    uint8_t *ch = (uint8_t *)ctx[0]; void *sim = E.sim;
    if (!sim || !ch || ctx[9] != (uint64_t)(g_libg->base + 0xb8dd3c) || (ctx[6] & 1)) return;
    int owner = I32(ch, 0x80); if (owner < 0 || owner >= NBE_MAXP || !((g_lead_mask >> owner) & 1)) return;
    double ax = (int32_t)ctx[2], ay = (int32_t)ctx[3], bd = 260.0 * 260.0; int best = -1; uint8_t *bc = NULL;
    int np; void **ps = players(sim, &np);
    for (int i = 0; i < np && i < NBE_MAXP; i++) {
        if (i == owner || !ps[i]) continue;
        uint8_t *c = obj_by_id(sim, player_char_id(ps[i])); if (!c || VTOF(c) != VT_CHAR || I32(c, 0x3c4) <= 0) continue;
        double dx = I32(c, 0x38) - ax, dy = I32(c, 0x3c) - ay, d = dx * dx + dy * dy;
        if (d < bd) { bd = d; best = i; bc = c; }
    }
    if (best < 0) { g_lead_skip++; return; }
    double Sx = I32(ch, 0x38), Sy = I32(ch, 0x3c), Tx = I32(bc, 0x38), Ty = I32(bc, 0x3c), vx = 0, vy = 0;
    int n = E.hn[best];
    if (n >= 5 && E.hid[best] == I32(bc, 8)) { int k0 = (n - 1) & 7, k4 = (n - 5) & 7; vx = (E.hx[best][k0] - E.hx[best][k4]) / 4.0; vy = (E.hy[best][k0] - E.hy[best][k4]) / 4.0; }
    double s = g_lead_speed > 0 ? g_lead_speed : 197.0, dt = g_lead_dt, Dx = Tx - Sx, Dy = Ty - Sy;
    double a = vx * vx + vy * vy - s * s, b = 2 * (Dx * vx + Dy * vy + s * s * dt), c = Dx * Dx + Dy * Dy - s * s * dt * dt;
    double disc = b * b - 4 * a * c, t = 0;
    if (disc >= 0 && a < 0) { double r1 = (-b + sqrt(disc)) / (2 * a), r2 = (-b - sqrt(disc)) / (2 * a); t = r1 > r2 ? r1 : r2; if (t < 0) t = 0; if (t > 40) t = 40; }
    t *= g_lead_frac;
    ctx[2] = (uint64_t)(uint32_t)jround(Tx + vx * t); ctx[3] = (uint64_t)(uint32_t)jround(Ty + vy * t);
    g_lead_n++;
}
static void lead_set(const NbeCmd *c) { g_lead_mask = c->lead_mask; g_lead_dt = c->lead_dt; g_lead_speed = c->lead_speed > 0 ? c->lead_speed : 197.0f; g_lead_frac = c->lead_frac; }
static void my_skill_block(uint64_t *ctx) {   /* 0xb487c4 onEnter: no attack/super while airborne */
    if (g_bf_on && E.sim && ctx[0] && ctx[9] == (uint64_t)(g_libg->base + 0xb8dd3c) && !(ctx[6] & 1)) {   /* botfx: the AI's main attack */
        int ow = brawler_owner(E.sim, (uint8_t *)ctx[0]), ax = (int)ctx[2], ay = (int)ctx[3];
        if (ow >= 0) { botfx_aim(E.sim, (uint8_t *)ctx[0], ow, &ax, &ay); ctx[2] = (uint64_t)(uint32_t)ax; ctx[3] = (uint64_t)(uint32_t)ay; }
    }
    if (g_lead_mask) lead_aim(ctx);
    if (E.njobs && ctx[0]) { int id = I32(ctx[0], 8); if (leaping(id)) { ctx[1] = 1; E.sf_blocked++; } }
    if (ctx[0] && VTOF((uint8_t *)ctx[0]) == VT_CHAR && superfix_status_taunt) {   /* issue #19: taunted / feared: no attack */
        int x, y; if (superfix_status_taunt((uint8_t *)ctx[0], &x, &y)) { ctx[1] = 1; E.st_blocked++; } }
    rec_put(1, (uint8_t *)ctx[0], (int)ctx[2], (int)ctx[3], (int)ctx[6], ctx[1] == 1 ? 1 : 0);
}
static uint8_t g_empty_list[64] __attribute__((aligned(16)));
static int my_modlist(void *list, void *out, int type) {   /* 0x50a7a0: bl 0xba8374(list, &out, 0xef): client guard */
    if (list) {
        int n = I32(list, 0xc); void **arr = PTR(list, 0);
        uint64_t hi = (uint64_t)list >> 48;
        #define BADP(q) (!(q) || (uint64_t)(q) < 0x10000 || ((uint64_t)(q) >> 48) != hi)
        if (n > 0) {
            if (n > 512 || BADP(arr)) { list = g_empty_list; E.guard_hits++; }
            else for (int i = 0; i < n; i++) if (BADP(arr[i])) { list = g_empty_list; E.guard_hits++; break; }
        }
    }
    return ((int (*)(void *, void *, int))B(0xba8374))(list, out, type);
}

/* ------------------------------------------------------------------ elimination tracker (Brawlers left, end, rank) */
static void elimination_tick(void *sim) {
    int np; void **ps = players(sim, &np); int tick = I32(sim, 0x10), li = local_index();
    int rows_alive[NBE_MAXP], present[NBE_MAXP], total = 0;
    for (int i = 0; i < np && i < NBE_MAXP; i++) {
        present[i] = 0; if (!ps[i]) continue; present[i] = 1; total++;
        uint8_t *c = obj_by_id(sim, player_char_id(ps[i]));
        rows_alive[i] = c && VTOF(c) == VT_CHAR && I32(c, 0x3c4) > 0;
    }
    E.total = total;
    for (int i = 0; i < np && i < NBE_MAXP; i++) {
        if (!present[i]) continue;
        if (rows_alive[i]) { E.seen[i] = 1; continue; }
        if (!E.seen[i] || E.elim[i]) continue;
        int id = player_char_id(ps[i]), gas = 0;
        for (int k = 0; k < NBE_MAXP; k++) if (E.gas_lethal_id[k] == id && tick - E.gas_lethal_tick[k] <= 2) gas = 1;
        E.elim[i] = 1; E.erank[i] = total - E.order_n; E.etick[i] = tick; E.egas[i] = gas; E.order_n++;
        if (U8(ps[i], 0x48)) U8(ps[i], 0x48) = 0;     /* sdPlayersLeft */
        E.elim_ptr[E.eptr_n++ % NBE_MAXP] = ps[i];
    }
    E.alive = total - E.order_n;
    /* showdown round (issue #21): with teams (g_div_team) the battle ends when one team is left (sdEndOnLastTeam), not
     * one player. A player still in the battle (respawning included) keeps its team in. Solo: teams = players. */
    int teams_left = 0, win_team = 0;
#define SD_TEAM(k) (g_div_team ? I32(ps[k], 12) : (k))
    for (int i = 0; i < np && i < NBE_MAXP; i++) if (present[i] && !E.elim[i]) {
        int dup = 0; for (int j = 0; j < i; j++) if (present[j] && !E.elim[j] && SD_TEAM(j) == SD_TEAM(i)) dup = 1;
        teams_left += !dup;
    }
    if (!E.end_req && E.order_n > 0 && (E.alive <= 1 || teams_left <= 1)) {     /* sdEndOnLastAlive / sdEndOnLastTeam */
        E.end_req = 1; E.winner = -1; int surv = 0;
        /* winner: the last survivor; with a team left, its lowest-index player (MAEnv ranks the winner 1, the group rank =
         * the best of its members, env_v5.team_ranks) */
        for (int i = np < NBE_MAXP ? np - 1 : NBE_MAXP - 1; i >= 0; i--) if (present[i] && !E.elim[i]) { E.winner = i; surv++; }
        if (surv != 1 && teams_left != 1) E.winner = -1;
        win_team = E.winner >= 0 && li >= 0 && li < np && ps[li] && !E.elim[li] && SD_TEAM(li) == SD_TEAM(E.winner);
#undef SD_TEAM
        E.local_rank = li < 0 ? 0 : (E.elim[li] ? E.erank[li] : win_team ? 1 : surv);
        int e4 = U8(sim, 0x4ea); U8(sim, 0x121) = 1; if (e4) U8(sim, 0xa1) = 1;
    }
}
typedef uint64_t (*fn1)(void *);
static fn1 o_alive;
static uint64_t my_alive(void *p) {   /* 0xc42ae8 "dead but still counted" -> 0 for players we eliminated */
    uint64_t r = o_alive(p);
    if ((r & 1) && E.order_n) for (int i = 0; i < NBE_MAXP; i++) if (E.elim_ptr[i] == p) { E.alive_forced++; return 0; }
    return r;
}

/* ------------------------------------------------------------------ per-tick work */
static int is_player_brawler(void *sim, uint8_t *o) {   /* o is the current character of its owner player */
    int np, ow = I32(o, 0x80); void **ps = players(sim, &np);
    return ow >= 0 && ow < np && ps[ow] && player_char_id(ps[ow]) == I32(o, 8);
}
static void item_tick(void *sim) {   /* itemTick: credit a power cube when the cube item is consumed natively */
    int n; void **v = objvec(sim, &n); ItemRow now[512]; int nn = 0;
    for (int i = 0; i < n && nn < 512; i++) {
        uint8_t *o = v[i]; if (!o) continue; int vo = VTOF(o); if (vo != VT_ITEM && vo != VT_ITEM2) continue;
        uint8_t *d = PTR(o, 0x10); now[nn++] = (ItemRow){I32(o, 8), d ? I32(d, 0x20) : NIL, I32(o, 0x80), I32(o, 0x38), I32(o, 0x3c)};
    }
    for (int k = 0; k < E.nitems; k++) {
        int still = 0; for (int i = 0; i < nn; i++) if (now[i].id == E.items[k].id) { still = 1; break; }
        if (still || E.items[k].data != CUBE_ITEM) continue;
        int dup = 0; for (int c = 0; c < E.nconsumed; c++) if (E.consumed[c] == E.items[k].id) dup = 1;
        if (dup) continue;
        if (E.nconsumed < 1024) E.consumed[E.nconsumed++] = E.items[k].id;
        /* nearestPlayerTo: any character of a player (not a box), alive or not */
        long bd = -1; uint8_t *best = NULL;
        for (int i = 0; i < n; i++) { uint8_t *o = v[i]; if (!o) continue; int vo = VTOF(o); if (vo != VT_CHAR && vo != VT_CHAR2) continue;
            if (I32(o, 0x80) < 0) continue; uint8_t *d = PTR(o, 0x10); if (d && I32(d, 0x20) == BOX_ID) continue;
            if (!is_player_brawler(sim, o)) continue;   /* diversity round: summons do not pick up cubes */
            double dd = hypot(I32(o, 0x38) - E.items[k].x, I32(o, 0x3c) - E.items[k].y); long di = jround(dd);
            if (bd < 0 || di < bd) { bd = di; best = o; } }
        if (!best) continue;
        int pid = I32(best, 8); uint8_t *p = obj_by_id(sim, pid); if (!p) continue;   /* creditCube */
        int mx = I32(p, 0x3c8), hp = I32(p, 0x3c4);
        I32(p, 0x3c8) = mx + 400; I32(p, 0x3c4) = hp + 400;
        cubes_add(pid); sd_mirror_cubes(sim, p);   /* showdown round: libg's death drop reads +0x874 */
    }
    memcpy(E.items, now, nn * sizeof *now); E.nitems = nn;
}
/* cube counter (cubecounter round 2026-10-07, client mode): the client draws the power-cube counter above a brawler
 * ("player_buffs" / "buff_text" of its sc/ui.sc info badge, badge update 0x526038) from client character +0x2c4, which the
 * snapshot decoder 0xb2de2c reads from tag 0x84; the character encoder 0xb360ac writes there the simulation's cube count
 * +0x874 (<< 1 under status 0xd5). The offline build sets sim+0x11b = (mode 1 or 2) = 0 (0x9bbbe0), so the native pickup
 * 0xb6b8e0 never credits +0x874 and the counter never shows; env credits cubes itself (item_tick). The two `bl`s that write
 * tag 0x84 (0xb36904 -> 0xc75a98 for variation 0x23, 0xb36924 -> 0xc75a0c) send max(+0x874, env's count) instead: only the
 * serialised snapshot changes, the simulation's state is untouched. x20 = the character, x9 = the 0xd5 shift there. */
int g_cube_counter = 1;   /* --no-cube-counter: off */
__asm__(".pushsection .text\n.p2align 2\ncube84_a: mov x3, x20\n mov x4, x9\n mov w5, #0\n b cube84_w\n"
        "cube84_b: mov x3, x20\n mov x4, x9\n mov w5, #1\n b cube84_w\n.popsection\n");
void cube84_a(void), cube84_b(void);
void cube84_w(void *wr, int v, int tag, uint8_t *ch, uint64_t shift, int which) {
    if (I32(g_libg->base, 0x12eefb4) == 3 && ch) { int a = I32(ch, 0x874), b = cubes_of(I32(ch, 8)); v = (a > b ? a : b) << (shift & 1); }   /* +0x874 mirrors env's count (showdown round) */
    ((void (*)(void *, int, int))B(which ? 0xc75a98 : 0xc75a0c))(wr, v, tag);
}
static void cube_counter_install(void) {
    static const uint32_t a[6] = {0xb9487688, 0x92400009, 0x52801082, 0xaa1303e0, 0x1ac92101, 0x9404fc3a},   /* 0xb36910.. */
                          b[6] = {0xb9487688, 0x92400009, 0x52801082, 0xaa1303e0, 0x1ac92101, 0x9404fc65};   /* 0xb368f0.. */
    if (memcmp(B(0xb36910), a, sizeof a) || memcmp(B(0xb368f0), b, sizeof b)) { LOG("[env] cube counter: unexpected bytes, not applied\n"); return; }
    hook_bl(g_libg, 0xb36924, cube84_a); hook_bl(g_libg, 0xb36904, cube84_b);
    LOG("[env] cube counter: snapshot tag 0x84 = env's power cubes (0xb36904, 0xb36924)\n");
}
/* issue #21: the game's storm rules on top of the phone agent's (NB_GAS_RULES=0 turns them off): Trio's ramp after 1 s, and
 * healing inside the gas halved, all sources (since 04/09/24, #22 comment). The cut is on the hp gained since the last tick
 * while in the gas both ticks with the same max hp (a cube pickup or a respawn is not a heal); a heal and a hit in the same
 * tick are cut on the net gain. Not modelled: the extra damage deeper in the gas (since 22/04/26, amount not published). */
int g_gas_rules = 1;
static void gas_tick(void *sim) {   /* the storm schedule (check every 20 ticks) + regen block + per-tick gas flags */
    int tick = I32(sim, 0x10), np; void **ps = players(sim, &np);
    E.gas_count++;
    for (int i = 0; i < np && i < NBE_MAXP; i++) {
        if (!ps[i]) continue; uint8_t *c = obj_by_id(sim, player_char_id(ps[i]));
        int alive = c && VTOF(c) == VT_CHAR && I32(c, 0x3c4) > 0;
        if (!alive || waiting(i)) { E.ingas[i] = 0; E.gas_hp_valid[i] = 0; continue; }
        int g = in_gas_tile(sim, (int)floor(I32(c, 0x38) / 300.0), (int)floor(I32(c, 0x3c) / 300.0));
        if (g && E.gas_on && g_gas_rules && E.gas_hp_valid[i] && E.ingas[i] && I32(c, 0x3c8) == E.gas_mx[i]) {
            int hp = I32(c, 0x3c4), up = hp - E.gas_hp[i];
            if (up > 1) {   /* half healing in the gas */
                I32(c, 0x3c4) = hp - up / 2; E.gas_heal_cut += up / 2;
                extern int g_sd_dbg; if (g_sd_dbg) LOG("[gas] heal cut player %d tick %d hp %d -> %d (gain %d)\n", i, tick, E.gas_hp[i], hp - up / 2, up);
            }
        }
        E.ingas[i] = g; if (g) E.gast[i]++;
        E.gas_hp[i] = I32(c, 0x3c4); E.gas_mx[i] = I32(c, 0x3c8); E.gas_hp_valid[i] = 1;
        if (g && E.gas_on) I32(c, 0x7d8) = tick;        /* gasBlockRegen */
        if (E.gas_on && E.gas_count % 20 == 0) {
            if (!g) { E.gas_since_valid[i] = 0; continue; }
            if (!E.gas_since_valid[i]) { E.gas_since_valid[i] = 1; E.gas_since[i] = tick; }
            /* the ramp starts after 5 s in Solo / Duo and after 1 s in Trio (#22 comment: wiki + patch notes); the
             * phone agent's storm (g_gas_rules 0) used 5 s everywhere */
            double secs = (tick - E.gas_since[i]) / 20.0, pct = 20, ramp = g_gas_rules && sd_group_size(i) >= 3 ? 1 : 5;
            if (secs > ramp) pct += (secs - ramp) * 5;
            int mx = I32(c, 0x3c8), dmg = jround(mx * pct / 100); if (dmg < 1) dmg = 1;
            if (E.ngq < NBE_MAXP) E.gq[E.ngq++] = (GasHit){I32(c, 8), dmg, (int)pct, (int)(secs * 10), mx, 0, 0};
            { extern int g_sd_dbg; if (g_sd_dbg) LOG("[gas] hit player %d group %d tick %d secs %.2f pct %.1f max %d dmg %d\n", i, sd_group_size(i), tick, secs, pct, mx, dmg); }
        }
    }
    if (E.gas_on && E.gas_count % 20 == 0 && superfix_split_legs) split_gas(sim);   /* R-T's legs */
}
/* issue #21: what showdown_mods.c (event modifiers) needs from env: the living, placed player brawlers, storm flags, the
 * battle's seed, the game's knockback and circle tile destroy */
int env_sd_chars(void *sim, uint8_t **out, int *pidx, int max) {
    int np, n = 0; void **ps = players(sim, &np);
    for (int i = 0; i < np && i < NBE_MAXP && n < max; i++) {
        if (!ps[i] || waiting(i)) continue; uint8_t *c = obj_by_id(sim, player_char_id(ps[i]));
        if (c && VTOF(c) == VT_CHAR && I32(c, 0x3c4) > 0) { out[n] = c; pidx[n++] = i; }
    }
    return n;
}
int env_sd_in_gas_xy(void *sim, int x, int y) { return E.gas_on && in_gas_tile(sim, (int)floor(x / 300.0), (int)floor(y / 300.0)); }
int env_sd_seed(void) { return E.reset_seed; }
void env_sd_knockback(uint8_t *v, int sx, int sy, int strength) { KNOCKBACK(v, sx, sy, strength, -1); }
void env_sd_break(void *sim, int x, int y, int r) {   /* as charge_break, with no owner (team -1) */
    void *m = PTR(sim, 0x68); if (m) ((fn_circ)B(0xa53b60))(m, x, y, r, 0, -1, -1, 0, 0, PTR(sim, 0));
}
static void apply_setup(void *sim) {   /* the phone test's debug_js_tick: park/freeze/teleport inside a tick */
    int np; void **ps = players(sim, &np);
    for (int i = 0; i < np && i < NBE_MAXP; i++) {
        if (!ps[i]) continue; uint8_t *c = obj_by_id(sim, player_char_id(ps[i])); if (!c || VTOF(c) != VT_CHAR) continue;
        if ((g_setup.ai_off_mask >> i) & 1) U8(c, 0x469) = 0;
        if ((g_setup.div.setup_super_mask >> i) & 1) I32(ps[i], 0x54) = I32(ps[i], 0x58);   /* diversity round: fill the super */
        if ((g_setup.div.setup_super_mask >> (16 + i)) & 1) I32(ps[i], 0x98) = I32(ps[i], 0x9c);   /* bit 16+i: fill the hypercharge (+0x98 charge, +0x9c max; found by dump 2026-11-11) */
        if ((g_setup.div.setup_unprotect_mask >> i) & 1) { I32(c, 0x4f0) = 0; U8(c, 0x431) = 0; }   /* diversity round: spawn protection ends (+0x4f0 = its end tick, 0xb3995c) */
        if ((g_setup.set_mask >> i) & 1) { sf_stop(c); I32(c, 0x38) = g_setup.set_x[i]; I32(c, 0x3c) = g_setup.set_y[i]; I32(c, 0x3c4) = I32(c, 0x3c8); sf_stop(c); }
    }
}
int superfix_land(void *sim, int *x, int *y) __attribute__((weak));   /* superfix_moves.c: blocked spot -> nearest walkable */
static void respawn_tick(void *sim) {
    int np, tick = I32(sim, 0x10); void **ps = players(sim, &np);
    for (int i = 0; i < np && i < NBE_MAXP; i++) {
        if (!waiting(i)) continue;
        uint8_t *c = ps[i] ? obj_by_id(sim, player_char_id(ps[i])) : NULL;
        if (!c || VTOF(c) != VT_CHAR) { E.resp_at[i] = 0; continue; }
        uint8_t *m = E.life_rv[i] ? c : resp_mate(sim, i);   /* a revive needs no living teammate */
        sf_stop(c); E.moving[i] = 0; E.sent_valid[i] = 0; E.pf[i].n = 0;
        if (!m) { E.resp_at[i] = 0; I32(c, 0x3c4) = 0; E.resp_wipe++; continue; }   /* team out: eliminated like its mates */
        if (tick >= E.resp_at[i]) {
            if (g_meg_mech[i] && dig_ok() && ((void *(*)(void *))B(0xb6a384))(c) == g_meg_small[i]) {   /* small Meg: back in her mech */
                uint8_t *nc = ((uint8_t *(*)(void *, void *, uint64_t, uint64_t))B(0xb4ffec))(c, g_meg_mech[i], 0, 0);
                if (nc && nc != c) { c = nc; g_mech_remechs++; }
            }
            int rv = E.life_rv[i]; E.life_rv[i] = 0;
            E.resp_at[i] = 0; E.resp_done++; I32(c, 0x38) = rv ? E.life_x[i] : I32(m, 0x38); I32(c, 0x3c) = rv ? E.life_y[i] : I32(m, 0x3c);
            { int x = I32(c, 0x38), y = I32(c, 0x3c); if (superfix_land && superfix_land(sim, &x, &y)) { I32(c, 0x38) = x; I32(c, 0x3c) = y; E.resp_land++; } }
            /* R-T's split head walks on water: a mate respawning on his spot goes to the nearest land */
            I32(c, 0x3c4) = rv ? (int)((long)I32(c, 0x3c8) * E.life_pct[i] / 100) : I32(c, 0x3c8); U8(c, 0x469) = E.resp_ai[i]; sf_stop(c);
            if (I32(c, 0x3c4) < 1) I32(c, 0x3c4) = 1;
            if (rv) { I32(c, 0x4f0) = 0; U8(c, 0x431) = 0; continue; }   /* [?] no spawn protection after a revive (none in the data) */
            /* showdown round: spawn protection (every character tick sets +0x431 = +0x4f0 > tick, 0xb3995c; the root blocks
             * damage while +0x431 is set, the storm's too). Trio: none when the respawn tile is in the gas ("teammates will
             * spawn without an immunity shield when respawning inside the poison", since 04/09/24, #22 wiki findings) */
            int gas = E.gas_on && in_gas_tile(sim, (int)floor(I32(c, 0x38) / 300.0), (int)floor(I32(c, 0x3c) / 300.0));
            int prot = !(g_gas_rules && gas && sd_group_size(i) >= 3);
            if (prot) { I32(c, 0x4f0) = tick + RESP_PROTECT; U8(c, 0x431) = 1; }
            else { I32(c, 0x4f0) = 0; U8(c, 0x431) = 0; E.resp_gas_noprot++; }
            { extern int g_sd_dbg; if (g_sd_dbg) LOG("[resp] player %d group %d tick %d gas %d protect %d\n", i, sd_group_size(i), tick, gas, prot); }
        } else { I32(c, 0x38) = PARK_X; I32(c, 0x3c) = PARK_Y; I32(c, 0x3c4) = I32(c, 0x3c8); U8(c, 0x469) = 0; }
    }
}
void gadget_tick(void *sim, int tick);   /* gadget.c */
static void pre_snapshot(void *sim) {   /* 0xb63b0c, once per tick: storm hits, leaps, tick jobs, local AI */
    if (g_setup_pending) { g_setup_pending = 0; apply_setup(sim); }
    if (E.resp_n) respawn_tick(sim);
    for (int i = 0; i < E.ngq; i++) gas_hit(sim, obj_by_id(sim, E.gq[i].id), &E.gq[i]);
    E.ngq = 0;
    if (E.njobs) sf_tick(sim);
    if (g_ncj) charge_contact_tick(sim);   /* diversity round: env charge contact (only after a native charge start) */
    if (g_nwp) wallpass_tick(sim);         /* hypercharged Bolt's wall pass */
    gadget_tick(sim, I32(sim, 0x10));      /* gadget round: heals over time */
    if (g_nzone) zone_tick(sim);
    hyper_pets_tick(sim);                  /* hypercharge round: last positions of pets with an overcharged death area */
    hyper_spirits_tick(sim);               /* hypercharge round: Gus's hypercharged spirits (hyper.c) */
    int ntj = E.ntj; TickJob tj[64]; memcpy(tj, E.tj, ntj * sizeof *tj); E.ntj = 0;
    for (int i = 0; i < ntj; i++) {
        if (tj[i].kind == 1) sf_spawn_box(sim, tj[i].p, tj[i].a, tj[i].b, tj[i].c);
        else if (tj[i].kind == 2) { Bomb b = {tj[i].d, tj[i].a, tj[i].b, tj[i].c}; sf_explode(sim, &b); }
    }
    if (g_bf_on) botfx_tick(sim);
    int li = local_index(), np; void **ps = players(sim, &np);
    if (li >= 0 && li < np && ps[li]) {   /* local_ai: the native AI drives the local player while its bit is set */
        /* the phone agent (demo_record local_ai) sets char+0x469 in the pre-snapshot of the first tick after the pause = the
         * reset observation's tick; during the intro the local Piper is the (idle) human player. Same here: flag 0 during
         * the intro, then the native_mask bit from the reset observation's tick on (the AI acts from the next tick). */
        uint8_t *c = obj_by_id(sim, player_char_id(ps[li]));
        /* RESET reserved[1] = 1: the local AI also plays the intro = the phone from the 2nd episode of a session on (the agent's
         * local_ai switch persists across reset_battle; T6 seeds 1235/1236) */
        if (c && VTOF(c) == VT_CHAR) { int want = (E.intro && E.cur.reserved[1] != 1) ? 0 : (g_native_mask >> li) & 1; if (U8(c, 0x469) != want) U8(c, 0x469) = want; }
    }
}
static void presnap_hook(uint64_t *ctx) {
    (void)ctx; void *sim = E.sim;
    if (!sim || I32(g_libg->base, 0x12eefb4) != 3) return;
    int t = I32(sim, 0x10); if (t == E.presnap_tick) return;
    E.presnap_tick = t; pre_snapshot(sim);
}
/* --no-snapshot (sim-only episodes): the per-tick client snapshot serializer 0xb63b0c is skipped (nothing receives
 * it); the pre-snapshot work still runs at its entry. Checked bit-identical with t2_determinism.py (NOTES T1). */
int g_no_snapshot = 1;   /* default on in sim-only mode; --snapshot to keep the serializer */
typedef uint64_t (*fn10)(uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t);
static fn10 o_snapw;
static uint64_t my_snapw(uint64_t a0, uint64_t a1, uint64_t a2, uint64_t a3, uint64_t a4, uint64_t a5, uint64_t a6, uint64_t a7, uint64_t s0, uint64_t s1) {
    uint64_t ctx[1] = {a0}; presnap_hook(ctx);
    if (g_no_snapshot && g_in_loop && E.sim) return 0;
    return o_snapw(a0, a1, a2, a3, a4, a5, a6, a7, s0, s1);
}
void env_tick_enter(void *sim) { if (sim == E.sim) E.depth++; }
static void record_positions(void *sim) {
    int np; void **ps = players(sim, &np);
    for (int i = 0; i < np && i < NBE_MAXP; i++) {
        uint8_t *c = ps[i] ? obj_by_id(sim, player_char_id(ps[i])) : NULL;
        if (!c || VTOF(c) != VT_CHAR) { E.hn[i] = 0; continue; }
        int id = I32(c, 8); if (id != E.hid[i]) { E.hid[i] = id; E.hn[i] = 0; }
        int k = E.hn[i]++ & 7; E.hx[i][k] = I32(c, 0x38); E.hy[i][k] = I32(c, 0x3c);
    }
}
/* the client draws (and the finger's joystick uses) the local brawler ~1.73 ticks behind the simulation: demos s1b,
 * client = sim(t) - 0.432 * (sim(t) - sim(t-4)), residual median 6 units (NOTES T1); sim-only episodes have no client */
#define CLIENT_LAG_F 0.432
static void client_pos(int i, uint8_t *ch, int *x, int *y) {
    int X = I32(ch, 0x38), Y = I32(ch, 0x3c), n = E.hn[i];
    if (n < 5 || E.hid[i] != I32(ch, 8)) { *x = X; *y = Y; return; }
    int k = (n - 5) & 7;      /* 4 ticks before the newest entry */
    *x = jround(X - CLIENT_LAG_F * (X - E.hx[i][k])); *y = jround(Y - CLIENT_LAG_F * (Y - E.hy[i][k]));
}
/* The super's charge over time (characters.csv ChargeUltiAutomatically, CharacterData getter 0xab3f40: Darryl / Edgar 132,
 * Kit 200, Jae-Yong 600, Chuck 800, Shade 3000, small Bonnie 3500). In this build only the UI reads it (0x5a991c, 0x5aa514,
 * 0x8c3de8: the super button's "charged" flash for a gain above it), the server code that adds it is compiled out.
 * RE-IMPLEMENTED: player +0x54 rises by the rate per second ([?] the unit: charge per second of player +0x58's 4000, Darryl's
 * full super in 30 s) at 20 ticks a second, while the brawler lives. A hypercharged Jae-Yong (overcharge_super_charge_rate 316,
 * Alternator_overcharge Value 600: "Jae's Super has a reduced cooldown during Hypercharge") adds the card's Value to the rate
 * ([?] added: 600 -> 1200, the super back in 3.3 s instead of 6.7 s). NB_AUTOCHARGE=0 turns it off (the earlier host). */
#define CT_SUPER_CHARGE_RATE 316
static int g_autocharge = 1; static int g_ac_rem[NBE_MAXP]; static long g_ac_ticks;
static void auto_charge(int i, void *p, uint8_t *c) {
    void *cd = ((void *(*)(void *))B(0xb6a384))(c);
    int rate = cd ? ((int (*)(void *))B(0xab3f40))(cd) : 0;
    if (rate <= 0) return;
    if (hyper_active(p)) { int v = hyper_card_live(c, CT_SUPER_CHARGE_RATE, 1); if (v > 0) rate += v; }
    int mx = I32(p, 0x58), sc = I32(p, 0x54);
    if (mx <= 0 || sc >= mx) { g_ac_rem[i] = 0; return; }
    int add = (g_ac_rem[i] + rate) / 20; g_ac_rem[i] = (g_ac_rem[i] + rate) % 20;   /* 20 ticks a second */
    I32(p, 0x54) = sc + add < mx ? sc + add : mx; g_ac_ticks++;
}
static void hyper_tick(void *sim) {   /* hypercharge round: drain / end (hyper.c); an ended one re-sends the move at normal speed */
    int np; void **ps = players(sim, &np);
    for (int i = 0; i < np && i < NBE_MAXP; i++) {
        if (!ps[i]) continue;
        uint8_t *c = obj_by_id(sim, player_char_id(ps[i])); if (c && VTOF(c) != VT_CHAR) c = NULL;
        if (g_autocharge && c && I32(c, 0x3c4) > 0 && !waiting(i)) auto_charge(i, ps[i], c);   /* before the drain: Jae's card */
        if (hyper_active(ps[i]) && hyper_tick_player(i, ps[i], c, c && I32(c, 0x3c4) > 0 && !waiting(i))) E.sent_valid[i] = 0;
        hyper_unswap(i, c);   /* the normal super back after a hypercharged one (hyper.c) */
        int alive = c && I32(c, 0x3c4) > 0 && !waiting(i);   /* gear round: the shield's regeneration; a bush change re-sends the move */
        if (alive) hyper_trail_tick(i, c);
        if (gear_tick_player(i, c, alive, c && alive && gear_has(i, 0) ? bush_at(sim, I32(c, 0x38), I32(c, 0x3c)) : 0)) E.sent_valid[i] = 0;
        if (starfx_tick_player(i, c, ps[i], alive, I32(sim, 0x10))) E.sent_valid[i] = 0;   /* star power round (issue #47): heal over time; a speed line crossed */
    }
}
void env_tick_leave(void *sim) {   /* after a completed outer tick: showdownTick + afterState */
    if (sim != E.sim) return;
    if (--E.depth > 0) return;
    record_positions(sim);
    hyper_tick(sim);
    { extern void superfix_proj_trail(void *) __attribute__((weak)); if (superfix_proj_trail) superfix_proj_trail(sim); }   /* #113: Jae-Yong's slipstream */
    if (I32(sim, 0x104) != VAR_SOLO && I32(sim, 0x104) != VAR_TRIO) return;   /* Showdown rules: Solo underneath (duo / trio faked by teams) or the real Trio */
    item_tick(sim);
    elimination_tick(sim);
    { extern void sd_mods_tick(void *); sd_mods_tick(sim); }   /* issue #21: event modifiers (showdown_mods.c), before the
                                                                  * storm's heal cut sees their heals */
    gas_tick(sim);
    sf_bomb_state(sim);
}

/* ------------------------------------------------------------------ actions (ClientInputs through 0xc2cef4) */
static const uint8_t *KIND_BY_TYPE;   /* libg 0x185710: skill +0x1ac type 2..5 -> input kind */
static void apply_input(void *sim, int pidx, int kind, int x, int y, void *skilldata) {
    uint8_t in[0x48] __attribute__((aligned(16))); memset(in, 0, sizeof in);
    *(int32_t *)(in + 8) = kind; *(int32_t *)(in + 0xc) = x; *(int32_t *)(in + 0x10) = y; *(void **)(in + 0x40) = skilldata;
    ((fn_cef4)B(0xc2cef4))(sim, in, pidx, 1);
}
/* the client's joystick -> world target (0x877448, decompiled re/c/877448.c) on simulation objects:
 * 600 units toward the direction, raycast against the tile map, pulled back 20 units from a hit, wall sliding */
static int g_joy_flag_override = -1; static void *g_joy_map_override;
static void joy_target_at(void *sim, int X, int Y, float dx, float dy, int *ox, int *oy) {
    void *map = g_joy_map_override ? g_joy_map_override : PTR(sim, 0x68);
    /* raycast flag = 1 & ~0xb31e20(client object); 0xb31e20 reads client-object fields (not valid on the sim
     * character); for a walking Piper the client returns 0 (JOYTEST, runs/t1_joytest.txt) -> 1 */
    int flag = g_joy_flag_override >= 0 ? g_joy_flag_override : 1;
    float L = sqrtf(dx * dx + dy * dy), fx = dx * 600.0f / L, fy = dy * 600.0f / L, r14, r18;
    if (fx >= 0.001f || fx <= -0.001f) {
        if (fy >= 0.001f || fy <= -0.001f) { r14 = fabsf(fy / fx); r18 = fabsf(fx / fy); } else { r14 = 0; r18 = 100; }
    } else { r14 = 100; r18 = 0; }
    if (*(uint8_t *)PTR(B(0x1238408), 0)) { fx = -fx; fy = -fy; }
    int x = (int)(fx + (float)X), y = (int)(fy + (float)Y), out[2] = {-1, -1}, hit, ddx, ddy, d;
    hit = RAYCAST(X, Y, x, y, map, out, flag);
    if (!hit) goto final;
    ddx = out[0] - X; ddy = out[1] - Y; d = ISQRT(ddx * ddx + ddy * ddy);
    if (d > 20) { int a = (d - 20) * ddx, b = (d - 20) * ddy; ddx = d ? a / d : 0; ddy = d ? b / d : 0; }
    x = X + ddx; y = Y + ddy;
    if (d > 299) goto final;
    if (hit == 4 || hit == 1) {
        if (!(r14 <= 2.5f) && ddy != 0) {
            int s = ddy > 0 ? 200 : -200;
            int a = RAYCAST(X, Y, x + 100, y + s, map, out, flag), b = RAYCAST(X, Y, x - 100, y + s, map, out, flag);
            if (!((b == 0 && a == 0) || (a != 0 && b != 0))) { if (b == 0) x -= 500; else x += 500; goto slide; }
        }
        if (ddx < 1) x = ddx != 0 ? x - 500 : X; else x += 500;
    } else {
        if (!(r18 <= 2.5f) && ddx != 0) {
            int s = ddx > 0 ? 200 : -200;
            int a = RAYCAST(X, Y, x + s, y + 100, map, out, flag), b = RAYCAST(X, Y, x + s, y - 100, map, out, flag);
            if (!((b == 0 && a == 0) || (a != 0 && b != 0))) { if (b == 0) y -= 500; else y += 500; goto slide; }
        }
        if (ddy > 0) y += 500; else y = ddy != 0 ? y - 500 : Y;
    }
slide:
    hit = RAYCAST(X, Y, x, y, map, out, flag);
    if (hit) {
        ddx = out[0] - X; ddy = out[1] - Y; d = ISQRT(ddx * ddx + ddy * ddy);
        if (d > 20) { int a = (d - 20) * ddx, b = (d - 20) * ddy; ddx = d ? a / d : 0; ddy = d ? b / d : 0; }
        x = X + ddx; y = Y + ddy;
    }
final:;
    int W = I32(map, 0xc4) * 300 - 2, Hh = I32(map, 0xc8) * 300 - 2;
    *ox = x < 2 ? 1 : x >= W ? W : x; *oy = y < 2 ? 1 : y >= Hh ? Hh : y;
}
static void joy_target(void *sim, uint8_t *ch, float dx, float dy, int *ox, int *oy) { joy_target_at(sim, I32(ch, 0x38), I32(ch, 0x3c), dx, dy, ox, oy); }
/* T6 (phone scripted episodes, runs/t6/phone_scripted): the phone agent's client intents queue moves (and a super's
 * prepare input 5) straight into the simulation's input queue, but attacks go through the client's attack function
 * 0x85d094, whose input reaches the simulation only after that frame's ticks: every recorded fire call of the local player
 * happened at the start of the NEXT step (moves: the same step). g_fire_delay 1 reproduces that: the fire input
 * (target from this step's client position) is applied at the start of the next step, before that step's moves. */
int g_fire_delay = 1;
/* T6 (phone fire records vs the scripted actions, runs/t6/phone_scripted): 45 of 48 recorded local attacks have their
 * target on the commanded aim line from the shooter's SIMULATION position at the tick the input is applied (the start of
 * the next step) — the client's attack function 0x85d094 stores a pending attack that the client executes one frame
 * later from the then-current position. (The target is sometimes pulled in along the line: the client clamps the aim
 * point to the visible screen, e.g. dy <= ~2,800; not reproduced, the direction is unchanged.) So the delayed attack keeps
 * the aim and builds the input at application time from the sim position. */
static void fire_input_now(void *sim, int pidx, uint8_t *ch, int super, double deg, double dist, int X, int Y) {
    if (newbrawl_nov_fire && I32(g_libg->base, 0x12eefb4) == 3 && newbrawl_nov_fire(pidx, ch, super)) return;   /* #31: Rey's super channel */
    uint8_t *sd = super ? SKILL_SUPER(ch) : SKILL_ATTACK(ch); if (!sd) return;   /* 0xb35c00 / 0xb38fe8 return the SkillData */
    if (super) sd = hyper_super_data(pidx, ch, sd);   /* hypercharge round: counts the hypercharged supers (hyper.c) */
    if (super && rail_dash(sim, pidx, ch, sd)) return;   /* Chuck: a post in sight makes the super his dash */
    int type = I32(sd, 0x1ac), kind = (type - 2u < 4u) ? KIND_BY_TYPE[(type - 2) * 4] : 0;
    /* diversity round: the aim point at the skill's own range (SkillData CastingRange 0xb0d948, tiles x 100): Piper's 30 / 26
     * give exactly the former constants 3000 / 2600; other brawlers' lobs / placed summons land at their range */
    int cr = ((int (*)(void *))B(0xb0d948))(sd); double rng = cr > 0 ? cr * 100.0 : (super ? 2600 : 3000);
    double r = deg * M_PI / 180, L = super ? rng * dist : rng;
    int tx = jround(X + L * cos(r)), ty = jround(Y + L * sin(r));
    int ix = SKILL_ABS(sd) ? tx : tx - X, iy = SKILL_ABS(sd) ? ty : ty - Y;
    apply_input(sim, pidx, kind, ix, iy, sd);
}
static void fire_input_at(void *sim, int pidx, uint8_t *ch, int super, double deg, double dist, int X, int Y) {
    if (super) apply_input(sim, pidx, 5, 0, 0, NULL);       /* super prepare: straight into the simulation (queueKinds) */
    if (g_fire_delay && pidx < NBE_MAXP) {
        int n = E.pf[pidx].n; if (n < 2) { E.pf[pidx].super[n] = super; E.pf[pidx].deg[n] = deg; E.pf[pidx].dist[n] = dist; E.pf[pidx].n = n + 1; }
        return;
    }
    fire_input_now(sim, pidx, ch, super, deg, dist, X, Y);
}
static void fire_input(void *sim, int pidx, uint8_t *ch, int super, double deg, double dist) {
    int X, Y; client_pos(pidx, ch, &X, &Y); fire_input_at(sim, pidx, ch, super, deg, dist, X, Y);
}
/* diversity round: gadget input (kind 8 -> 0xc2cef4 -> 0xb27c58(player+0x190, char, x, y, 0)); the aim as a displacement of
 * 1000 u (like a relative attack input). NOTE: 0xb27c58 is a bare ret in this libg: the input reaches the game, nothing happens.
 * gadget round: a gadget with a host implementation (gadget.c) is activated there instead. */
int gadget_use(void *sim, int i, uint8_t *ch, double deg, double dist, int tick); void gadget_publish(NbeResp *r, int tick);
void gadget_clear(void); void gadget_reset_player(int i, void *acc); void gadget_tick(void *sim, int tick); void gadget_ready_refresh(void *sim);
void *env_obj_by_id(void *sim, int id) { return obj_by_id(sim, id); }   /* for gadget.c */
/* gadget.c's dash: the native charge mover (as native_charge_start) with charge type 1, but no active-skill slot (+0x6d8 = 0)
 * and no env contact job, so a brawler whose super is a charge (Bull, El Primo) does not run that super's hits while it
 * dashes. -> the path length (0 = no dash: the brawler is down or already in a charge / leap) */
int newbrawl_grounded(uint8_t *ch) __attribute__((weak));   /* newbrawl.c */
int env_dash_start(uint8_t *ch, int tx, int ty, int speed) {
    if (newbrawl_grounded && newbrawl_grounded(ch)) return 0;   /* Cosmo's Telescope Trap: no movement abilities */
    if (!ch || I32(ch, 0x3c4) <= 0 || speed <= 0 || U8(ch, 0x490)) return 0;
    if (newbrawl_nov_grounded && newbrawl_nov_grounded(ch)) return 0;   /* #31: grounded in Ruby's zone */
    ((void (*)(void *, int, int, uint64_t, unsigned, unsigned, int))B(0xb4790c))(ch, tx, ty, 1, (unsigned)speed, 0, 0);
    if (I32(ch, 0x41c) <= 0) return 0;
    U8(ch, 0x490) = 1; I32(ch, 0x508) = 1; I32(ch, 0x6d8) = 0;
    return I32(ch, 0x41c);
}
/* gadget.c: contact hits for the dash env_dash_start has just started (Bonnie's Crash Test, "knocking back enemies and
 * dealing <VALUE1> damage on hit"): a gadget charge job (job type 0: no wall breaking, no areas, no super charge-end
 * listeners) whose charge contact (charge_contact_tick) hits every enemy the brawler passes within CHARGE_HIT_R once for `dmg`
 * (raw, scaled there as every charge contact: x2 power level, +10 % per cube) and knocks it back with strength `push`
 * (6 x push u away from the brawler). Without --native-charge 1 the dash moves only. */
/* superfix_moves.c (Nori's pull through the brawler his rod hooked, which the rod's projectile already hit): v is not hit by
 * the contact of ch's dash job */
void env_dash_mark(uint8_t *ch, uint8_t *v) {
    if (!ch || !v) return;
    for (int k = 0; k < g_ncj; k++) if (g_cj[k].id == I32(ch, 8) && g_cj[k].nhit < 32) { g_cj[k].hit[g_cj[k].nhit++] = I32(v, 8); return; }
}
void env_dash_hits(uint8_t *ch, int dmg, int push) {
    if (!ch || !E.sim || g_native_charge != 1 || !U8(ch, 0x490) || (dmg <= 0 && push <= 0) || g_ncj >= NBE_MAXP) return;
    int id = I32(ch, 8), k; for (k = 0; k < g_ncj && g_cj[k].id != id; k++) {}
    if (k == g_ncj) g_ncj++;
    g_cj[k] = (ChargeJob){id, I32(ch, 0x80), dmg, I32(E.sim, 0x10), 0, 0, 0, push, -1000000, -1000000, NULL, NULL, PTR(ch, 0x550),
                          NULL, {0}, NULL, 0, 0, 1};
    static int nlog; if (nlog++ < 10) LOG("[env] dash hits: character %d, damage %d, push %d\n", id, dmg, push);
}
/* gadget.c's CHARGE kind (issue #46 batch 4: the gadgets whose Skill is a Charge skill, Brock's and Bolt's jumps, Max's and
 * Shelly's dashes, ...): the native charge as native_charge_start runs it, with the skill's real ChargeType (+0x508: libg's
 * per-type height curve, and 0xb5033c's "not hittable in the air" for the airborne types 11 / 20), but no active-skill slot
 * (+0x6d8 = 0: a brawler whose super is a charge does not run that super's hit processing), no contact damage, no trail
 * (+0x550 untouched) and no super charge-end event. area_start is spawned once at take-off (Brock's and Angelo's
 * AreaEffectObject), area_end at the landing (charge_end: AreaEffectObject2 with AreaEffect2AtEndOfCharge). straight: a
 * straight path over walls and water (+0x98d / +0x98e for the mover, as Bull's), its end pulled back onto walkable ground
 * [?] the server's jump rule; the live game's jumps cross walls. Without --native-charge 1 there is no job (movement only).
 * -> the path length (0 = no charge: the brawler is down, already in a charge, or the mover laid no path) */
int env_charge_start(uint8_t *ch, int tx, int ty, int speed, int type, int push, void *area_start, void *area_end, int straight) {
    if (newbrawl_grounded && newbrawl_grounded(ch)) return 0;   /* Cosmo's Telescope Trap: no movement abilities */
    if (!ch || !E.sim || I32(ch, 0x3c4) <= 0 || speed <= 0 || U8(ch, 0x490)) return 0;
    if (newbrawl_nov_grounded && newbrawl_nov_grounded(ch)) return 0;   /* #31: grounded in Ruby's zone */
    void *sim = E.sim; int x0 = I32(ch, 0x38), y0 = I32(ch, 0x3c);
    if (straight) {
        double L = hypot(tx - x0, ty - y0); int ok = 0;
        for (double t = L; t > 0; t -= 50) { int px = jround(x0 + (tx - x0) * t / L), py = jround(y0 + (ty - y0) * t / L);
            if (charge_walkable(sim, px, py)) { tx = px; ty = py; ok = 1; break; } }
        if (!ok) return 0;
    }
    uint8_t s98d = U8(ch, 0x98d), s98e = U8(ch, 0x98e);
    if (straight) { U8(ch, 0x98d) = 1; U8(ch, 0x98e) = 1; }
    ((void (*)(void *, int, int, uint64_t, unsigned, unsigned, int))B(0xb4790c))(ch, tx, ty, 1, (unsigned)speed, 0, 0);
    U8(ch, 0x98d) = s98d; U8(ch, 0x98e) = s98e;
    if (I32(ch, 0x41c) <= 0) return 0;
    U8(ch, 0x490) = 1; I32(ch, 0x508) = type; I32(ch, 0x6d8) = 0;
    if (g_native_charge == 1 && g_ncj < NBE_MAXP) {
        int id = I32(ch, 8), k; for (k = 0; k < g_ncj && g_cj[k].id != id; k++) {}
        if (k == g_ncj) g_ncj++;
        g_cj[k] = (ChargeJob){id, I32(ch, 0x80), 0, I32(sim, 0x10), 0, 0, type, push, -1000000, -1000000, NULL, area_end, PTR(ch, 0x550),
                              NULL, {0}, NULL, tx - x0, ty - y0, 1};
        if (area_start) charge_area(sim, ch, area_start, x0, y0);
    }
    static int nlog; if (nlog++ < 20) LOG("[env] gadget charge type %d%s: path %d u, ticks %d..%d, areas %p %p\n", type,
        straight ? " (straight)" : "", I32(ch, 0x41c), I32(ch, 0x28), I32(ch, 0x2c), area_start, area_end);
    return I32(ch, 0x41c);
}
static void gadget_input(void *sim, int pidx, uint8_t *ch, double deg, double dist) {   /* dist: super_dist (0 = full range) */
    if (gadget_use(sim, pidx, ch, deg, dist, I32(sim, 0x10))) return;
    double r = deg * M_PI / 180; apply_input(sim, pidx, 8, jround(1000 * cos(r)), jround(1000 * sin(r)), NULL);
}
/* hypercharge round: NbeAction.fire 4 -> libg's activation 0xc42584 (hyper.c); the move is re-sent at the hypercharged speed */
static void hyper_input(void *sim, int pidx, uint8_t *ch) {
    int np; void **ps = players(sim, &np);
    if (pidx < np && hyper_use(pidx, ps[pidx], ch)) E.sent_valid[pidx] = 0;
}
/* rl round (tests): fire the character's skill instance idx (char +0x458 array, +0x464 count; instance +0 = SkillData) like an attack */
static void skill_idx_input(void *sim, int pidx, uint8_t *ch, int idx, double deg) {
    uint8_t **arr = PTR(ch, 0x458); int n = I32(ch, 0x464);
    uint8_t *sk = arr && idx >= 0 && idx < n && n <= 16 ? arr[idx] : NULL, *sd = sk ? PTR(sk, 0) : NULL;
    if (!sd) { LOG("[skillidx] player %d idx %d: none (count %d)\n", pidx, idx, n); return; }
    int type = I32(sd, 0x1ac), kind = (type - 2u < 4u) ? KIND_BY_TYPE[(type - 2) * 4] : 0;
    int cr = ((int (*)(void *))B(0xb0d948))(sd), X = I32(ch, 0x38), Y = I32(ch, 0x3c); double r = deg * M_PI / 180, L = cr > 0 ? cr * 100.0 : 1000;
    int tx = jround(X + L * cos(r)), ty = jround(Y + L * sin(r)), ab = SKILL_ABS(sd);
    LOG("[skillidx] player %d idx %d of %d: data id %d type %d kind %d range %d abs %d timers %d %d charge %d\n", pidx, idx, n,
        I32(sd, 0x20), type, kind, cr, ab, I32(sk, 0x10), I32(sk, 0x18), I32(sk, 0x30));
    apply_input(sim, pidx, kind, ab ? tx : tx - X, ab ? ty : ty - Y, sd);
}
/* gadget round (issue #46): player i's main attacks still queued for the next step start (g_fire_delay), which spend
 * ammo before that step's gadget input: gadget.c's readiness of an ammo-cost gadget (Byron) counts them */
int env_pending_attacks(int i) {
    int n = 0; if (i < 0 || i >= NBE_MAXP) return 0;
    for (int k = 0; k < E.pf[i].n; k++) n += !E.pf[i].super[k];
    return n;
}
static void apply_pending_fires(void *sim, int i, uint8_t *ch) {   /* origin = the shooter's sim position now */
    for (int k = 0; k < E.pf[i].n; k++) fire_input_now(sim, i, ch, E.pf[i].super[k], E.pf[i].deg[k], E.pf[i].dist[k], I32(ch, 0x38), I32(ch, 0x3c));
    E.pf[i].n = 0;
}
/* Client mode, local player: the phone agent's runClientIntents on the real client objects (the BattleScreen joystick
 * update's arguments 0x863d88: screen, client char, position object, map): position = 0xb5dac4/0xb5dacc(pos), move target
 * = the client's own 0x877448. Attacks: the phone calls the client's attack function 0x85d094 at frame START (before
 * BattleMode::update flushes the client's inputs), so the input is drained at the next frame; here the step runs inside
 * BattleMode::update (after that flush), where the same call would reach the simulation one frame later than on the
 * phone (T6: 2 steps instead of 1). So the attack input is built like the sim-only path (fire_input_at, kind table,
 * absolute/relative target) from the REAL client position and applied at the next step start (g_fire_delay) = the
 * phone's tick. --cl-native-intents 0: the sim-only path (lag-model client position) in client mode too. */
int g_cl_native_intents = 1;
typedef uint64_t (*fn_joy2)(void *, void *, void *, int, float, float);
static int client_intents(void *sim, int i, uint8_t *ch, const NbeAction *a) {
    if (g_env_simonly || !g_cl_native_intents || i != local_index() || !g_joy_args[0] || !g_joy_args[1] || !g_joy_args[2]) return 0;
    void *scr = (void *)g_joy_args[0], *cc = (void *)g_joy_args[1], *pos = (void *)g_joy_args[2], *x3 = (void *)g_joy_args[3];
    int cx = ((int (*)(void *))B(0xb5dac4))(pos), cy = ((int (*)(void *))B(0xb5dacc))(pos);
    if (a->move_dir >= 0 && a->move_dir < 16) {
        double r = a->move_dir * M_PI / 8; int w3 = 1 & ~CHAR_FLAG31E20(pos);
        uint64_t t = ((fn_joy2)B(0x877448))(scr, pos, x3, w3, (float)cos(r), (float)sin(r)); int tx = (int)(uint32_t)t, ty = (int)(t >> 32);
        int far = !E.sent_valid[i] || (long)(tx - E.sent_x[i]) * (tx - E.sent_x[i]) + (long)(ty - E.sent_y[i]) * (ty - E.sent_y[i]) > 225L * 225;
        if (far || E.last_dir[i] != a->move_dir) { apply_input(sim, i, 2, tx, ty, NULL); E.sent_valid[i] = 1; E.sent_x[i] = tx; E.sent_y[i] = ty; E.cl_moves++; }
        E.moving[i] = 1; E.last_dir[i] = a->move_dir;
    } else if (a->move_dir < 0 && E.moving[i]) {
        apply_input(sim, i, 2, cx, cy, NULL); E.moving[i] = 0; E.last_dir[i] = -1; E.sent_valid[i] = 0;
    }
    if (a->fire == 1) { fire_input_at(sim, i, ch, 0, a->aim_deg, 1, cx, cy); E.cl_attacks++; }
    else if (a->fire == 2) { fire_input_at(sim, i, ch, 1, a->aim_deg, a->super_dist > 0 && a->super_dist <= 1 ? a->super_dist : 1, cx, cy); E.cl_attacks++; }
    else if (a->fire == 3) gadget_input(sim, i, ch, a->aim_deg, a->super_dist);   /* diversity round */
    else if (a->fire == 4) hyper_input(sim, i, ch);                /* hypercharge round */
    else if (a->fire == 5) { if (superfix_nori_cast) superfix_nori_cast(sim, i, ch, a->aim_deg, a->super_dist); }   /* issue #113: Nori's held attack */
    else if (a->fire >= 200) skill_idx_input(sim, i, ch, a->fire - 200, a->aim_deg);   /* rl round (tests) */
        else if (a->fire >= 100) apply_input(sim, i, a->fire - 100, 1, 1, NULL);   /* rl round: raw input kind (tests) */
    (void)cc; return 1;
}
/* issue #113 (Nani): a guided projectile (projectiles_logic TravelType 5: Peep) of brawler ch still flies -> 1. While it does,
 * the player's joystick steers it (hyper.c on_travel reads env_steer_dir) and the brawler stands (the super's skill has no
 * CanMoveAtSameTime). */
static int g_steer_dir1[NBE_MAXP];   /* joystick direction + 1 this step (0 = none) of a player whose guided projectile flies */
static long g_guided_steps;
static int guided_flying(void *sim, uint8_t *ch) {
    int n; void **o = objvec(sim, &n); if (!o || n < 0 || n > MAXOBJ) return 0;
    for (int k = 0; k < n; k++)
        if (o[k] && VTOF(o[k]) == VT_PROJ && PTR(o[k], 0xe0) == ch && PTR(o[k], 0x10) && !I32(o[k], 0x90)
            && ((int (*)(void *))B(0xb7625c))(o[k]) == 5) return 1;
    return 0;
}
int env_guided(uint8_t *ch) { return E.sim && ch ? guided_flying(E.sim, ch) : 0; }   /* starfx.c: Tempered Steel */
int env_steer_dir(int i) { return i >= 0 && i < NBE_MAXP ? g_steer_dir1[i] - 1 : -1; }
static double g_aim_deg[NBE_MAXP]; static int g_aim_tick[NBE_MAXP];   /* the step's aim_deg and the tick + 1 it came at */
static void apply_actions(void *sim, const NbeCmd *c) {
    int np; void **ps = players(sim, &np);
    for (int i = 0; i < np && i < NBE_MAXP; i++) {
        g_steer_dir1[i] = 0;
        if (E.pf[i].n) {   /* last step's attacks (g_fire_delay) arrive first, like the client's queued inputs */
            uint8_t *ch0 = ps[i] ? obj_by_id(sim, player_char_id(ps[i])) : NULL;
            if (ch0 && VTOF(ch0) == VT_CHAR && I32(ch0, 0x3c4) > 0 && !waiting(i)) apply_pending_fires(sim, i, ch0); else E.pf[i].n = 0;
        }
        if (!((c->ctl_mask >> i) & 1) || !ps[i]) continue;
        uint8_t *ch = obj_by_id(sim, player_char_id(ps[i]));
        if (!ch || VTOF(ch) != VT_CHAR || I32(ch, 0x3c4) <= 0 || waiting(i)) { E.moving[i] = 0; E.sent_valid[i] = 0; continue; }
        const NbeAction *a = &c->act[i];
        g_aim_deg[i] = a->aim_deg; g_aim_tick[i] = I32(sim, 0x10) + 1;   /* #31: Rey's mark cone (newbrawl_nov.c env_aim) */
        /* issue #19: a stunned brawler (the game's own 0xb38b54 refuses its moves and attacks; host-side gadgets would not ask)
         * sends nothing; a silenced one no super, gadget or hypercharge. A change of its status speed or stun state re-sends
         * its move (the mover times a path once, at the move). */
        int blk = superfix_status_blocked && superfix_status_blocked(ch), sil = superfix_status_silenced && superfix_status_silenced(ch);
        {   int key = blk ? -2 : superfix_status_speed ? superfix_status_speed(ch, 1000) : -1;
            if (key != E.st_key[i]) { if (E.sent_valid[i]) E.st_resend++; E.sent_valid[i] = 0; E.st_key[i] = key; } }
        if (blk) { E.st_blocked += a->fire != 0; E.pf[i].n = 0; continue; }
        NbeAction q;
        if (sil && (a->fire == 2 || a->fire == 3 || a->fire == 4)) { E.st_blocked++; q = *a; q.fire = 0; a = &q; }
        {   /* issue #19: taunted / feared: the move goes to (away from) the source, no attack (superfix_status_taunt) */
            int tx, ty;
            if (taunt_target(ch, &tx, &ty)) {
                q = *a; E.st_blocked += q.fire != 0; q.fire = 0; E.pf[i].n = 0; E.st_taunts++;
                q.move_dir = (int)lround(atan2(ty - I32(ch, 0x3c), tx - I32(ch, 0x38)) / (M_PI / 8)) & 15;
                if ((long)(tx - I32(ch, 0x38)) * (tx - I32(ch, 0x38)) + (long)(ty - I32(ch, 0x3c)) * (ty - I32(ch, 0x3c)) < 150L * 150) q.move_dir = -1;
                a = &q;
            }
        }
        if (guided_flying(sim, ch)) {   /* Peep flies: the joystick steers him, Nani stands */
            g_steer_dir1[i] = a->move_dir >= 0 && a->move_dir < 16 ? a->move_dir + 1 : 0;
            if (a->move_dir >= 0) { q = *a; q.move_dir = -1; a = &q; }
            if (g_guided_steps++ < 4) LOG("[env] player %d steers a guided projectile: joystick %d\n", i, g_steer_dir1[i] - 1);
        }
        if (client_intents(sim, i, ch, a)) continue;
        if (a->move_dir >= 0 && a->move_dir < 16) {
            double r = a->move_dir * M_PI / 8; int tx, ty, cx, cy, jf = g_joy_flag_override; client_pos(i, ch, &cx, &cy);
            /* R-T's split head: the client's flag is 1 & ~0xb31e20 (its canWalkOverWater: the data's, or a split head), 0 = the
             * raycast passes water */
            if (jf < 0 && superfix_split_water && superfix_split_water(ch)) g_joy_flag_override = 0;
            joy_target_at(sim, cx, cy, (float)cos(r), (float)sin(r), &tx, &ty);
            g_joy_flag_override = jf;
            int far = !E.sent_valid[i] || (long)(tx - E.sent_x[i]) * (tx - E.sent_x[i]) + (long)(ty - E.sent_y[i]) * (ty - E.sent_y[i]) > 225L * 225;
            if (far || E.last_dir[i] != a->move_dir) { apply_input(sim, i, 2, tx, ty, NULL); E.sent_valid[i] = 1; E.sent_x[i] = tx; E.sent_y[i] = ty; }
            E.moving[i] = 1; E.last_dir[i] = a->move_dir;
        } else if (E.moving[i]) {
            int cx, cy; client_pos(i, ch, &cx, &cy);
            apply_input(sim, i, 2, cx, cy, NULL);
            E.moving[i] = 0; E.last_dir[i] = -1; E.sent_valid[i] = 0;
        }
        if (a->fire == 3) gadget_input(sim, i, ch, a->aim_deg, a->super_dist);   /* diversity round */
        else if (a->fire == 4) hyper_input(sim, i, ch);                /* hypercharge round */
        else if (a->fire == 5) { if (superfix_nori_cast) superfix_nori_cast(sim, i, ch, a->aim_deg, a->super_dist); }   /* issue #113: Nori's held attack */
        else if (a->fire >= 200) skill_idx_input(sim, i, ch, a->fire - 200, a->aim_deg);   /* rl round (tests) */
        else if (a->fire >= 100) apply_input(sim, i, a->fire - 100, 1, 1, NULL);   /* rl round: raw input kind (tests) */
        if (a->fire == 1) fire_input(sim, i, ch, 0, a->aim_deg, 1);
        else if (a->fire == 2) { double dd = a->super_dist > 0 && a->super_dist <= 1 ? a->super_dist : 1; fire_input(sim, i, ch, 1, a->aim_deg, dd); }
    }
}
/* joystick update 0x863d88(screen, clientChar, posObj, map): keep the client's arguments (JOYTEST compares) */
static void my_joy_enter(uint64_t *ctx) { g_joy_args[0] = ctx[0]; g_joy_args[1] = ctx[1]; g_joy_args[2] = ctx[2]; g_joy_args[3] = ctx[3]; g_joy_calls++; }
typedef uint64_t (*fn_joy)(void *, void *, void *, int, float, float);
/* JOYTEST: for 16 directions at (x, y): the client's own 0x877448 on the client objects (pos temporarily moved) and the
 * port on the simulation character (temporarily moved). out: [native x, y, port x, y] x 16 */
static int joytest(void *sim, int x, int y, int32_t *out) {
    int n = 0; int np; void **ps = players(sim, &np); uint8_t *ch = np > 0 && ps[0] ? obj_by_id(sim, player_char_id(ps[0])) : NULL;
    uint8_t *pos = (uint8_t *)g_joy_args[2];
    for (int k = 0; k < 16; k++) {
        double r = k * M_PI / 8; float dx = (float)cos(r), dy = (float)sin(r);
        int nx = NIL, ny = NIL, px = NIL, py = NIL;
        if (pos) {
            int sx = I32(pos, 0x30), sy = I32(pos, 0x34); I32(pos, 0x30) = x; I32(pos, 0x34) = y;
            int w3 = 1 & ~CHAR_FLAG31E20(pos);
            uint64_t t = ((fn_joy)B(0x877448))((void *)g_joy_args[0], pos, (void *)g_joy_args[3], w3, dx, dy);
            nx = (int)(uint32_t)t; ny = (int)(t >> 32);
            I32(pos, 0x30) = sx; I32(pos, 0x34) = sy;
        }
        int qx = NIL, qy = NIL;
        if (ch) { int sx = I32(ch, 0x38), sy = I32(ch, 0x3c); I32(ch, 0x38) = x; I32(ch, 0x3c) = y; joy_target(sim, ch, dx, dy, &px, &py);
            g_joy_map_override = (void *)g_joy_args[3]; joy_target(sim, ch, dx, dy, &qx, &qy); g_joy_map_override = NULL;
            I32(ch, 0x38) = sx; I32(ch, 0x3c) = sy; }
        out[n++] = nx; out[n++] = ny; out[n++] = px; out[n++] = py; out[n++] = qx; out[n++] = qy;
    }
    if (pos && ch) LOG("[env] joytest flags: client pos object %d, sim char %d; client pos data %p sim data %p\n", CHAR_FLAG31E20(pos), CHAR_FLAG31E20(ch), PTR(pos, 0x10), PTR(ch, 0x10));
    LOG("[env] joytest at (%d,%d): client map %p (vt %s) sim map %p (vt %s), joy calls %ld\n", x, y, (void *)g_joy_args[3],
        g_joy_args[3] ? addr_desc(PTR(g_joy_args[3], 0)) : "-", PTR(sim, 0x68), addr_desc(PTR(PTR(sim, 0x68), 0)), g_joy_calls);
    return n;
}
/* AI dispatcher 0xb47084(char): env-controlled players and 'hold' bots skip the native AI */
static fn1 o_dispatch;
static uint64_t my_dispatch(void *ch) {
    if (E.sim && ch && I32(g_libg->base, 0x12eefb4) == 3) {
        int owner = I32(ch, 0x80);
        if (owner >= 0 && owner < 32) {
            if ((g_hold_mask >> owner) & 1) { if (U8(ch, 0x469) && I32(ch, 0x3c4) > 0) sf_stop(ch); return 0; }
            if (!((g_native_mask >> owner) & 1) && owner != local_index()) return 0;
        }
    }
    return o_dispatch(ch);
}

/* ------------------------------------------------------------------ soft reset (StartLoading re-injection) */
static uint8_t g_sl[4096]; static int g_sl_len, g_sl_seed_off = -1; static void *g_msgmgr;
static void sl_parse(void) {   /* NB68Clock.parseStartLoading: big-endian ints; seed after the modifier list */
    const uint8_t *u = g_sl; int n = g_sl_len;
#define BE(o) ((int32_t)((uint32_t)u[o] << 24 | (uint32_t)u[(o) + 1] << 16 | (uint32_t)u[(o) + 2] << 8 | u[(o) + 3]))
    g_sl_seed_off = -1;
    if (n < 28 || BE(12) != 0 || BE(16) != 0) { LOG("[env] StartLoading layout not parsed (roster %d list2 %d)\n", n >= 16 ? BE(12) : -1, n >= 20 ? BE(16) : -1); return; }
    int mc = BE(20); if (mc < 0 || mc > 64 || 24 + 4 * mc + 4 > n) return;
    g_sl_seed_off = 24 + 4 * mc;
    LOG("[env] StartLoading captured: %d bytes, players %d, index %d, %d modifiers, seed %d (offset %d)\n", n, BE(0), BE(4), mc, BE(g_sl_seed_off), g_sl_seed_off);
}
static void my_schedule_play(void *mgr, void *msg) {   /* startGame 0x963488: bl 0x816ff8(mgr, StartLoading) */
    if (msg && PTR(msg, 0) == (void *)B(0x120f808)) {
        uint8_t *bs = (uint8_t *)msg + 8; int n = I32(bs, 0x14) > I32(bs, 0x18) ? I32(bs, 0x14) : I32(bs, 0x18);
        uint8_t *data = PTR(bs, 0x30); if (!data) data = PTR(bs, 0x38);
        if (n > 0 && n <= (int)sizeof g_sl && data) { memcpy(g_sl, data, n); g_sl_len = n; g_msgmgr = mgr; sl_parse(); }
        else LOG("[env] StartLoading bytes not attached at schedule (len %d)\n", n);
    }
    ((void (*)(void *, void *))B(0x816ff8))(mgr, msg);
}
static void *g_hold_data, *g_hold_el0; static int g_hold_count, g_hold_on;
static int inject_reset(int seed) {
    if (!g_sl_len || !g_msgmgr) { LOG("[env] reset: no StartLoading captured\n"); return -1; }
    if (I32(g_libg->base, 0x12eefb4) != 3) { LOG("[env] reset: offline battle flag not set\n"); return -2; }
    uint8_t *L = B(0x12eefa0); void *d = PTR(L, 0); int n = I32(L, 0xc);
    if (!d || n < 1) { LOG("[env] reset: no local player setup in 0x12eefa0 (count %d)\n", n); return -3; }
    g_hold_data = d; g_hold_count = n; g_hold_el0 = PTR(d, 0); g_hold_on = 1; I32(L, 0xc) = 0;   /* keep it alive */
    uint8_t bytes[4096]; memcpy(bytes, g_sl, g_sl_len);
    if (g_sl_seed_off >= 0) { bytes[g_sl_seed_off] = seed >> 24; bytes[g_sl_seed_off + 1] = seed >> 16; bytes[g_sl_seed_off + 2] = seed >> 8; bytes[g_sl_seed_off + 3] = seed; }
    static uint64_t fac[8]; fac[0] = (uint64_t)B(0x120bb20); fac[1] = 0;
    void *m = ((void *(*)(void *, int))B(0xbc1628))(fac, 20559);
    if (!m) { fac[1] = 1; m = ((void *(*)(void *, int))B(0xbc1628))(fac, 20559); fac[1] = 0; }
    if (!m || PTR(m, 0) != (void *)B(0x120f808)) { I32(L, 0xc) = n; g_hold_on = 0; LOG("[env] reset: createMessage(20559) failed\n"); return -4; }
    void *buf = ((void *(*)(unsigned long))B(0x11a5050))(g_sl_len);
    memcpy(buf, bytes, g_sl_len);
    ((void (*)(void *, void *, int))B(0xcf9528))((uint8_t *)m + 8, buf, g_sl_len);
    ((void (*)(void *, void *))B(0x816ff8))(g_msgmgr, m);
    return 0;
}
void env_before_build(void) {   /* builder 0x9bb710 entry: restore the held setup list */
    E.t_build0 = tnow();
    if (!g_hold_on) return; g_hold_on = 0;
    uint8_t *L = B(0x12eefa0);
    if (PTR(L, 0) != g_hold_data) { LOG("[env] setup list moved\n"); return; }
    if (PTR(g_hold_data, 0) != g_hold_el0) PTR(g_hold_data, 0) = g_hold_el0;
    I32(L, 0xc) = g_hold_count;
}
static void my_setseed(void *sim, int seed) {   /* builder 0x9bb7c4: bl 0xc24a08(sim, seed) */
    if (E.have_reset) seed = E.reset_seed;
    ((void (*)(void *, int))B(0xc24a08))(sim, seed);
    E.seed_applied = I32(sim, 0x14);
}

/* ------------------------------------------------------------------ diversity round (2026-10-09): battle setup per RESET
 * Location: the builder 0x9bb710 takes the battle's LocationData from the global 0x12eefc0 (startGame 0x962af4 stores the
 * PLAY event's there; nothing else writes it in a battle): its GameModeVariation (+0x60), and the sim's tile map comes from
 * the location (sim+0x50, 0xc2e1e8) = its "Map" row (0xaeabd4). The client controller gets the location from the StartLoading
 * message instead (decode 0xbe6d3c: +0xe8 -> 0xc22d00(client, location) -> client+0xc8); a client-mode reset re-injects the
 * PLAY battle's message, so 0xc22d00 receives our location instead. Theme: LocationData+0x58 (LocationTheme, resolved by
 * 0xaea9d0): replaced for the battle, restored at the next RESET. Roster: offline.c my_player_ctor (per player index).
 * All requests are checked against the game's own tables; a rejected one falls back to the default (NbeResp.div_err). */
#define LOC_GLOBAL 0x12eefc0
int32_t g_div_char[NBE_MAXP], g_div_skin[NBE_MAXP], g_div_gadget[NBE_MAXP], g_div_star[NBE_MAXP];   /* offline.c my_player_ctor */
uint32_t g_div_hyper;   /* hypercharge round: RESET div.hyper_mask (offline.c my_player_ctor) */
static uint32_t g_div_team;
static void *g_div_map_loc;   /* RESET div.reserved[1]: a location (any mode) whose Map row the battle location uses instead (my_loc_map) */   /* RESET div.reserved[0]: bit i = player i joins player 0's team (env_after_build) */
static void *g_play_loc, *g_div_cl_loc; static uint8_t *g_theme_loc; static void *g_theme_orig; static int32_t g_div_err;
void *div_data(int id) {   /* LogicDataTables by global id (0xacc26c without its unchecked index): NULL unless the table has it */
    int type = id / 1000000, idx = id % 1000000;
    if (id <= 0 || type < 1 || type > 0x96) return NULL;
    void *tbl = *(void **)B(0x12f00d8 + 8 * type); if (!tbl) return NULL;
    void **vt = *(void ***)tbl; int n = ((int (*)(void *))vt[4])(tbl);
    if (idx >= n) return NULL;
    void *d = ((void *(*)(void *, int))vt[5])(tbl, idx);
    return d && I32(d, 0x20) == id ? d : NULL;
}
static int data_id(void *d) { return d ? I32(d, 0x20) : 0; }
static int loc_variation(void *loc) { void *v = loc ? PTR(loc, 0x60) : NULL; return v ? I32(v, 0x54) : -1; }   /* 0xaeabc8 */
static void div_reset(const NbeCmd *c) {   /* a RESET was accepted: set up the next build */
    uint8_t *G = B(LOC_GLOBAL);
    if (!g_play_loc) g_play_loc = PTR(G, 0);
    if (g_theme_loc) { PTR(g_theme_loc, 0x58) = g_theme_orig; g_theme_loc = NULL; }
    g_div_err = 0; void *loc = NULL;
    if (c->div.location) {
        loc = div_data(c->div.location);
        if (!loc || c->div.location / 1000000 != 15 || (loc_variation(loc) != loc_variation(g_play_loc) && !(loc_variation(g_play_loc) == VAR_SOLO && loc_variation(loc) == VAR_TRIO))) { g_div_err |= 1 << 30; loc = NULL; }
    }
    if (PTR(G, 0) != (loc ? loc : g_play_loc)) PTR(G, 0) = loc ? loc : g_play_loc;
    g_div_cl_loc = loc;
    if (c->div.theme) {
        void *th = div_data(c->div.theme), *own = g_play_loc ? PTR(g_play_loc, 0x58) : NULL;
        uint8_t *tgt = loc ? loc : g_play_loc;
        if (th && own && tgt && c->div.theme / 1000000 == data_id(own) / 1000000) { g_theme_loc = tgt; g_theme_orig = PTR(tgt, 0x58); PTR(tgt, 0x58) = th; }
        else g_div_err |= 1u << 31;
    }
    g_div_team = (uint32_t)c->div.reserved[0]; g_div_team_hi = c->div.team_hi;
    if (loc && loc_variation(loc) == VAR_TRIO) g_div_team |= 1u << 31;   /* Trio: teams are libg's; the flag turns on respawn and the team-based end */
    g_div_hyper = c->div.hyper_mask;   /* hypercharge round: offline.c my_player_ctor */
    g_div_map_loc = c->div.reserved[1] ? div_data(c->div.reserved[1]) : NULL;
    if (c->div.reserved[1] && (!g_div_map_loc || c->div.reserved[1] / 1000000 != 15)) { g_div_err |= 1 << 30; g_div_map_loc = NULL; }
    for (int i = 0; i < NBE_MAXP; i++) { g_div_char[i] = c->div.chr[i]; g_div_skin[i] = c->div.skin[i]; g_div_gadget[i] = c->div.gadget[i]; g_div_star[i] = c->div.star[i];
                                    g_div_gear[i][0] = c->div.gear[i][0]; g_div_gear[i][1] = c->div.gear[i][1]; }   /* gear round */
    static int nlog; if ((c->div.location || c->div.theme) && nlog++ < 20)
        LOG("[div] reset: location %d -> %p, theme %d (err %#x)\n", c->div.location, loc, c->div.theme, (unsigned)g_div_err);
}
void div_reject(int i) { if (i >= 0 && i < NBE_MAXP) g_div_err |= 1 << i; }
static void my_cl_location(uint64_t *ctx) {   /* 0xc22d00(client, location) onEnter: the client draws our location */
    if (g_div_cl_loc && ctx[1]) ctx[1] = (uint64_t)g_div_cl_loc;
}
static void my_loc_map(uint64_t *ctx) {   /* 0xaeabd4 LocationData::getMap(this) onEnter: the battle location reads the Map row of
                                             g_div_map_loc (game mode stays Showdown; sim and client both build the tiles from it) */
    if (g_div_map_loc && ctx[0] == (uint64_t)PTR(B(LOC_GLOBAL), 0)) ctx[0] = (uint64_t)g_div_map_loc;
}
static void div_publish(void *sim) {   /* RESET response: read the battle back from the game's objects */
    R->div_valid = 1; R->div_err = g_div_err; R->div_reserved[1] = R->div_reserved[2] = 0;
    void *loc = PTR(sim, 0x50); R->div_location = data_id(loc); R->div_theme = loc ? data_id(PTR(loc, 0x58)) : 0;
    void *cl = (!g_env_simonly && E.battle) ? PTR(E.battle, 0x28) : NULL; R->div_cl_location = cl ? data_id(PTR(cl, 0xc8)) : 0;
    R->div_variation = I32(sim, 0x104);
    R->div_reserved[0] = U8(sim, 0x134);   /* the builder's "cards" flag (global 0x12eefd4): 0 = player configs get no star power /
                                              gadget / overcharge cards (0xc27d64) */
    int np; void **ps = players(sim, &np); gadget_clear(); hyper_clear(); mech_reset(); gear_clear(); starfx_clear();
    for (int i = 0; i < NBE_MAXP; i++) {
        R->pl_char[i] = R->pl_skin[i] = 0;
        if (i >= np || !ps[i]) continue;
        void **lo = PTR(ps[i], 0x30); int li = I32(ps[i], 0x40); void **ld = lo && li >= 0 ? lo[li] : NULL;
        void *skin = PTR(ps[i], 0x1d8); if (!skin && ld) skin = ld[4];
        R->pl_char[i] = ld ? data_id(ld[0]) : 0; R->pl_skin[i] = data_id(skin);
        if (PTR(ps[i], 0x190)) R->div_reserved[1] |= 1 << i;
        gadget_reset_player(i, PTR(ps[i], 0x190));   /* gadget round: the player's accessory object (NULL = no gadget) */
        hyper_reset_player(i, ps[i]);                         /* hypercharge round */
        gear_reset_player(i, ((void *(*)(void *))B(0xc41460))(ps[i]));   /* gear round: the config the battle reads (player+0x348, else the loadout's) */
        starfx_reset_player(i, ((void *(*)(void *))B(0xc41460))(ps[i]));   /* star power round: the card in that config */
        { extern void newbrawl_reset_player(int, void *) __attribute__((weak)); if (newbrawl_reset_player) newbrawl_reset_player(i, ((void *(*)(void *))B(0xc41460))(ps[i])); }   /* Cosmo's / Vince's star powers */
        if (ld && ld[1] && PTR(ld[1], 0x08)) R->div_reserved[2] |= 1 << i;
    }
}

/* ------------------------------------------------------------------ the step loop */
static void tick1(void *sim, void *x2) { ((void (*)(void *, int, void *))B(0xc2ccd0))(sim, 1, x2); }
static void ep_clear_step(void) {
    memset(E.dealt, 0, sizeof E.dealt); memset(E.taken, 0, sizeof E.taken); memset(E.gasd, 0, sizeof E.gasd);
    memset(E.kills, 0, sizeof E.kills); memset(E.hits, 0, sizeof E.hits); memset(E.boxd, 0, sizeof E.boxd);
    memset(E.bombd, 0, sizeof E.bombd); memset(E.gast, 0, sizeof E.gast);
    int np; void **ps = E.sim ? players(E.sim, &np) : NULL; if (!ps) np = 0;
    for (int i = 0; i < NBE_MAXP; i++) E.cubes0[i] = i < np && ps[i] ? cubes_of(player_char_id(ps[i])) : 0;
}
static void hook_listener(void *sim);
static void hits_mark(void); void hits_dump(const char *why);
static long g_streams_freed; int g_free_snap_stream = 1;   /* --keep-snap-streams: 0 (keeps the game's per-tick leak, see my_deliver) */
static void apply_teams(void *sim);
void superfix_summon_area_clear(void) __attribute__((weak));   /* superfix.c */
void env_on_build(void *battle, void *sim) {   /* a new battle was built: forget the old one */
    g_lead_n = 0; g_lead_skip = 0;
    gadget_clear();   /* gadget round: the old battle's accessories are freed; its table must not reach the intro ticks */
    if (superfix_summon_area_clear) superfix_summon_area_clear();   /* issue #64: character ids restart in the new battle */
    g_ncj = 0;   /* a charge job left by an episode that ended mid-charge would end on a new battle's character of that id */
    { extern void superfix_cc_jester_clear(void) __attribute__((weak)); if (superfix_cc_jester_clear) superfix_cc_jester_clear(); }   /* Chester's super roll records (#113) */
    { extern void superfix_cc_crab_clear(void) __attribute__((weak)); if (superfix_cc_crab_clear) superfix_cc_crab_clear(); }   /* Clancy's tokens (#113) */
    { extern void newbrawl_clear(void) __attribute__((weak)); if (newbrawl_clear) newbrawl_clear(); }   /* Cosmo's orbits, Vince's moths (#31) */
    { extern void newbrawl_nov_clear(void) __attribute__((weak)); if (newbrawl_nov_clear) newbrawl_nov_clear(); }   /* Thunder Frogs, Rey, Ruby (#31) */
    int gen = E.gen + 1, hr = E.have_reset, seed = E.reset_seed, gas = E.gas_on, act = E.act_tick, sa = E.seed_applied, rr = E.reset_req;
    int ga_ok = E.gas_args_ok, a4 = E.ga4, a5 = E.ga5, a7 = E.ga7, s0 = E.gs0;
    NbeCmd cur = E.cur;
    memset(&E, 0, sizeof E);
    E.battle = battle; E.sim = sim; E.gen = gen; E.presnap_tick = -1; E.gas_on = gas; E.act_tick = act; E.seed_applied = sa;
    E.gas_args_ok = ga_ok; E.ga4 = a4; E.ga5 = a5; E.ga7 = a7; E.gs0 = s0;
    E.have_reset = hr; E.reset_seed = seed; E.cur = cur;
    for (int i = 0; i < NBE_MAXP; i++) E.last_dir[i] = -1;
    if (rr) { E.active = 1; E.intro = 1; E.started_tick = -1; }   /* the battle our reset asked for */
    if (gen <= 3 || gen % 100 == 0)
        LOG("[env] battle %d built (sim %p, seed requested %d, applied %d)%s, snapshot streams freed so far %ld\n", gen, sim, hr ? seed : -1, sa,
            (rr || g_env_simonly) ? "" : " [PLAY battle: waiting for RESET]", g_streams_freed);
    hook_listener(sim);
    memset(g_joy_args, 0, sizeof g_joy_args);   /* the old battle's client objects (the phone: JOY.frame = null on reset) */
}
static void fill_players(void *sim) {
    int np; void **ps = players(sim, &np);
    for (int i = 0; i < NBE_MAXP; i++) {
        NbePlayer *p = &R->pl[i]; memset(p, 0, sizeof *p);
        if (i >= np || !ps[i]) continue;
        uint8_t *c = obj_by_id(sim, player_char_id(ps[i]));
        p->present = 1; p->char_id = player_char_id(ps[i]);
        if (c && VTOF(c) == VT_CHAR) {
            p->hp = I32(c, 0x3c4); p->max_hp = I32(c, 0x3c8); p->alive = p->hp > 0; p->x = I32(c, 0x38); p->y = I32(c, 0x3c);
            p->ammo = s2_skill_word(c, 0, 0x18);
        }
        p->damage_dealt = E.dealt[i]; p->damage_taken = E.taken[i] + E.gasd[i]; p->gas_damage = E.gasd[i]; p->kills = E.kills[i];
        p->hits = E.hits[i]; p->box_damage = E.boxd[i]; p->bomb_damage = E.bombd[i];
        p->cubes_total = cubes_of(p->char_id); p->cubes = p->cubes_total - E.cubes0[i]; p->gas_ticks = E.gast[i]; p->in_gas = E.ingas[i];
        p->eliminated = E.elim[i]; p->elim_rank = E.erank[i]; p->elim_tick = E.etick[i]; p->elim_gas = E.egas[i];
        p->leaping = leaping(p->char_id); p->super_charge = I32(ps[i], 0x54); p->super_max = I32(ps[i], 0x58);
        if (waiting(i)) { p->hp = 0; p->alive = 1; p->reserved[3] = E.resp_at[i] > I32(sim, 0x10) ? E.resp_at[i] - I32(sim, 0x10) : 1; }   /* >= 1 until respawn_tick ran */   /* rl round: respawning */
        p->reserved[0] = I32(ps[i], 0x98); p->reserved[1] = I32(ps[i], 0x9c); p->reserved[2] = I32(ps[i], 12);   /* rl round: hypercharge charge / max, team */
    }
}
/* status round: NbeResp.st_*, a read of the brawlers as they stand after the step (nbenv_proto.h says what each means). It calls only
 * getters, so the simulation is the same with and without it. Call it after hyper_publish (it reads hyp_left / hyp_shield_pct). */
static int skill_shield(uint8_t *ch) {   /* the percent the damage root 0xb422d0 takes from libg's own shields (0xb42720..0xb427f4) */
    if (I32(ch, 0x4a4) > 0 && I32(ch, 0xb38) > 0) return I32(ch, 0xb38);   /* a timed one */
    uint8_t **sk = PTR(ch, 0x458); int n = I32(ch, 0x464);
    for (int k = 0; sk && k < n && k < 16; k++) if (sk[k] && I32(sk[k], 8) > 0) {   /* a running skill of BehaviorType Shield (7): Rosa's super */
        uint8_t *d = ((uint8_t *(*)(void *, int))B(0xb7adfc))(sk[k], 0); int v = d && I32(d, 0x1a8) == 7 ? ((int (*)(void *))B(0xb0dc5c))(d) : 0;
        if (v > 0) return v;
    }
    return 0;
}
static void status_publish(void *sim) {   /* every response */
    int np; void **ps = players(sim, &np); R->st_valid = 1;
    for (int i = 0; i < NBE_MAXP; i++) {
        R->st_flags[i] = R->st_shield[i] = R->st_left[i] = 0; R->st_speed[i] = 100;
        uint8_t *c = i < np && ps[i] && !waiting(i) ? obj_by_id(sim, player_char_id(ps[i])) : NULL;
        if (!c || VTOF(c) != VT_CHAR || I32(c, 0x3c4) <= 0) continue;
        int f = 0, base = base_speed(c), v = hyper_speed(i, ps[i], c), s;
        if (v <= 0) v = base;
        if (superfix_status_speed && (s = superfix_status_speed(c, v)) >= 0) v = s;   /* as rec_move */
        if (base > 0) R->st_speed[i] = (int)(100L * v / base);
        int a = skill_shield(c), h = R->hyp_left[i] > 0 ? R->hyp_shield_pct[i] : 0;
        if (I32(c, 0x954) > a) a = I32(c, 0x954);   /* the root takes the larger of the two */
        if (a > 100) a = 100;
        R->st_shield[i] = 100 - (100 - a) * (100 - h) / 100;
        if (superfix_status_blocked && superfix_status_blocked(c)) { f |= NBE_STF_STUN; R->st_left[i] = superfix_status_stun_left ? superfix_status_stun_left(c) : 1; }
        if (superfix_status_silenced && superfix_status_silenced(c)) f |= NBE_STF_SILENCE;
        if (R->st_speed[i] != 100) f |= R->st_speed[i] < 100 ? NBE_STF_SLOW : NBE_STF_FAST;
        if (R->st_shield[i] > 0) f |= NBE_STF_SHIELD;
        if (U8(c, 0x431) || R->st_shield[i] >= 100) f |= NBE_STF_IMMUNE;   /* +0x431: spawn protection */
        if (superfix_status_cc_immune && superfix_status_cc_immune(c)) f |= NBE_STF_CC_IMMUNE;
        if (superfix_status_feared && superfix_status_feared(c)) f |= NBE_STF_FEAR;
        R->st_flags[i] = f;
    }
}
/* ---------------- encoded observations (encode.c = state2.encode) */
typedef struct { int W, H; uint8_t *wall, *water, *bush, *tile; } EncMap;
typedef struct { int id, x, y; } PrevPos;
typedef struct { const int32_t *pl, *ch, *pj, *it; int npl, nch, npj, nit, tick; const int32_t (*cubes)[2]; int ncubes;
                 const int32_t (*jumps)[5]; int njumps; const PrevPos *prev; int nprev, prev_tick; int hyper[16], hmax[16];
                 int invis[16]; int attack[16]; } EncState;   /* issue #92: = encode.c */
void enc_map_build(EncMap *m, const int32_t *tiles, int W, int H);
int enc_encode(const EncMap *m, const EncState *s, int pidx, float *vec, float *grid);
static EncMap g_emap; static uint32_t g_emap_hash; static PrevPos g_prev[4096]; static int g_nprev, g_prev_tick = -1, g_prev_valid;
static int32_t g_maptmp[NBE_MAP_CAP];
static void enc_map_update(void *sim) {
    int wh[2]; uint32_t h = snap_map(sim, g_maptmp, NBE_MAP_CAP, wh);
    if (h != g_emap_hash) { enc_map_build(&g_emap, g_maptmp, wh[0], wh[1]); g_emap_hash = h; }
}
uint8_t *env_brawler(int i) {   /* starfx.c (sp3): player i's living brawler, or NULL */
    int np; void **ps = E.sim ? players(E.sim, &np) : NULL; if (!ps || i < 0 || i >= np || !ps[i]) return NULL;
    uint8_t *c = obj_by_id(E.sim, player_char_id(ps[i])); return c && VTOF(c) == VT_CHAR && I32(c, 0x3c4) > 0 ? c : NULL;
}
int env_char_owner(void *ch) { return E.sim && ch && VTOF(ch) == VT_CHAR ? brawler_owner(E.sim, ch) : -1; }   /* gear round: player index of a brawler, -1 */
/* bsrl-sim #31 (newbrawl_nov.c): player i (+0x54 its super charge, +0x58 full); the aim_deg its action sent this step (1) or
 * none; a hit of attacker atk on character c through the damage root as the charge landing's (zone_damage's for an attack's
 * hit): kind 0 = a main attack's (dmg power 1: x2, +10 % a cube; charges the super as the attack's hits), 1 = a super's (the
 * same scale, no super charge), 2 = dmg as it is, no charge (Ruby's percent hits); a heal of amt (power 1, x P11_SCALE) on c
 * by player pid through libg's heal (area_heal's call) */
void *env_player_ptr(int i) { int np; void **ps = E.sim ? players(E.sim, &np) : NULL; return ps && i >= 0 && i < np ? ps[i] : NULL; }
int env_aim(int i, double *deg) {
    if (!E.sim || i < 0 || i >= NBE_MAXP || g_aim_tick[i] <= 0 || I32(E.sim, 0x10) + 1 - g_aim_tick[i] > 4) return 0;
    *deg = g_aim_deg[i]; return 1;
}
void env_hit(uint8_t *atk, uint8_t *c, int dmg, int kind) {
    void *sim = E.sim;
    if (!sim || !atk || !c || VTOF(c) != VT_CHAR || I32(c, 0x3c4) <= 0 || dmg <= 0 || just_popped(c)) return;
    int owner = I32(atk, 0x80), np; void **ps = players(sim, &np); uint8_t *pl = owner >= 0 && owner < np ? ps[owner] : NULL;
    int d = kind == 2 ? dmg : jround(dmg * 2.0 * (1 + 0.10 * cubes_of(I32(atk, 8)))), hp0 = I32(c, 0x3c4), charge0 = pl ? I32(pl, 0x54) : 0;
    if (kind == 0) {   /* zone_damage's path: the root's kind 1 (main attack: UltiChargeMul) */
        int lvl0 = E.charge_level; E.in_own_call = 3; E.charge_level = 2;
        o_root(c, owner, d, d, 0, atk, NULL, 1, I32(c, 0x38), I32(c, 0x3c), NULL, 0, 1, 0, 1, 0, 0, 0);
        E.charge_level = lvl0;
        int pz = mech_pop(sim, c, hp0);
        E.in_own_call = 0; record_event(c, atk, pz ? hp0 + 1 : hp0, pz ? 1 : I32(c, 0x3c4));
        return;
    }
    E.in_own_call = 3;   /* the charge landing's path: hypercharge, statuses, respawn protection, knock-outs, the event */
    my_root(c, owner, d, d, 0, atk, NULL, 1, I32(c, 0x38), I32(c, 0x3c), NULL, 0, 0, 0, 1, 0, 0, 0);
    E.in_own_call = 0;
    if (pl) I32(pl, 0x54) = charge0;
}
void env_heal(uint8_t *c, int pid, int amt) {
    if (!c || VTOF(c) != VT_CHAR || I32(c, 0x3c4) <= 0 || amt <= 0) return;
    E.heal_level = P11_SCALE;
    ((void (*)(void *, int, int, int, void *, int, int, int, long, long))B(0xb41554))(c, pid, amt * P11_SCALE, 1, NULL, 1, 0, 0, 0, 0);
    E.heal_level = 0;
}
#define WALL_NEAR 300   /* [?] Kick, Push's "near walls": a wall tile within one tile (300 units) of Ollie's centre */
int env_wall_near(int x, int y) {   /* round sp5 (starfx.c Kick, Push): a wall tile overlaps the square WALL_NEAR around (x, y) */
    void *sim = E.sim; static void *last_sim; static int last_tick = -1;
    if (!sim) return 0;
    if (sim != last_sim || I32(sim, 0x10) != last_tick) { enc_map_update(sim); last_sim = sim; last_tick = I32(sim, 0x10); }
    if (!g_emap.wall) return 0;
    for (int ty = (y - WALL_NEAR) / 300; ty <= (y + WALL_NEAR) / 300; ty++)
        for (int tx = (x - WALL_NEAR) / 300; tx <= (x + WALL_NEAR) / 300; tx++)
            if (tx >= 0 && ty >= 0 && tx < g_emap.W && ty < g_emap.H && g_emap.wall[ty * g_emap.W + tx]) return 1;
    return 0;
}
static int bush_at(void *sim, int x, int y) {   /* gear round: a bush tile (300 units) at world (x, y) on the live map */
    static void *last_sim; static int last_tick = -1;
    if (!sim) return 0;
    if (sim != last_sim || I32(sim, 0x10) != last_tick) { enc_map_update(sim); last_sim = sim; last_tick = I32(sim, 0x10); }   /* once per tick */
    int tx = x / 300, ty = y / 300;
    return g_emap.bush && x >= 0 && y >= 0 && tx < g_emap.W && ty < g_emap.H && g_emap.bush[ty * g_emap.W + tx];
}
int env_ground(void *sim, int x, int y) {   /* gadget round (issue #46, Juju): 1 bush, 2 water, 0 other ground at world (x, y) */
    if (bush_at(sim, x, y)) return 1;
    int tx = x / 300, ty = y / 300;
    return g_emap.water && x >= 0 && y >= 0 && tx < g_emap.W && ty < g_emap.H && g_emap.water[ty * g_emap.W + tx] ? 2 : 0;
}
/* Sim-only mode has no client, so state2's 'client' flags (presence in the client's object list = what the viewer sees;
 * the encoder's enemy 'visible' feature r[19]) would all be -1 (= not visible: bc3p then ranked 6.84 on the PC vs 5.85 on
 * the phone). Emulation fitted to the phone (T6, runs/t6/_vis_fit.py: 10,632 enemy rows of 7 phone episodes, 98.7 %
 * agreement, open ground 99.4 %, bushes 95.8 %; all-invisible: 89.7 %): camera centre = the local brawler with x clamped
 * to [3000, W*300-3000]; in view iff |dx| < 4500 and -3500 < dy < 2900 (dy = y - camera y; the view reaches further up
 * than down); an enemy brawler on a bush tile is hidden beyond 900 units from the local brawler. Client positions stay
 * NIL. Client mode uses the real client's object list. --vis-model 0: off (all -1). */
int g_vis_model = 1;
int g_item_guard = 1;
int g_weak_skip = 1;   /* client mode: the 0xdc1f64 weak-lock skip patch (--no-weak-skip: off) */
/* issue #92: per player index, its brawler's main attack is running (the weapon skill instance, +8 > 0: its ActiveTime,
 * the attack animation: 150 ms for a one-volley shot, 650 Colt, 950 Pam). The real client draws a brawler that attacks
 * from a bush for that long; set every step by invis_update */
static int g_attack[16];
static void emulate_client_flags(void *sim, int32_t *a) {
    int npl = a[3], nch = a[4], npj = a[5], nit = a[6]; int32_t *ch = a + 8 + npl * 8, *pj = ch + nch * 23, *it = pj + npj * 18;
    int li = local_index(); const int32_t *me = NULL;
    /* diversity round: the local brawler = the character whose id is the local player's character id (players rows:
     * [2] characterId, [3] controlledId); a summon of the local player is not "me" */
    int my_id = li >= 0 && li < npl ? (a[8 + li * 8 + 3] && a[8 + li * 8 + 3] != NIL ? a[8 + li * 8 + 3] : a[8 + li * 8 + 2]) : NIL;
    for (int k = 0; k < nch; k++) { const int32_t *r = ch + k * 23; if (r[0] == my_id && r[18] == 0 && r[1] != 16000120) { me = r; break; } }
    enc_map_update(sim);
    int W = g_emap.W, Hh = g_emap.H;
    double mx = me ? me[3] : 0, my = me ? me[4] : 0, cx = mx, cy = my;
    if (cx < 3000) cx = 3000; if (cx > W * 300 - 3000) cx = W * 300 - 3000;
    #define INVIEW(x, y) (me && fabs((x) - cx) < 4500 && ((y) - cy) > -3500 && ((y) - cy) < 2900)
    for (int k = 0; k < nch; k++) {
        int32_t *r = ch + k * 23; int v = INVIEW(r[3], r[4]);
        if (v && r[2] >= 0 && r[2] != li && r[18] == 0 && r[1] != 16000120) {   /* enemy brawler (or its summon): bush hiding */
            int tx = r[3] / 300, ty = r[4] / 300; if (tx >= W) tx = W - 1; if (ty >= Hh) ty = Hh - 1;
            if (tx >= 0 && ty >= 0 && g_emap.bush && g_emap.bush[ty * W + tx] && hypot(r[3] - mx, r[4] - my) > 900 &&
                !(r[2] < 16 && g_attack[r[2]]) &&                           /* issue #92: attacking from the bush reveals */
                !(gadget_vision && gadget_vision(li, r[3], r[4]))) v = 0;   /* gadget round: Tara's / Buzz's vision */
        }
        if (me == r) v = 1;
        r[19] = v;
    }
    for (int k = 0; k < npj; k++) { int32_t *r = pj + k * 18; r[14] = INVIEW(r[3], r[4]); }
    for (int k = 0; k < nit; k++) { int32_t *r = it + k * 12; r[8] = INVIEW(r[3], r[4]); }
    #undef INVIEW
}
/* issue #19: how far an invisible brawler is seen from (0 = not invisible), per player index, for the encoder. The status
 * aggregate char +0x97c (superfix_status.c: 1 normal / 2 attacks_dont_reveal, 3 full) and Leon's super (a skill with
 * BehaviorType Invisibility, SkillData +0x1a8 == 3, while its instance runs, +8 > 0; BreakInvisibilityOnAttack: an attack
 * of his (weapon instance running) ends it until the super is over; not for a super cast hypercharged, the latch +0x31 that
 * 0xb82d34 sets: "Leon stays invisible while attacking his enemies", TID_LEON_OVERCHARGE_DESC; NinjaUlti has no Overcharged
 * column and the card is overcharge_default, so no libg code carries it). */
#define INVIS_SEE 1200          /* NinjaUlti SeeInvisibilityDistance; the status rows name no distance */
#define INVIS_FULL (1 << 28)    /* "full": not seen at any distance */
static int g_inv_broken[NBE_MAXP];
static int invis_reach(uint8_t *ch, int pi) {
    int lvl = I32(ch, 0x97c), skill = 0, inv_oc = 0;   /* inv_oc: the super was cast hypercharged (skill instance +0x31 latch) */
    uint8_t **sk = PTR(ch, 0x458); int n = I32(ch, 0x464);
    for (int k = 1; sk && k < n && k < 4; k++) if (sk[k] && I32(sk[k], 8) > 0) {
        uint8_t *d = ((uint8_t *(*)(void *, int))B(0xb7adfc))(sk[k], 0);
        if (d && I32(d, 0x1a8) == 3) { skill = 1; inv_oc |= U8(sk[k], 0x31) & 1; }
    }
    if (!skill) g_inv_broken[pi] = 0;
    else if (sk && n > 0 && sk[0] && I32(sk[0], 8) > 0 && !inv_oc) g_inv_broken[pi] = 1;
    if (skill && g_inv_broken[pi]) skill = 0;
    return lvl >= 3 ? INVIS_FULL : (lvl > 0 || skill) ? INVIS_SEE : 0;
}
static int g_invis[16];
int env_invis(int i) { return i >= 0 && i < 16 && g_invis[i] > 0; }   /* starfx.c (sp3): Leon's Smoke Trails / Invisiheal */
/* every step, observation or not, so that an attack between two observed steps still ends Leon's invisibility */
static void invis_update(void *sim) {
    memset(g_invis, 0, sizeof g_invis); memset(g_attack, 0, sizeof g_attack);
    int np; void **ps = players(sim, &np);
    for (int i = 0; i < np && i < 16 && i < NBE_MAXP; i++) if (ps[i]) { uint8_t *ch = obj_by_id(sim, player_char_id(ps[i]));
        if (ch && VTOF(ch) == VT_CHAR && I32(ch, 0x3c4) > 0) { g_invis[i] = invis_reach(ch, i);
            uint8_t **sk = PTR(ch, 0x458); g_attack[i] = sk && I32(ch, 0x464) > 0 && sk[0] && I32(sk[0], 8) > 0; }   /* issue #92 */
        else g_inv_broken[i] = 0; }
}
static void write_obs(void *sim, uint32_t mask) {
    enc_map_update(sim);
    const int32_t *a = ST; EncState s; memset(&s, 0, sizeof s);
    s.tick = a[2]; s.npl = a[3]; s.nch = a[4]; s.npj = a[5]; s.nit = a[6];
    s.pl = a + 8; s.ch = s.pl + s.npl * 8; s.pj = s.ch + s.nch * 23; s.it = s.pj + s.npj * 18;
    s.cubes = (const int32_t (*)[2])R->cubes; s.ncubes = R->ncubes; s.jumps = (const int32_t (*)[5])R->jumps; s.njumps = R->njumps;
    if (g_prev_valid) { s.prev = g_prev; s.nprev = g_nprev; s.prev_tick = g_prev_tick; }
    { int np; void **ps = players(sim, &np); for (int i = 0; i < np && i < 16; i++) if (ps[i]) { s.hyper[i] = I32(ps[i], 0x98); s.hmax[i] = I32(ps[i], 0x9c); } }   /* rl round */
    memcpy(s.invis, g_invis, sizeof s.invis);   /* issue #19 (invis_update) */
    memcpy(s.attack, g_attack, sizeof s.attack);   /* issue #92 */
    int written = 0;
    for (int p = 0; p < NBE_MAXP; p++) if ((mask >> p) & 1) {
        float *v = OBSB + p * (NBE_OBS_VEC + NBE_OBS_GRID);
        if (enc_encode(&g_emap, &s, p, v, v + NBE_OBS_VEC)) written |= 1 << p;
    }
    R->obs_written = written;
}
static void remember_prev(void) {   /* the next step's velocities come from this dump (state2.StateView prev) */
    const int32_t *a = ST; int npl = a[3], nch = a[4]; const int32_t *ch = a + 8 + npl * 8;
    g_nprev = nch < 4096 ? nch : 4096;
    for (int k = 0; k < g_nprev; k++) { g_prev[k].id = ch[k * 23]; g_prev[k].x = ch[k * 23 + 3]; g_prev[k].y = ch[k * 23 + 4]; }
    g_prev_tick = a[2]; g_prev_valid = 1;
}
static int g_publish_defer;
static volatile int g_cl_capstep;   /* expertbot round: the deferred client step captures pixels -> env_on_swap writes reserved[6] */
static void publish(void *sim, uint32_t seq, int status, const char *err) {
    double t0 = tnow();
    R->seq = seq; R->status = status; snprintf(R->err, sizeof R->err, "%s", err ? err : "");
    R->tick = I32(sim, 0x10); R->done = U8(sim, 0xa1) || U8(sim, 0x121) || U8(sim, 0xa3);
    R->result = E.battle && PTR(E.battle, 0x28) ? I32(PTR(E.battle, 0x28), 0x11c) : -1;
    R->local_index = local_index(); R->generation = E.gen; R->alive = E.alive ? E.alive : E.total; R->winner = E.end_req ? E.winner : -1;
    int li = R->local_index; R->local_rank = li >= 0 && li < NBE_MAXP && E.elim[li] ? E.erank[li] : (E.end_req ? E.local_rank : 0);
    void *cl = E.battle ? PTR(E.battle, 0x28) : NULL, *mode = cl ? PTR(cl, 0x28) : NULL;
    R->hud_left = -1; (void)mode;
    R->reserved[5] = g_lead_n; { extern int g_swaps_count(void); if (!(g_publish_defer && g_cl_capstep)) R->reserved[6] = g_swaps_count() - 1; }   /* expertbot round: eglSwapBuffers count (aligns nbgl ID-buffer dumps) instead of g_lead_skip */ R->seed_applied = E.seed_applied; R->reserved[0] = E.gas_latched; R->reserved[1] = E.gas_phase; R->reserved[2] = E.gas_j; { void *cb = E.battle ? PTR(E.battle, 0x28) : NULL; R->reserved[3] = (!g_env_simonly && cb) ? I32(cb, 0x4c) : -1; } R->seed_plus1 = I32(B(0x12f40c0), 0) && (uint64_t)(*(int64_t *)B(0x12f40c0) - *(int64_t *)B(0x12f40b8)) > 15;
    R->steps_in_frame = E.steps_in_frame; R->frame = E.frame;
    fill_players(sim);
    if (E.cur.type == NBE_CMD_RESET) div_publish(sim);   /* diversity round (before gadget_publish: it sets up the gadgets) */
    gadget_ready_refresh(sim); gadget_publish(R, I32(sim, 0x10));   /* gadget round (readiness on this response's state) */
    { int np; void **ps = players(sim, &np); hyper_publish(R, ps, np); }   /* hypercharge round */
    gear_publish(R);                                                        /* gear round */
    starfx_publish(R);                                                      /* star power round */
    status_publish(sim);                                                    /* status round */
    R->njumps = 0; for (int i = 0; i < E.njobs && i < NBE_MAXP; i++) { int *j = R->jumps[R->njumps++]; j[0] = E.jobs[i].id; j[1] = E.jobs[i].t; j[2] = E.jobs[i].T; j[3] = E.jobs[i].x1; j[4] = E.jobs[i].y1; }
    R->ncubes = 0; for (int i = 0; i < E.ncube && i < NBE_MAXP; i++) { R->cubes[R->ncubes][0] = E.cube_id[i]; R->cubes[R->ncubes++][1] = E.cube_n[i]; }
    R->cam_valid = 0;
    { void *scr = E.battle ? PTR(E.battle, 0x10) : NULL; if (scr) { R->cam_valid = 1; R->cam_x = *(float *)((uint8_t *)scr + 0xbf8); R->cam_y = *(float *)((uint8_t *)scr + 0xbfc); } }
    { float zf = g_cam_zoom_arg; memcpy(&R->reserved[7], &zf, 4); }   /* expertbot round: camera zoom argument */
    { extern int g_dbg_tick; g_dbg_tick = I32(sim, 0x10); }
    {   /* expertbot round: the world camera matrix of the frame drawn since the last response (gl_client.c capture) */
        extern volatile float g_cam_mat[16]; extern volatile int g_cam_mat_seq, g_cam_mat_n;
        for (int tries = 0; tries < 100; tries++) {
            int s0 = __atomic_load_n(&g_cam_mat_seq, __ATOMIC_ACQUIRE); if (s0 & 1) continue;
            for (int k = 0; k < 16; k++) R->cam_mat[k] = g_cam_mat[k];
            if (__atomic_load_n(&g_cam_mat_seq, __ATOMIC_ACQUIRE) == s0) { R->cam_mat_seq = s0 / 2; break; }
        }
        R->cam_mat_n = g_cam_mat_n; g_cam_mat_n = 0;
    }
    if (getenv("NBHOST_CAMDBG")) {   /* expertbot round: dump the screen object's floats around the camera anchor */
        void *scr = E.battle ? PTR(E.battle, 0x10) : NULL;
        if (scr) { const float *f = (const float *)((uint8_t *)scr + 0xbc0); char buf[1024]; int n = snprintf(buf, sizeof buf, "[camdbg] tick %d zoomarg %.5f scr", I32(sim, 0x10), g_cam_zoom_arg);
            for (int k = 0; k < 40 && n < (int)sizeof buf - 24; k++) n += snprintf(buf + n, sizeof buf - n, " %+.5g", f[k]);
            LOG("%s\n", buf); }
    }
    invis_update(sim);
    R->state_ints = 0; R->obs_written = 0;
    if (E.cur_flags & (NBE_F_STATE | NBE_F_OBS)) {
        void *cm = client_mgr();
        int k = snap2(sim, ST, NBE_STATE_CAP, cm); R->state_ints = k > 0 ? k : 0; if (k < 0) R->status = k * 100;
        if (k > 0 && !cm && g_vis_model) emulate_client_flags(sim, ST);
        if (k > 0) {
            if (E.cur.type == NBE_CMD_RESET) g_prev_valid = 0;   /* the reset observation has no previous view */
            if (E.cur_flags & NBE_F_OBS) write_obs(sim, E.cur.obs_mask);
            remember_prev();
            if (!(E.cur_flags & NBE_F_STATE)) R->state_ints = 0;
        }
    }
    R->map_written = 0;
    if ((E.cur_flags & NBE_F_MAP) || E.cur.type == NBE_CMD_RESET) { int wh[2]; R->map_hash = snap_map(sim, MAPB, NBE_MAP_CAP, wh); R->map_w = wh[0]; R->map_h = wh[1]; R->map_written = 1; }
    R->rec_n = (E.cur_flags & NBE_F_REC) ? g_rec_n : 0; R->rec_lost = g_rec_lost;
    R->us_state = (int)((tnow() - t0) * 1e6);
    R->us_step = (int)((tnow() - E.t_step0) * 1e6);
    if (!g_publish_defer) { __atomic_store_n(&H->resp_seq, seq, __ATOMIC_RELEASE); bell_ring(); }
    ep_clear_step(); g_rec_n = 0; g_rec_lost = 0;
}
static int wait_cmd(void) {   /* -> 1 when a new command is in CMD */
    double t0 = tnow(); long spins = 0;
    if (g_cmd_fd >= 0) {   /* bell pipes (--cmd-fd/--resp-fd): spin briefly (--bell-spin-us, default 200), then block until
                            * Python rings instead of spinning on */
        for (;;) {
            uint32_t s = __atomic_load_n(&H->cmd_seq, __ATOMIC_ACQUIRE);
            if (s != g_served) { R->us_wait = (int)((tnow() - t0) * 1e6); return 1; }
            { int sp = CMD->reserved[3] > 0 ? CMD->reserved[3] : g_bell_spin_us;   /* the last command says how long to spin */
              if ((tnow() - t0) * 1e6 < sp) { sched_yield(); continue; } }
            struct pollfd p = {g_cmd_fd, POLLIN, 0};
            int r = poll(&p, 1, 200);
            if (r > 0) { char b[256]; if (read(g_cmd_fd, b, sizeof b) == 0) { LOG("[env] command pipe closed: exiting\n"); _exit(3); } }
            else if (r == 0 && getppid() == 1) { LOG("[env] parent died: exiting\n"); _exit(3); }
        }
    }
    for (;;) {
        uint32_t s = __atomic_load_n(&H->cmd_seq, __ATOMIC_ACQUIRE);
        if (s != g_served) { R->us_wait = (int)((tnow() - t0) * 1e6); return 1; }
        if (++spins < 2000) { sched_yield(); continue; }
        struct timespec ts = {0, 100000}; nanosleep(&ts, NULL);
        if ((spins & 1023) == 0 && getppid() == 1) { LOG("[env] parent died: exiting\n"); _exit(3); }
    }
}
static void (*o_ticks)(void *, int, void *);
/* ======================= client mode (--env-client): the real battle with its client, renderer and the phone's clock
 * One step per client frame (the phone's lockstep frame). Frame f: [frame start hook: root dt := expected ticks x 50 ms]
 * -> the game waits for the render of frame f-1 -> BattleMode::update -> my_ticks: wait for the command, apply the
 * inputs, run the ticks, arm the capture -> the client update runs AFTER the ticks in round(dt*60) 1/60-s substeps
 * (0x9c32a4) -> BattleScreen update (camera: one 1/60 update per 1/60 s of game time) -> draw -> render job f.
 * Frame f+1 start hook: the state part of the response (snap2 after the client update, like the agent's state2());
 * the swap of render job f (render thread): GPU capture. The response is released when both are done. */
int g_intro_tpf = 3;   /* client mode: intro ticks per frame. The phone harness skips the intro at "speed 8" = 8 x 20 ticks/s at
                        * ~60 frames/s = ~2.7 ticks per frame; measured against the phone's frames (runs/opt/frames_tpf*): 3 is
                        * the closest (first 10 steps |diff| 1.4/255 vs 5.5 at 4, 10.7 at 8, 13.7 at 25). --intro-tpf N */
#define INTRO_TICKS_PER_FRAME g_intro_tpf
static long g_frames_undrawn;   /* --intro-render / --loading-render: frames not drawn so far */
static long g_load_frames;      /* frames of reset loading so far (counted when the no-draw patch is on) */
static int intro_skip(void); extern int g_intro_render, g_loading_render; static volatile int g_no_draw;
static int g_swapn, g_trace = 0; int g_trace_n;
static int g_cl_parts, g_cl_cap; static uint32_t g_cl_seq;
static volatile int g_cl_cap_frame = -1;              /* the frame whose swap is captured */
static volatile int g_fifo[64]; static volatile unsigned g_fifo_w, g_fifo_r; static long g_fifo_bad;
static void submit_hook(uint64_t *ctx) {   /* 0xe82924: the frame root enqueues this frame's render job (main thread) */
    (void)ctx; g_fifo[g_fifo_w % 64] = E.frame; __atomic_store_n(&g_fifo_w, g_fifo_w + 1, __ATOMIC_RELEASE);
}
static double g_frame_dt = -1;            /* game time of the current frame (s); -1 = native clock */
static int g_last_ticks = 4, g_cl_ticks_this_frame;
static int g_cl_pending;                  /* a step ended in the previous frame: publish its state at this frame's start */
static void cl_release(void) { if (__atomic_sub_fetch(&g_cl_parts, 1, __ATOMIC_ACQ_REL) == 0) { __atomic_store_n(&H->resp_seq, g_cl_seq, __ATOMIC_RELEASE); bell_ring(); } }
static void cl_step_done(uint32_t seq, int pixels) {   /* end of a step's ticks (main thread, frame f) */
    g_cl_seq = seq; g_cl_pending = 1;
    __atomic_store_n(&g_cl_parts, pixels ? 2 : 1, __ATOMIC_RELEASE);
    g_cl_capstep = pixels;
    if (pixels) { g_cl_cap_frame = E.frame; __atomic_store_n(&g_cl_cap, 1, __ATOMIC_RELEASE); }
}
static void env_frame_ticks(void *sim, void *x2) {
    g_cl_ticks_this_frame = 0;
    if (E.reset_req) return;
    if (!E.active) {   /* the PLAY battle: serve commands until a RESET arrives */
        H->status = NBE_ST_READY;
        for (;;) {
            wait_cmd(); uint32_t seq = __atomic_load_n(&H->cmd_seq, __ATOMIC_ACQUIRE); NbeCmd c = *CMD; g_served = seq;
            if (c.type == NBE_CMD_QUIT) _exit(0);
            if (c.type == NBE_CMD_RESET) { hits_mark(); g_hold_mask = c.hold_mask; g_native_mask = c.native_mask; lead_set(&c); div_reset(&c);
                E.cur = c; E.reset_req = 1; E.have_reset = 1; E.reset_seed = c.seed & 0x7fffffff;
                E.act_tick = c.act_tick > 0 ? c.act_tick : 200; E.gas_on = c.gas; E.t_step0 = tnow(); return; }
            E.cur = c; E.cur_flags = 0; publish(sim, seq, c.type == NBE_CMD_PING ? 0 : -1, c.type == NBE_CMD_PING ? NULL : "no episode: send RESET first");
        }
    }
    int tick = I32(sim, 0x10);
    if (g_intro_render >= 0 || !g_loading_render) g_no_draw = intro_skip();   /* this frame runs the battle: not a loading frame */
    if (E.intro) {
        if (!E.t_tick1) { E.t_tick1 = tnow(); static int nl; if (nl++ < 3) { prof_dump("client reset: build end -> first intro tick (loading)"); prof_begin(); } }
        if (tick < E.act_tick) { int n = E.act_tick - tick; if (n > INTRO_TICKS_PER_FRAME) n = INTRO_TICKS_PER_FRAME;
            for (int i = 0; i < n; i++) tick1(sim, x2); g_cl_ticks_this_frame = n; return; }
        /* the reset observation: an empty 1-tick step */
        { extern int g_memstat; static int nmem; if (g_memstat && ++nmem % 20 == 0) { char lb[64]; snprintf(lb, sizeof lb, "client reset %d", nmem);
            extern void heap_memstat_dump(const char *), jni_stats_log(void); heap_memstat_dump(lb); jni_stats_log(); struct mallinfo2 mi = mallinfo2();
            LOG("[memstat] glibc arena %zu MB in use %zu MB free %zu MB mmap %zu MB\n", mi.arena >> 20, mi.uordblks >> 20, mi.fordblks >> 20, mi.hblkhd >> 20); } }
        { static int nres; double t = tnow(); if (nres < 3) prof_dump("client reset: first intro tick -> intro end (intro)");
          if (++nres <= 5 || nres % 50 == 0)
            LOG("[env] client reset %d: cmd->inject %.0f ms, inject->build %.0f ms, build->first intro tick %.0f ms, intro %.0f ms (frame %d, undrawn so far %ld, loading frames so far %ld)\n", nres,
                (E.t_inject - E.t_step0) * 1e3, (E.t_build1 - E.t_inject) * 1e3, (E.t_tick1 - E.t_build1) * 1e3, (t - E.t_tick1) * 1e3, E.frame, g_frames_undrawn, g_load_frames); }
        E.intro = 0; E.cur_flags = E.cur.flags | NBE_F_MAP; ep_clear_step(); E.step_start = tick; gas_latch_reset(tick); g_rec_n = 0; g_rec_lost = 0;
        for (int i = 0; i < NBE_MAXP; i++) { E.moving[i] = 0; E.last_dir[i] = -1; E.sent_valid[i] = 0; }
        tick1(sim, x2); g_cl_ticks_this_frame = 1;
        cl_step_done(g_served, (E.cur_flags & NBE_F_PIXELS) != 0);
        return;
    }
    H->status = NBE_ST_RUNNING;
    if (__atomic_load_n(&g_cl_cap, __ATOMIC_ACQUIRE) == 1) {   /* render job f-1 (already submitted) is presented by the render
        thread independently; wait for its swap (the game's own frame wait is not tied to it) */
        double t0 = tnow();
        while (__atomic_load_n(&g_cl_cap, __ATOMIC_ACQUIRE) == 1 && tnow() - t0 < 3.0) { struct timespec ts = {0, 50000}; nanosleep(&ts, NULL); }
        if (__atomic_exchange_n(&g_cl_cap, 0, __ATOMIC_ACQ_REL) == 1) { R->pix_bytes = 0; LOG("[env] no swap within 3 s for the captured frame: pixels missing\n"); cl_release(); }
    }
    for (;;) {
        wait_cmd(); uint32_t seq = __atomic_load_n(&H->cmd_seq, __ATOMIC_ACQUIRE); NbeCmd c = *CMD; g_served = seq;
        g_hold_mask = c.hold_mask; g_native_mask = c.native_mask; lead_set(&c);
        if (c.type == NBE_CMD_QUIT) { hits_dump("quit"); LOG("[env] QUIT\n"); _exit(0); }
        if (c.type == NBE_CMD_PING) { E.cur = c; E.cur_flags = c.flags; publish(sim, seq, 0, NULL); continue; }
        if (c.type == NBE_CMD_SETUP) { g_setup = c; g_setup_pending = 1; E.cur = c; E.cur_flags = 0; publish(sim, seq, 0, NULL); continue; }
        if (c.type == NBE_CMD_RESET) {
            div_reset(&c);
            E.cur = c; E.reset_req = 1; E.have_reset = 1; E.reset_seed = c.seed & 0x7fffffff; E.act_tick = c.act_tick > 0 ? c.act_tick : 200;
            E.gas_on = c.gas; E.t_step0 = tnow(); return;
        }
        if (c.type == NBE_CMD_STEP) {
            if (U8(sim, 0xa1) || U8(sim, 0x121) || U8(sim, 0xa3)) { E.cur = c; E.cur_flags = c.flags; publish(sim, seq, -2, "episode done: RESET"); continue; }
            E.cur = c; E.cur_flags = c.flags; E.t_step0 = tnow(); g_ctl_mask = c.ctl_mask; E.step_start = tick; gas_latch_step(tick, c.gas);
            int n = c.ticks > 0 && c.ticks <= 400 ? (int)c.ticks : 4; g_last_ticks = n;
            apply_actions(sim, &c);
            for (int i = 0; i < n; i++) tick1(sim, x2);
            g_cl_ticks_this_frame = n; E.steps_in_frame = 1;
            { static int ncs; if (++ncs == 20) prof_begin(); else if (ncs == 150) prof_dump("client mode: 130 steps"); }
            if (g_trace > 0) LOG("[trace] step done in frame %d (swaps so far %d)\n", E.frame, g_swapn);
            cl_step_done(seq, (c.flags & NBE_F_PIXELS) != 0);
            return;
        }
        E.cur = c; publish(sim, seq, -9, "unknown command");
    }
}
/* render thread: eglSwapBuffers of the frame about to be presented (render job f when the capture is armed) */
extern int nb_gl_capture(void *dst, int w, int h), nb_gl_capture_obs(void *dst, int w, int h);
static long g_captures; static double g_cap_us;
void env_on_swap(void) {
    g_swapn++;
    int fr = -1;
    if (g_fifo_r != __atomic_load_n(&g_fifo_w, __ATOMIC_ACQUIRE)) { fr = g_fifo[g_fifo_r % 64]; g_fifo_r++; }
    if (g_trace > 0 && E.active && !E.intro) { g_trace--; LOG("[trace] swap %d of frame %d at main frame %d cap %d\n", g_swapn, fr, E.frame, g_cl_cap); }
    if (!g_env_on || g_env_simonly || __atomic_load_n(&g_cl_cap, __ATOMIC_ACQUIRE) != 1) return;
    if (fr != g_cl_cap_frame) { if (fr > g_cl_cap_frame) g_fifo_bad++; return; }   /* not the step's frame (yet) */
    int w = E.cur.pix_w > 0 ? E.cur.pix_w : 300, h = E.cur.pix_h > 0 ? E.cur.pix_h : 135;
    if (w * h * 4 > NBE_PIX_CAP) { w = 300; h = 135; }
    int obsfmt = E.cur.reserved[2] == 1;   /* cmd reserved[2] = 1: policy observation (RGB top-left, PIL-exact BOX from the 300x135 capture) */
    double t0 = tnow(); int r = obsfmt ? nb_gl_capture_obs(PIXB, w, h) : nb_gl_capture(PIXB, w, h);
    g_cap_us += (tnow() - t0) * 1e6; g_captures++;
    R->pix_w = w; R->pix_h = h; R->pix_bytes = r > 0 ? w * h * (obsfmt ? 3 : 4) : 0; R->reserved[4] = obsfmt;
    { extern int g_swaps_count(void); R->reserved[6] = g_swaps_count() - 1; }   /* expertbot round: nbgl frame index of THIS captured frame (swap k presents nbgl frame k-1) */
    if (__atomic_exchange_n(&g_cl_cap, 0, __ATOMIC_ACQ_REL) == 1) cl_release();
}
static void my_ticks(void *sim, int n, void *x2) {   /* BattleMode::update 0x9c31b8: bl 0xc2ccd0(sim, 1, NULL) */
    if (g_env_on && g_env_simonly) {   /* the PLAY battle runs natively until its intro is over (client fully set up) */
        if (g_play_ready || !sim) return;
        ((void (*)(void *, int, void *))B(0xc2ccd0))(sim, n, x2);
        if (I32(sim, 0x10) >= 260 && (g_joy_calls > 0 || I32(sim, 0x10) >= 600)) { g_play_ready = 1; g_real_battle = E.battle;
            LOG("[env] PLAY battle at tick %d (joystick updates %ld, storm args %d): entering the sim-only loop\n", I32(sim, 0x10), g_joy_calls, E.gas_args_ok); }
        return;
    }
    if (!g_env_on || sim != E.sim) { ((void (*)(void *, int, void *))B(0xc2ccd0))(sim, n, x2); return; }
    env_frame_ticks(sim, x2);
}
/* ---------------- sim-only mode: the main loop thread stays in env_loop_simonly() once the PLAY battle runs */
static uint8_t g_fake_battle[0x400] __attribute__((aligned(16))), g_fake_owner[0x100] __attribute__((aligned(16)));
static int32_t g_list_copy[64]; static struct { void *data; int32_t cap, count; } g_list_vec;
static void *g_listener_fn; typedef void (*fn_deliver)(void *, int, void *); static fn_deliver o_deliver;
static long g_deliver_skipped;   /* --keep-snap-streams: 0 (the game's leak) */
static int g_listener_is_ret;
/* Sim listener vtable+0x178 (tick, encoder): the tick (0xc29208..) allocates a ByteStream (0x28 B + a 500-B buffer) per tick,
 * serialises the snapshot into it through an encoder (0xc74b44), calls the listener, then detaches the stream from the
 * encoder (0xc74b60) and deletes only the encoder. In this offline battle the listener is libg+0x87a4ac = a bare `ret`, so
 * the stream is never freed: ~2,300 streams (~1.1 MB) per episode, the game's own leak (the phone has it too). When the
 * listener is that `ret`, we free the stream after it returns: 0xc5d888 (frees the buffer +0x18 if owned) then operator
 * delete 0x11a4d60 (= what the ByteStream's deleting destructor 0xc65780 does, minus the buffer it forgets). */
static void my_deliver(void *l, int tick, void *enc) {
    if (g_env_simonly && g_in_loop) g_deliver_skipped++;
    else o_deliver(l, tick, enc);
    if (g_free_snap_stream && g_listener_is_ret && enc) {
        void *bs = PTR(enc, 8);
        if (bs && VTOF(bs) == 0x12155c8) { ((void (*)(void *))B(0xc5d888))(bs); ((void (*)(void *))B(0x11a4d60))(bs); g_streams_freed++; }
    }
}
static void hook_listener(void *sim) {
    void *lst = sim ? PTR(sim, 0x20) : NULL;
    if (g_listener_fn || !lst) return;
    g_listener_fn = ((void **)PTR(lst, 0))[0x178 / 8];
    g_listener_is_ret = *(uint32_t *)g_listener_fn == 0xd65f03c0u;
    o_deliver = hook_replace(g_libg, (uint64_t)((uint8_t *)g_listener_fn - g_libg->base), my_deliver);
    LOG("[env] snapshot delivery %s hooked (%s; sim-only episodes do not feed the client; per-tick stream freed: %s)\n", addr_desc(g_listener_fn),
        g_listener_is_ret ? "a bare ret" : "NOT a bare ret", g_free_snap_stream && g_listener_is_ret ? "yes" : "no");
}
extern void *offline_build_raw(void *battle, void *list, int a2, int a3);
extern uint64_t g_build_args[4];
static void delete_sim(void *sim) {
    ((void (*)(void *))B(0xc24c4c))(sim); ((void (*)(void *))B(0x9bafe0))(sim); ((void (*)(void *))B(0x11a4d60))(sim);
}
static int sim_reset(int seed) {
    double t0 = tnow();
    void *old = E.sim != PTR(g_real_battle, 0x30) ? E.sim : NULL;
    if (old) { E.sim = NULL; delete_sim(old); }   /* first: the game deletes the old sim before building (global registries) */
    double tdel = tnow();
    E.have_reset = 1; E.reset_seed = seed;
    memset(g_fake_battle, 0, sizeof g_fake_battle); memset(g_fake_owner, 0, sizeof g_fake_owner);
    PTR(g_fake_battle, 0x58) = g_fake_owner; PTR(g_fake_battle, 0x28) = PTR(g_real_battle, 0x28);
    memcpy(g_list_copy, g_build_list, sizeof g_list_copy);
    g_list_vec.data = g_list_copy; g_list_vec.cap = g_build_nlist; g_list_vec.count = g_build_nlist;
    static int prof_build = -1; if (prof_build < 0) prof_build = getenv("NBHOST_PROF_BUILD") != NULL;   /* debug: profile the builds */
    extern void prof_resume(void), prof_pause(void);
    if (prof_build) { static int nb; if (nb++ == 0) prof_begin(); else prof_resume(); }
    void *sim = offline_build_raw(g_fake_battle, g_build_args[0] ? &g_list_vec : NULL, (int)g_build_args[1], (int)g_build_args[2]);
    if (prof_build) { static int nb2; prof_pause(); if (++nb2 == 60) prof_dump("sim-only: 60 builds"); }
    if (!sim) { LOG("[env] sim-only build failed\n"); return -1; }
    hook_listener(sim);
    double t1 = tnow(), t2 = t1;
    extern void *g_sim; g_sim = sim;
    env_on_build(g_real_battle, sim); apply_teams(sim);   /* rl round: the sim-only reset path */
    E.active = 1; E.intro = 1;
    E.t_inject = t0; E.t_build0 = tdel; E.t_build1 = t1; E.t_tick1 = t2; E.t_del = tdel - t0;
    return 0;
}
/* BattleMode::update 0x9c30c0 runs, once per client frame before the input drain and the ticks, 0xc2a064(sim): frees
 * the pending list and removes destroyed objects (0xb63798). The phone's lockstep frame = one 4-tick step, so the
 * sim-only loop calls it once per step (and once per 8 intro ticks, the phone's speed-8 frames). */
static void frame_cleanup(void *sim) { ((void (*)(void *))B(0xc2a064))(sim); }
static void env_loop_simonly(void) {
    void *sim = NULL;
    LOG("[env] sim-only loop entered (frame %d)\n", E.frame);
    { extern void heap_memstat_dump(const char *); heap_memstat_dump("sim-only loop entry"); }
    { extern size_t heap_quarantine_bytes(void); size_t q = heap_quarantine_bytes(); malloc_trim(0);
      LOG("[env] malloc_trim done (quarantine holds %zu MB)\n", q >> 20); }
    for (;;) {
        sim = E.sim;
        if (E.active && E.intro) {
            if (I32(sim, 0x10) < E.act_tick) { if (I32(sim, 0x10) % 8 == 0) { frame_cleanup(sim); E.step_start = I32(sim, 0x10); } tick1(sim, NULL); continue; }
            { double t = tnow(); if (E.gen <= 3 || E.gen % 100 == 0) LOG("[env] reset %d: delete old %.0f ms, build %.0f ms, intro %.0f ms (registry lookups %ld, indexed %ld)\n", E.gen, E.t_del * 1e3,
                (E.t_build1 - E.t_build0) * 1e3, (t - E.t_tick1) * 1e3, g_acc694_calls, g_ax_hits); }
            { extern int g_memstat; if (g_memstat && E.gen % 20 == 0) { char lb[64]; snprintf(lb, sizeof lb, "reset %d", E.gen);
                extern void heap_memstat_dump(const char *), jni_stats_log(void); heap_memstat_dump(lb); jni_stats_log(); struct mallinfo2 mi = mallinfo2();
                extern size_t heap_quarantine_bytes(void);
                LOG("[memstat] glibc arena %zu MB in use %zu MB free %zu MB mmap %zu MB quarantine %zu MB\n", mi.arena >> 20, mi.uordblks >> 20,
                    mi.fordblks >> 20, mi.hblkhd >> 20, heap_quarantine_bytes() >> 20); } }
            E.intro = 0; E.cur_flags = E.cur.flags | NBE_F_MAP; E.step_left = 1; ep_clear_step();
            for (int i = 0; i < NBE_MAXP; i++) { E.moving[i] = 0; E.last_dir[i] = -1; E.sent_valid[i] = 0; }
            frame_cleanup(sim); E.step_start = I32(sim, 0x10); gas_latch_reset(E.step_start); g_rec_n = 0; g_rec_lost = 0;
        }
        if (E.active && E.step_left > 0) {
            tick1(sim, NULL);
            if (--E.step_left == 0) { E.frame++; H->heartbeat++; publish(sim, g_served, 0, NULL);
                static int nst; if (!getenv("NBHOST_PROF_BUILD")) { if (++nst == 50) prof_begin(); else if (nst == 3050) prof_dump("sim-only: 3000 steps"); } }
            continue;
        }
        H->status = E.active ? NBE_ST_RUNNING : NBE_ST_READY;
        wait_cmd();
        uint32_t seq = __atomic_load_n(&H->cmd_seq, __ATOMIC_ACQUIRE); NbeCmd c = *CMD; g_served = seq;
        g_hold_mask = c.hold_mask; g_native_mask = c.native_mask; lead_set(&c);
        if (c.type == NBE_CMD_QUIT) { hits_dump("quit"); LOG("[env] QUIT\n"); _exit(0); }
        if (c.type == NBE_CMD_PING) { E.cur = c; E.cur_flags = c.flags; publish(E.sim, seq, 0, NULL); continue; }
        if (c.type == NBE_CMD_JOYTEST) { E.cur = c; E.cur_flags = 0; g_publish_defer = 1; publish(E.sim, seq, 0, NULL); g_publish_defer = 0;
            R->state_ints = joytest(E.sim, c.set_x[0], c.set_y[0], ST); __atomic_store_n(&H->resp_seq, seq, __ATOMIC_RELEASE); bell_ring(); continue; }
        if (c.type == NBE_CMD_SETUP) { g_setup = c; g_setup_pending = 1; E.cur = c; E.cur_flags = 0; publish(E.sim, seq, 0, NULL); continue; }
        if (c.type == NBE_CMD_RESET) {
            hits_mark(); E.cur = c; E.act_tick = c.act_tick > 0 ? c.act_tick : 200; E.gas_on = c.gas; E.t_step0 = tnow();
            div_reset(&c);
            if (sim_reset(c.seed & 0x7fffffff)) { publish(E.sim, seq, -20, "sim build failed"); continue; }
            E.cur = c; E.gas_on = c.gas; E.act_tick = c.act_tick > 0 ? c.act_tick : 200;
            continue;
        }
        if (c.type == NBE_CMD_STEP) {
            if (!E.active) { E.cur = c; E.cur_flags = 0; publish(E.sim, seq, -1, "no episode: send RESET first"); continue; }
            if (c.flags & NBE_F_PIXELS) { E.cur = c; E.cur_flags = c.flags; publish(sim, seq, -3, "pixels need --env-client"); continue; }
            if (U8(sim, 0xa1) || U8(sim, 0x121) || U8(sim, 0xa3)) { E.cur = c; E.cur_flags = c.flags; publish(sim, seq, -2, "episode done: RESET"); continue; }
            E.cur = c; E.cur_flags = c.flags; E.t_step0 = tnow();
            g_ctl_mask = c.ctl_mask;
            frame_cleanup(sim);          /* frame start: object cleanup, then the inputs (the drain), then the ticks */
            E.step_start = I32(sim, 0x10); gas_latch_step(E.step_start, c.gas);
            apply_actions(sim, &c);
            E.step_left = c.ticks > 0 && c.ticks <= 400 ? (int)c.ticks : 4;
            continue;
        }
        E.cur = c; publish(E.sim, seq, -9, "unknown command");
    }
}
extern void prof_set_thread(int), prof_begin(void), prof_dump(const char *);
/* ---------------- client mode: the phone agent's 'app' clock (lockstep frames of exactly the step's game time) */
static int64_t now_ns(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1000000000LL + t.tv_nsec; }
static int64_t g_app_tns; static int g_app_tns_valid, g_frame_plan;
static int cl_expected_plan(void) {
    if (!E.active || E.reset_req || !E.sim) return 0;
    if (E.intro) { int tick = I32(E.sim, 0x10); if (tick < E.act_tick) { int n = E.act_tick - tick; return n > INTRO_TICKS_PER_FRAME ? INTRO_TICKS_PER_FRAME : n; } return 1; }
    return g_last_ticks;
}
static void cl_frame_start(uint8_t *app) {
    { extern int g_trace_n; static int once; if (!once) { once = 1; } (void)g_trace_n; }
    if (g_cl_pending && E.sim) {   /* the state part of the last step's response (after its frame's client update) */
        g_cl_pending = 0; g_publish_defer = 1; publish(E.sim, g_cl_seq, 0, NULL); g_publish_defer = 0; cl_release();
    }
    int plan = cl_expected_plan(); g_frame_plan = plan;
    if (plan <= 0 || !app) { g_frame_dt = -1; g_app_tns_valid = 0; return; }
    int64_t now = now_ns(), ns = (int64_t)plan * 50000000LL;
    *(int64_t *)(app + 0x48) = now - ns;                       /* native dt = now - [app+0x48] */
    if (!g_app_tns_valid) { g_app_tns = now - *(int64_t *)(app + 0x40); g_app_tns_valid = 1; } else g_app_tns += ns;
    *(int64_t *)(app + 0x40) = now - g_app_tns;                /* absolute app time advances by exactly the game time */
    g_frame_dt = ns / 1e9;
}
typedef void (*fn_cupd)(void *, float, float);
static fn_cupd o_cupd; static struct { void *c; float t, dt; double fd; int pending; } g_defer;
static long g_cs_calls, g_cs_sub;
/* Facing (nirkt nb_gpu_compositing 116e3c4, 2026-11-10): the simulation turns every character (character +0x324 = facing: the
 * attack's aim while attacking, else the walking direction; +0x320 = the walking direction; degrees), but the snapshot encoder
 * 0xb360ac sends them (fields 86 / 87) only under "changed" conditions that never hold offline, so the client's copy (decoder
 * 0xb2de2c: +0x9c / +0x98) stays 0 and every brawler faces the camera. facing_sync copies them into the client's characters
 * around every client update, as a full snapshot would. Rendering only (the simulation is not touched). NBHOST_FACING=1: on;
 * default off here so training hosts stay as they were (work/video/policy_video.py turns it on). */
int g_facing_sync = -1;
static void facing_sync(void) {
    if (g_facing_sync < 0) { const char *e = getenv("NBHOST_FACING"); g_facing_sync = e && atoi(e) == 1;
        LOG("[env] facing sync %s\n", g_facing_sync ? "on" : "off"); }
    if (!g_facing_sync || g_env_simonly || !E.sim) return;
    void *cm = client_mgr(); if (!cm) return;
    void **a = PTR(cm, 0); int n = I32(cm, 0xc);
    if (n < 0 || n > 4096 || (n && !a)) return;
    for (int i = 0; i < n; i++) {
        uint8_t *co = a[i]; if (!co) continue;
        uint8_t *so = obj_by_id(E.sim, I32(co, 8)); if (!so || VTOF(so) != VT_CHAR) continue;
        I32(co, 0x9c) = I32(so, 0x324); I32(co, 0x98) = I32(so, 0x320);
    }
}
static void cs_run(void *c, float t, float dt, double fd) {   /* client_substeps: round(fd*60) updates of 1/60 s */
    /* no cap below the frame's game time: with longer intro frames (--intro-tpf) a 64 cap dropped client time (T4) */
    int n = (int)llround(fd * 60); if (n < 1) n = 1; if (n > 4096) n = 4096;
    double sub = fd / n, t0 = t - fd, mfd = fd < 0.1 ? fd : 0.1, ds = dt > 0 ? (sub < 0.1 ? sub : 0.1) * (dt / mfd) : 0;
    g_cs_calls++; g_cs_sub += n;
    for (int i = 1; i <= n; i++) { facing_sync(); o_cupd(c, (float)(t0 + i * sub), (float)ds); }
    facing_sync();
}
void *g_client_obj;   /* spawnfix: the client battle object of the last update */
static void my_cupd(void *c, float t, float dt) {   /* 0xc210b0 client battle update (once per frame by BattleMode) */
    g_client_obj = c;
    if (g_env_simonly || !(g_frame_dt > 0)) { facing_sync(); o_cupd(c, t, dt); facing_sync(); return; }
    if (g_frame_plan > 0) { g_defer.c = c; g_defer.t = t; g_defer.dt = dt; g_defer.fd = g_frame_dt; g_defer.pending = 1; return; }   /* client_defer */
    cs_run(c, t, dt, g_frame_dt);
}
static void defer_hook(uint64_t *ctx) {   /* 0x9c32a4: after this frame's ticks, before the BattleScreen update draws */
    (void)ctx; if (!g_defer.pending) return; g_defer.pending = 0; cs_run(g_defer.c, g_defer.t, g_defer.dt, g_defer.fd);
}
typedef void (*fn_cam)(void *, void *, void *, void *, int, int, float, float);
static fn_cam o_cam; static double g_cam_carry; static void *g_screen;
static void my_cam(void *scr, void *a1, void *a2, void *a3, int a4, int a5, float dt, float zoom) {   /* 0x862bfc battle camera */
    g_screen = scr; g_cam_zoom_arg = zoom;
    if (g_env_simonly || g_frame_dt < 0) { g_cam_carry = 0; o_cam(scr, a1, a2, a3, a4, a5, dt, zoom); return; }
    g_cam_carry += g_frame_dt * 60; int n = (int)floor(g_cam_carry + 1e-6); g_cam_carry -= n; if (n > 4096) { n = 4096; g_cam_carry = 0; }
    for (int i = 0; i < n; i++) o_cam(scr, a1, a2, a3, a4, a5, 1.0f / 60, zoom);
}
typedef void (*fn_view)(void *, float); static fn_view o_view;
static void my_view(void *v, float dt) { if (!g_env_simonly && E.active && !(dt > 0)) return; o_view(v, dt); }   /* 0x83b030 dt<=0 guard */
typedef void (*fn_lag)(void *, float, float); static fn_lag o_lag;
static void my_lag(void *io, float a, float b) {   /* 0x7f003c input owner: no lag timer while the env drives the clock */
    o_lag(io, a, b);
    if (!g_env_simonly && E.active && io && *(float *)((uint8_t *)io + 0x3c) != 0) { *(float *)((uint8_t *)io + 0x3c) = 0; *(float *)((uint8_t *)io + 0x40) = 0; }
}
static void my_hud(uint64_t *ctx) {   /* 0x59cb7c HUD update: lag accumulator reset, hide a lag icon that is up */
    if (g_env_simonly || !E.active) return; uint8_t *hud = (uint8_t *)ctx[0]; if (!hud) return;
    if (*(float *)(hud + 0x694) != 0) *(float *)(hud + 0x694) = 0;
    uint8_t *ui = *(uint8_t **)B(0x12edc88); if (!ui) return; uint8_t *icon = PTR(ui, 0x1b8);
    if (icon && U8(icon, 8)) ((void (*)(void *))B(0x5c9588))(ui);
}
/* Client mode: frames that are not drawn. AndroidMain's frame (0xeaa9f0) draws only while app+0x84 (window focus) is set,
 * else it takes the game's own no-draw path (screen vt+0x38, as with an unfocused window); the update (ticks, client
 * substeps, camera) runs either way. Patch at 0xeaab68 (ldrb w8,[x19,#0x84]): g_no_draw != 0 -> 0xeaac58 (no draw).
 * --intro-render N: during a reset only the last N intro frames are drawn (-1: all frames, the patch is not installed);
 * --loading-render 0: the loading frames (inject -> battle built) are not drawn either. */
int g_intro_render = -1, g_loading_render = 1;
static int intro_skip(void) {
    return g_intro_render >= 0 && E.active && E.intro && E.sim && !E.reset_req && I32(E.sim, 0x10) + g_intro_render * INTRO_TICKS_PER_FRAME < E.act_tick;
}
/* frame start: a reset's loading frame (injected, or built but no intro tick yet) or not; a frame that runs ticks
 * overrides the decision in env_frame_ticks (the draw check comes after the frame's update) */
static void no_draw_decide(void) {
    g_frames_undrawn += g_no_draw;   /* the previous frame's final decision */
    int skip = 0;
    if ((g_intro_render >= 0 || !g_loading_render) && g_env_on && !g_env_simonly) {
        int loading = E.reset_req || (E.active && E.intro && E.sim && !E.t_tick1);
        skip = loading ? !g_loading_render : intro_skip();
        if (loading) g_load_frames++;
    }
    g_no_draw = skip;
}
/* f_acc694 (libg 0xacc694, ~100 callers): "the registry entry whose data object is `data`". A cache (libc++
 * unordered_map<int, entry*> at [0x12eff40], key f_ac3a80(data)) is probed first; on a miss the list at [0x12f0190] is
 * scanned (virtual count vt+0x20 / get vt+0x28) for the first entry e with e+0xd8 == data and e+0x100 == 0, which is then
 * inserted (emplace 0xad78a4). Misses are never cached, so each one walks the whole list with 2 virtual + 2 getter calls
 * per element; a sim-only reset's battle build spends nearly all its time here (f_acc4c0 calls it for every entry of
 * the list at [0x12f0158]). Exact C port of the same steps in the same order; the scan reads the list's array directly
 * when its getter is the plain array getter 0xac8bec (else it calls the virtual getter). --no-acc694: the original;
 * --acc694-check: run both and count disagreements (debug). */
int g_acc694 = 1, g_acc694_check; static long (*o_acc694)(long); static long g_acc694_bad;
static long acc694_cache(long data, int id, int *found) {   /* the cache probe: *found = an entry with this key exists */
    uint64_t *map = *(uint64_t **)B(0x12eff40); *found = 0;
    if (map && map[1]) {
        uint64_t bc = map[1], h = (uint64_t)(int64_t)id;
        int pow2 = __builtin_popcountll(bc) < 2;
        uint64_t idx = pow2 ? (h & (bc - 1)) : (bc > h ? h : h % bc);
        uint64_t *nd = ((uint64_t **)map[0])[idx];
        if (nd) for (nd = (uint64_t *)nd[0]; nd; nd = (uint64_t *)nd[0]) {
            uint64_t nh = nd[1];
            if (nh == h) { if ((int32_t)nd[2] == id) { *found = 1; return (long)nd[3]; } }
            else if ((pow2 ? (nh & (bc - 1)) : (nh < bc ? nh : nh % bc)) != idx) break;
        }
    }
    (void)data; return 0;
}
static long acc694_scan(long data, int id, int insert) {   /* the list scan (+ insertion into the cache) */
    void *list = *(void **)B(0x12f0190);
    int n = ((int (*)(void *))(*(void ***)list)[4])(list);
    for (int i = 0; i < n; i++) {
        void **vt = *(void ***)list;
        long e = vt[5] == (void *)B(0xac8bec) ? ((long *)PTR(list, 8))[i] : ((long (*)(void *, int))vt[5])(list, i);
        if (*(long *)(e + 0xd8) != data || *(int32_t *)(e + 0x100) != 0) continue;
        uint64_t *map = *(uint64_t **)B(0x12eff40);
        if (map && insert) { int key = id; int *tup = &key; char empty;
            uint8_t *node = ((uint8_t *(*)(void *, int *, void *, int **, char *))B(0xad78a4))(map, &key, B(0x1f858c), &tup, &empty);
            *(long *)(node + 0x18) = e; }
        return e;
    }
    return 0;
}
/* f_acc4c0 (0xacc4c0, the battle build's weighted list of the [0x12f0158] entries) calls f_acc694 for every entry: N x M
 * scans of the [0x12f0190] list. While it runs (it only reads that list), the list is indexed once: data pointer -> the
 * first entry with e+0xd8 == data and e+0x100 == 0, i.e. exactly what the scan returns. The index is used only on the
 * thread that built it, inside the outermost f_acc4c0 call, and is rebuilt if the list's count or array changes;
 * --acc694-check compares every indexed answer with a full scan. */
static struct { long *key, *val; int cap, on, tid, n; void *arr; } g_ax;
static void ax_build(void) {
    void *list = *(void **)B(0x12f0190); void **vt = *(void ***)list;
    g_ax.on = 0; if (vt[5] != (void *)B(0xac8bec)) return;   /* only for the plain array getter */
    int n = ((int (*)(void *))vt[4])(list); long *a = (long *)PTR(list, 8);
    int cap = 64; while (cap < 2 * n + 2) cap <<= 1;
    if (cap > g_ax.cap) { free(g_ax.key); free(g_ax.val); g_ax.key = malloc(cap * sizeof(long)); g_ax.val = malloc(cap * sizeof(long)); g_ax.cap = cap; }
    memset(g_ax.key, 0, g_ax.cap * sizeof(long));
    for (int i = 0; i < n; i++) {
        long e = a[i], d = *(long *)(e + 0xd8);
        if (!d || *(int32_t *)(e + 0x100) != 0) continue;
        unsigned h = (unsigned)(((uint64_t)d * 0x9E3779B97F4A7C15ULL) >> 40) & (g_ax.cap - 1);
        while (g_ax.key[h] && g_ax.key[h] != d) h = (h + 1) & (g_ax.cap - 1);
        if (!g_ax.key[h]) { g_ax.key[h] = d; g_ax.val[h] = e; }   /* keep the first match */
    }
    g_ax.n = n; g_ax.arr = a; g_ax.tid = gettid(); g_ax.on = 1;
}
static long ax_find(long d) {
    unsigned h = (unsigned)(((uint64_t)d * 0x9E3779B97F4A7C15ULL) >> 40) & (g_ax.cap - 1);
    while (g_ax.key[h]) { if (g_ax.key[h] == d) return g_ax.val[h]; h = (h + 1) & (g_ax.cap - 1); }
    return 0;
}
static __thread int g_ax_depth; static long (*o_acc4c0)(long, long, long);
static long my_acc4c0(long a, long b, long c) {
    int outer = g_ax_depth++ == 0;
    if (outer) ax_build();
    long r = o_acc4c0(a, b, c);
    if (outer) g_ax.on = 0;
    g_ax_depth--;
    return r;
}
static long my_acc694(long data) {
    g_acc694_calls++;
    if (!data) return 0;
    int id = ((int (*)(long))B(0xac3a80))(data), found;
    long c = acc694_cache(data, id, &found);
    if (g_acc694_check) {   /* the original decides (and inserts); compare with what the port would have returned */
        long want = c;
        if (!want) { want = acc694_scan(data, id, 0);
            if (g_ax.on && g_ax.tid == gettid()) { void *list = *(void **)B(0x12f0190);
                if (PTR(list, 8) == g_ax.arr && ((int (*)(void *))(*(void ***)list)[4])(list) == g_ax.n && ax_find(data) != want && g_acc694_bad++ < 20)
                    LOG("[acc694] INDEX MISMATCH data %#lx: index %#lx scan %#lx\n", data, ax_find(data), want); } }
        long o = o_acc694(data);
        if (o != want && g_acc694_bad++ < 20) LOG("[acc694] MISMATCH data %#lx: port %#lx original %#lx (cached %d)\n", data, want, o, found);
        return o;
    }
    if (c) return c;
    if (g_ax.on && g_ax.tid == gettid()) {
        void *list = *(void **)B(0x12f0190);
        if (PTR(list, 8) != g_ax.arr || ((int (*)(void *))(*(void ***)list)[4])(list) != g_ax.n) ax_build();
        if (g_ax.on) {
            long e = ax_find(data); g_ax_hits++;
            if (e) { uint64_t *map = *(uint64_t **)B(0x12eff40);
                if (map) { int key = id; int *tup = &key; char empty;
                    uint8_t *node = ((uint8_t *(*)(void *, int *, void *, int **, char *))B(0xad78a4))(map, &key, B(0x1f858c), &tup, &empty);
                    *(long *)(node + 0x18) = e; } }
            return e;
        }
    }
    return acc694_scan(data, id, 1);
}
/* Loading wait loop f_c84b3c (the main thread waits for a loader task): while (!isDone(task)) { run the main-thread
 * executor's queued jobs }. With no queued job it spins on isDone (f_d3434c: task+0x20 == 3), a quarter of the main
 * thread's loading time, a hardware thread taken from the other instances. The bl at 0xc84b64 calls this instead: the
 * same answer; when not done, 50 us of sleep before the loop polls again. --no-load-yield: off. */
int g_load_yield = 1; static long g_load_waits;
static int my_wait_done(void *task) {
    if (__atomic_load_n((int32_t *)((uint8_t *)task + 0x20), __ATOMIC_ACQUIRE) == 3) return 1;
    g_load_waits++; struct timespec ts = {0, 50000}; nanosleep(&ts, NULL);
    return 0;
}
/* Resource manager deadlock (the rare "loading deadlock", T5): f_dc1ebc (per-frame maintenance of the manager whose mutex
 * is at +0x68) holds that mutex while it promotes weak references (weak_ptr::lock 0x11a51c0); when another thread drops
 * its reference at that moment, the temporary shared_ptr is the last one, its destructor runs inside the critical section
 * and calls f_dbfa1c(manager, id), which locks the same mutex: self-deadlock (hang dumps: the mutex's owner = the waiting
 * thread). A race in the game (tiny on the phone, wide under emulation: 1 per ~1,300 pixel resets). f_dbfa1c called by
 * a thread that already owns manager+0x68 is deferred (in order, same thread) until f_dc1ebc returns — as if the other
 * thread's release had come a moment later; every other call is unchanged. --no-release-defer: off. */
int g_release_defer = 1; static long g_releases_deferred;
static void (*o_dbfa1c)(void *, uint32_t); static void (*o_dc1ebc)(void *);
static __thread struct { void *m; uint32_t id; } t_pend[64]; static __thread int t_npend;
extern int bionic_mutex_owner(void *bm);
static void flush_releases(void) {
    for (int i = 0; i < t_npend; i++) o_dbfa1c(t_pend[i].m, t_pend[i].id);
    t_npend = 0;
}
static void my_dbfa1c(void *m, uint32_t id) {
    if (m && bionic_mutex_owner((uint8_t *)m + 0x68) == gettid() && t_npend < 64) {
        t_pend[t_npend].m = m; t_pend[t_npend].id = id; t_npend++; g_releases_deferred++;
        if (g_releases_deferred <= 20) LOG("[env] release of resource %u deferred (its manager's lock is held by this thread)\n", id);
        return;
    }
    if (t_npend) flush_releases();
    o_dbfa1c(m, id);
}
static void my_dc1ebc(void *m) { o_dc1ebc(m); if (t_npend) flush_releases(); }
/* debug (NBHOST_TRACE_MBANK=1): streaming matrix-bank chunk loads (0xcc0ffc, worker threads): file, offset, sizes */
static void mbank_hook(uint64_t *ctx) {
    uint8_t *o = (uint8_t *)ctx[0]; if (!o || (I32(o, 0x34) & 3) != 1) return;
    const char *fn = (U8(o, 0xd8) & 1) ? (const char *)PTR(o, 0xe8) : (const char *)(o + 0xd9);
    LOG("[mbank] obj %p frame %d file %s off %u csize %u dsize %u\n", (void *)o, E.frame, fn, (unsigned)I32(o, 0xf0), (unsigned)I32(o, 0xf4), (unsigned)I32(o, 0xf8));
}
static void frame_hook(uint64_t *ctx) {   /* AndroidMain frame 0xeaa9f0 entry (main thread, before any game logic) */
    E.frame++; H->heartbeat++;
    if (!g_env_simonly && g_env_on) { cl_frame_start((uint8_t *)ctx[0]); no_draw_decide(); }
    { static int once; if (!once) { once = 1; prof_set_thread(gettid()); } }
    if (g_env_simonly && g_play_ready && !g_in_loop) { g_in_loop = 1; env_loop_simonly(); }
    if (E.reset_req == 1) {
        E.reset_req = 2;   /* injected, waiting for the build */
        prof_begin(); E.t_inject = tnow();
        int r = inject_reset(E.reset_seed);
        if (r) { E.reset_req = 0; if (E.sim) publish(E.sim, g_served, -10 + r, "reset injection failed"); }
    }
}
/* NB_BOT_LEVEL=0..4 (notes/native_bot_level.md): pin the native AI's bot level. Unset = the account's level (2 in the host,
 * already the strongest level that changes anything). Set: sim+0x11c = level, every player's override +0x1ac = -1 (use
 * the sim's) and sim+0x50b = 0 (no dynamic adjuster 0xc25300), after every build. */
static int g_bot_level = -1;
static void bot_level_apply(void *sim) {
    if (g_bot_level < 0 || !sim) return;
    static int nb; int old = I32(sim, 0x11c), adj = U8(sim, 0x50b), np; void **ps = players(sim, &np);
    I32(sim, 0x11c) = g_bot_level; U8(sim, 0x50b) = 0;
    for (int i = 0; i < np; i++) if (ps[i]) I32(ps[i], 0x1ac) = -1;
    if (nb++ % 500 == 0) LOG("[botlevel] build %d: level %d -> %d, adjuster %d -> 0, %d players\n", nb, old, g_bot_level, adj, np);
}
/* botfx.c's view of the battle */
void *env_bf_sim(void) { return E.sim; }
int env_bf_chars(void *sim, uint8_t **ch, int *team, int max) {
    int np; void **ps = players(sim, &np); if (np > max) np = max; if (np > NBE_MAXP) np = NBE_MAXP;
    for (int i = 0; i < np; i++) {
        ch[i] = NULL; team[i] = -1 - i; if (!ps[i]) continue; team[i] = I32(ps[i], 12);
        uint8_t *c = obj_by_id(sim, player_char_id(ps[i]));
        if (c && VTOF(c) == VT_CHAR && I32(c, 0x3c4) > 0 && !waiting(i) && !E.elim[i]) ch[i] = c;
    }
    return np;
}
int env_bf_safe(void *sim, int *x0, int *y0, int *x1, int *y1) {   /* the tiles in_gas_tile's formula leaves out */
    int W, Hh; if (!E.gas_on || !map_wh(sim, &W, &Hh)) return 0;
    int st = gas_test_step(sim); *x0 = st; *y0 = st; *x1 = W - 1 - st; *y1 = Hh - 1 - st;
    if (*x1 < *x0) *x0 = *x1 = W / 2; if (*y1 < *y0) *y0 = *y1 = Hh / 2;
    return 1;
}
int env_bf_bush(void *sim, int x, int y) { return bush_at(sim, x, y); }
int env_bf_walk(void *sim, int x, int y) { return walkable(sim, x, y); }
void env_bf_move(void *sim, int i, int x, int y) { apply_input(sim, i, 2, x, y, NULL); }
void env_bf_fire(void *sim, int i, uint8_t *ch, int x, int y) {
    int X = I32(ch, 0x38), Y = I32(ch, 0x3c); fire_input_now(sim, i, ch, 0, atan2(y - Y, x - X) * 180 / M_PI, 1, X, Y);
}
int env_bf_attacking(int i) { return i >= 0 && i < 16 && g_attack[i]; }
int env_bf_range(uint8_t *ch) { void *sd = SKILL_ATTACK(ch); int cr = sd ? ((int (*)(void *))B(0xb0d948))(sd) : 0; return cr > 0 ? cr * 100 : 3000; }
int env_bf_ammo(uint8_t *ch) { int a = s2_skill_word(ch, 0, 0x18); return a == NIL ? 0 : a; }
int env_bf_projs(void *sim, int32_t *out, int max) {
    int n, k = 0; void **o = objvec(sim, &n); if (!o || n < 0 || n > MAXOBJ) return 0;
    for (int i = 0; i < n && k < max; i++) if (o[i] && VTOF(o[i]) == VT_PROJ) {
        out[k * 4] = I32(o[i], 8); out[k * 4 + 1] = I32(o[i], 0x80); out[k * 4 + 2] = I32(o[i], 0x38); out[k * 4 + 3] = I32(o[i], 0x3c); k++; }
    return k;
}
void env_bf_lead(uint32_t mask, float frac) { if (!g_lead_mask) { g_lead_mask = mask; g_lead_frac = frac; } }
/* Trio round: libg builds the 12 players and their teams of a Trio Showdown battle (variation 38) but, in this offline build, leaves
 * every brawler at (-150, 150) (the spawn step is the server's: ShouldSpawnCloseToTeammate), so the host places them. The map's
 * spawn grid (map +0x68 -> grid +0x68: int32 tile codes, width at +0, height at +4, data at +8; the one 0xa50968 reads) holds the
 * layer's markers as ASCII; '3' marks the 12 Trio spawns, 3 tiles per team. A team's tiles need not be in a row (they can be
 * vertical, or two teams can share rows), so the tiles are grouped by distance: greedy, the first unassigned tile in row-major
 * order plus its 2 nearest unassigned ones. Each team takes a random triple (seeded by the battle seed), its members the
 * triple's tiles in player order. */
static void trio_spawn(void *sim) {
    void *map = PTR(sim, 0x68), *grid = map ? PTR(map, 0x68) : NULL; int32_t *d = grid ? PTR(grid, 8) : NULL;
    if (!d) { LOG("[trio] no spawn grid\n"); return; }
    int W = I32(grid, 0), H = I32(grid, 4), n = 0, tx[24], ty[24];
    if (W < 1 || H < 1 || W > 256 || H > 256) { LOG("[trio] bad spawn grid %dx%d\n", W, H); return; }
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) if (d[y * W + x] == '3' && n < 24) { tx[n] = x; ty[n] = y; n++; }
    int np; void **ps = players(sim, &np); if (np > NBE_MAXP) np = NBE_MAXP;
    int nt = n / 3, team_of[NBE_MAXP], tid[NBE_MAXP], ntm = 0, member[NBE_MAXP];
    LOG("[trio] grid %dx%d, %d '3' markers, %d players\n", W, H, n, np);
    if (nt < 1) return;
    int gx[24], gy[24], used[24] = {0}, ng = 0;   /* tiles reordered so that gx[3 * t .. 3 * t + 2] is triple t */
    for (int a = 0; a < n && ng + 3 <= n; a++) {
        if (used[a]) continue;
        used[a] = 1; gx[ng] = tx[a]; gy[ng] = ty[a]; ng++;
        for (int k = 0; k < 2; k++) {
            int best = -1, bd = 0;
            for (int b = 0; b < n; b++) {
                if (used[b]) continue;
                int dx = tx[b] - tx[a], dy = ty[b] - ty[a], d = dx * dx + dy * dy;
                if (best < 0 || d < bd) { best = b; bd = d; }
            }
            if (best < 0) break;
            used[best] = 1; gx[ng] = tx[best]; gy[ng] = ty[best]; ng++;
        }
    }
    if (ng != 3 * nt) nt = ng / 3;   /* leftover markers (n not a multiple of 3): the last triple may be short, left out */
    for (int t = 0; t < nt; t++) {
        int md = 0; for (int i = 0; i < 3; i++) for (int j = i + 1; j < 3; j++) { int dx = gx[3*t+i] - gx[3*t+j], dy = gy[3*t+i] - gy[3*t+j]; if (dx*dx + dy*dy > md) md = dx*dx + dy*dy; }
        LOG("[trio] triple %d: (%d,%d) (%d,%d) (%d,%d) max pair d^2 %d\n", t, gx[3*t], gy[3*t], gx[3*t+1], gy[3*t+1], gx[3*t+2], gy[3*t+2], md);
    }
    memcpy(tx, gx, sizeof gx); memcpy(ty, gy, sizeof gy);
    for (int i = 0; i < np; i++) {   /* a team's index (order of first player) and the player's place in it */
        team_of[i] = -1; member[i] = 0; if (!ps[i]) continue;
        int t = I32(ps[i], 12), k = -1; for (int j = 0; j < ntm; j++) if (tid[j] == t) k = j;
        if (k < 0) { tid[ntm] = t; k = ntm++; }
        team_of[i] = k; for (int j = 0; j < i; j++) member[i] += team_of[j] == k;
    }
    int perm[8], m = nt < 8 ? nt : 8; for (int j = 0; j < m; j++) perm[j] = j;
    uint32_t r = (uint32_t)E.reset_seed * 2654435761u + 12345u;
    for (int j = m - 1; j > 0; j--) { r = r * 1664525u + 1013904223u; int k = (int)((r >> 8) % (uint32_t)(j + 1)), t = perm[j]; perm[j] = perm[k]; perm[k] = t; }
    for (int i = 0; i < np; i++) {
        if (team_of[i] < 0) continue;
        uint8_t *c = obj_by_id(sim, player_char_id(ps[i])); if (!c) continue;
        int q = perm[team_of[i] % m] * 3 + member[i] % 3;
        I32(c, 0x38) = tx[q] * 300 + 150; I32(c, 0x3c) = ty[q] * 300 + 150;
    }
}
static void apply_teams(void *sim) {   /* after every build (both reset paths) */
    bot_level_apply(sim);
    botfx_build(sim);
    if (g_div_team && sim) {   /* teams: player +0xc = team, its character +0x84 = team (as projectiles / items).
                                  bit 31 clear: bit i = player i joins player 0's team. rl round, bit 31 set: 3 bits per player
                                  (player i < 10 at bit 3 * i of g_div_team, 10..15 in g_div_team_hi) = its group, 0 = stays alone; a group takes its lowest player's team */
        int np; void **ps = players(sim, &np);
        for (int i = 1; i < np && i < NBE_MAXP; i++) {
            int lead = -1;
            if (g_div_team >> 31) {
                int g = div_group(i);
                for (int j = 0; g && j < i; j++) if (div_group(j) == g) { lead = j; break; }
            } else if ((g_div_team >> i) & 1) lead = 0;
            if (lead < 0 || !ps[i] || !ps[lead]) continue;
            uint8_t *c = obj_by_id(sim, player_char_id(ps[i])); int t = I32(ps[lead], 12);
            LOG("[team] %#x: player %d team %d -> %d (player %d)\n", g_div_team, i, I32(ps[i], 12), t, lead);
            I32(ps[i], 12) = t; if (c) I32(c, 0x84) = t;
        }
    }
    if (sim && I32(sim, 0x104) == VAR_TRIO) trio_spawn(sim);   /* after the teams: a spawn triple per team */
}
void env_after_build(void *battle) {   /* builder returned: the new battle's sim */
    void *sim = PTR(battle, 0x30);
    int was = E.reset_req; double ti = E.t_inject, tb = E.t_build0, ts = E.t_step0; env_on_build(battle, sim); E.t_inject = ti; E.t_build0 = tb; E.t_build1 = tnow();
    apply_teams(sim);
    E.t_step0 = ts;
    if (was) { E.reset_req = 0; E.active = 1; E.intro = 1; }
    if (!H->boot_ms) H->boot_ms = (int)((tnow() - g_t0) * 1000);
    prof_dump("inject -> build end"); prof_begin();
}

/* ------------------------------------------------------------------ setup */
int env_attach(const char *path) {
    int fd = open(path, O_RDWR); if (fd < 0) { LOG("[env] cannot open %s\n", path); return -1; }
    struct stat st; fstat(fd, &st);
    if (st.st_size < NBE_TOTAL) { LOG("[env] %s too small (%ld < %d)\n", path, (long)st.st_size, NBE_TOTAL); return -1; }
    uint8_t *m = mmap(NULL, NBE_TOTAL, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0); close(fd);
    if (m == MAP_FAILED) { LOG("[env] mmap failed\n"); return -1; }
    H = (NbeHdr *)m; CMD = (NbeCmd *)(m + NBE_OFF_CMD); R = (NbeResp *)(m + NBE_OFF_RESP);
    ST = (int32_t *)(m + NBE_OFF_STATE); MAPB = (int32_t *)(m + NBE_OFF_MAP); RECB = (int32_t *)(m + NBE_OFF_REC);
    PIXB = m + NBE_OFF_PIX; OBSB = (float *)(m + NBE_OFF_OBS);
    H->magic = NBE_MAGIC; H->version = NBE_VERSION; H->total_size = NBE_TOTAL; H->hdr_size = sizeof(NbeHdr);
    H->off_cmd = NBE_OFF_CMD; H->off_resp = NBE_OFF_RESP; H->off_state = NBE_OFF_STATE; H->off_map = NBE_OFF_MAP;
    H->off_rec = NBE_OFF_REC; H->off_pix = NBE_OFF_PIX; H->off_obs = NBE_OFF_OBS; H->state_cap = NBE_STATE_CAP;
    H->map_cap = NBE_MAP_CAP; H->rec_cap = NBE_REC_CAP; H->pix_cap = NBE_PIX_CAP; H->obs_vec = NBE_OBS_VEC; H->obs_grid = NBE_OBS_GRID; H->maxp = NBE_MAXP;
    H->pid = getpid(); H->status = NBE_ST_BOOT; H->reserved[0] = NBE_DIV_MAGIC;
    g_served = __atomic_load_n(&H->cmd_seq, __ATOMIC_ACQUIRE);
    g_env_on = 1; E.gas_on = 1; E.act_tick = 200;
    LOG("[env] attached %s (%d bytes, cmd %zu B, resp %zu B)\n", path, NBE_TOTAL, sizeof(NbeCmd), sizeof(NbeResp));
    return 0;
}
void env_mark_crash(int sig) { if (H) H->crashed = sig; }
/* --count-hits FILE (T6a): hit counters on a list of libg addresses (the phone's WildCat-patched ranges), dumped to the
 * log at every reset and on QUIT, to show which patched code runs in a PC battle at all. Debug only. */
#include "hits_gen.h"
const char *g_hits_file;
static void hits_install(void) {
    if (!g_hits_file) return;
    FILE *f = fopen(g_hits_file, "r"); if (!f) { LOG("[hits] cannot open %s\n", g_hits_file); return; }
    char line[64];
    while (fgets(line, sizeof line, f) && g_nhit < 512) {
        uint64_t a = strtoull(line, NULL, 16); if (!a) continue;
        uint32_t insn = *(uint32_t *)B(a);   /* hook_enter cannot relocate these first instructions: not instrumented */
        if ((insn & 0x9f000000) == 0x90000000 || (insn & 0x7c000000) == 0x14000000 || (insn & 0x3b000000) == 0x18000000 ||
            (insn & 0x9f000000) == 0x10000000) {
            uint32_t i2 = *(uint32_t *)B(a + 4);   /* count at the second instruction (same basic block) */
            if ((i2 & 0x9f000000) == 0x90000000 || (i2 & 0x7c000000) == 0x14000000 || (i2 & 0x3b000000) == 0x18000000 ||
                (i2 & 0x9f000000) == 0x10000000 || (i2 & 0x7e000000) == 0x34000000 || (i2 & 0x7e000000) == 0x36000000 || (i2 & 0xff000010) == 0x54000000) {
                LOG("[hits] %lx not instrumented (first two instructions %08x %08x are PC-relative/branches)\n", (unsigned long)a, insn, i2); continue; }
            a += 4;
        }
        g_hit_addr[g_nhit] = a; hook_enter(g_libg, a, g_hc[g_nhit]); g_nhit++;
    }
    fclose(f); LOG("[hits] %d counters installed\n", g_nhit);
}
static long g_hits0[512]; static int g_hits_snap;
static void hits_mark(void) {   /* first RESET: what ran before = boot, lobby, the PLAY battle's start */
    if (!g_nhit || g_hits_snap) return;
    memcpy(g_hits0, g_hits, sizeof g_hits0); g_hits_snap = 1;
    int nz = 0; for (int i = 0; i < g_nhit; i++) nz += g_hits[i] > 0;
    LOG("[hits] before the first reset (boot + lobby + PLAY battle start): %d of %d addresses executed\n", nz, g_nhit);
}
void hits_dump(const char *why) {
    if (!g_nhit) return;
    int nz = 0; for (int i = 0; i < g_nhit; i++) nz += g_hits[i] - g_hits0[i] > 0;
    LOG("[hits] %s: %d of %d addresses executed since the first reset (env episodes):", why, nz, g_nhit);
    for (int i = 0; i < g_nhit; i++) if (g_hits[i] - g_hits0[i]) LOG(" %lx=%ld", (unsigned long)g_hit_addr[i], g_hits[i] - g_hits0[i]);
    LOG("\n");
}
/* Survival651's trains: at battle start libg places Train0-3 characters (characters.csv 16000277 / 303 / 304 / 305, Type Train,
 * hp 1, CollisionRadius 200) on the map's PayloadTrack: 0xc2f570 bl 0xc2fc14, its one caller, gated by the mode check 0xc2f564.
 * On the host they never move or die, brawlers walk through them and they are not in state2 or the observation, but
 * projectile collision (0xb70d94) stops on them, so they act as invisible walls for shots. NB_NO_TRAINS=1 skips the
 * creation call (the code after it reads no result of it); off by default, which keeps the trains (the earlier host). */
static void no_trains(void *battle) { (void)battle; }
void env_install(void) {
    if (!g_env_on) return;
    KIND_BY_TYPE = B(0x185710);
    { const char *e = getenv("NB_GAS_RULES"); if (e) g_gas_rules = atoi(e); extern void sd_mods_install(void); sd_mods_install(); }
    /* B3 determinism patch: 0x9bb864 cbnz w8,#0x9bb890 -> b #0x9bb890 (keep the seed; no srand(time)/rand reseed) */
    if (*(uint32_t *)B(0x9bb864) != 0x35000168) { LOG("[env] seed patch: unexpected bytes %08x\n", *(uint32_t *)B(0x9bb864)); exit(1); }
    patch_u32(g_libg, 0x9bb864, 0x1400000b);
    hook_bl(g_libg, 0x9c31b8, my_ticks);
    hook_bl(g_libg, 0x963488, my_schedule_play);
    hook_bl(g_libg, 0x9bb7c4, my_setseed);
    hook_bl(g_libg, 0x50a7a0, my_modlist);
    hook_bl(g_libg, 0x86afe8, my_gastest_call);
    o_gastest = (fn_gas)B(0xc69094);
    hook_enter(g_libg, 0xeaa9f0, frame_hook);
    o_snapw = hook_replace(g_libg, 0xb63b0c, my_snapw);
    hook_enter(g_libg, 0xb475cc, sf_start_hook);
    if ((*(uint32_t *)B(0xb3eae0) & 0xfc000000) == 0x94000000 && *(uint32_t *)B(0xb3eae4) == 0xaa1f03e0) {   /* bl 0xb4ffec; mov x0, xzr */
        hook_bl(g_libg, 0xb3eae0, (void *)dig_change); patch_u32(g_libg, 0xb3eae4, 0x14000009);   /* b 0xb3eb08 */
    } else LOG("[env] 0xb3eae0: not the folded DiggerDrill change, Moe's dive left off\n");
    hook_enter(g_libg, 0xb487c4, my_skill_block);
    hook_enter(g_libg, 0xb4790c, rec_move);
    hook_enter(g_libg, 0xb4103c, rec_stop);
    hook_enter(g_libg, 0x863d88, my_joy_enter);
    o_root = hook_replace(g_libg, 0xb422d0, my_root);
    o_mkarea = hook_replace(g_libg, 0xb2aefc, my_mkarea);   /* issue #22: heal areas at power 11 */
    { const char *e = getenv("NB_BOT_LEVEL"); if (e && *e) { char *end; long v = strtol(e, &end, 10);
        if (!*end && v >= 0 && v <= 4) { g_bot_level = (int)v; LOG("[botlevel] NB_BOT_LEVEL=%d\n", g_bot_level); }
        else LOG("[botlevel] NB_BOT_LEVEL=%s ignored (0..4)\n", e); } }
    if (getenv("NB_HEAL_SCALE")) g_heal_scale = atoi(getenv("NB_HEAL_SCALE"));
    if (getenv("NB_AUTOCHARGE")) g_autocharge = atoi(getenv("NB_AUTOCHARGE"));   /* the super's charge over time (auto_charge) */
    o_charge = hook_replace(g_libg, 0xc420d8, my_charge);
    if (*(uint32_t *)B(0xb7462c) == 0x97ff9284) hook_bl(g_libg, 0xb7462c, (void *)life_mark);   /* bl 0xb5903c: Doug's hot dog (life_mark) */
    else LOG("[env] 0xb7462c: not the hot dog's mark call, no revive\n");
    o_b29350 = hook_replace(g_libg, 0xb29350, my_b29350);   /* diversity round: null-owner guard */
    o_alive = hook_replace(g_libg, 0xc42ae8, my_alive);
    o_dispatch = hook_replace(g_libg, 0xb47084, my_dispatch);
    if (getenv("NB_NO_TRAINS") && atoi(getenv("NB_NO_TRAINS"))) {
        if (*(uint32_t *)B(0xc2f570) == 0x940001a9) hook_bl(g_libg, 0xc2f570, (void *)no_trains);   /* bl 0xc2fc14 */
        else LOG("[env] 0xc2f570: not the train creation call, trains left in\n");
    }
    botfx_install();   /* harder native bots (botfx.c): NB_BOT_* */
    hyper_install();   /* hypercharge round: Character::isOvercharged (hyper.c) */
    gear_install();    /* gear round (issue #51): NB_GEARS */
    { extern void gadget_install(void); gadget_install(); }   /* gadget round (issue #46): the next-attack gadgets' hooks */
    starfx_install();  /* star power round (issue #47): NB_STAR_FX */
    if (!g_env_simonly) {
        /* client-mode crash fix (T4/T5): 0xdc1ec0 walks a slot table of weak pointers (x19+0xd0); when lock() 0x11a51c0 fails
         * for an entry that was not yet marked expired (freed concurrently, seen during a reset's loading screen: SIGSEGV
         * at 0xdc1fb0 reading null+0xb6) it dereferences the null result. Patch: 0xdc1f64 cbz x0,#0xdc1f8c -> cbz x0,#0xdc1f10
         * (skip the entry this frame; the expired-entry path frees it later). Byte-checked, reversible, client mode only. */
        if (!g_weak_skip) LOG("[env] patch 0xdc1f64 disabled (--no-weak-skip)\n");
        else if (*(uint32_t *)B(0xdc1f64) == 0xb4000140) { patch_u32(g_libg, 0xdc1f64, 0xb4fffd60); LOG("[env] patch 0xdc1f64 (weak-lock null skip) applied\n"); }
        else LOG("[env] patch 0xdc1f64: unexpected bytes %08x, not applied\n", *(uint32_t *)B(0xdc1f64));
    }
    if (!g_env_simonly) {   /* client mode: the phone agent's lockstep clock for the client and the renderer */
        o_cupd = hook_replace(g_libg, 0xc210b0, my_cupd);
        hook_enter(g_libg, 0x9c32a4, defer_hook);
        o_cam = hook_replace(g_libg, 0x862bfc, my_cam);
        o_view = hook_replace(g_libg, 0x83b030, my_view);
        o_lag = hook_replace(g_libg, 0x7f003c, my_lag);
        hook_enter(g_libg, 0x59cb7c, my_hud);
        hook_enter(g_libg, 0xe82924, submit_hook);
        hook_enter(g_libg, 0xc22d00, my_cl_location);   /* diversity round: the client's location (div_reset) */
        hook_enter(g_libg, 0xaeabd4, my_loc_map);   /* custom map layout (div.reserved[1]) */
        if (g_cube_counter) cube_counter_install();
        if (g_intro_render >= 0 || !g_loading_render) { int r = hook_flag_skip(g_libg, 0xeaab68, 0x39421268, &g_no_draw, 0xeaac58);
            LOG("[env] no-draw patch 0xeaab68 (intro frames drawn: last %d, loading frames drawn: %d): %s\n", g_intro_render, g_loading_render, r ? "NOT applied" : "applied"); }
    }
    (void)g_cube_tbl_dummy;
    if (getenv("NBHOST_TRACE_MBANK")) hook_enter(g_libg, 0xcc0ffc, mbank_hook);
    /* diversity round: area effect types Dot (2) and Hot (4) are not in the type whitelist of the area apply 0xb29494 (mask
     * 0x10400440000001 built at 0xb29600: mov x8,#1; movk ...), so damage / heal over time areas (Barley's puddle, ...) never
     * act, although the damage amount 0xb29078 handles Dot. Byte-checked patch: mov x8,#0x15 (bits 0, 2, 4). --area-dot 0: off. */
    if (g_area_dot) {
        if (*(uint32_t *)B(0xb29600) == 0xd2800028) { patch_u32(g_libg, 0xb29600, 0xd28002a8); LOG("[env] area types Dot / Hot admitted (0xb29600)\n"); }
        else LOG("[env] area whitelist 0xb29600: unexpected bytes %08x, not patched\n", *(uint32_t *)B(0xb29600));
    }
    if (g_release_defer) { o_dbfa1c = hook_replace(g_libg, 0xdbfa1c, my_dbfa1c); o_dc1ebc = hook_replace(g_libg, 0xdc1ebc, my_dc1ebc); }
    if (g_load_yield) { extern void hook_bl(Module *, uint64_t, void *); uint32_t w = *(uint32_t *)B(0xc84b64);
        if (w == 0x9402bdfa) { hook_bl(g_libg, 0xc84b64, my_wait_done); LOG("[env] loading wait loop 0xc84b64: sleeps when idle\n"); }
        else LOG("[env] loading wait loop: unexpected bytes %08x, not patched\n", w); }
    if (g_acc694) { o_acc694 = hook_replace(g_libg, 0xacc694, my_acc694); o_acc4c0 = hook_replace(g_libg, 0xacc4c0, my_acc4c0); LOG("[env] registry lookup 0xacc694: C port%s\n", g_acc694_check ? " (checked against the original)" : ""); }
    hits_install();
    /* Item update 0xb6b8e0 (vtable 0x1209240 +0x28), arrival of an item flying to a target (+0x90 set, target +0xa8): two
     * virtual calls on the target without a null check. The target pointer was NULL in two soak crashes (SIGSEGV at
     * 0xb6df7c, sim-only and client mode, ~1 per 5k episodes with random actions). Guards: NULL -> the game's own
     * "target not alive" paths (0xb6defc -> 0xb6df68, 0xb6df78 -> 0xb6d154). Byte-checked; --no-item-guard: off. */
    if (g_item_guard) {
        int r1 = hook_null_skip(g_libg, 0xb6defc, 0xf9405660, 0, 0xb6df68), r2 = hook_null_skip(g_libg, 0xb6df78, 0xf9405660, 0, 0xb6d154);
        LOG("[env] item target null guards 0xb6defc/0xb6df78: %s\n", (r1 || r2) ? "NOT applied" : "applied");
    }
    LOG("[env] hooks installed (seed patch on, %d steps per client frame)\n", g_env_spf);
}
