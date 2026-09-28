"""Compute measured API costs from answer files (reproduces Table 1 cost columns).

Usage:  python3 costs.py            # reads answers_*__eval_10k.jsonl in cwd

Accounting. Each problem is costed by the tokens of the answer that is scored
for it, which is the last non-empty answer in the file, the same one
count_all.py scores. Two runs were partly repeated (GLM-5.2 has a second pass
over 8,261 problems, Gemini 3.5 Flash repeated 3,612), and empty rows are
failed calls, so summing every row would count the same problem more than
once. $/100k queries is cost per answered problem times 100,000, and $/1M
tokens is cost divided by those same tokens.

Rates are posted July 2026 prices, USD per 1M tokens, from the provider that
served each run (OpenAI, Anthropic, Google, or Together AI). EXPECTED holds
the values printed in Table 1; a FAIL means the two disagree.
"""
import json, glob

# (input, output) USD per 1M tokens.
PRICES = {
    "gpt-5.5":                          (5.00, 30.00),   # openai.com/pricing
    "claude-fable-5":                   (10.00, 50.00),  # anthropic pricing docs
    "gemini-3.5-flash":                 (1.50, 9.00),    # ai.google.dev (thinking billed as output)
    "zai-org_GLM-5.2":                  (1.40, 4.40),    # together.ai
    "deepseek-ai_DeepSeek-V4-Pro":      (1.74, 3.48),    # together.ai
    "moonshotai_Kimi-K2.6":             (1.20, 4.50),    # together.ai
}
# ($/100k queries, $/1M tokens) as printed in Table 1 of the paper.
EXPECTED = {
    "gpt-5.5": (550, 13.92), "claude-fable-5": (988, 21.04),
    "gemini-3.5-flash": (376, 5.92), "zai-org_GLM-5.2": (117, 2.65),
    "deepseek-ai_DeepSeek-V4-Pro": (119, 2.54), "moonshotai_Kimi-K2.6": (349, 3.62),
}

for f in sorted(glob.glob("answers_*__eval_10k.jsonl")):
    tag = f[len("answers_"):].split("__")[0]
    if tag not in PRICES:
        continue  # local models: owned hardware, no posted token price
    scored = {}
    for line in open(f):
        r = json.loads(line)
        if r.get("model_answer"):
            scored[r["idx"]] = r
    n = len(scored)
    tin = sum(r.get("in_tokens", 0) for r in scored.values())
    tout = sum(r.get("out_tokens", 0) for r in scored.values())
    pin, pout = PRICES[tag]
    run_cost = tin / 1e6 * pin + tout / 1e6 * pout
    per_100k = run_cost / n * 100_000
    per_1m = run_cost / ((tin + tout) / 1e6)
    e100k, e1m = EXPECTED[tag]
    ok = round(per_100k) == e100k and round(per_1m, 2) == e1m
    print(f"{tag:32s} answered={n:>6,} in={tin:>10,} out={tout:>10,}  run=${run_cost:7.2f}  "
          f"$/100k={per_100k:7.1f}  $/1M={per_1m:6.3f}  "
          f"[{'PASS' if ok else f'FAIL vs paper {e100k} / {e1m}'}]")
