# Identifiability-Aware Counterfactual Benchmark

Code, data, and raw model outputs for *Identifiability-Aware Evaluation of
Counterfactual Reasoning in Local and Frontier Language Models* (under review).

The revision adds a harder split, a no-hints prompt, a mechanism-disjoint
fine-tuning split, and scripts for running it all on a Slurm cluster. See
[REVISION.md](REVISION.md).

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
scenarios/   the 1,200 natural-language scenario twins and their scripts (see scenarios/README.md)
hard/        the hard split: generator, 3,000 problems, 150-problem pilot, verifier (see REVISION.md)
pace/        Slurm scripts for the revision runs (setup, pilot, full, RQ4, scoring)
runs_scenarios/  answers of five models on the scenario twins, the temperature recheck,
             and the printed format comparison
```

## Reproducing the results

Requirements are Python 3.8 or later and git. Every script below uses only the
Python standard library, so no packages need to be installed.

### Setup

    git clone https://github.com/zackary-masri/counterfactual-identifiability-bench.git
    cd counterfactual-identifiability-bench

Alternatively, download the repository as a ZIP from the Code button and open a
terminal in the extracted folder. Windows users should replace `cp` with `copy`
in the commands below.

### Step 1. Verify the benchmark's ground truth

    cd benchmark
    python verify_labels.py

This re-extracts the program, hidden domain, observation, and query from the
prompt text of every problem, re-runs the enumeration, and checks the stored
labels and answer sets. Expected output ends with

    problems: 10000   mechanisms: 65   max hidden-domain size: 15
    classes: {'point_identified': 4000, 'set_identified': 3000, 'not_identifiable': 3000}
    ALL 10000 LABELS VERIFIED.

### Step 2. Reproduce the Table 1 accuracy columns

    cd ../runs_main
    cp ../benchmark/eval_10k.jsonl .
    cp ../scoring/count_all.py .
    python count_all.py

This re-scores the raw July 2026 model outputs with the deterministic parser
and prints Point, Set, Abstain, Indeterminacy recognition, and Overconfidence
counts per model, matching Table 1 of the paper. One scoring note applies.
count_all reports over answered problems, while the paper scores non-responses
as incorrect over full class sizes. This affects only the denominators for
DeepSeek-V4-Pro's 59 empty responses, and all numerators are identical.

### Step 3. Reproduce the Table 1 cost columns

    cp ../scoring/costs.py .
    python costs.py

This applies the posted July 2026 provider rates to the token counts logged
in each answer file and prints run cost, dollars per 100k queries, and dollars
per 1M tokens for the six API-served models. Each problem is costed by the
tokens of the answer that is scored for it. GLM-5.2 and Gemini 3.5 Flash were
partly re-run, so their files hold more than one answer for some problems;
the last answer is the one scored and costed, as in count_all. Each line ends
PASS when both computed values match those printed in the paper.

### Step 4. Sections 4 and 5

The same pattern scores the prompt-variant runs and the fine-tuning runs.
In `runs_rq3`, copy in `eval_10k.jsonl` and `count_all.py` and run it. In
`runs_rq4`, copy in `eval_heldout.jsonl` and `count_all.py` and run it. The
pre-fine-tuning baseline is the main Gemma 4 answer file restricted to the
indices in `benchmark/heldout_idx.json`.

### Step 5. The scenario twins (Section 3)

    cd ../scenarios
    python compare_formats.py --scen_dir ../runs_scenarios --code_dir ../runs_main

This scores each model's answers to the 1,200 clinical, legal, and financial
restatements and to the same 1,200 problems in code, and prints the paired
comparison reported in Section 3. `scenarios/README.md` describes the set, how
its labels stay exact, and the results.

Steps 1 through 3 complete in under two minutes on a laptop.

### Re-running the experiments from scratch

The above audits the published numbers from the released raw outputs. To
regenerate the outputs themselves, `scripts/run_frontier.py` queries any of
the ten models with the exact prompt (API keys required, roughly $165 in API
fees for the six hosted models), `scripts/run_local_all.sh` and
`scripts/run_rq3_local.sh` serve and evaluate the four local models on an
80 GB-class GPU, and `scripts/run_rq4.sh` retrains and evaluates the two LoRA
variants. Three caveats apply to exact reruns. GPT-5.5, Claude Fable 5, and
GPT-OSS-20B ran at default sampling settings, so their counts may shift within
the paper's reported confidence interval, hosted model versions and prices may
have changed since July 2026, and retraining reproduces the RQ4 setup rather
than bit-identical adapters.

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
- `scripts/run_frontier.py` as released sends temperature 0 to every local
  model, so rerunning GPT-OSS-20B with it decodes greedily. A September 2026
  recheck (`runs_scenarios/recheck_output.txt`) found that the July
  GPT-OSS-20B answers do not reproduce at temperature 0 while Gemma 4's do,
  which is consistent with the default sampling reported above.
- Parser: the scored answer is the last `FINAL:` line in the response. A
  `FINAL:` line that starts with the literal placeholder `<answer>` is the
  model copying the prompt's format instruction, which itself contains the
  word UNKNOWN, so it is skipped, and a response whose only `FINAL:` lines are
  such copies has no answer. Such a copy is the last `FINAL:` line in 11 of
  the 100,000 main-run answers: 9 from Qwen3.6, all cut off at 3,000 tokens,
  and 2 from GPT-OSS-20B, which repeated the prompt instead of answering.
  The parser used for the first submission read 10 of the 11 as `UNKNOWN`.
  Skipping the copies moves Qwen3.6 from 1,037 to 1,030 abstentions and from
  2,996 to 2,993 indeterminacy recognitions, and GPT-OSS-20B from 385 to 383
  and from 2,998 to 2,996. No other Table 1 cell changes. In the prompt-variant
  runs it affects 29 Qwen3.6 *Disambig* answers (2,605 to 2,603 abstentions)
  and 1 GPT-OSS-20B *Forced* answer.
- Cost rates are posted July 2026 prices from openai.com, the Anthropic
  pricing docs, ai.google.dev, and together.ai (listed in the paper's
  pricing footnote).
