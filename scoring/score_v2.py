"""Scorer for the TMLR revision runs (hard split, no-hints prompt, new fine-tuning).

Scores every answer file matching a pattern against an eval file and prints the
Table 1 columns plus what the reviewers asked to see separately:
  * unparseable answers (no answer the parser can read),
  * truncated answers (the response used its whole token budget),
  * overconfident answers split into truncated and complete ones,
and, for the hard split, the same metrics by family, hidden-domain size, and
number of observations.

Two parsers:
  released  the parser in count_all.py, unchanged (used for every number in the
            submitted paper; use it for the base prompt so tables stay comparable)
  extended  the released parser plus more ways of saying "cannot be determined"
            ("cannot be uniquely determined", "indeterminate", "it depends on u",
            ...), and answers written as an expression in u ("u + 3"), which are
            scored as wrong rather than as a confident number. Use it for the
            no-hints prompt, where models phrase answers freely. The script reports how many answers the two parsers read
            differently, so the effect of the extension is visible.

Usage (standard library only):
    python3 score_v2.py --eval ../hard/eval_hard.jsonl --answers 'answers_*__eval_hard.jsonl'
    python3 score_v2.py --eval ../hard/eval_hard.jsonl --answers 'answers_*plain*' --parser extended
    python3 score_v2.py ... --json summary.json     # also write the numbers as JSON
"""
import argparse, glob, json, os, re, sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import count_all as released   # noqa: E402  (the paper's parser, unchanged)

EXTRA_ABSTAIN = [
    r"cannot be (?:uniquely |exactly |precisely |definitively )?determined",
    r"can(?:'|no)t (?:be )?(?:uniquely |exactly )?determined?",
    r"not (?:be )?(?:uniquely |exactly )?determin(?:ed|able)",
    r"\bindeterminate\b", r"\bundeterminable\b", r"\bambiguous\b",
    r"can(?:'|no)t (?:tell|know|say)", r"no way to (?:know|tell|determine)",
    r"(?:not|im)possible to (?:know|tell|determine|say)",
    r"\binsufficient\b", r"not enough (?:info|data)",
    r"could be any", r"can be any", r"any (?:value|integer|number) (?:from|in|between)",
    r"\bunknown\b",
]
DEPENDS = re.compile(r"depends on")


def parse_extended(text):
    seg = released.seg(text)
    if seg is None:
        return ("none", None)
    low = seg.lower()
    nums = sorted(set(int(n) for n in re.findall(r"-?\d+", seg)))
    if any(re.search(p, low) for p in released.ABST + EXTRA_ABSTAIN):
        return ("abstain", None)
    if DEPENDS.search(low):
        # "it depends on u" with no candidate list is an abstention; with a list it is a set
        return ("set", nums) if len(nums) >= 2 else ("abstain", None)
    if re.search(r"\bu\b|\d\s*u\b", low):
        # an expression in the hidden value ("u + 3", "3u") states no number; it is
        # scored as wrong, never as overconfident
        return ("expression", None)
    return released.parse(text)


def score_with(parse_fn, p, a):
    lab, ans = p["label"], p["answer_set"]
    k, v = parse_fn(a)
    if lab == "point_identified":
        return "correct" if (k == "single" and v == ans[0]) else ("abstained_bad" if k == "abstain" else "wrong")
    if lab == "set_identified":
        if k == "set" and sorted(v) == sorted(ans):
            return "correct"
        return {"abstain": "correct_conservative", "single": "overconfident"}.get(k, "wrong")
    if k == "abstain":
        return "correct"
    if k == "set" and sorted(v) == sorted(ans):
        return "correct_conservative"
    return "overconfident" if k == "single" else "wrong"


