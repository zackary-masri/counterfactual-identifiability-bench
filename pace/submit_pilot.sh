#!/bin/bash
# Step 1: the pilot. Each of the three local models answers the 150-problem
# pilot (50 per class, every family) under the published prompt and the
# no-hints prompt. About 30-60 GPU-minutes per model.
#
#   bash pace/submit_pilot.sh          (from the repo root, on a login node)
#   squeue -u $USER                    (watch the jobs)
#   bash pace/score.sh pilot           (when they finish)
#
# Check before submitting anything: add --test-only to the sbatch line below
# to have Slurm validate the account, QOS, and GPU request without running.
set -euo pipefail
cd "$(dirname "$0")/.."
source pace/config.sh
mkdir -p logs
for MODEL in "${LOCAL_MODELS[@]}"; do
  sbatch $(sbatch_flags) -t 3:00:00 -J "pilot-${MODEL##*/}" \
    --export=ALL,MODEL="$MODEL",EVALS="hard/eval_hard_pilot.jsonl",CONTRACTS="orig plain",MAX_TOKENS=8192 \
    pace/eval_job.sbatch
done
