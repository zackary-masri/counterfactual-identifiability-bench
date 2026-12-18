#!/bin/bash
# Score finished runs (CPU only, seconds; fine on a login node or a laptop).
#   bash pace/score.sh pilot     pilot answers in runs_revision/
#   bash pace/score.sh full      hard split (both prompts) and the 10k no-hints runs
#   bash pace/score.sh rq4       fine-tuned models on held-out mechanisms and the hard split
#   bash pace/score.sh extra     two-field prompt, repeated samples, LoRA rank 64
# Published prompt -> released parser (comparable with the paper's tables).
# No-hints prompt  -> extended parser (free-form abstentions; differences are counted).
set -euo pipefail
cd "$(dirname "$0")/.."
S=scoring/score_v2.py
case "${1:-}" in
  pilot)
    python3 $S --eval hard/eval_hard_pilot.jsonl --answers 'runs_revision/answers_*__eval_hard_pilot.jsonl' \
        --exclude __plain__ --json runs_revision/score_pilot_orig.json
    python3 $S --eval hard/eval_hard_pilot.jsonl --answers 'runs_revision/answers_*__plain__eval_hard_pilot.jsonl' \
        --parser extended --json runs_revision/score_pilot_plain.json ;;
  full)
    python3 $S --eval hard/eval_hard.jsonl --answers 'runs_revision/answers_*__eval_hard.jsonl' \
        --exclude __plain__,__twofield__,__t0 --json runs_revision/score_hard_orig.json
    python3 $S --eval hard/eval_hard.jsonl --answers 'runs_revision/answers_*__plain__eval_hard.jsonl' \
        --parser extended --json runs_revision/score_hard_plain.json
    python3 $S --eval benchmark/eval_10k.jsonl --answers 'runs_revision/answers_*__plain__eval_10k.jsonl' \
        --parser extended --json runs_revision/score_10k_plain.json ;;
  rq4)
    python3 $S --eval training/eval_heldout_mech.jsonl --answers 'runs_revision/rq4/answers_*__eval_heldout_mech.jsonl' \
        --json runs_revision/rq4/score_heldout_mech.json
    python3 $S --eval hard/eval_hard.jsonl --answers 'runs_revision/rq4/answers_*__eval_hard.jsonl' \
        --exclude __plain__ --json runs_revision/rq4/score_hard_orig.json
    python3 $S --eval hard/eval_hard.jsonl --answers 'runs_revision/rq4/answers_*__plain__eval_hard.jsonl' \
        --parser extended --json runs_revision/rq4/score_hard_plain.json ;;
  extra)
    python3 $S --eval hard/eval_hard.jsonl --answers 'runs_revision/answers_*__twofield__eval_hard.jsonl' \
        --json runs_revision/score_hard_twofield.json
    python3 scoring/sample_stability.py --eval hard/eval_hard.jsonl \
        --answers 'runs_revision/answers_*__plain__t*_s*__eval_hard.jsonl'
    python3 $S --eval training/eval_heldout_mech.jsonl --answers 'runs_revision/rq4/answers_*-r64__eval_heldout_mech.jsonl' \
        --json runs_revision/rq4/score_heldout_mech_r64.json ;;
  *) echo "usage: bash pace/score.sh pilot|full|rq4|extra"; exit 1 ;;
esac
