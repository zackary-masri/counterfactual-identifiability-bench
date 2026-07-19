# Identifiability-Aware Counterfactual Benchmark

Code, data, and raw model outputs for *Identifiability-Aware Evaluation of
Counterfactual Reasoning in Local and Frontier Language Models* (Masri and
Madisetti, ACM AI Letters, 2026).

10,000 executable counterfactual problems labeled by exact enumeration as
point identified (4,000), set identified (3,000), or not identifiable (3,000),
evaluated on ten models under one prompt and one deterministic parser.

## Layout

```
benchmark/   eval_10k.jsonl, eval_heldout.jsonl, heldout_idx.json, verify_labels.py
prompts/     base prompt and the Disambig / Forced variants (as run)
runs_main/   answers_<model>__eval_10k.jsonl, one per model (raw outputs + token usage)
runs_rq3/    answers_<model>__{disambig,forced}__eval_10k.jsonl (12 files)
runs_rq4/    answers_gemma4-sft-{point,mix}__eval_heldout.jsonl
training/    sft_train_point.jsonl, sft_train_mix.jsonl, build_sft_data.py, train_sft.py
scoring/     grade_identifiability.py, count_all.py, costs.py
scripts/     run_frontier.py, run_local_all.sh, run_rq3_local.sh, run_rq4.sh
```

## Reproducing each number in the paper
Copy eval_10k.jsonl and the scoring scripts into the answer-file folder before running them.
**Table 1 accuracy columns**  `python3 scoring/count_all.py` prints
Point / Set / Abstain / Indet. rec. / Overconf. per answer file. Note:
count_all reports over *answered* problems. The paper scores non-responses as
incorrect over full class sizes (affects DeepSeek-V4-Pro's 59 empty responses
only, numerators are identical).

**Table 1 cost columns**  `python3 scoring/costs.py` sums the logged token
counts, applies the posted July 2026 rates, and checks the result against the
paper's printed $/1M values (PASS/FAIL per model).

**Section 4 (prompt variants)**  the rq3 answer files were produced by
`scripts/run_rq3_local.sh` (local models) and `run_frontier.py --contract
{disambig,forced}` (GLM-5.2, DeepSeek-V4-Pro), score with count_all.

**Section 5 (fine-tuning)**  training data from
`training/build_sft_data.py` (seed 42, fully deterministic), adapters trained
by `training/train_sft.py` (LoRA r=16 on attention projections, the printed
trainable-parameter count is the paper's 45.0M), evaluated via
`scripts/run_rq4.sh` on the 6,300 held-out problems. The pre-fine-tuning
baseline is the main Gemma 4 answer file restricted to
`benchmark/heldout_idx.json`. Merged fine-tuned weights are not included
(deleted after evaluation, per run_rq4.sh), retraining is deterministic from
the included data and config.

## Ground truth

Every problem embeds its program, hidden domain, observation, and query in the
prompt itself. `python3 benchmark/verify_labels.py` re-derives all
consistent-latent sets, answer sets, and labels by exact enumeration and
checks them against the stored fields. No LLM grades anything anywhere.

## Notes

- All API runs logged input/output token counts per call (in the answer files).
- Local models served in bf16 via vLLM on one NVIDIA B200. Kimi K2.6 is served
  in FP4 by its host (Together AI).
- GPT-5.5, Claude Fable 5, and GPT-OSS-20B ran at default sampling settings,
  all other runs at temperature 0. RQ4 evaluations used --max_tokens 1000
  (vs. 3000 in the main local runs).
- Cost rates are posted July 2026 prices from openai.com, the Anthropic
  pricing docs, ai.google.dev, and together.ai (paper ref [6]).
