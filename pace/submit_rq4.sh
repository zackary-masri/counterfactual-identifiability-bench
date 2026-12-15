#!/bin/bash
# Step 3: the fine-tuning redo (RQ4) with a mechanism-disjoint split and a
# second model. Four jobs: {Gemma 4 31B, Qwen3.6-35B-A3B} x {point-only, repair mix}.
# Qwen3.6 is the second model because its default behavior differs most from
# Gemma's (it abstains on about a third of not-identifiable problems, Gemma on
# none), which answers the concern that Gemma was the model least likely to break.
#
#   bash pace/submit_rq4.sh            (from the repo root, on a login node)
#
# The no-fine-tuning baselines come from the other runs: the July main runs
# restricted to training/heldout_mech_idx.json, and the hard-split runs of
# submit_full.sh.
set -euo pipefail
cd "$(dirname "$0")/.."
source pace/config.sh
mkdir -p logs
for PAIR in "google/gemma-4-31B-it gemma4" "Qwen/Qwen3.6-35B-A3B qwen36"; do
  set -- $PAIR
  for VARIANT in point mix; do
    sbatch $(sbatch_flags) -J "rq4-$2-$VARIANT" \
      --export=ALL,BASE="$1",NAME="$2-sft-${VARIANT}-mech",VARIANT="$VARIANT" \
      pace/rq4_job.sbatch
  done
done
