#!/bin/bash
# train_fast --curriculum with relaunches: exit 3 = the next step boots other instances (arena / maps / native profile /
# reward / intents: steps 3, 4, 6, 7, 8), so run
# again with --resume RUN/ckpt_last.pt (the checkpoint carries the step). Any other exit code ends the loop.
#   source env.sh; bash launch_curriculum.sh --run NAME --curriculum 1 [train_fast flags]
# shortcut: --hours counts from each relaunch, not from the first start.
set -u
args=("$@"); run=""
for ((i = 0; i < ${#args[@]}; i++)); do [ "${args[i]}" = --run ] && run=${args[i+1]:-}; done
[ -n "$run" ] || { echo "launch_curriculum: --run NAME needed"; exit 2; }
while true; do
  python -m train_fast "${args[@]}"; rc=$?
  [ $rc -eq 3 ] || exit $rc
  new=(); skip=0
  for x in "${args[@]}"; do
    if [ $skip = 1 ]; then skip=0; continue; fi
    if [ "$x" = --resume ]; then skip=1; continue; fi
    new+=("$x")
  done
  args=("${new[@]}" --resume "$SIM_WORK/runs/$run/ckpt_last.pt")
  echo "[launch_curriculum] exit 3: relaunch ${args[*]}"
done
