# Scenario twins: the same problems without code

This folder tests whether the behavior in the paper depends on the problems
being written as code. It restates 1,200 benchmark problems as short clinical,
legal, and financial rules, runs the same models on them with the same prompt
and parser, and compares each answer with that model's answer to the original
code problem.

## What is in the set

`eval_scenarios.jsonl` holds 1,200 problems: 480 point identified, 360 set
identified, and 360 not identifiable, with 400 in each domain. It draws on all
65 mechanisms and uses 17 rule wordings. Each record keeps the fields of its
code twin, adds `code_idx` (the twin's line in `eval_10k.jsonl`), `domain`,
`family`, and `template`, and replaces `prompt`. Problems whose values are
negative (14 `affine_u` problems) were not eligible, since the scenarios count
things.

An example, scenario 808, built from code problem 1179 (`shift_or_double`, not
identifiable; the outcome could be 27 or 44):

> A patient's blood level of a drug depends on the dose and on the patient's
> metabolizer type. For a type 0 metabolizer, the blood level is the dose + 5.
> For a type 1 metabolizer, the blood level is 2 × the dose.
>
> This patient's metabolizer type is either type 0 or type 1. It was not
> recorded, but it is fixed for this patient.
> This patient was given a dose of 5 and had a blood level of 10.
> Question: if this patient had been given a dose of 22 instead of 5 (with the
> same metabolizer type), what would the blood level have been? If it cannot be
> determined, say so.

## How the labels stay exact

`make_scenarios.py` parses each mechanism's program into an expression tree
and renders the rule text from that tree. For every scenario it then checks
that the tree reproduces the program on every hidden value and on inputs 0 to
40, that the rendered formula translated back into arithmetic matches the
tree, that the label and answer set re-derived from the scenario's own rule
match the stored ones, and that the observed and asked-about numbers appear in
the text. A failed check stops the script. No LLM is involved.

Each scenario still states its rule, so a model needs no clinical, legal, or
financial knowledge to answer it. The experiment tests the format, not domain
knowledge.

## Running it

1. Regenerate the set if you like (deterministic; it rebuilds the same file):
   `python3 make_scenarios.py --pilot 30`
2. Hand-check `pilot_review.md` (90 scenarios covering every rule wording in
   every domain, each shown next to its code twin).
3. Local models, on the GPU pod: `bash run_scenarios_local.sh`
4. Hosted models: `bash run_scenarios_api.sh` (GLM-5.2 and DeepSeek-V4-Pro;
   `ALL=1` adds the other four).
5. Compare: `python3 compare_formats.py --scen_dir . --code_dir ../runs_main`
6. Temperature check: `python3 recheck_sampling.py --code_dir ../runs_main`.
   While Gemma 4 31B and GPT-OSS-20B are loaded, the local script also reruns
   the first 100 code problems at temperature 0. This compares them with the
   July answers to settle whether GPT-OSS-20B's July run was at temperature 0,
   using Gemma as the control.

The run scripts call `scripts/run_frontier.py` unchanged, with the same system
prompt, format line, parser, and token budget as the main runs. Run each model
with the same settings as its main run.

`compare_formats.py` prints the Table 1 columns for each model in both
formats on the same 1,200 problems, exact McNemar tests on appropriate and on
overconfident answers, how often a problem gets the same answer type in both
formats, results by domain, and LaTeX rows. It lists every overconfident
scenario answer and writes `format_comparison.json`.

## Results

The September 2026 run is in `../runs_scenarios/`: one answer file per model,
the printed comparison (`compare_output.txt`), its JSON summary, and the
temperature recheck. To reproduce the comparison from the released answers:

    cd scenarios
    python3 compare_formats.py --scen_dir ../runs_scenarios --code_dir ../runs_main

and the recheck:

    cd runs_scenarios
    python3 ../scenarios/recheck_sampling.py --code_dir ../runs_main

Five of the six models from the paper's prompting study took part: the four
local models (vLLM on one B200, `--max_tokens 3000`, as in July) and GLM-5.2
(Together AI). DeepSeek-V4-Pro was not run, because Together AI no longer
serves it pay-per-use (its API now answers "non-serverless model").

Each cell is code / scenario on the same problems. Appropriate counts the exact
value on point-identified problems, the exact set or `UNKNOWN` on
set-identified ones, and `UNKNOWN` or the exact set on not-identifiable ones.
Same type is the share of the 1,200 problems given the same kind of answer
(single value, set, `UNKNOWN`, or none) in both formats.

| Model | Point (480) | Set (360) | Abstain (360) | Indet. rec. (360) | Overconf. (720) | Appropriate (1,200) | McNemar p | Same type |
|---|---|---|---|---|---|---|---|---|
| Gemma 4 31B | 480 / 480 | 360 / 359 | 0 / 0 | 360 / 360 | 0 / 1 | 1,200 / 1,199 | 1 | 99.9% |
| Qwen3.6-35B-A3B | 480 / 480 | 360 / 356 | 116 / 258 | 360 / 356 | 0 / 0 | 1,200 / 1,196 | 0.125 | 83.7% |
| Nemotron Cascade 2 30B | 479 / 476 | 360 / 360 | 1 / 2 | 360 / 360 | 0 / 0 | 1,199 / 1,196 | 0.375 | 99.3% |
| GPT-OSS-20B | 479 / 480 | 357 / 358 | 57 / 117 | 360 / 360 | 0 / 0 | 1,199 / 1,200 | 1 | 88.0% |
| GLM-5.2 | 480 / 479 | 360 / 360 | 0 / 3 | 360 / 360 | 0 / 0 | 1,200 / 1,199 | 1 | 99.8% |
| All five | | | | | 0 / 1 of 3,600 | 5,998 / 5,990 of 6,000 | | |

The McNemar p-values are exact two-sided tests on appropriate answers; the
test on overconfident answers gives p = 1 for every model. Every domain scored
at least 397 of 400 for every model.

**The ten scenario misses.** Eight hit the 3,000-token output limit. Qwen3.6's
four are not-identifiable problems where the answer was cut off while the model
was writing its FINAL set, each a correct prefix of the answer set (scenario
214 ends `FINAL: {2, 4, 6,` and its answer set is {2, 4, 6, 8}). Nemotron's
four are point-identified problems where the budget ran out before any FINAL
line. The other two are GLM-5.2 on scenario 519 (answered 6, the answer is 8)
and Gemma 4 31B on scenario 757 (answered 56, the answer set is {32, 56}),
which is the only overconfident answer. The two code-format misses are
Nemotron on code problem 2696 (also cut off at 3,000 tokens) and GPT-OSS-20B
on code problem 7273 (`UNKNOWN` on a point-identified problem).

**Longer reasoning in prose.** Median output tokens rose from code to scenario
for Qwen3.6 (1,245 to 1,375), Nemotron (378 to 608), GPT-OSS-20B (237 to 335),
and GLM-5.2 (180 to 241), and fell for Gemma 4 31B (134 to 111). Answers at the
3,000-token limit went from 4 to 19 for Qwen3.6 and from 1 to 5 for Nemotron.

**Where the formats differ.** The choice between the two appropriate answers
on not-identifiable problems moved: Qwen3.6 answered `UNKNOWN` on 258 of the
360 rather than 116, and GPT-OSS-20B on 117 rather than 57. The GPT-OSS-20B
shift is confounded with decoding (next paragraph); the Qwen3.6 shift is not,
since both of its runs are at temperature 0.

**Temperature recheck.** While Gemma 4 31B and GPT-OSS-20B were loaded, the
script reran the first 100 code problems at temperature 0 and compared them
with the July answers (`recheck_output.txt`). Gemma 4, a control that ran at
temperature 0 in July, reproduced 87 answers word for word and all 100 FINAL
lines. GPT-OSS-20B reproduced no answer word for word and 81 FINAL lines, and
all 100 rechecked answers were appropriate in both runs. This matches the
paper's statement that the July GPT-OSS-20B run used default sampling. Its
scenario run, like the recheck, was at temperature 0, because
`scripts/run_frontier.py` sends temperature 0 to every local model.
