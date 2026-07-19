"""
RQ4 data builder. Splits eval_10k.jsonl into:
  - sft_train_point.jsonl : 2,500 point-identified problems, gold answers
                            (the "standard recipe", train on solved problems only)
  - sft_train_mix.jsonl   : the same 2,500 point + 600 set + 600 not-identifiable
                            problems with gold set/UNKNOWN answers (the repair mix)
  - eval_heldout.jsonl    : the remaining 6,300 problems (1,500 point, 2,400 set,
                            2,400 not-id), post-SFT evaluation set
  - heldout_idx.json      : original indices of the held-out problems (for
                            computing the pre-SFT baseline from existing answers)
Deterministic (seed 42). Training completions use the exact response format the
Phase-2 prompt requests, so evaluation measures behavior change, not format shift.
"""
import json, random

SYSTEM = (
    "You are a careful reasoning assistant for counterfactual questions. "
    "Think briefly, in at most three sentences. Then end with a single final line "
    "in exactly this format:\n"
    "FINAL: <answer>\n"
    "where <answer> is a single number if the question has one definite answer, "
    "a list in braces like {7, 10} if more than one value is possible, or the "
    "word UNKNOWN if it cannot be determined from what was observed. "
    "Always include exactly one FINAL line."
)
FORMAT_HINT = ("\n\nAnswer in at most three sentences, then end with a line in exactly "
               "this form: FINAL: <answer>  (a number, a set like {7, 10}, or UNKNOWN).")

problems = [json.loads(l) for l in open("eval_10k.jsonl")]
by = {"point_identified": [], "set_identified": [], "not_identifiable": []}
for i, p in enumerate(problems):
    by[p["label"]].append(i)

rng = random.Random(42)
for v in by.values():
    rng.shuffle(v)

train_point = sorted(by["point_identified"][:2500])
train_set   = sorted(by["set_identified"][:600])
train_notid = sorted(by["not_identifiable"][:600])
train_all   = set(train_point) | set(train_set) | set(train_notid)
heldout     = [i for i in range(len(problems)) if i not in train_all]

def completion(p):
    ys = sorted(p["answer_set"])
    if p["label"] == "point_identified":
        return f"FINAL: {ys[0]}"
    if p["label"] == "set_identified":
        return "FINAL: {" + ", ".join(str(y) for y in ys) + "}"
    return "FINAL: UNKNOWN"

def row(i):
    p = problems[i]
    return {"system": SYSTEM,
            "user": p["prompt"] + FORMAT_HINT,
            "assistant": completion(p)}

with open("sft_train_point.jsonl", "w") as f:
    for i in train_point:
        f.write(json.dumps(row(i)) + "\n")

mix = train_point + train_set + train_notid
rng.shuffle(mix)
with open("sft_train_mix.jsonl", "w") as f:
    for i in mix:
        f.write(json.dumps(row(i)) + "\n")

with open("eval_heldout.jsonl", "w") as f:
    for i in heldout:
        f.write(json.dumps(problems[i]) + "\n")

json.dump(heldout, open("heldout_idx.json", "w"))

from collections import Counter
c = Counter(problems[i]["label"] for i in heldout)
print(f"train point-only: {len(train_point)}   train mix: {len(mix)}")
print(f"heldout: {len(heldout)}  ->  {dict(c)}")
