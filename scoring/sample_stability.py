"""Are the overconfident answers stable across samples? (Reviewer Nzdo)

Reads the repeated-sample runs (no-hints prompt, temperature > 0, one file per
seed, named answers_<model>__plain__t<T>_s<seed>__<eval>.jsonl), scores them
with the extended parser, and prints per model:
  * overconfidence per seed and its range,
  * for the problems with no single answer, how many were answered
    overconfidently in 0, 1, ..., k of the k samples.
A rate that barely moves across seeds, with most overconfident problems
overconfident in every sample, means the effect is not sampling noise.

    python3 sample_stability.py --eval ../hard/eval_hard.jsonl \
        --answers '../runs_revision/answers_*__plain__t*_s*__eval_hard.jsonl'
"""
import argparse, glob, json, os, re, sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from score_v2 import parse_extended, score_with  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--eval", required=True)
ap.add_argument("--answers", required=True)
ap.add_argument("--json", default="")
args = ap.parse_args()

probs = [json.loads(l) for l in open(args.eval)]
nonpoint = [i for i, p in enumerate(probs) if p["label"] != "point_identified"]
runs = defaultdict(dict)                       # model -> seed -> {idx: outcome}
for f in sorted(glob.glob(args.answers)):
    m = re.match(r"answers_(.+?)__plain__t([\d.]+)_s(\w+)__", os.path.basename(f))
    if not m:
        continue
    model, seed = m.group(1), m.group(3)
    last = {}
    for l in open(f):
        r = json.loads(l)
        if r.get("model_answer"):
            last[r["idx"]] = r["model_answer"]
    runs[model][seed] = {i: score_with(parse_extended, probs[i], a) for i, a in last.items()}

out = {}
for model, seeds in sorted(runs.items()):
    rates = {}
    for s, oc in sorted(seeds.items()):
        n = sum(1 for i in nonpoint if i in oc)
        rates[s] = [sum(1 for i in nonpoint if oc.get(i) == "overconfident"), n]
    common = [i for i in nonpoint if all(i in oc for oc in seeds.values())]
    hist = Counter(sum(oc[i] == "overconfident" for oc in seeds.values()) for i in common)
    pcts = [100.0 * a / b for a, b in rates.values() if b]
    print(f"{model}  ({len(seeds)} samples)")
    for s, (a, b) in rates.items():
        print(f"   seed {s}: overconfident {a}/{b} ({100.0 * a / b:.1f}%)")
    if pcts:
        print(f"   range {min(pcts):.1f}% to {max(pcts):.1f}%")
    print(f"   problems overconfident in k of {len(seeds)} samples: "
          + ", ".join(f"k={k}: {hist[k]}" for k in range(len(seeds) + 1)))
    out[model] = {"per_seed": rates, "k_of_n": {str(k): hist[k] for k in range(len(seeds) + 1)}}
if args.json:
    json.dump(out, open(args.json, "w"), indent=1)
