#!/bin/bash
# Piper in the fast copy of Showdown (fastsim/), one step a call: source env.sh; bash launch_fast.sh STEP [flags of that step's program]
#   measure             find this PC's fastest training settings, any NVIDIA card (about 5 minutes)
#   practice HOURS      train run piper_fast for HOURS more; stopping it (Ctrl+C) loses at most 2 minutes, calling it again carries on
#   exam [CKPT]         300 battles in the real game through the bot's eyes, 100 with clean eyes and 100 with her place unknown
#   export [CKPT]       write the file the BSRL bot plays to $SIM_WORK/fast/policy_z_<run>.onnx (copy it into the bot's models/policy/)
#   DRY=1: print the command and stop. Nothing here starts by itself.
set -eu
st=${1:?launch_fast: STEP needed (measure, practice, exam, export)}; shift; run=${RUN:-piper_fast}; dir=$SIM_WORK/fast/$run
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
  exam)     ck=${1:-$dir/last.pt}; [ $# -gt 0 ] && shift; cmd=(python -m fastsim.host --ckpt "$ck" --episodes 300 --n "${N:-4}" --also clean:100,noloc:100 "$@");;
  export)   ck=${1:-$dir/last.pt}; [ $# -gt 0 ] && shift; cmd=(python -m fastsim.export "$ck" "$SIM_WORK/fast/policy_z_$run.onnx" "$@");;
  *) echo "launch_fast: unknown step $st"; exit 2;;
esac
echo "${cmd[*]}"; [ -n "${DRY:-}" ] || exec "${cmd[@]}"
