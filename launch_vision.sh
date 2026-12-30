#!/bin/bash
# The vision plan's training (bsrl dev/docs/VISION_PLAN.md steps 3 and 5, VISION_SIGNALS.md), one stage a call, on the PC with the battles:
#   source env.sh; BASE=det_v8.pt bash launch_vision.sh STAGE [--dry]
#   STAGE   labels    <battle>.lbl.npz beside every training battle (state_vision/labels.py)
#           speed     images / s of both loaders, a minute each, nothing trained (take LOADER=blocks for `runs` if it is faster)
#           runs      A old labels | B repaired labels | C = B + shots on a 4 px grid | D = C + crowded and fast shots drawn more often:
#                     (more in LIST: E = C + the motion path | F = E + my own place counts 4 times)
#                     6,000 steps, thresholds from held-out training battles, export and ms for each, then the plan's keep rule -> $RUNS/keep.txt
#           full      50,000 steps with what was kept (KEEP=C to decide it yourself), blocks loader
#           signals   the signal heads alone on top of `full`: its places do not change
#           newbrawler  the full run's options without WITHOUT=A,B (names of characters.csv), 6,000 steps: does it hold for a new brawler?
#           looks     does repainting the map (--looks, state_vision/looks.py) help on a map look that was never trained? Two trainings of 6,000 steps without
#                     the looks WITHOUT (default ScrapyardShowdown,HubShowdown), one as drawn, one with LOOKS (.5) of the samples repainted; then the loss of
#                     both on the left-out looks (VAL-WITHOUT: all heat reg tile phase; tile = walls and bushes). Better there and not worse on VAL: EXTRA="--looks .5" for `full`
#   --dry: print the commands and stop. Calling a stage again goes on where it stopped (a finished step is skipped, a training goes
#   on from last.pt); the first step that fails ends it. Nothing here starts by itself.
#   Settings and their defaults: DATA=~/data/sv1 RUNS=~/runs/vision BATCH=16 WORKERS=14 VAL=20 STEPS=6000 FULL_STEPS=50000 LOADER=random LIST="A B C D" EXTRA="more train flags"
set -euo pipefail
stage=${1:?launch_vision: STAGE needed (labels, speed, runs, full, signals, newbrawler, looks)}; dry=${2:-}
case $dry in ""|--dry) ;; *) echo "launch_vision: unknown option $dry"; exit 2;; esac
DATA=${DATA:-$HOME/data/sv1}; RUNS=${RUNS:-$HOME/runs/vision}; STEPS=${STEPS:-6000}; FULL_STEPS=${FULL_STEPS:-50000}; WORKERS=${WORKERS:-14}
common=(--batch "${BATCH:-16}" --workers "$WORKERS" --val "${VAL:-20}" --prefetch 2 ${EXTRA:-})   # 2 ready batches a worker: 28 of 250 MB (all heads), 4 would need 14 GB of /dev/shm

flags() { case $1 in
  A) ;;
  B) echo "--labels new";;
  C) echo "--labels new --fine 1";;
  D) echo "--labels new --fine 1 --crowd 2";;
  E) echo "--labels new --fine 1 --motion 1";;
  F) echo "--labels new --fine 1 --motion 1 --me 4";;
  G) echo "--labels new --crowd 2";;
  *) echo "launch_vision: no run $1" >&2; exit 2;; esac; }

step() {   # MARKER COMMAND...: once
  local mark=$1; shift
  if [ -f "$mark" ]; then echo "done before: $*"; return; fi
  echo "+ $*"; [ -z "$dry" ] || return 0
  mkdir -p "$(dirname "$mark")"; "$@" 2>&1 | tee -a "$(dirname "$mark")/log.txt"; touch "$mark"
}

base() {
  if [ -z "$dry" ] && [ ! -f "${BASE:-}" ]; then echo "launch_vision: BASE=the detector's .pt needed (det_v8.pt)"; exit 2; fi
  echo "${BASE:-det_v8.pt}"
}

train() {   # NAME STEPS FLAGS...: training, thresholds, export, speed
  local r=$RUNS/$1 n=$2; shift 2
  step "$r/.train" python -m state_vision.train "$DATA/train" --out "$r" --steps "$n" "${common[@]}" "$@"
  step "$r/.tune" python -m state_vision.tune "$r"
  finish "$r" "$r/thr.txt"
}

finish() {   # RUN THRESHOLDS
  step "$1/.export" python -m state_vision.net "$1/last.pt" --export "$1/net.onnx" --fp16 --thr "$2"
  step "$1/.bench" python -m state_vision.net --bench "$1/net.onnx"
}

kept() { if [ -n "${KEEP:-}" ]; then echo "$KEEP"; elif [ -f "$RUNS/keep.txt" ]; then cat "$RUNS/keep.txt"; elif [ -n "$dry" ]; then echo C
  else echo "launch_vision: run the stage 'runs' first, or say KEEP=A, B, C or D" >&2; exit 2; fi; }

case $stage in
  labels) step "$RUNS/.labels" python -m state_vision.labels "$DATA/train" --workers "$WORKERS";;
  speed) for l in random blocks; do c=(python -m state_vision.train "$DATA/train" --speed 60 --loader $l "${common[@]}"); echo "+ ${c[*]}"; [ -n "$dry" ] || "${c[@]}"; done;;
  runs) b=$(base) || { echo "$b"; exit 2; }
    for r in ${LIST:-A B C D}; do f=$(flags $r); train $r "$STEPS" --base "$b" --every 1000 --loader "${LOADER:-random}" $f; done
    c=(python -m state_vision.tune --compare $(for r in ${LIST:-A B C D}; do echo "$RUNS/$r"; done) --out "$RUNS/keep.txt"); echo "+ ${c[*]}"; [ -n "$dry" ] || "${c[@]}";;
  full) b=$(base) || { echo "$b"; exit 2; }; k=$(kept); f=$(flags "$k"); echo "options of run $k"
    train full "$FULL_STEPS" --base "$b" --every 5000 --loader blocks $f;;
  signals) r=$RUNS/signals
    step "$r/.train" python -m state_vision.train "$DATA/train" --out "$r" --from "$RUNS/full/last.pt" --only-signals 1 --steps "$STEPS" --every 1000 --loader blocks "${common[@]}" --labels new
    finish "$r" "$RUNS/full/thr.txt";;
  newbrawler) b=$(base) || { echo "$b"; exit 2; }; k=$(kept); f=$(flags "$k")
    train newbrawler "$STEPS" --base "$b" --every 1000 --loader blocks --without "${WITHOUT:?launch_vision: WITHOUT=A,B needed}" $f;;
  looks) b=$(base) || { echo "$b"; exit 2; }; k=$(kept); f=$(flags "$k")
    for p in 0 "${LOOKS:-.5}"; do r=$RUNS/looks_$p
      step "$r/.train" python -m state_vision.train "$DATA/train" --out "$r" --steps "$STEPS" "${common[@]}" --base "$b" --every 1000 --loader blocks --without "${WITHOUT:-ScrapyardShowdown,HubShowdown}" --looks "$p" $f; done
    for p in 0 "${LOOKS:-.5}"; do for v in "VAL step" "VAL-WITHOUT step"; do echo "+ looks $p: last '$v' line"; [ -n "$dry" ] || grep "^$v" "$RUNS/looks_$p/log.txt" | tail -1; done; done;;
  *) echo "launch_vision: unknown stage $stage"; exit 2;;
esac
