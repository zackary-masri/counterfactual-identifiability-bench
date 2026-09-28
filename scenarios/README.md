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
