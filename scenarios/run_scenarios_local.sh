#!/bin/bash
# Scenario-twin experiment, local roster: serve each model with vLLM and run
# the 1,200 scenarios with the same prompt, parser, and settings as the main
# runs. Mirrors scripts/run_local_all.sh. Resumable and safe to re-run.
# Run from this folder on an 80 GB-class GPU (a B200 was used for the paper).
set -u
mkdir -p logs
export HF_HOME=${HF_HOME:-/workspace/hf}
pip install -q hf_transfer 2>/dev/null || true
export HF_HUB_ENABLE_HF_TRANSFER=1

# run_frontier.py and the grader it imports must sit next to the eval file.
[ -f run_frontier.py ] || cp ../scripts/run_frontier.py .
[ -f grade_identifiability.py ] || cp ../scoring/grade_identifiability.py .

EVAL=eval_scenarios.jsonl
N=$(wc -l < "$EVAL")
MODELS=(
  "google/gemma-4-31B-it"
  "Qwen/Qwen3.6-35B-A3B"
  "nvidia/Nemotron-Cascade-2-30B-A3B"
  "openai/gpt-oss-20b"
)
BUDGET=3000   # same --max_tokens as the main local runs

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
  OUT="answers_${TAG}__eval_scenarios.jsonl"
  DONE=$(python3 -c "
import json,os
print(len({json.loads(l)['idx'] for l in open('$OUT') if json.loads(l).get('model_answer')}) if os.path.exists('$OUT') else 0)")
  RECHECK=0   # rerun 100 original code problems to confirm the July temperature
  case "$MODEL" in google/gemma-4-31B-it|openai/gpt-oss-20b)
    [ -s "recheck_${TAG}.jsonl" ] || RECHECK=1 ;;
  esac
  if [ "$DONE" -ge "$N" ] && [ "$RECHECK" -eq 0 ]; then
    echo "=== $MODEL: already complete ($DONE answers), skipping ==="
    continue
  fi

  echo "=== $MODEL: starting vLLM server ==="
  nohup vllm serve "$MODEL" --port 8000 --max-model-len 4096 \
      --gpu-memory-utilization 0.94 --max-num-seqs 64 \
      > "logs/vllm_scen_${TAG}.log" 2>&1 &
  VPID=$!
  if ! wait_ready $VPID; then
    echo "!!! $MODEL: server failed. Last lines of its log:"
    tail -40 "logs/vllm_scen_${TAG}.log" | grep -v "^$" | tail -25
    kill $VPID 2>/dev/null; pkill -f "vllm serve" 2>/dev/null; sleep 5; continue
  fi

  echo "    server up -> evaluating $N scenarios"
  python3 run_frontier.py --provider local --model "$MODEL" --eval "$EVAL" \
      --max_tokens "$BUDGET" --workers 32 2>&1 | tee "logs/eval_scen_${TAG}.log"
  if [ "$RECHECK" -eq 1 ]; then
    echo "    rechecking 100 original code problems at temperature 0"
    python3 run_frontier.py --provider local --model "$MODEL" \
        --eval ../benchmark/eval_10k.jsonl --limit 100 --max_tokens "$BUDGET" \
        --workers 32 --out "recheck_${TAG}.jsonl" > "logs/recheck_${TAG}.log" 2>&1
  fi

  kill $VPID 2>/dev/null
  pkill -f "vllm serve" 2>/dev/null
  sleep 10
done

echo
echo "Done. Compare with the code twins:  python3 compare_formats.py --scen_dir . --code_dir ../runs_main"
echo "Temperature check for GPT-OSS-20B:   python3 recheck_sampling.py --code_dir ../runs_main"
