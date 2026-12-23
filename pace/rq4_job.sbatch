#!/bin/bash
#SBATCH -J cfbench-rq4
#SBATCH -N 1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=160G
#SBATCH -t 8:00:00
#SBATCH -o logs/%x-%j.out
#
# RQ4 redo: LoRA fine-tune one base model on one training set drawn only from
# training mechanisms, merge, serve, and evaluate on
#   training/eval_heldout_mech.jsonl  (3,200 problems from 21 held-out mechanisms),
#                                     published prompt
#   hard/eval_hard.jsonl              (3,000 problems, 48 mechanisms never trained on),
#                                     published prompt and no-hints prompt; the
#                                     no-hints prompt is where untuned models are
#                                     off the ceiling, so it is the sharper test
# Variables from submit_rq4.sh:
#   BASE     base model, e.g. google/gemma-4-31B-it
#   NAME     short name for outputs, e.g. gemma4-sft-point-mech
#   VARIANT  point | mix
#   RANK     LoRA rank (optional, default 16 as in the paper; alpha = 2 x rank)
set -u
RANK="${RANK:-16}"
cd "$SLURM_SUBMIT_DIR"
source pace/config.sh
source "$VENV/bin/activate"
[ -f "$HOME/.cfbench_secrets" ] && source "$HOME/.cfbench_secrets"
export PYTHONPATH="$REPO/scoring"
export GPU_NAME="$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)"
echo "job $SLURM_JOB_ID on $(hostname): $GPU_NAME"
python3 -c "import vllm, transformers, peft, torch; print('vllm', vllm.__version__, '| transformers', transformers.__version__, '| peft', peft.__version__, '| torch', torch.__version__)"
mkdir -p logs runs_revision/rq4 "$WORK/models"
DIR="$WORK/models/$NAME"

if [ ! -f "$DIR/config.json" ]; then
  echo "=== training $NAME on training/sft_train_${VARIANT}_mech.jsonl ==="
  T0=$(date +%s)
  python3 training/train_sft.py --base "$BASE" --data "training/sft_train_${VARIANT}_mech.jsonl" \
      --rank "$RANK" --out "$DIR" --log_json "runs_revision/rq4/train_${NAME}.json" \
      2>&1 | tee "logs/train_${NAME}_${SLURM_JOB_ID}.log" || exit 1
  echo "training took $(( $(date +%s) - T0 )) s"
fi

# GPT-OSS was dequantized from MXFP4 to bf16 for training; drop any leftover
# MXFP4 quantization entry from the merged config so vLLM loads plain bf16.
python3 - "$DIR/config.json" <<'PY'
import json, sys
p = sys.argv[1]; c = json.load(open(p))
q = c.get("quantization_config") or {}
if str(q.get("quant_method", "")).lower() == "mxfp4":
    del c["quantization_config"]; json.dump(c, open(p, "w"), indent=2)
    print("removed leftover MXFP4 quantization_config from", p)
PY

PORT=$((8100 + SLURM_JOB_ID % 800))
export LOCAL_BASE_URL="http://localhost:${PORT}/v1/chat/completions"
# The tokenizer comes from the base model: LoRA does not change it, and the
# merged copy may lack the fast-tokenizer file vLLM needs.
vllm serve "$DIR" --tokenizer "$BASE" --served-model-name "$NAME" --port "$PORT" --max-model-len 10240 \
    --gpu-memory-utilization 0.92 --max-num-seqs 64 \
    > "logs/vllm_${NAME}_${SLURM_JOB_ID}.log" 2>&1 &
VPID=$!
trap 'kill $VPID 2>/dev/null' EXIT
for i in $(seq 1 180); do
  if ! kill -0 $VPID 2>/dev/null; then
    echo "!!! vLLM exited:"; tail -40 "logs/vllm_${NAME}_${SLURM_JOB_ID}.log"; exit 1
  fi
  curl -s "http://localhost:${PORT}/v1/models" | grep -q '"id"' && break
  sleep 10
done

cd runs_revision/rq4
python3 "$REPO/scripts/run_frontier.py" --provider local --model "$NAME" \
    --eval "$REPO/training/eval_heldout_mech.jsonl" --max_tokens 3000 --workers 32 2>&1 | tail -20
for C in orig plain; do
  python3 "$REPO/scripts/run_frontier.py" --provider local --model "$NAME" \
      --eval "$REPO/hard/eval_hard.jsonl" --contract "$C" --max_tokens 8192 --workers 32 2>&1 | tail -20
done
cd "$REPO"

count () { grep -c model_answer "$1" 2>/dev/null || echo 0; }
N1=$(count "runs_revision/rq4/answers_${NAME}__eval_heldout_mech.jsonl")
N2=$(count "runs_revision/rq4/answers_${NAME}__eval_hard.jsonl")
N3=$(count "runs_revision/rq4/answers_${NAME}__plain__eval_hard.jsonl")
if [ "$N1" -ge 3200 ] && [ "$N2" -ge 3000 ] && [ "$N3" -ge 3000 ]; then
  echo "=== all three evaluations complete; deleting merged weights for $NAME ==="
  rm -rf "$DIR" "${DIR}-ckpt"
else
  echo "evaluations incomplete ($N1/3200, $N2/3000, $N3/3000); weights kept so a resubmit skips training"
fi
