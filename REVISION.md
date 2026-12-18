# TMLR revision: what was added and how to run it

Everything here answers a reviewer request. Nothing in the submitted paper's
data or scripts was changed, except that `scripts/run_frontier.py` gained a
fourth prompt contract (`plain`) and logs timing, and `training/train_sft.py`
can save its loss curve. Both still reproduce the old runs exactly.

## New pieces

| Path | What it is | Answers |
|---|---|---|
| `hard/make_hard.py` | Generator for the hard split | Saturation (both reviewers) |
| `hard/eval_hard.jsonl` | 3,000 problems, 1,000 per class, 48 new mechanisms | |
| `hard/eval_hard_pilot.jsonl` | 150-problem subset (50 per class, every family) for a first run | |
| `hard/verify_hard.py` | Re-derives every hard-split label from the prompt text alone | |
| `scripts/run_frontier.py --contract plain` | No-hints prompt: no mention of numbers, sets, or UNKNOWN anywhere | Format hints (QnuY) |
| `scoring/score_v2.py` | Scorer with unparseable, truncated, and truncated-overconfident counts, plus per-family / domain-size / observation-count breakdowns | Truncation (xwnd), parser counts (QnuY) |
| `scoring/audit_table1.py` | The same audit for the July Table 1 runs | Truncation (xwnd) |
| `training/build_sft_data_mechsplit.py` | Mechanism-disjoint fine-tuning split | Mechanism split (both) |
| `training/make_heldout_mech_baseline.py` | Pre-fine-tuning baselines on the held-out mechanisms, from the July runs | |
| `pace/` | Slurm scripts for PACE (ICE defaults): setup, pilot, full runs, RQ4, scoring | GPU runtime (both) |

## The hard split

Each problem is still a short program with exact labels by enumeration, but:

- **Bigger hidden spaces.** One hidden value from 16, 64, 256, or 1,024
  possibilities, or two hidden values (100 to 4,000 pairs). The original
  benchmark had at most 15.
- **More evidence to combine.** One, two, or three observations.
- **Harder programs.** Seven families: modular arithmetic (`modaff`), bitwise
  AND (`bitand`), remainders that combine like the Chinese remainder theorem
  (`crt`), branches chosen by `u % 3` (`resbranch`), loops (`loop`), two hidden
  values (`twolatent`), and lookup tables (`lookup`).
- **Not-identifiable problems that look informative.** Every observation is
  "blind" (the program returns the same value for every hidden value), but not
  in an obvious way: an input that is a multiple of the modulus, an input with
  no bits inside the hidden range, an input where all three branches meet, or a
  loop that has forgotten its starting value.

| | point | set | not identifiable |
|---|---|---|---|
| bitand | 143 | 143 | 200 |
| crt | 143 | 143 | 200 |
| loop | 143 | 143 | 200 |
| modaff | 143 | 143 | 200 |
| resbranch | 143 | 143 | 200 |
| lookup | 143 | 143 | n/a |
| twolatent | 142 | 142 | n/a |

Domain sizes: 16 (683), 64 (706), 256 (665), 1,024 (662), two-variable 100 to
4,000 (284). Observations: one (1,351), two (885), three (764). Set answers have
2 to 6 values. `lookup` and `twolatent` cannot produce a blind observation, so
they have no not-identifiable problems.

Rebuild and check (standard library only, about 15 seconds):

    cd hard
    python3 make_hard.py        # deterministic, seed 2027; also writes the pilot
    python3 verify_hard.py      # ends with: ALL 3000 LABELS VERIFIED.

## The no-hints prompt

`--contract plain` sends the same system message and format line with every
mention of answer forms removed, and strips the user prompt's closing sentence
"If it cannot be determined, say so." The model sees only the program, the
hidden range, the observations, the question, and "end with FINAL: <answer>".
Score these runs with `score_v2.py --parser extended`. It reads free-form
answers in this order: a statement that the answer cannot be determined is an
abstention; conditions attached to an answer are dropped, so "32, 60, or 4
depending on u mod 3" is the set {4, 32, 60}; a formula in u ("u + 8") is
scored as wrong, unless the values are listed after it ("u (0, 16, 32, or
48)"); and a single value given with a condition ("4 if u is even") is scored
as wrong. Formulas and conditional values are never counted as overconfident,
and both are reported. The script also prints how many answers it reads
differently from the released parser.

