#!/bin/bash
# Hosted models on the hard split, both prompts. No GPU needed: run this from
# your laptop (Git Bash or WSL) or a PACE login node, with API keys in
# ~/.cfbench_secrets or the environment (TOGETHER_API_KEY, OPENAI_API_KEY).
#
#   bash pace/run_api.sh pilot     150 pilot problems (cents to a few dollars)
#   bash pace/run_api.sh full      3,000 problems x 2 prompts per model
#
# Hosted models keep the local-versus-frontier comparison (RQ2): GLM-5.2
# (open weights, hosted) and GPT-5.5 (closed). From July token counts, 6,000
# queries cost roughly $7-17 for GLM-5.2 and $33-84 for GPT-5.5, depending on
# how much longer the answers get. Add others by extending MODELS.
#
# DeepSeek-V4-Pro is not in the default list. Georgia's prohibited software and
# services standard names DeepSeek and bars its use on state-owned systems, so
# never run it from PACE or another Georgia Tech machine. Whether to run it at
# all from a personal computer is a question for your advisor.
#
# The budget is 8,192 output tokens. In July, DeepSeek-V4-Pro ran at the
# script's 400-token default and was cut off on 3 problems, one of which was
# then scored as overconfident.
set -uo pipefail
cd "$(dirname "$0")/.."
[ -f "$HOME/.cfbench_secrets" ] && source "$HOME/.cfbench_secrets"
export PYTHONPATH="$(pwd)/scoring"
pip install -q requests 2>/dev/null || true
case "${1:-}" in
  pilot) EVAL=hard/eval_hard_pilot.jsonl ;;
  full)  EVAL=hard/eval_hard.jsonl ;;
  *) echo "usage: bash pace/run_api.sh pilot|full"; exit 1 ;;
esac
MODELS=(
  "together zai-org/GLM-5.2"
  "openai gpt-5.5"
)
mkdir -p runs_revision && cd runs_revision
for PM in "${MODELS[@]}"; do
  set -- $PM
  for C in orig plain; do
    echo "=== $2 | $EVAL | contract=$C ==="
    python3 ../scripts/run_frontier.py --provider "$1" --model "$2" --eval "../$EVAL" \
        --contract "$C" --max_tokens 8192 --workers 8 2>&1 | tail -20
  done
done
