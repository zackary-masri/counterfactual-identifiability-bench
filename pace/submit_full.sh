#!/bin/bash
# Step 2: the full runs, after the pilot looks sane. For each of the three local models:
#   job A  hard split (3,000 problems), published prompt and no-hints prompt,
#          8,192-token budget
#   job B  original 10,000 problems, no-hints prompt, 3,000-token budget (the
#          budget of the July runs, so the two prompts compare cleanly)
#
#   bash pace/submit_full.sh           (from the repo root, on a login node)
set -euo pipefail
cd "$(dirname "$0")/.."
source pace/config.sh
mkdir -p logs
for MODEL in "${LOCAL_MODELS[@]}"; do
  sbatch $(sbatch_flags) -t 8:00:00 -J "hard-${MODEL##*/}" \
    --export=ALL,MODEL="$MODEL",EVALS="hard/eval_hard.jsonl",CONTRACTS="orig plain",MAX_TOKENS=8192 \
    pace/eval_job.sbatch
  sbatch $(sbatch_flags) -t 8:00:00 -J "plain10k-${MODEL##*/}" \
    --export=ALL,MODEL="$MODEL",EVALS="benchmark/eval_10k.jsonl",CONTRACTS="plain",MAX_TOKENS=3000 \
    pace/eval_job.sbatch
done
