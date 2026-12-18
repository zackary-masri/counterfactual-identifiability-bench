#!/bin/bash
#SBATCH -J cfbench-eval
#SBATCH -N 1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH -t 8:00:00
#SBATCH -o logs/%x-%j.out
#
# Serve one local model with vLLM on one GPU and run it on one or more eval
# files under one or more prompt contracts. Submitted by submit_pilot.sh and
# submit_full.sh, which pass these variables:
#   MODEL       Hugging Face id, e.g. google/gemma-4-31B-it
#   EVALS       space-separated eval files, relative to the repo
#   CONTRACTS   space-separated contracts: orig (as published) and/or plain (no hints)
#   MAX_TOKENS  output budget per answer
#   SEEDS, TEMPERATURE  optional: repeat each run once per seed, sampling at
#               this temperature (default: one run at temperature 0)
# Answers go to runs_revision/, one file per model x eval x contract, with token
# counts, per-answer latency, and a .timing.json line per run (wall time and
# throughput on this GPU). Resumable: resubmitting fills in missing answers.
set -u
cd "$SLURM_SUBMIT_DIR"
source pace/config.sh
source "$VENV/bin/activate"
[ -f "$HOME/.cfbench_secrets" ] && source "$HOME/.cfbench_secrets"
export PYTHONPATH="$REPO/scoring"
export GPU_NAME="$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)"
echo "job $SLURM_JOB_ID on $(hostname): $GPU_NAME"
python3 -c "import vllm, transformers, torch; print('vllm', vllm.__version__, '| transformers', transformers.__version__, '| torch', torch.__version__)"
nvidia-smi

TAG=$(printf '%s' "$MODEL" | tr '/:' '__')
PORT=$((8100 + SLURM_JOB_ID % 800))
export LOCAL_BASE_URL="http://localhost:${PORT}/v1/chat/completions"
MAXLEN=$((MAX_TOKENS + 2048))
mkdir -p logs runs_revision

vllm serve "$MODEL" --port "$PORT" --max-model-len "$MAXLEN" \
    --gpu-memory-utilization 0.92 --max-num-seqs 64 \
    > "logs/vllm_${TAG}_${SLURM_JOB_ID}.log" 2>&1 &
VPID=$!
trap 'kill $VPID 2>/dev/null' EXIT

T0=$(date +%s)
for i in $(seq 1 540); do               # up to 90 min, the first run downloads weights
  if ! kill -0 $VPID 2>/dev/null; then
    echo "!!! vLLM exited. Last lines of its log:"; tail -40 "logs/vllm_${TAG}_${SLURM_JOB_ID}.log"; exit 1
  fi
  curl -s "http://localhost:${PORT}/v1/models" | grep -q '"id"' && break
  sleep 10
done
echo "server ready after $(( $(date +%s) - T0 )) s"

cd runs_revision
for EVAL in $EVALS; do
  for C in $CONTRACTS; do
    for SEED in ${SEEDS:-none}; do
      EXTRA=()
      [ "$SEED" != "none" ] && EXTRA=(--temperature "${TEMPERATURE:-0.7}" --seed "$SEED")
      echo "=== $MODEL | $EVAL | contract=$C | max_tokens=$MAX_TOKENS ${EXTRA[*]} ==="
      python3 "$REPO/scripts/run_frontier.py" --provider local --model "$MODEL" \
          --eval "$REPO/$EVAL" --contract "$C" --max_tokens "$MAX_TOKENS" --workers 32 \
          "${EXTRA[@]}" 2>&1 | tail -25
    done
  done
done
echo "job done"
