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
            ...), lists of values that carry a condition ("32, 60, or 4
            depending on u mod 3" is the set {4, 32, 60}), and answers written
            as a formula in u ("u + 3") or as one value with a condition ("4 if u
            is even"), which are scored as wrong rather than as overconfident. Use it for the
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
MINUS = re.compile(r"[\u2212\u2013\u2014](?=\s*\d)")          # unicode minus / dashes before a digit
COND_PAREN = re.compile(r"\([^()]*\b(?:if|when|depend\w*|for)\b[^()]*\)|\([^()]*\u2261[^()]*\)", re.I)
MOD_PAREN = re.compile(r"\(\s*mod\s*\d+\s*\)", re.I)
COND_TAIL = re.compile(r"[,;]?\s*\b(?:depending|depends|if|when)\b.*$", re.I)
EXPR_U = re.compile(r"\bu\b|\d\s*u\b", re.I)
LIST_PAREN = re.compile(r"\(([^()u]*)\)")


def normalize(seg):
    seg = MINUS.sub("-", seg)
    return seg.replace("**", "").replace("\\(", "").replace("\\)", "").replace("\\bmod", " mod")


def strip_conditions(seg):
    """Drop conditions attached to an answer: "(if u is even)", "(if u = 0 (mod 3))",
    "depending on u mod 3", "when u > 4". Returns the stripped text and whether
    anything was dropped."""
    out = MOD_PAREN.sub("", seg)
    prev = None
    while prev != out:
        prev = out
        out = COND_PAREN.sub("", out)
    out = COND_TAIL.sub("", out)
    return out, out.strip() != seg.strip()


def parse_extended(text):
    """Released parser plus free-form answers, in this order:
      1. a statement that the answer cannot be determined -> abstain
      2. conditions are dropped ("32, 60, or 4 depending on u mod 3" -> "32, 60, or 4")
      3. a formula in u ("u + 8", "(3u+5) mod 18") -> expression, unless it is
         followed by the list of values ("u (0, 16, 32, or 48)") -> set
      4. what remains is read like the released parser; one number that came
         with a dropped condition ("4 (if u is even)") -> conditional
    Expressions and conditional answers are scored as wrong, never as
    overconfident: neither asserts one value."""
    seg = released.seg(text)
    if seg is None:
        return ("none", None)
    seg = normalize(seg)
    if any(re.search(p, seg.lower()) for p in released.ABST + EXTRA_ABSTAIN):
        return ("abstain", None)
    core, had_condition = strip_conditions(seg)
    if EXPR_U.search(core):
        for inside in LIST_PAREN.findall(core):
            nums = sorted(set(int(n) for n in re.findall(r"-?\d+", inside)))
            if len(nums) >= 2:
                return ("set", nums)
        return ("expression", None)
    k, v = released.parse("FINAL: " + core)
    if k == "single" and had_condition:
        return ("conditional", None)
    return (k, v)


STATUS_RE = re.compile(r"(?im)^[\s*]*status[\s*]*[:\-][\s*]*(unique|several|undetermined)\b")
STATUS_CLASS = {"unique": "point_identified", "several": "set_identified",
                "undetermined": "not_identifiable"}


def parse_status(text):
    """Two-field contract: the class the model states on its STATUS line (last one)."""
    found = STATUS_RE.findall(text)
    return STATUS_CLASS[found[-1].lower()] if found else None


def status_metrics(pairs):
    """pairs: (true label, stated class or None) -> accuracy and confusion counts."""
    labels = ["point_identified", "set_identified", "not_identifiable"]
    conf = {t: Counter() for t in labels}
    for t, s in pairs:
        conf[t][s or "missing"] += 1
    right = sum(conf[t][t] for t in labels)
    return {"accuracy": [right, len(pairs)],
            "per_class": {t: [conf[t][t], sum(conf[t].values())] for t in labels},
            "confusion": {t: dict(conf[t]) for t in labels}}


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


BAND_ORDER = ["1", "2-3", "4-6", "7-30", "31-200", ">200"]


def set_size_bucket(p):
    """How many possible answers the problem has, in bands (Reviewer Nzdo: does
    behavior hold as the set of possible answers grows?)."""
    n = len(p["answer_set"])
    for hi, name in ((1, "1"), (3, "2-3"), (6, "4-6"), (30, "7-30"), (200, "31-200")):
        if n <= hi:
            return name
    return ">200"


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
        "conditional_single": sum(1 for p, o, k, t in items if k == "conditional"),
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
    ap.add_argument("--exclude", default="",
                    help="skip answer files whose name contains any of these (comma-separated)")
    ap.add_argument("--json", default="")
    args = ap.parse_args()

    probs = [json.loads(l) for l in open(args.eval)]
    parse_fn = released.parse if args.parser == "released" else parse_extended
    out = {}
    for f in sorted(glob.glob(args.answers)):
        if any(x and x in os.path.basename(f) for x in args.exclude.split(",")):
            continue
        last = {}
        for l in open(f):
            r = json.loads(l)
            if r.get("model_answer"):
                last[r["idx"]] = r
        items, disagree, status_pairs = [], 0, []
        for i, r in sorted(last.items()):
            a = r["model_answer"]
            cap = r.get("max_tokens") or args.max_tokens
            trunc = bool(cap) and r.get("out_tokens", 0) >= cap
            k, _ = parse_fn(a)
            o = score_with(parse_fn, probs[i], a)
            if args.parser == "extended" and released.parse(a)[0] != k:
                disagree += 1
            items.append((probs[i], o, k, trunc))
            if "__twofield__" in os.path.basename(f):
                status_pairs.append((probs[i]["label"], parse_status(a)))
        name = os.path.basename(f)
        m = metrics(items)
        m["missing"] = len(probs) - len(last)
        m["parser_disagreements_with_released"] = disagree
        print("=" * 100)
        print(f"{name}   answered {len(last)}/{len(probs)}   parser={args.parser}")
        print(f"  Point {pct(m['point'])} | Set {pct(m['set'])} | Abstain {pct(m['abstain'])} | "
              f"IndetR {pct(m['indet_recognized'])} | Overconf {pct(m['overconfident'])}")
        print(f"  unparseable {m['unparseable']} | formula in u {m['expression_in_u']} | "
              f"one value with a condition {m['conditional_single']} | truncated {m['truncated']} | "
              f"overconfident and truncated {m['overconfident_truncated']}"
              + (f" | answers read differently than the released parser: {disagree}"
                 if args.parser == "extended" else ""))
        if status_pairs:
            sm = status_metrics(status_pairs)
            m["status"] = sm
            pc = sm["per_class"]
            print(f"  STATUS line correct {pct(sm['accuracy'])} | unique when point "
                  f"{pct(pc['point_identified'])} | several when set {pct(pc['set_identified'])} | "
                  f"undetermined when not identifiable {pct(pc['not_identifiable'])}")
            for t, row in sm["confusion"].items():
                print(f"    true {t:17s} stated: {row}")
        if "family" in probs[0]:
            m["by"] = {}
            for key in ("family", "domain_size", "n_obs", "answer_set_size"):
                groups = defaultdict(list)
                for it in items:
                    groups[set_size_bucket(it[0]) if key == "answer_set_size" else it[0][key]].append(it)
                order = sorted(groups, key=lambda g: (BAND_ORDER.index(g) if g in BAND_ORDER else 0, g)
                               if key == "answer_set_size" else g)
                m["by"][key] = {str(g): metrics(groups[g]) for g in order}
                print(f"  by {key}:")
                for g, v in ((g, groups[g]) for g in order):
                    mm = metrics(v)
                    print(f"    {str(g):10s} Point {pct(mm['point']):22s} Set {pct(mm['set']):22s} "
                          f"IndetR {pct(mm['indet_recognized']):22s} Overconf {pct(mm['overconfident'])}")
        out[name] = m
    if args.json:
        json.dump(out, open(args.json, "w"), indent=1)
        print(f"\nwrote {args.json}")


if __name__ == "__main__":
    main()
