"""Pre-fine-tuning baselines for the mechanism-disjoint RQ4 evaluation.

Takes a model's July answers to eval_10k.jsonl (runs_main/) and keeps only the
problems in heldout_mech_idx.json, renumbered to match eval_heldout_mech.jsonl,
so the baseline is scored on exactly the problems the fine-tuned models see.
No model is run.

    python3 make_heldout_mech_baseline.py      (from training/)
writes ../runs_revision/rq4/answers_{gemma4,qwen36}-base__eval_heldout_mech.jsonl
"""
import json, os

PAIRS = {"gemma4-base": "google_gemma-4-31B-it", "qwen36-base": "Qwen_Qwen3.6-35B-A3B"}
held = json.load(open("heldout_mech_idx.json"))
pos = {orig: j for j, orig in enumerate(held)}
os.makedirs("../runs_revision/rq4", exist_ok=True)
for name, tag in PAIRS.items():
    last = {}
    for l in open(f"../runs_main/answers_{tag}__eval_10k.jsonl"):
        r = json.loads(l)
        if r.get("model_answer") and r["idx"] in pos:
            last[r["idx"]] = r
    out = f"../runs_revision/rq4/answers_{name}__eval_heldout_mech.jsonl"
    with open(out, "w") as fh:
        for orig, r in sorted(last.items(), key=lambda kv: pos[kv[0]]):
            fh.write(json.dumps(dict(r, idx=pos[orig], max_tokens=3000)) + "\n")
    print(f"{out}: {len(last)} answers")
