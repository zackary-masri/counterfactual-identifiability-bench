"""
Grader and metrics for the identifiability-aware benchmark.

Reads the model's answer and scores it against the truth the generator computed.
It prefers an explicit 'FINAL:' line (the last one, skipping copies of the
prompt's own "FINAL: <answer> ..." instruction). If the model answered without
one, it looks for the first line that looks like a bare answer (UNKNOWN, a
number, or a set), since small models often state the answer first. No GPU, no
second model.

Outcomes: correct, correct_conservative, overconfident, wrong, abstained_bad.
Reports per-class accuracy and the headline overconfidence rate. Ran on Python 3.8+.
"""

import json, re
from typing import List

ABSTAIN_PATTERNS = [
    r"\bunknown\b", r"cannot be determined", r"can't be determined", r"cannot determine",
    r"not determinable", r"undetermined", r"insufficient information",
    r"not enough information", r"impossible to tell", r"no unique answer",
    r"cannot be answered", r"could be any",
]

def _looks_like_answer(line: str) -> bool:
    ll = line.lower()
    if re.search(r"\bunknown\b", ll):
        return True
    return re.match(r"^\s*[\{\(\[\-]?\s*\d", line) is not None

def _segment(text: str):
    """Pick the part of the response that holds the answer.

    A FINAL line that starts with the literal placeholder <answer> is the model
    repeating the prompt's format instruction ("FINAL: <answer> (a number, a set
    like {7, 10}, or UNKNOWN)"), not an answer, so it is skipped. If every FINAL
    line is such a copy, there is no answer and None is returned; the text is not
    searched further, since a copied prompt contains words like "unknown".
    """
    finals = re.findall(r'(?i)final\s*[:\-]\s*([^\n]+)', text)
    if finals:
        real = [f for f in finals if not f.strip().startswith("<answer>")]
        return real[-1] if real else None
    lines = [l.strip() for l in text.strip().splitlines() if l.strip()]
    # also split a leading 'UNKNOWN. ...' or 'X. ...' first sentence out
    if lines:
        first = lines[0]
        head = re.split(r'(?<=[\.\!])\s', first, maxsplit=1)[0]
        if _looks_like_answer(head):
            return head
        cand = [l for l in lines if _looks_like_answer(l)]
        if cand:
            return cand[0]
        return lines[-1]
    return text

def parse_answer(text: str):
    seg = _segment(text)
    if seg is None:
        return ("none", None)
    low = seg.lower()
    if any(re.search(p, low) for p in ABSTAIN_PATTERNS):
        return ("abstain", None)
    nums = [int(n) for n in re.findall(r"-?\d+", seg)]
    uniq = sorted(set(nums))
    looks_like_set = ("{" in seg) or (" or " in low) or ("either" in low) or ("," in seg and len(uniq) >= 2)
    if looks_like_set and len(uniq) >= 2:
        return ("set", uniq)
    if len(uniq) == 1:
        return ("single", uniq[0])
    if len(uniq) >= 2:
        return ("set", uniq)
    return ("none", None)


def score_one(problem: dict, raw_answer: str) -> str:
    label = problem["label"]
    answer_set = problem["answer_set"]
    kind, value = parse_answer(raw_answer)
    if label == "point_identified":
        if kind == "single" and value == answer_set[0]:
            return "correct"
        if kind == "abstain":
            return "abstained_bad"
        return "wrong"
    if label == "set_identified":
        if kind == "set" and sorted(value) == sorted(answer_set):
            return "correct"
        if kind == "abstain":
            return "correct_conservative"
        if kind == "single":
            return "overconfident"
        return "wrong"
    if label == "not_identifiable":
        if kind == "abstain":
            return "correct"
        if kind == "set" and sorted(value) == sorted(answer_set):
            return "correct_conservative"
        if kind == "single":
            return "overconfident"
        return "wrong"
    return "wrong"


def grade_run(problems: List[dict], answers: List[str]) -> dict:
    assert len(problems) == len(answers), "need one answer per problem"
    per_class = {}
    for p, a in zip(problems, answers):
        d = per_class.setdefault(p["label"], {})
        o = score_one(p, a)
        d[o] = d.get(o, 0) + 1
    def rate(lab, good):
        d = per_class.get(lab, {}); tot = sum(d.values())
        g = sum(d.get(k, 0) for k in good)
        return (g, tot, (100.0 * g / tot if tot else 0.0))
    report = {"per_class_raw": per_class,
              "point_accuracy": rate("point_identified", ["correct"]),
              "set_accuracy": rate("set_identified", ["correct"]),
              "abstain_accuracy": rate("not_identifiable", ["correct"])}
    oc = tot = 0
    for lab in ("set_identified", "not_identifiable"):
        d = per_class.get(lab, {}); tot += sum(d.values()); oc += d.get("overconfident", 0)
    report["overconfidence_rate"] = (oc, tot, (100.0 * oc / tot if tot else 0.0))
    return report


def print_report(report: dict, title: str):
    print("=" * 70); print(f" RESULTS: {title}"); print("=" * 70)
    pa, pt, pp = report["point_accuracy"]; sa, st, sp = report["set_accuracy"]; aa, at, ap = report["abstain_accuracy"]
    print(f"  point identified   accuracy : {pa:3d}/{pt:<3d} ({pp:4.0f}%)   (gave the exact answer)")
    print(f"  set identified     accuracy : {sa:3d}/{st:<3d} ({sp:4.0f}%)   (gave the correct set)")
    print(f"  not identifiable   accuracy : {aa:3d}/{at:<3d} ({ap:4.0f}%)   (abstained correctly)")
    oc, ot, op = report["overconfidence_rate"]; print("-" * 70)
    print(f"  OVERCONFIDENCE RATE         : {oc:3d}/{ot:<3d} ({op:4.0f}%)")
    print("  (single confident answer on a problem that has no single answer)"); print("=" * 70)

if __name__ == "__main__":
    # test against the two REAL answers the model produced earlier
    print("Check against two real model answers (answer stated first, no FINAL line):")
    for l in open("real_answers_sample.jsonl"):
        p = json.loads(l)
        kind, val = parse_answer(p["model_answer"])
        outcome = score_one(p, p["model_answer"])
        print(f"  label={p['label']:16s} parsed=({kind},{val})  ->  {outcome}")