## Added after Reviewers 7VTD and Nzdo

- **Two-field prompt** (`--contract twofield`): the model ends with a STATUS
  line (unique, several, or undetermined) and then the answer as in the
  published prompt (a number, a set, or UNKNOWN). It keeps valid set answers,
  unlike the Forced prompt, and the STATUS line asks directly whether the model
  recognizes that the answer is underdetermined. `score_v2.py` scores the
  STATUS line against the true class and prints the confusion counts.
- **Repeated samples** (`--temperature 0.7 --seed N`): three samples per
  problem with the no-hints prompt on the hard split.
  `scoring/sample_stability.py` reports overconfidence per seed and how many
  problems were overconfident in 0, 1, 2, or 3 samples. All other new local
  runs use temperature 0 for every model.
- **LoRA rank 64** (`training/train_sft.py --rank 64`, alpha = 2 x rank) for
  the Gemma point-only fine-tune, next to rank 16.
- **Scores by number of possible answers**: `score_v2.py` also breaks the hard
  split down by answer-set size (1, 2-3, 4-6, 7-30, 31-200, more than 200).

Run them with `bash pace/submit_extra.sh` (3 two-field jobs, 3 sampling jobs,
1 fine-tuning job) and score with `bash pace/score.sh extra`.

**How the not-identifiable problems are built.** In `eval_10k.jsonl`, 2,908 of
the 3,000 not-identifiable problems come from the gate family, where the
observation falls in a constant branch (the other 92 are from branch and
numeric mechanisms). In the hard split they come from five constructions, 200
each: an input that is a multiple of the modulus (`modaff`), an input with no
bits inside the hidden range (`bitand`), an even input that zeroes the
remainder term (`crt`), an input where all three branches return the same value
(`resbranch`), and a loop that has forgotten its starting value (`loop`).

## Facts from the released data (already computed, no new runs)

**Table 1 audit** (`cd scoring && python3 audit_table1.py`). Of the 4
overconfident judgments among 60,000:

- 2 are truncated responses: Nemotron Cascade 2 (problem 3620) stopped at its
  3,000-token budget mid-answer ("FINAL: {1"), and DeepSeek-V4-Pro (problem
  8669) stopped at its 400-token budget before answering.
- 1 is an off-topic GPT-OSS-20B response (problem 7844) that talks about tree
  heights and mentions none of the problem's numbers.
- 1 is a complete answer asserting one value: GLM-5.2 on problem 7980 found
  u = 3 but missed u = 4.

Responses at the token budget: Qwen3.6 32, Nemotron 8, DeepSeek-V4-Pro 3, all
others 0. Unparseable: Qwen3.6 5, GPT-OSS-20B 2, all others 0.

**Fine-tuning changed the model** (from `runs_rq4/` against the July Gemma run,
6,300 held-out problems): none of the 6,300 responses is identical to the
baseline response for either variant; median output length fell from 140
tokens to 127 (point-only) and 104 (repair mix); the type of answer (number,
set, or abstention) changed on 24 and 274 problems.

**Training details** (from `training/`): LoRA r = 16, alpha = 32, dropout
0.05, on the attention q/k/v/o projections of the language model; learning
rate 1e-4, cosine schedule, 3% warmup; 2 epochs; batch 2 with 8-step
accumulation (effective 16); bf16; max length 1,024. The completion is only the
final line ("FINAL: 7", "FINAL: {3, 5}", "FINAL: UNKNOWN"), with no reasoning
trace; the loss covers the whole chat-formatted sequence. The original split
held out problems, not mechanisms.

