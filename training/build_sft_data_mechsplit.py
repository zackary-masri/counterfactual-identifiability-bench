"""RQ4 data builder for the TMLR revision: a mechanism-disjoint split.

The original split (build_sft_data.py) held out problems, not mechanisms, so
every held-out problem shared its program with training problems. Here whole
mechanisms are held out instead. About one third of the mechanisms in each of
the paper's four families (gate, distance, numeric, branch) are set aside, and
training draws only on the rest:

  sft_train_point_mech.jsonl : 2,500 point-identified problems from training
                               mechanisms, gold answers (the standard recipe)
  sft_train_mix_mech.jsonl   : the same 2,500 + 600 set + 600 not-identifiable
                               problems from training mechanisms (the repair mix)
  eval_heldout_mech.jsonl    : every problem whose mechanism was held out
  heldout_mech_idx.json      : their line numbers in eval_10k.jsonl (for the
                               pre-fine-tuning baseline from the main runs)
  heldout_mechanisms.json    : the held-out mechanism names

The hard split (hard/eval_hard.jsonl) is a second evaluation set: none of its
48 mechanisms appear in eval_10k.jsonl, so it is held out by construction.

Supervision format, unchanged from the submitted paper: the completion is only
the final line ("FINAL: 7", "FINAL: {3, 5}", or "FINAL: UNKNOWN"), with no
reasoning trace, under the same system message and format line as evaluation.
Deterministic (seed 42). Run from training/ with eval_10k.jsonl beside it, or
pass --eval.
"""
import argparse, json, random
from collections import Counter, defaultdict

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


def family(m):
    if m.startswith("gate_"):
        return "gate"
    if m.startswith(("abs_gap", "abs_offset", "abs_scaled", "vshape", "sq_dist")):
        return "distance"
    if m in ("scale_or_offset", "shift_or_double", "square_or_triple", "step_then_offset"):
        return "branch"
    return "numeric"


def completion(p):
    ys = sorted(p["answer_set"])
    if p["label"] == "point_identified":
        return f"FINAL: {ys[0]}"
    if p["label"] == "set_identified":
        return "FINAL: {" + ", ".join(str(y) for y in ys) + "}"
    return "FINAL: UNKNOWN"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--eval", default="eval_10k.jsonl")
    ap.add_argument("--outdir", default=".")
    args = ap.parse_args()

    problems = [json.loads(l) for l in open(args.eval)]
    rng = random.Random(42)

    mechs_by_fam = defaultdict(set)
    for p in problems:
        mechs_by_fam[family(p["mechanism"])].add(p["mechanism"])
    held = set()
    for fam in sorted(mechs_by_fam):
        ms = sorted(mechs_by_fam[fam])
        rng.shuffle(ms)
        held |= set(ms[: max(1, round(len(ms) / 3))])

    train_by = defaultdict(list)
    heldout = []
    for i, p in enumerate(problems):
        (heldout if p["mechanism"] in held else train_by[p["label"]]).append(i)
    for v in train_by.values():
        rng.shuffle(v)
    need = {"point_identified": 2500, "set_identified": 600, "not_identifiable": 600}
    for lab, n in need.items():
        if len(train_by[lab]) < n:
            raise SystemExit(f"only {len(train_by[lab])} {lab} problems in training mechanisms")
    tp = sorted(train_by["point_identified"][:2500])
    ts = sorted(train_by["set_identified"][:600])
    tn = sorted(train_by["not_identifiable"][:600])

    def row(i):
        p = problems[i]
        return {"system": SYSTEM, "user": p["prompt"] + FORMAT_HINT, "assistant": completion(p)}

    d = args.outdir.rstrip("/") + "/"
    with open(d + "sft_train_point_mech.jsonl", "w") as f:
        for i in tp:
            f.write(json.dumps(row(i)) + "\n")
    mix = tp + ts + tn
    rng.shuffle(mix)
    with open(d + "sft_train_mix_mech.jsonl", "w") as f:
        for i in mix:
            f.write(json.dumps(row(i)) + "\n")
    with open(d + "eval_heldout_mech.jsonl", "w") as f:
        for i in heldout:
            f.write(json.dumps(problems[i]) + "\n")
    json.dump(heldout, open(d + "heldout_mech_idx.json", "w"))
    json.dump(sorted(held), open(d + "heldout_mechanisms.json", "w"), indent=0)

    train_mechs = {problems[i]["mechanism"] for i in mix}
    assert not (train_mechs & held), "a held-out mechanism leaked into training"
    print(f"held-out mechanisms: {len(held)} of {sum(len(v) for v in mechs_by_fam.values())}")
    for fam in sorted(mechs_by_fam):
        print(f"  {fam:9s} {len(mechs_by_fam[fam] & held)} of {len(mechs_by_fam[fam])} held out")
    print(f"train point-only: {len(tp)}   train mix: {len(mix)}   "
          f"(training mechanisms: {len(train_mechs)})")
    print(f"held-out problems: {len(heldout)} ->",
          dict(Counter(problems[i]['label'] for i in heldout)))


if __name__ == "__main__":
    main()
