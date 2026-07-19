#!/bin/bash
# RQ3 on the local roster, for each model, start vLLM once, then run the
# disambiguated and forced-choice contracts against it (the original contract
# is the Phase-2 baseline and is already done). Resumable, safe to re-run.
# Pod used: NVIDIA B200 GPU.
set -u
mkdir -p logs
export HF_HOME=${HF_HOME:-/workspace/hf}
pip install -q hf_transfer 2>/dev/null || true
export HF_HUB_ENABLE_HF_TRANSFER=1

MODELS=(
  "google/gemma-4-31B-it"
  "Qwen/Qwen3.6-35B-A3B"
  "nvidia/Nemotron-Cascade-2-30B-A3B"
  "openai/gpt-oss-20b"
)
CONTRACTS=(disambig forced)
BUDGET=3000

count_valid () {
  python3 -c "
import json,os
n=0
if os.path.exists('$1'):
    n=len({json.loads(l)['idx'] for l in open('$1') if json.loads(l).get('model_answer')})
print(n)"
}

wait_ready () {
  for i in $(seq 1 540); do
    if ! kill -0 "$1" 2>/dev/null; then return 1; fi
    if curl -s http://localhost:8000/v1/models | grep -q "\"id\""; then return 0; fi
    sleep 10
  done
  return 1
}

for MODEL in "${MODELS[@]}"; do
  TAG=$(printf '%s' "$MODEL" | tr '/:' '__')
  NEED=0
  for C in "${CONTRACTS[@]}"; do
    OUT="answers_${TAG}__${C}__eval_10k.jsonl"
    if [ "$(count_valid "$OUT")" -lt 10000 ]; then NEED=1; fi
  done
  if [ "$NEED" -eq 0 ]; then
    echo "=== $MODEL: both contracts complete, skipping ==="
    continue
  fi

  echo "=== $MODEL: starting vLLM server ==="
  nohup vllm serve "$MODEL" --port 8000 --max-model-len 4096 \
      --gpu-memory-utilization 0.94 --max-num-seqs 64 \
      > "logs/vllm_rq3_${TAG}.log" 2>&1 &
  VPID=$!
  if ! wait_ready $VPID; then
    echo "!!! $MODEL: server failed. Last lines of its log:"
    tail -40 "logs/vllm_rq3_${TAG}.log" | grep -v "^$" | tail -25
    kill $VPID 2>/dev/null; pkill -f "vllm serve" 2>/dev/null; sleep 5; continue
  fi

  for C in "${CONTRACTS[@]}"; do
    OUT="answers_${TAG}__${C}__eval_10k.jsonl"
    if [ "$(count_valid "$OUT")" -ge 10000 ]; then
      echo "    $C: already complete, skipping"
      continue
    fi
    echo "    running contract: $C"
    python3 run_frontier.py --provider local --model "$MODEL" \
        --contract "$C" --max_tokens "$BUDGET" --workers 32 \
        2>&1 | tee "logs/eval_rq3_${TAG}_${C}.log"
  done

  kill $VPID 2>/dev/null
  pkill -f "vllm serve" 2>/dev/null
  sleep 10
done

echo
echo "RQ3 local done. Reports: tail -40 logs/eval_rq3_*.log"
