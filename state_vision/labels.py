"""Repaired labels and signal labels, built from the raw state stored with every battle (no rendering).

    python -m state_vision.labels                         # self-check
    python -m state_vision.labels DATA/train --workers 8  # writes <battle>.lbl.npz beside every <battle>.npz

data.py's own `obj` stays as it is (the "old" labels). <battle>.lbl.npz holds:
  obj (m, 14), obj_off (n + 1,)  rows per frame, columns LCOLS = data.COLS + flag, data
      u, v = pixel of the DRAWN place (cx, cy, cz of the dump), the thing the network finds; gx, gy and gu, gv = the game logic's
      place, the answer the policy gets; vx, vy = NaN and flag & BAD_VEL where the value is impossible; data = the game's data id
  sig (m, len(SIG))   a row's signals, NaN = does not apply or is not known (the loss skips it)
  own (n, len(OWN))   my own buttons and status per frame, NaN = not known
flag is a bit set: a row with IGNORE is neither a thing to find nor "nothing here"."""
import os
import numpy as np
from state_vision.data import COLS

LCOLS = COLS + ("flag", "data")
L = {n: i for i, n in enumerate(LCOLS)}
IGNORE, BAD_VEL, BAD_HP, BAD_PLACE = 1, 2, 4, 8

# signals of one row (docs: bsrl dev/docs/VISION_SIGNALS.md; the number in brackets is its row there)
SIG = ("hp_abs", "hp_max",                                      # B1 C5 E4: hit points (characters, summons, boxes)
       "super",                                                 # B3: super charge 0..1 (players)
       "face_x", "face_y", "windup",                            # B5: unit vector of the facing; 1 = an attack is about to leave
       "stun", "slow", "fast", "silence", "shield", "immune",   # B4, D4: 0 / 1 (players)
       "lob", "land_dx", "land_dy", "land_t",                   # C1: 1 = thrown; landing place from the row's place (tiles), seconds to it
       "width", "damage",                                       # C2: radius of the shot (tiles), damage in hit points
       "hurts", "slows", "heals", "trap", "left",               # C3, C4: areas, 0 / 1 for a member of the other team; seconds left
       "moves", "shoots")                                       # C5: summons, 0 / 1
S = {n: i for i, n in enumerate(SIG)}
OWN = ("super", "hyper_charge", "hyper_on", "gadget_ready", "gadget_uses", "gadget_cd", "stun", "slow", "fast", "silence", "shield", "immune")   # D1..D4; shares and 0 / 1; gadget_cd in seconds
O = {n: i for i, n in enumerate(OWN)}


def path(base): return base + ".lbl.npz"


def load(base, z=None):
    """a battle's repaired labels -> dict(obj, obj_off, sig, own), or None when labels.py has not run on it"""
    if not os.path.exists(path(base)): return None
    with np.load(path(base)) as q: return {k: q[k] for k in q.files}