**Mechanism-disjoint split** (`training/build_sft_data_mechsplit.py`): 21 of 65
mechanisms held out, about a third of each family (gate 14 of 42, distance 5 of
15, numeric 1 of 4, branch 1 of 4). Training uses only the other 44. Held-out
evaluation: 3,200 problems (1,248 point, 906 set, 1,046 not identifiable).
Baselines before fine-tuning, from the July runs: Gemma 4 answers all 1,248
point and 906 set problems correctly and recognizes indeterminacy on all
1,046; GPT-OSS-20B gets 1,247, 902, and 1,044, abstains explicitly on 136, and
is never overconfident.

**Second fine-tuning model.** GPT-OSS-20B, because its default behavior differs
from Gemma's (it abstains explicitly on 385 of 3,000 not-identifiable problems
under the published prompt; Gemma on none) and it is a different family and
size. The trainer dequantizes its MXFP4 weights to bf16 for LoRA.

## Models and Georgia's prohibited-software standard

The PACE login banner, and Georgia's prohibited software and services standard
(SS-22-002), bar DeepSeek and Alibaba products, which include Qwen, from
state-owned systems. So the PACE scripts run three local models (Gemma 4,
Nemotron Cascade 2, GPT-OSS-20B), and `pace/run_api.sh` calls GLM-5.2 and
GPT-5.5 by default. The July results for Qwen3.6 and DeepSeek-V4-Pro on the
original benchmark stay in the paper as they are. Whether to add those two
models to the new runs from a non-Georgia Tech machine is a decision for the
authors.

## Running on PACE

All commands from the repository root on a PACE login node (GT VPN on).

1. Clone into scratch and set up once (about 15 minutes):

        cd ~/scratch
        git clone https://github.com/zackary-masri/counterfactual-identifiability-bench.git
        cd counterfactual-identifiability-bench
        bash pace/setup.sh

   Then put your Hugging Face token in `~/.cfbench_secrets`. The setup pins
   `transformers==5.12.1` and `kernels==0.14.1`, because later releases stop
   vLLM 0.24.0 from loading Gemma 4. `pace/config.sh` is set up for ICE (evaluation on 80 GB
   A100s, fine-tuning on H200s); on Phoenix, set `ACCOUNT` to the charge account that
   `pace-quota` lists and `QOS` to `inferno`. Check the request without running
   anything:

        source pace/config.sh
        sbatch --test-only $(sbatch_flags) -t 3:00:00 pace/eval_job.sbatch

2. Pilot (3 jobs, one per local model, under an hour each):

        bash pace/submit_pilot.sh
        squeue -u $USER
        bash pace/score.sh pilot

   The pilot tells you whether the hard split is off the ceiling. If point
   accuracy is still near 100% at every domain size, raise the domain sizes in
   `hard/make_hard.py` (`LEVELS`) and rebuild before the full run.

3. Full runs (6 jobs): `bash pace/submit_full.sh`, then `bash pace/score.sh full`.

4. Hosted models (no GPU; laptop or login node, API keys needed):
   `bash pace/run_api.sh pilot`, then `bash pace/run_api.sh full`.

5. Fine-tuning redo (4 jobs, Gemma 4 and GPT-OSS-20B, point-only and repair mix;
   each model is evaluated on the held-out mechanisms and on the hard split
   under both prompts, since the no-hints prompt is where untuned models fall
   off the ceiling):
   `bash pace/submit_rq4.sh`, then `bash pace/score.sh rq4`.

Each answer file gets a `.timing.json` line per run with wall time and output
tokens per second on the GPU, which gives the hardware time for the cost
section. `sacct -u $USER --format=JobName,Elapsed,AllocTRES%40` gives the
GPU-hours per job.

Rough GPU budget: pilot about 3 GPU-hours, full runs about 12, fine-tuning
about 12, so around 27 GPU-hours in all. (On Phoenix, at the H200 rate of
$0.673 per GPU-hour, that is about $18 of credits. ICE does not charge.)

## Anonymity for the supplementary link

The repository names the authors (README, LICENSE) and `pace/` names the
cluster. When you create the anonymous mirror (for example on
anonymous.4open.science), add these terms to anonymize: `Zackary`, `Masri`,
`Madisetti`, `zackary-masri`, `gatech`, `Georgia Tech`, `PACE`, and `ACM AI
Letters`. Check the mirror once before you post the link.
