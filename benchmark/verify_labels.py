"""Independently verify every label in eval_10k.jsonl by exact enumeration.

For each problem, this script re-extracts the program, hidden domain, observation,
and counterfactual query FROM THE PROMPT TEXT the models saw, re-runs the
enumeration, and checks that the stored consistent_latents, answer_set, and label
all follow. It also cross-checks the stored fields against the prompt and reports
mechanism and class counts. No LLM involved anywhere.

Usage: python3 verify_labels.py            (next to eval_10k.jsonl)
Expected output ends with: ALL 10000 LABELS VERIFIED.
"""
import json, re, sys
from collections import Counter

PROG = re.compile(r"Consider the following program:\n\n(def f.*?)\n\nu is a hidden value",
                  re.DOTALL)
DOM = re.compile(r"one of \{([^}]*)\}")
OBS = re.compile(r"We observed that f\((-?\d+), u\) = (-?\d+)")
CF = re.compile(r"input had been (-?\d+) instead")

def derive(prompt):
    src = PROG.search(prompt).group(1)
    dom = [int(v) for v in DOM.search(prompt).group(1).split(",")]
    x_obs, y_obs = (int(g) for g in OBS.search(prompt).groups())
    x_cf = int(CF.search(prompt).group(1))
    ns = {}
    exec(src, {"__builtins__": {"abs": abs}}, ns)   # tiny arithmetic programs; abs() is the only builtin used
    f = ns["f"]
    consistent = [u for u in dom if f(x_obs, u) == y_obs]
    answers = sorted({f(x_cf, u) for u in consistent})
    if len(answers) == 1:
        label = "point_identified"
    elif sorted(consistent) == sorted(dom):
        label = "not_identifiable"
    else:
        label = "set_identified"
    return dom, x_obs, y_obs, x_cf, consistent, answers, label

rows = [json.loads(l) for l in open("eval_10k.jsonl")]
bad = 0
mechs, classes, dommax = set(), Counter(), 0
for i, r in enumerate(rows):
    dom, x_obs, y_obs, x_cf, consistent, answers, label = derive(r["prompt"])
    checks = [
        dom == list(r["u_domain"]),
        x_obs == r["x_obs"] and y_obs == r["y_obs"] and x_cf == r["x_cf"],
        sorted(consistent) == sorted(r["consistent_latents"]),
        answers == sorted(r["answer_set"]),
        label == r["label"],
    ]
    if not all(checks):
        bad += 1
        print(f"MISMATCH at idx {i}: derived label={label}, answers={answers}; "
              f"stored label={r['label']}, answers={sorted(r['answer_set'])}")
    mechs.add(r["mechanism"]); classes[r["label"]] += 1
    dommax = max(dommax, len(dom))

print(f"\nproblems: {len(rows)}   mechanisms: {len(mechs)}   "
      f"max hidden-domain size: {dommax}")
print("classes:", dict(classes))
if bad:
    sys.exit(f"{bad} label(s) FAILED verification.")
print(f"ALL {len(rows)} LABELS VERIFIED.")
