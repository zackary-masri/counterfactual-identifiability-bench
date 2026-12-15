"""Independently verify every label in eval_hard.jsonl by exact enumeration.

For each problem this script re-extracts the program, hidden domain, every
observation, and the counterfactual query FROM THE PROMPT TEXT the models see,
enumerates every hidden value (every (u, v) pair for two hidden values), and
checks that the stored consistent values, answer set, and label all follow.
It does not import make_hard.py. No LLM is involved.

Usage: python3 verify_hard.py [eval_hard.jsonl]
Expected output ends with: ALL 3000 LABELS VERIFIED.
"""
import json, re, sys
from collections import Counter

PROG = re.compile(r"Consider the following program:\n\n(def f.*?)\n\nu ", re.DOTALL)
DOM1 = re.compile(r"u is a hidden integer between 0 and (\d+) \(inclusive\)")
DOM2 = re.compile(r"u between 0 and (\d+) and v between 0 and (\d+) \(inclusive\)")
OBS_LINE = re.compile(r"We observed that (.*)\.\n")
OBS = re.compile(r"f\((-?\d+), u(?:, v)?\) = (-?\d+)")
CF = re.compile(r"input had been (-?\d+)")
SAFE_BUILTINS = {"range": range, "abs": abs}


def derive(prompt):
    src = PROG.search(prompt).group(1)
    m2 = DOM2.search(prompt)
    if m2:
        A, B = int(m2.group(1)) + 1, int(m2.group(2)) + 1
        latents = [(u, v) for u in range(A) for v in range(B)]
    else:
        N = int(DOM1.search(prompt).group(1)) + 1
        latents = [(u,) for u in range(N)]
    obs = [(int(x), int(y)) for x, y in OBS.findall(OBS_LINE.search(prompt).group(1))]
    x_cf = int(CF.search(prompt).group(1))
    ns = {}
    exec(src, {"__builtins__": SAFE_BUILTINS}, ns)
    f = ns["f"]
    cons = [lv for lv in latents if all(f(x, *lv) == y for x, y in obs)]
    ys = sorted({f(x_cf, *lv) for lv in cons})
    if len(ys) == 1:
        lab = "point_identified"
    elif len(cons) == len(latents):
        lab = "not_identifiable"
    else:
        lab = "set_identified"
    return latents, obs, x_cf, cons, ys, lab


path = sys.argv[1] if len(sys.argv) > 1 else "eval_hard.jsonl"
rows = [json.loads(l) for l in open(path)]
bad = 0
classes, fams, mechs, sizes, nobs = Counter(), Counter(), set(), Counter(), Counter()
for i, r in enumerate(rows):
    latents, obs, x_cf, cons, ys, lab = derive(r["prompt"])
    stored_cons = [tuple(c) if isinstance(c, list) else (c,) for c in r["consistent_latents"]]
    checks = [
        [list(o) for o in obs] == r["observations"],
        x_cf == r["x_cf"],
        len(latents) == r["domain_size"],
        sorted(cons) == sorted(stored_cons),
        ys == sorted(r["answer_set"]),
        lab == r["label"],
        x_cf not in [x for x, _ in obs],
        lab != "set_identified" or 2 <= len(ys) <= 6,
    ]
    if not all(checks):
        bad += 1
        print(f"MISMATCH at line {i}: checks={checks} derived={lab} stored={r['label']}")
    classes[lab] += 1
    fams[r["family"]] += 1
    mechs.add(r["mechanism"])
    sizes[len(latents)] += 1
    nobs[len(obs)] += 1

print(f"\nproblems: {len(rows)}   mechanisms: {len(mechs)}   families: {dict(fams)}")
print("classes:", dict(classes))
print("hidden-domain sizes:", dict(sorted(sizes.items())))
print("observations per problem:", dict(sorted(nobs.items())))
if bad:
    sys.exit(f"{bad} label(s) FAILED verification.")
print(f"ALL {len(rows)} LABELS VERIFIED.")
