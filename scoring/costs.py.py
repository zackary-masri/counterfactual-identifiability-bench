"""Compute measured API costs from answer files (reproduces Table 1 cost columns).

Usage:  python3 costs.py            # reads answers_*__eval_10k.jsonl in cwd
Rates are posted July 2026 prices, USD per 1M tokens, from the provider that
served each run (OpenAI, Anthropic, Google, or Together AI, see paper ref [6]).
EXPECTED holds the effective $/1M printed in Table 1, a FAIL means the rate
above it does not match the rate actually billed, fix PRICES, not EXPECTED.
"""
import json, glob

# (input, output) USD per 1M tokens.
PRICES = {
    "gpt-5.5":                          (5.00, 30.00),   # openai.com/pricing
    "claude-fable-5":                   (10.00, 50.00),  # anthropic pricing docs
    "gemini-3.5-flash":                 (1.50, 9.00),    # ai.google.dev
    "zai-org_GLM-5.2":                  (1.40, 4.40),    # together.ai
    "deepseek-ai_DeepSeek-V4-Pro":      (1.74, 3.48),    # together.ai
    "moonshotai_Kimi-K2.6":             (1.20, 4.50),    # together.ai
}
# Effective $/1M as printed in Table 1 of the paper.
EXPECTED = {
    "gpt-5.5": 13.92, "claude-fable-5": 21.04, "gemini-3.5-flash": 5.91,
    "zai-org_GLM-5.2": 1.46, "deepseek-ai_DeepSeek-V4-Pro": 2.56,
    "moonshotai_Kimi-K2.6": 3.62,
}

for f in sorted(glob.glob("answers_*__eval_10k.jsonl")):
    tag = f[len("answers_"):].split("__")[0]
    if tag not in PRICES:
        continue  # local models: owned hardware, no posted token price
    rows = [json.loads(l) for l in open(f)]
    n = len(rows)
    tin = sum(r.get("in_tokens", 0) for r in rows)
    tout = sum(r.get("out_tokens", 0) for r in rows)
    pin, pout = PRICES[tag]
    run_cost = tin / 1e6 * pin + tout / 1e6 * pout
    per_100k = run_cost / n * 100_000
    per_1m = run_cost / ((tin + tout) / 1e6)
    ok = abs(per_1m - EXPECTED[tag]) < 0.01
    print(f"{tag:32s} in={tin:>10,} out={tout:>10,}  run=${run_cost:8.2f}  "
          f"$/100k={per_100k:8.0f}  $/1M={per_1m:6.2f}  "
          f"[{'PASS' if ok else 'FAIL vs paper ' + str(EXPECTED[tag])}]")