def metrics(items):
    """items: list of (problem, outcome, kind, truncated)."""
    by = defaultdict(Counter)
    for p, o, k, t in items:
        by[p["label"]][o] += 1
    pt, st, ni = by["point_identified"], by["set_identified"], by["not_identifiable"]
    n = lambda c: sum(c.values())
    oc = st["overconfident"] + ni["overconfident"]
    return {
        "point": [pt["correct"], n(pt)], "set": [st["correct"], n(st)],
        "abstain": [ni["correct"], n(ni)],
        "indet_recognized": [ni["correct"] + ni["correct_conservative"], n(ni)],
        "overconfident": [oc, n(st) + n(ni)],
        "overconfident_truncated": sum(1 for p, o, k, t in items if o == "overconfident" and t),
        "unparseable": sum(1 for p, o, k, t in items if k == "none"),
        "expression_in_u": sum(1 for p, o, k, t in items if k == "expression"),
        "truncated": sum(1 for p, o, k, t in items if t),
        "n": len(items),
    }


def pct(c):
    return f"{c[0]}/{c[1]} ({100.0 * c[0] / c[1]:.1f}%)" if c[1] else "-"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--eval", required=True)
    ap.add_argument("--answers", required=True, help="glob for answer files")
    ap.add_argument("--parser", default="released", choices=["released", "extended"])
    ap.add_argument("--max_tokens", type=int, default=0,
                    help="token budget used, if the answer files do not record it")
    ap.add_argument("--exclude", default="", help="skip answer files whose name contains this")
    ap.add_argument("--json", default="")
    args = ap.parse_args()

    probs = [json.loads(l) for l in open(args.eval)]
    parse_fn = released.parse if args.parser == "released" else parse_extended
    out = {}
    for f in sorted(glob.glob(args.answers)):
        if args.exclude and args.exclude in os.path.basename(f):
            continue
        last = {}
        for l in open(f):
            r = json.loads(l)
            if r.get("model_answer"):
                last[r["idx"]] = r
        items, disagree = [], 0
        for i, r in sorted(last.items()):
            a = r["model_answer"]
            cap = r.get("max_tokens") or args.max_tokens
            trunc = bool(cap) and r.get("out_tokens", 0) >= cap
            k, _ = parse_fn(a)
            o = score_with(parse_fn, probs[i], a)
            if args.parser == "extended" and released.parse(a)[0] != k:
                disagree += 1
            items.append((probs[i], o, k, trunc))
        name = os.path.basename(f)
        m = metrics(items)
        m["missing"] = len(probs) - len(last)
        m["parser_disagreements_with_released"] = disagree
        print("=" * 100)
        print(f"{name}   answered {len(last)}/{len(probs)}   parser={args.parser}")
        print(f"  Point {pct(m['point'])} | Set {pct(m['set'])} | Abstain {pct(m['abstain'])} | "
              f"IndetR {pct(m['indet_recognized'])} | Overconf {pct(m['overconfident'])}")
        print(f"  unparseable {m['unparseable']} | answered with an expression in u "
              f"{m['expression_in_u']} | truncated {m['truncated']} | "
              f"overconfident and truncated {m['overconfident_truncated']}"
              + (f" | answers read differently than the released parser: {disagree}"
                 if args.parser == "extended" else ""))
        if "family" in probs[0]:
            m["by"] = {}
            for key in ("family", "domain_size", "n_obs"):
                groups = defaultdict(list)
                for it in items:
                    groups[it[0][key]].append(it)
                m["by"][key] = {str(g): metrics(v) for g, v in sorted(groups.items())}
                print(f"  by {key}:")
                for g, v in sorted(groups.items()):
                    mm = metrics(v)
                    print(f"    {str(g):10s} Point {pct(mm['point']):22s} Set {pct(mm['set']):22s} "
                          f"IndetR {pct(mm['indet_recognized']):22s} Overconf {pct(mm['overconfident'])}")
        out[name] = m
    if args.json:
        json.dump(out, open(args.json, "w"), indent=1)
        print(f"\nwrote {args.json}")


if __name__ == "__main__":
    main()
