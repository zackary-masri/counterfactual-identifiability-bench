#!/bin/bash
# Hosted models on the hard split, both prompts. No GPU needed: run this from
# your laptop or a PACE login node, with API keys in ~/.cfbench_secrets or the
# environment (TOGETHER_API_KEY, OPENAI_API_KEY).
#
#   bash pace/run_api.sh pilot     150 pilot problems (cents to a few dollars)
#   bash pace/run_api.sh full      3,000 problems x 2 prompts per model
#
# Three hosted models keep the local-versus-frontier comparison (RQ2) at a
# modest cost: GLM-5.2 and DeepSeek-V4-Pro (open weights, hosted), GPT-5.5
# (closed). From July token counts, 6,000 queries cost roughly $7-17 each for
# GLM-5.2 and DeepSeek-V4-Pro and $33-84 for GPT-5.5, depending on how much
# longer the answers get. Add Claude Fable 5 or others by extending MODELS.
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
  "together deepseek-ai/DeepSeek-V4-Pro"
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
