#!/bin/bash
# Piper in the fast copy of Showdown (fastsim/), one step a call: source env.sh; bash launch_fast.sh STEP [flags of that step's program]
#   measure             find this PC's fastest training settings, any NVIDIA card (about 5 minutes)
#   practice HOURS      train run piper_fast for HOURS more; stopping it (Ctrl+C) loses at most 2 minutes, calling it again carries on
#   race [CKPT]         every way of practicing (fastsim/race.py) from the same policy for 10 minutes each, then the same battles: which one to add to practice
#   size MINUTES [CKPT] how large should her network be? Width 256 and 512, each trained from nothing for MINUTES (120 or more: short runs favour the small one), then the
#                       same battles for both: usual, best scripted and nine players run by CKPT, as judge plays them. --only d256,d512,d256deep adds two more layers. Before the long run
#   judge [CKPT]        every finished race run (and CKPT) against easy opponents, scripted ones at their best, and nine players run by CKPT; trains nothing
#   exam_hard [CKPT]    300 battles against a better version of the game's AI (it dodges, retreats, leads its shots), 300 more with moves tried out first
#   exam [CKPT]         300 battles in the real game with the bot's delay, 300 with moves tried out first, 100 with no delay, 100 with her place unknown
#   drawn [CKPT]        60 battles of the drawn game, the bot's whole code on BrawlNet: BRAWLNET=path/BrawlNet.onnx, the bot in ../bsrl or BOT=path
#   loadout [CKPT]      which gadget, star power and gears she wins most with, and her worst maps
#   export [CKPT]       write the file the BSRL bot plays, $SIM_WORK/fast/policy_z_<run>.onnx, and the two .tryout files (Windows; needs pip install ziglang).
#                       All three go into the bot's models/policy/
#   RUN=name: another run than piper_fast. N=hosts of the exams. DRY=1: print the command and stop. Nothing here starts by itself.
set -eu
st=${1:?launch_fast: STEP needed (measure, practice, race, size, judge, exam, exam_hard, drawn, loadout, export)}; shift; run=${RUN:-piper_fast}; dir=$SIM_WORK/fast/$run; ck=$dir/last.pt; out=$SIM_WORK/fast/policy_z_$run.onnx
if [ "$st" = size ]; then m=${1:?launch_fast size: MINUTES needed}; shift; fi
case $st in race|size|judge|exam|exam_hard|drawn|loadout|export) case ${1:-} in ""|--*) ;; *) ck=$1; shift;; esac;; esac
case $st in
  measure)  cmd=(python -m fastsim.tune "$@");;
  practice) h=${1:?launch_fast practice: HOURS needed}; shift
            done_=$(python - "$dir/last.pt" <<'P'
import os, sys
if os.path.exists(sys.argv[1]): import torch; print(int(torch.load(sys.argv[1], map_location="cpu", weights_only=False).get("secs", 0) // 60))
else: print(0)
P
)
            cmd=(python -m fastsim.train --run "$run" --auto 1 --resume 1 --minutes $((done_ + h * 60)) --snap-min 20 --eval-min 10 "$@");;
  race)     cmd=(python -m fastsim.race --init "$ck" "$@");;
  size)     cmd=(python -m fastsim.race --set size --tough 1 --minutes "$m" "$@"); [ ! -f "$ck" ] || cmd+=(--ref "$ck");;
  judge)    shopt -s nullglob; cmd=(python -m fastsim.judge --ref "$ck" "$ck" "$SIM_WORK"/fast/race_*/last.pt "$@");;
  exam_hard) cmd=(python -m fastsim.host --ckpt "$ck" --suite hard --episodes 300 --n "${N:-4}" --also bot_try:300 "$@");;
  exam)     cmd=(python -m fastsim.host --ckpt "$ck" --episodes 300 --n "${N:-4}" --also bot_try:300,clean:100,noloc:100 "$@");;
  drawn)    [ -n "${DRY:-}" ] || python -m fastsim.export "$ck" "$out" --tryout here
            cmd=(python -m fastsim.host --mode pixels --also pixels_try,link --want 60 --n "${N:-3}" --onnx "$out" --eyes "${BRAWLNET:?launch_fast drawn: BRAWLNET=path/BrawlNet.onnx needed}" --bot "${BOT:-$(dirname "$PWD")/bsrl}" "$@");;
  loadout)  cmd=(python -m fastsim.loadout "$ck" "$@");;
  export)   cmd=(python -m fastsim.export "$ck" "$out" --tryout "${TARGET:-x86_64-windows-gnu}" "$@");;
  *) echo "launch_fast: unknown step $st"; exit 2;;
esac
echo "${cmd[*]}"; [ -n "${DRY:-}" ] || exec "${cmd[@]}"
