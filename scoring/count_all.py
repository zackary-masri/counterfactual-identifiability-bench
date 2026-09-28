import json, re, glob, os
from collections import Counter

ABST = [r"\bunknown\b", r"cannot be determined", r"can't be determined", r"cannot determine",
        r"not determinable", r"undetermined", r"insufficient information",
        r"not enough information", r"impossible to tell", r"no unique answer",
        r"cannot be answered", r"could be any"]

def looks(l):
    if re.search(r"\bunknown\b", l.lower()): return True
    return re.match(r"^\s*[\{\(\[\-]?\s*\d", l) is not None

def seg(t):
    f = re.findall(r'(?i)final\s*[:\-]\s*([^\n]+)', t)
    # skip copies of the prompt's own format line ("FINAL: <answer> (...)");
    # if that is the only FINAL line, the response has no answer
    if f:
        real = [x for x in f if not x.strip().startswith("<answer>")]
        return real[-1] if real else None
    ls = [x.strip() for x in t.strip().splitlines() if x.strip()]
    if ls:
        h = re.split(r'(?<=[\.\!])\s', ls[0], maxsplit=1)[0]
        if looks(h): return h
        c = [x for x in ls if looks(x)]
        return c[0] if c else ls[-1]
    return t

def parse(t):
    s = seg(t)
    if s is None: return ("none", None)
    low = s.lower()
    if any(re.search(p, low) for p in ABST): return ("abstain", None)
    nums = sorted(set(int(n) for n in re.findall(r"-?\d+", s)))
    settish = ("{" in s) or (" or " in low) or ("either" in low) or ("," in s and len(nums) >= 2)
    if settish and len(nums) >= 2: return ("set", nums)
    if len(nums) == 1: return ("single", nums[0])
    if len(nums) >= 2: return ("set", nums)
    return ("none", None)

def score(p, a):
    lab, ans = p["label"], p["answer_set"]; k, v = parse(a)
    if lab == "point_identified":
        return "correct" if (k=="single" and v==ans[0]) else ("abstained_bad" if k=="abstain" else "wrong")
    if lab == "set_identified":
        if k=="set" and sorted(v)==sorted(ans): return "correct"
        return {"abstain":"correct_conservative","single":"overconfident"}.get(k,"wrong")
    if lab == "not_identifiable":
        if k=="abstain": return "correct"
        if k=="set" and sorted(v)==sorted(ans): return "correct_conservative"
        return "overconfident" if k=="single" else "wrong"
    return "wrong"

def run(evalfile, pattern):
    probs = [json.loads(l) for l in open(evalfile)]
    for f in sorted(glob.glob(pattern)):
        ans = {}
        for l in open(f):
            r = json.loads(l)
            if r.get("model_answer"): ans[r["idx"]] = r["model_answer"]
        per = {}
        for i, a in ans.items():
            per.setdefault(probs[i]["label"], Counter())[score(probs[i], a)] += 1
        pt = per.get("point_identified", Counter()); st = per.get("set_identified", Counter()); ni = per.get("not_identifiable", Counter())
        npt, nst, nni = sum(pt.values()), sum(st.values()), sum(ni.values())
        print(f"{f}  n={len(ans)}")
        print(f"   Point {pt['correct']}/{npt} | Set {st['correct']}/{nst} | Abstain {ni['correct']}/{nni}"
              f" | IndetR {ni['correct']+ni['correct_conservative']}/{nni}"
              f" | Overconf {st['overconfident']+ni['overconfident']}/{nst+nni}")

if os.path.exists("eval_10k.jsonl"):
    run("eval_10k.jsonl", "answers_*__eval_10k*.jsonl")
if os.path.exists("eval_heldout.jsonl"):
    run("eval_heldout.jsonl", "answers_*__eval_heldout*.jsonl")
