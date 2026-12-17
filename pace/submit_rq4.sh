#!/bin/bash
# Step 3: the fine-tuning redo (RQ4) with a mechanism-disjoint split and a
# second model. Four jobs: {Gemma 4 31B, GPT-OSS-20B} x {point-only, repair mix}.
# GPT-OSS-20B is the second model because its default behavior differs from
# Gemma's (under the published prompt it abstains explicitly on 385 of 3,000
# not-identifiable problems, Gemma on none), which answers the concern that
# Gemma was the model least likely to break. It is also a different family
# and size (20B, OpenAI) from Gemma (31B, Google).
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
for PAIR in "google/gemma-4-31B-it gemma4" "openai/gpt-oss-20b gptoss"; do
  set -- $PAIR
  for VARIANT in point mix; do
    sbatch $(sbatch_flags "$RQ4_GPU" "$RQ4_FEATURE" "$RQ4_PARTITION") -J "rq4-$2-$VARIANT" \
      --export=ALL,BASE="$1",NAME="$2-sft-${VARIANT}-mech",VARIANT="$VARIANT" \
      pace/rq4_job.sbatch
  done
done
