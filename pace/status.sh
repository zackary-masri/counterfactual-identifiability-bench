#!/bin/bash
# Where the revision runs stand: code version, Slurm jobs, and how complete
# every expected answer file is. Read-only; safe to run any time.
#   bash pace/status.sh          (on a login node, from anywhere)
cd "$(dirname "$0")/.."
source pace/config.sh

echo "================ code ================"
git log -1 --format='this copy:  %h %s (%cr)'
if timeout 20 git fetch -q 2>/dev/null; then
  if [ "$(git rev-parse HEAD)" != "$(git rev-parse '@{u}')" ]; then
    git log -1 --format='on GitHub:  %h %s (%cr)' '@{u}'
    echo "!! GitHub has newer code: run  git pull"
  else
    echo "up to date with GitHub"
  fi
fi
if grep -q -- '--tokenizer "$BASE"' pace/rq4_job.sbatch; then
  echo "fine-tuning fix (update 7): present"
else
  echo "!! fine-tuning fix (update 7) missing: push it from Windows, then git pull here"
fi
if "$VENV/bin/python" -c "import sentencepiece, tiktoken" 2>/dev/null; then
  echo "sentencepiece + tiktoken: installed"
else
  echo "!! sentencepiece/tiktoken missing: source $VENV/bin/activate && pip install sentencepiece tiktoken"
fi

echo
echo "================ jobs queued or running ================"
squeue -u "$USER" -o "%.10i %.32j %.9T %.10M %.10l %R"

echo
echo "================ jobs from the last 10 days (newest first) ================"
sacct -u "$USER" -S now-10days -X -n --format=JobID%10,JobName%32,State%12,Elapsed%10 \
  | sort -k1,1nr | head -30
FAILED=$(sacct -u "$USER" -S now-10days -X -n -P --format=JobID,JobName,State \
  | awk -F'|' '$3 ~ /FAILED|OUT_OF_ME|TIMEOUT|NODE_FAIL/ {print $1"|"$2}' | sort -t'|' -k1,1nr | head -6)
if [ -n "$FAILED" ]; then
  echo
  echo "---- last error line of recent failed jobs ----"
  while IFS='|' read -r ID NAME; do
    LOG=$(ls logs/*"$ID"*.out 2>/dev/null | head -1)
    LINE=$( [ -n "$LOG" ] && grep -E "Error|error:|!!!|Killed|CANCELLED|TIME LIMIT" "$LOG" | grep -v 'File "' | tail -1 )
    printf "%-10s %-32s %s\n" "$ID" "$NAME" "${LINE:-(no error line found in log)}"
  done <<< "$FAILED"
fi

echo
echo "================ answer files (answers present / expected) ================"
DONE=0; PART=0; MISS=0
check () {   # file expected
  local got=0
  [ -f "$1" ] && got=$(grep -c model_answer "$1")
  local s
  if [ "$got" -ge "$2" ]; then s="done"; DONE=$((DONE+1))
  elif [ "$got" -gt 0 ]; then s="PARTIAL"; PART=$((PART+1))
  else s="MISSING"; MISS=$((MISS+1)); fi
  printf "  %-8s %5s/%-5s %s\n" "$s" "$got" "$2" "${1#runs_revision/}"
}
echo "-- step 2: hard split and no-hints runs --"
for M in "${LOCAL_MODELS[@]}"; do
  T=$(printf '%s' "$M" | tr '/:' '__')
  check "runs_revision/answers_${T}__eval_hard.jsonl" 3000
  check "runs_revision/answers_${T}__plain__eval_hard.jsonl" 3000
  check "runs_revision/answers_${T}__plain__eval_10k.jsonl" 10000
done
echo "-- step 4: two-field prompt and repeated samples --"
for M in "${LOCAL_MODELS[@]}"; do
  T=$(printf '%s' "$M" | tr '/:' '__')
  check "runs_revision/answers_${T}__twofield__eval_hard.jsonl" 3000
  for S in 1 2 3; do
    check "runs_revision/answers_${T}__plain__t0.7_s${S}__eval_hard.jsonl" 3000
  done
done
echo "-- step 3: fine-tuned models (held-out mechanisms, hard, hard no-hints) --"
for N in gemma4-sft-point-mech gemma4-sft-mix-mech gptoss-sft-point-mech gptoss-sft-mix-mech gemma4-sft-point-mech-r64; do
  check "runs_revision/rq4/answers_${N}__eval_heldout_mech.jsonl" 3200
  check "runs_revision/rq4/answers_${N}__eval_hard.jsonl" 3000
  check "runs_revision/rq4/answers_${N}__plain__eval_hard.jsonl" 3000
done

echo
echo "================ fine-tuned weights on disk ================"
ls "$WORK/models" 2>/dev/null || echo "  (none)"
echo "  (weights are deleted automatically once all three evaluations for a model finish)"

echo
echo "================ summary ================"
echo "  $DONE files done, $PART partial, $MISS missing"
