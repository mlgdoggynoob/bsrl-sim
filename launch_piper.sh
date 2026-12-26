#!/bin/bash
# Piper's training plan as command lines (notes/piper_plan.md): the stages' train_fast flags in one place.
#   source env.sh; bash launch_piper.sh STAGE [--resume CKPT] [any train_fast flag, wins over the stage's]
#   STAGE   measure         this PC's speed (bench_hw), then the ladder on every run's last checkpoint (or those in RUNS="r51 r52")
#           base            BC, then PPO mostly vs natives, on every map against every brawler
#           arm-control | arm-trade | arm-horizon | arm-free | arm-memory
#                           the 8 h comparisons from base's checkpoint: one change each against arm-control
#           league          self-play league; pass the winning arms' flags after it
#           robust          two-model vision noise and stronger natives
#   DRY=1: print the command and stop. Speed flags (--n, --workers, --tf32 ...): python -m bench_hw prints this PC's.
# Nothing here starts by itself: a stage runs only when it is launched.
set -eu
st=${1:?launch_piper: STAGE needed (measure, base, arm-control, arm-trade, arm-horizon, arm-free, arm-memory, league, robust)}; shift
if [ $st = measure ]; then
  cks=""; for r in ${RUNS:-$(ls "$SIM_WORK/runs")}; do [ -f "$SIM_WORK/runs/$r/ckpt_last.pt" ] && cks="$cks,$SIM_WORK/runs/$r/ckpt_last.pt"; done
  lad=(python -m ladder --players "native$cks" --episodes 300 --cmd-vel 1 "$@")
  echo "python -m bench_hw --json $SIM_WORK/bench_hw.json; ${lad[*]} --suite field, then --suite mirror"; [ -z "${DRY:-}" ] || exit 0
  python -m bench_hw --json "$SIM_WORK/bench_hw.json"
  NB_LIVE_NUMBERS=1 "${lad[@]}" --suite field; NB_LIVE_NUMBERS=1 "${lad[@]}" --suite mirror; exit 0
fi
# what a real match looks like: all maps, random brawlers for everyone else, the live bot's own-velocity reading, cards on,
# the balance changes since the build; evals on the same terms (100 battles = +-0.57 rank, a trend; ladder.py decides)
all=(--brawler Sniper --loc all --opp-roster all --eval-loc all --eval-opp-roster 1 --cmd-vel 1 --live-numbers 1
     --gadgets 1 --hyper 1 --star-powers 1 --gears 1 --native-profile none,human,hard
     --overlap-update 0 --eval-min 120 --eval-episodes 100 --evalb-episodes 100 --league-every 50 --league-size 24)
arm=(--hours 8 --sp 0.5 --main-share 0.5)
case $st in
  base)        s=(--run piper_base --hours 30 --bc-updates 40 --sp 0.3 --main-share 0.5);;
  arm-control) s=(--run piper_arm_control "${arm[@]}");;
  arm-trade)   s=(--run piper_arm_trade "${arm[@]}" --reward-w '{"dealt":1.0}');;   # default: 1000 dealt pays 0.5, 1000 lost costs 1
  arm-horizon) s=(--run piper_arm_horizon "${arm[@]}" --gamma-end 0.998 --gamma-updates 300);;   # 20 s -> 50 s
  arm-free)    s=(--run piper_arm_free "${arm[@]}" --kl-floor 0);;      # no pull to the native AI's play
  arm-memory)  s=(--run piper_arm_memory "${arm[@]}" --seq 32 --chunks 128);;   # gradients through 3.2 s, same rows per minibatch
  league)      s=(--run piper_league --hours 150 --sp 0.7 --main-share 0.5 --native-lead 0.5);;
  robust)      s=(--run piper_robust --hours 40 --sp 0.7 --main-share 0.5 --native-lead 0.7 --noise 2);;
  *) echo "launch_piper: unknown stage $st"; exit 2;;
esac
case $st in base) ;; *) case " $* " in *" --resume "*) ;; *) echo "launch_piper: $st needs --resume CKPT"; exit 2;; esac;; esac
cmd=(python -m train_fast "${all[@]}" "${s[@]}" "$@")
echo "${cmd[*]}"; [ -n "${DRY:-}" ] || exec "${cmd[@]}"
