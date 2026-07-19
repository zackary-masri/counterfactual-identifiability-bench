#!/bin/bash
# Local-model roster: serve each with vLLM, run the 10k benchmark, next model.
# Pod Used: NVIDIA B200, volume disk >= 300GB. pip install vllm. export HF_TOKEN.
# Safe to re-run: finished answers kept, failures retried.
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
BUDGET=3000

wait_ready () {
  for i in $(seq 1 540); do
    if curl -s http://localhost:8000/v1/models | grep -q "\"id\""; then return 0; fi
    sleep 10
  done
  return 1
}

for MODEL in "${MODELS[@]}"; do
  TAG=$(printf '%s' "$MODEL" | tr '/:' '__')
  OUT="answers_${TAG}__eval_10k.jsonl"
  DONE=$(python3 -c "
import json,os
n=0
if os.path.exists('$OUT'):
    n=sum(1 for l in open('$OUT') if json.loads(l).get('model_answer'))
print(n)")
  if [ "$DONE" -ge 10000 ]; then
    echo "=== $MODEL: already complete ($DONE answers), skipping ==="
    continue
  fi

  echo "=== $MODEL: checking repo id / access ==="
  if ! python3 -c "from huggingface_hub import model_info; model_info('$MODEL')" 2> "logs/hfcheck_${TAG}.log"; then
    echo "!!! $MODEL: repo not found or not accessible (wrong id, or license not accepted)"
    echo "    see logs/hfcheck_${TAG}.log -- skipping"
    continue
  fi

  echo "=== $MODEL: starting vLLM server ==="
  nohup vllm serve "$MODEL" --port 8000 --max-model-len 4096 \
      --gpu-memory-utilization 0.94 --max-num-seqs 64 \
      > "logs/vllm_${TAG}.log" 2>&1 &
  VPID=$!
  # If the 35B OOMs, add --enforce-eager to the line above and rerun.
  if ! wait_ready; then
    echo "!!! $MODEL: server failed or not ready in 90 min. Last lines of its log:"
    tail -40 "logs/vllm_${TAG}.log" | grep -v "^$" | tail -25
    kill $VPID 2>/dev/null; pkill -f "vllm serve" 2>/dev/null; sleep 5; continue
  fi

  echo "    server up -> evaluating"
  python3 run_frontier.py --provider local --model "$MODEL" \
      --max_tokens "$BUDGET" --workers 32 2>&1 | tee "logs/eval_${TAG}.log"

  kill $VPID 2>/dev/null
  pkill -f "vllm serve" 2>/dev/null
  sleep 10
done

echo
echo "Done. Reports: tail -40 logs/eval_*.log"
