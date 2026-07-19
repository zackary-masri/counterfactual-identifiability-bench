#!/bin/bash
# RQ4: fine-tuning stress test on Gemma 4 31B.
#   A) train LoRA on point-only problems (standard recipe), merge, serve, eval
#   B) train LoRA on the repair mix, merge, serve, eval
# Run AFTER run_rq3_local.sh (this step deletes other models' caches for disk).
# Evaluation uses eval_heldout.jsonl (6,300 problems never seen in training).
set -u
set -o pipefail
mkdir -p logs /workspace/models
export HF_HOME=${HF_HOME:-/workspace/.cache/huggingface}
command -v vllm >/dev/null 2>&1 || pip install --break-system-packages vllm==0.24.0

FREE_GB=$(df -BG --output=avail /workspace | tail -1 | tr -dc '0-9')
NEED_TRAIN=0
[ -f /workspace/models/gemma4-sft-point/config.json ] || NEED_TRAIN=1
[ -f /workspace/models/gemma4-sft-mix/config.json ] || NEED_TRAIN=1
if [ "$NEED_TRAIN" -eq 1 ] && [ "$FREE_GB" -lt 150 ]; then
  echo "Need ~150GB free on /workspace for merged weights; only ${FREE_GB}GB available."
  echo "RQ3 must be finished first. Then free space with:"
  echo '  rm -rf $HF_HOME/hub/models--Qwen--* $HF_HOME/hub/models--nvidia--* $HF_HOME/hub/models--openai--*'
  exit 1
fi

pip install -q --break-system-packages peft datasets accelerate 2>/dev/null || true

wait_ready () {
  for i in $(seq 1 120); do
    if ! kill -0 "$1" 2>/dev/null; then return 1; fi
    if curl -s http://localhost:8000/v1/models | grep -q "\"id\""; then return 0; fi
    sleep 10
  done
  return 1
}

run_variant () {  # $1 = point|mix
  local NAME="gemma4-sft-$1"
  local DIR="/workspace/models/$NAME"
  local OUT="answers_${NAME}__eval_heldout.jsonl"
  local DONE=$(python3 -c "
import json,os
n=0
if os.path.exists('$OUT'):
    n=len({json.loads(l)['idx'] for l in open('$OUT') if json.loads(l).get('model_answer')})
print(n)")
  if [ "$DONE" -ge 6300 ]; then echo "=== $NAME: eval already complete, skipping ==="; return; fi

  if [ ! -f "$DIR/config.json" ]; then
    echo "=== training $NAME ==="
    python3 train_sft.py --data "sft_train_$1.jsonl" --out "$DIR" \
        2>&1 | tee "logs/train_${NAME}.log" || { echo "!!! training failed"; return; }
  fi

  if [ ! -f "$DIR/config.json" ]; then
    echo "!!! $NAME: no merged model on disk (training failed) -- see logs/train_${NAME}.log"
    return
  fi
  echo "=== serving $NAME ==="
  nohup vllm serve "$DIR" --served-model-name "$NAME" --port 8000 \
      --max-model-len 4096 --gpu-memory-utilization 0.94 --max-num-seqs 64 \
      > "logs/vllm_${NAME}.log" 2>&1 &
  local VPID=$!
  if ! wait_ready $VPID; then
    echo "!!! $NAME: server failed. Last lines:"; tail -25 "logs/vllm_${NAME}.log"
    kill $VPID 2>/dev/null; pkill -f "vllm serve" 2>/dev/null; return
  fi

  echo "=== evaluating $NAME on the 6,300 held-out problems ==="
  python3 run_frontier.py --provider local --model "$NAME" \
      --eval eval_heldout.jsonl --max_tokens 1000 --workers 32 \
      2>&1 | tee "logs/eval_${NAME}.log"

  kill $VPID 2>/dev/null; pkill -f "vllm serve" 2>/dev/null; sleep 10
  echo "=== deleting merged weights for $NAME (answers + logs are kept) ==="
  rm -rf "$DIR" "${DIR}-ckpt"
}

run_variant point
run_variant mix

echo
echo "RQ4 done. Reports: tail -40 logs/eval_gemma4-sft-*.log"
echo "Upload answers_gemma4-sft-point__eval_heldout.jsonl and"
echo "       answers_gemma4-sft-mix__eval_heldout.jsonl for analysis."
