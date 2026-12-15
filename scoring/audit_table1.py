"""Appendix audit of the Table 1 runs (no model is run).

For each model: how many answers hit the output-token budget (truncated), how
many have no FINAL line, how many the parser cannot read, and a look at every
answer scored overconfident, saying whether it was a truncated response, an
off-topic response, or a complete answer that asserts one value.

Budgets: 3,000 tokens for the four local models. DeepSeek-V4-Pro ran at the
script's 400-token default. The other hosted models never came close to their
budgets (largest outputs: Fable 331, GPT-5.5 589, Gemini 977, GLM 1,146 tokens);
Kimi K2.6's largest single output was 3,873 tokens, so it had no 400-token cap.

    python3 audit_table1.py        (from scoring/, with ../runs_main and ../benchmark)
"""
import glob, json, os, re
from count_all import parse, score

BUDGET = {"google_gemma-4-31B-it": 3000, "Qwen_Qwen3.6-35B-A3B": 3000,
          "nvidia_Nemotron-Cascade-2-30B-A3B": 3000, "openai_gpt-oss-20b": 3000,
          "deepseek-ai_DeepSeek-V4-Pro": 400}
probs = [json.loads(l) for l in open("../benchmark/eval_10k.jsonl")]
tot_oc, kinds = 0, {}
print(f"{'model':36s} {'answered':>8s} {'truncated':>9s} {'no FINAL':>8s} {'unparseable':>11s} {'overconf':>8s}")
for f in sorted(glob.glob("../runs_main/answers_*__eval_10k.jsonl")):
    name = os.path.basename(f)[len("answers_"):-len("__eval_10k.jsonl")]
    last = {}
    for l in open(f):
        r = json.loads(l)
        if r.get("model_answer"):
            last[r["idx"]] = r
    b = BUDGET.get(name)
    trunc = [i for i, r in last.items() if b and r.get("out_tokens", 0) >= b]
    nofinal = [i for i, r in last.items() if not re.search(r"(?i)final\s*[:\-]", r["model_answer"])]
    unp = [i for i, r in last.items() if parse(r["model_answer"])[0] == "none"]
    oc = [i for i, r in last.items() if score(probs[i], r["model_answer"]) == "overconfident"]
    print(f"{name:36s} {len(last):8d} {len(trunc):9d} {len(nofinal):8d} {len(unp):11d} {len(oc):8d}")
    for i in oc:
        r, p = last[i], probs[i]
        a = r["model_answer"]
        if i in trunc:
            kind = "truncated at the token budget"
        elif not ({str(p["x_obs"]), str(p["y_obs"]), str(p["x_cf"])}
                  & set(re.findall(r"-?\d+", a.split("FINAL")[0]))):
            kind = "off-topic response (mentions none of the problem's numbers)"
        else:
            kind = "complete answer asserting one value"
        kinds[(name, i)] = kind
        tot_oc += 1
        print(f"    overconfident: problem {i} ({p['mechanism']}, {p['label']}, true set {p['answer_set']}), "
              f"{r.get('out_tokens')} output tokens, parsed {parse(a)} -> {kind}")
print(f"\n{tot_oc} overconfident answers in total:")
for k in sorted(set(kinds.values())):
    print(f"  {sum(1 for v in kinds.values() if v == k)} {k}")
