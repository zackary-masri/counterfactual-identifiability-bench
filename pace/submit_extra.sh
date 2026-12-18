#!/bin/bash
# Step 4: experiments added after Reviewers 7VTD and Nzdo.
#   * two-field prompt (STATUS line + answer) on the hard split, three local models
#     -> does the model state that the answer is underdetermined? (7VTD, Nzdo)
#   * three samples at temperature 0.7 (seeds 1-3) with the no-hints prompt on the
#     hard split, three local models -> is overconfidence stable, not noise? (Nzdo)
#   * LoRA rank 64 for the Gemma point-only fine-tune -> a second adapter
#     setting (7VTD, Nzdo, xwnd)
#
#   bash pace/submit_extra.sh          (from the repo root, on a login node)
#   bash pace/score.sh extra           (when they finish)
set -euo pipefail
cd "$(dirname "$0")/.."
source pace/config.sh
mkdir -p logs
for MODEL in "${LOCAL_MODELS[@]}"; do
  sbatch $(sbatch_flags) -t 8:00:00 -J "twofield-${MODEL##*/}" \
    --export=ALL,MODEL="$MODEL",EVALS="hard/eval_hard.jsonl",CONTRACTS="twofield",MAX_TOKENS=8192 \
    pace/eval_job.sbatch
  sbatch $(sbatch_flags) -t 8:00:00 -J "samples-${MODEL##*/}" \
    --export=ALL,MODEL="$MODEL",EVALS="hard/eval_hard.jsonl",CONTRACTS="plain",MAX_TOKENS=8192,SEEDS="1 2 3",TEMPERATURE=0.7 \
    pace/eval_job.sbatch
done
sbatch $(sbatch_flags "$RQ4_GPU" "$RQ4_FEATURE" "$RQ4_PARTITION") -J "rq4-gemma4-point-r64" \
  --export=ALL,BASE="google/gemma-4-31B-it",NAME="gemma4-sft-point-mech-r64",VARIANT="point",RANK=64 \
  pace/rq4_job.sbatch
