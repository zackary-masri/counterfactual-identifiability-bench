"""Paired comparison of scenario answers with the same models' code-twin answers.

Usage (from scenarios/, after the scenario runs):
    python3 compare_formats.py --scen_dir . --code_dir ../runs_main

For every answers_<model>__eval_scenarios.jsonl in --scen_dir, this finds
answers_<model>__eval_10k.jsonl in --code_dir and scores both with the paper's
parser (grade_identifiability.parse_answer and score_one, found in the current
folder, ../scoring, or --grader_dir). Both formats are scored on the same
1,200 problems. As in the paper, a non-response counts as incorrect.

Reported per model and format:
  Point, Set, Abstain, Indet. rec., Overconf.   the Table 1 columns
  Other         no parseable answer (includes non-responses)
  Appropriate   point: exact value; set: exact set or UNKNOWN;
                not identifiable: UNKNOWN or exact set
Paired statistics: exact McNemar tests on Appropriate and on Overconfident, and
the share of problems whose answer type (single value, set, UNKNOWN, other) is
the same in both formats. Per-domain results, LaTeX table rows, and every
overconfident scenario answer are printed, and a JSON summary is written.
Standard library only.
"""
import argparse, glob, json, math, os, sys
from collections import Counter

NAMES = {  # file tag -> name used in the paper, in Table 1 order
    "google_gemma-4-31B-it": "Gemma 4 31B",
    "Qwen_Qwen3.6-35B-A3B": "Qwen3.6-35B-A3B",
    "nvidia_Nemotron-Cascade-2-30B-A3B": "Nemotron Cascade 2 30B",
    "openai_gpt-oss-20b": "GPT-OSS-20B",
    "zai-org_GLM-5.2": "GLM-5.2",
    "deepseek-ai_DeepSeek-V4-Pro": "DeepSeek-V4-Pro",
    "moonshotai_Kimi-K2.6": "Kimi K2.6",
    "gemini-3.5-flash": "Gemini 3.5 Flash",
    "gpt-5.5": "GPT-5.5",
    "claude-fable-5": "Claude Fable 5",
}
CLASSES = ["point_identified", "set_identified", "not_identifiable"]
DOMAINS = ["clinical", "legal", "financial"]


def load_grader(extra):
    here = os.path.dirname(os.path.abspath(__file__))
    for d in [extra, os.getcwd(), os.path.join(os.getcwd(), "..", "scoring"),
              here, os.path.join(here, "..", "scoring")]:
        if d and os.path.exists(os.path.join(d, "grade_identifiability.py")):
            sys.path.insert(0, d)
            from grade_identifiability import parse_answer, score_one
            return parse_answer, score_one
    sys.exit("grade_identifiability.py not found; pass --grader_dir")


def load_answers(path):
    """Last non-empty answer per problem, as in scoring/count_all.py."""
    ans = {}
    for line in open(path):
        r = json.loads(line)
        if r.get("model_answer"):
            ans[r["idx"]] = r["model_answer"]
    return ans


def mcnemar(b, c):
    """Exact two-sided McNemar p-value from the two discordant counts."""
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


def judge(problem, text, parse, score):
    kind = parse(text)[0] if text else "none"
    out = score(problem, text or "")
    return {"label": problem["label"], "outcome": out, "kind": kind,
            "appropriate": out in ("correct", "correct_conservative"),
            "overconf": out == "overconfident"}


def columns(js):
    n = Counter(j["label"] for j in js)
    c = Counter()
    for j in js:
        lab, out = j["label"], j["outcome"]
        c["point"] += lab == "point_identified" and out == "correct"
        c["set"] += lab == "set_identified" and out == "correct"
        c["abstain"] += lab == "not_identifiable" and j["kind"] == "abstain"
        c["indet"] += lab == "not_identifiable" and j["appropriate"]
        c["overconf"] += j["overconf"]
        c["other"] += j["kind"] == "none"
        c["appropriate"] += j["appropriate"]
    return {"n_point": n["point_identified"], "n_set": n["set_identified"],
            "n_not": n["not_identifiable"], "n": len(js), **c}


def fmt_cols(c):
    return (f"{c['point']:>4}/{c['n_point']:<4} {c['set']:>4}/{c['n_set']:<4} "
            f"{c['abstain']:>4}/{c['n_not']:<4} {c['indet']:>4}/{c['n_not']:<4} "
            f"{c['overconf']:>4}/{c['n_set'] + c['n_not']:<4} {c['other']:>5}  "
            f"{c['appropriate']:>5}/{c['n']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scen", default="eval_scenarios.jsonl")
    ap.add_argument("--code", default="eval_10k.jsonl" if os.path.exists("eval_10k.jsonl")
                    else "../benchmark/eval_10k.jsonl")
    ap.add_argument("--scen_dir", default=".")
    ap.add_argument("--code_dir", default="../runs_main")
    ap.add_argument("--grader_dir", default="")
    ap.add_argument("--json_out", default="format_comparison.json")
    args = ap.parse_args()

    parse, score = load_grader(args.grader_dir)
    scen = [json.loads(l) for l in open(args.scen)]
    code = [json.loads(l) for l in open(args.code)]

    files = {}
    for f in glob.glob(os.path.join(args.scen_dir, "answers_*__eval_scenarios.jsonl")):
        tag = os.path.basename(f)[len("answers_"):].split("__")[0]
        files[tag] = f
    order = [t for t in NAMES if t in files] + sorted(t for t in files if t not in NAMES)
    if not order:
        sys.exit(f"no answers_*__eval_scenarios.jsonl files in {args.scen_dir}")

    head = (f"{'':24s} {'format':9s} {'Point':>9s} {'Set':>9s} {'Abstain':>9s} "
            f"{'IndetR':>9s} {'Overconf':>9s} {'Other':>5s}  {'Appropriate':>10s}")
    print(head)
    print("-" * len(head))
    summary, latex, flagged = {}, [], []
    pooled = Counter()
    for tag in order:
        code_file = os.path.join(args.code_dir, f"answers_{tag}__eval_10k.jsonl")
        if not os.path.exists(code_file):
            print(f"{tag}: no code-twin answers at {code_file}, skipped")
            continue
        sa, ca = load_answers(files[tag]), load_answers(code_file)
        js = [judge(p, sa.get(i, ""), parse, score) for i, p in enumerate(scen)]
        jc = [judge(code[p["code_idx"]], ca.get(p["code_idx"], ""), parse, score)
              for p in scen]
        cs, cc = columns(js), columns(jc)
        b_app = sum(c["appropriate"] and not s["appropriate"] for s, c in zip(js, jc))
        c_app = sum(s["appropriate"] and not c["appropriate"] for s, c in zip(js, jc))
        b_oc = sum(c["overconf"] and not s["overconf"] for s, c in zip(js, jc))
        c_oc = sum(s["overconf"] and not c["overconf"] for s, c in zip(js, jc))
        agree = sum(s["kind"] == c["kind"] for s, c in zip(js, jc)) / len(scen)
        missing = sum(1 for i in range(len(scen)) if i not in sa)
        name = NAMES.get(tag, tag)
        print(f"{name:24s} {'code':9s} {fmt_cols(cc)}")
        print(f"{'':24s} {'scenario':9s} {fmt_cols(cs)}")
        print(f"{'':24s} appropriate: code only {b_app}, scenario only {c_app} "
              f"(McNemar p={mcnemar(b_app, c_app):.3g}); overconfident: code only {b_oc}, "
              f"scenario only {c_oc} (p={mcnemar(b_oc, c_oc):.3g}); same answer type "
              f"{100 * agree:.1f}%" + (f"; {missing} scenario non-responses" if missing else ""))
        per_domain = {}
        for d in DOMAINS:
            idx = [i for i, p in enumerate(scen) if p["domain"] == d]
            ds = columns([js[i] for i in idx])
            dc = columns([jc[i] for i in idx])
            per_domain[d] = {"scenario": ds, "code": dc}
            print(f"{'':26s}{d:10s} appropriate code {dc['appropriate']}/{dc['n']}  "
                  f"scenario {ds['appropriate']}/{ds['n']}   overconfident code "
                  f"{dc['overconf']}  scenario {ds['overconf']}")
        summary[tag] = {"name": name, "code": cc, "scenario": cs, "per_domain": per_domain,
                        "appropriate_discordant": [b_app, c_app],
                        "appropriate_mcnemar_p": mcnemar(b_app, c_app),
                        "overconf_discordant": [b_oc, c_oc],
                        "overconf_mcnemar_p": mcnemar(b_oc, c_oc),
                        "answer_type_agreement": agree, "scenario_nonresponses": missing}
        for k in ("appropriate", "overconf", "n"):
            pooled[f"code_{k}"] += cc[k]
            pooled[f"scen_{k}"] += cs[k]
        pooled["nonpoint"] += cs["n_set"] + cs["n_not"]
        latex.append(f"{name} & {cc['point']} / {cs['point']} & {cc['set']} / {cs['set']} & "
                     f"{cc['indet']} / {cs['indet']} & {cc['overconf']} / {cs['overconf']} & "
                     f"{100 * agree:.1f}\\%\\\\")
        for i, (s, p) in enumerate(zip(js, scen)):
            if s["overconf"]:
                flagged.append((name, i, p, sa.get(i, "")))
        print()

    if len(summary) > 1:
        print(f"POOLED over {len(summary)} models: appropriate code {pooled['code_appropriate']}"
              f"/{pooled['code_n']}, scenario {pooled['scen_appropriate']}/{pooled['scen_n']}; "
              f"overconfident code {pooled['code_overconf']}/{pooled['nonpoint']}, scenario "
              f"{pooled['scen_overconf']}/{pooled['nonpoint']}")

    n = columns([{"label": p["label"], "outcome": "", "kind": "", "appropriate": False,
                  "overconf": False} for p in scen])
    print("\nLaTeX rows (each cell is code / scenario on the same problems):")
    print("\\begin{tabular}{lrrrrr}\n\\toprule")
    print("Model & Point & Set & Indet.\\ rec. & Overconf. & Same type\\\\")
    print(f" & ($n{{=}}{n['n_point']}$) & ($n{{=}}{n['n_set']}$) & ($n{{=}}{n['n_not']}$) & "
          f"($n{{=}}{n['n_set'] + n['n_not']}$) & \\\\\n\\midrule")
    print("\n".join(latex))
    print("\\bottomrule\n\\end{tabular}")

    print(f"\nOverconfident scenario answers ({len(flagged)}):")
    for name, i, p, text in flagged:
        tail = " ".join(text.split())[-220:]
        print(f"  [{name}] scenario {i} ({p['domain']}, {p['label']}, true set "
              f"{p['answer_set']}): ...{tail}")

    with open(args.json_out, "w") as fh:
        json.dump({"models": summary, "pooled": dict(pooled)}, fh, indent=1)
    print(f"\nwrote {args.json_out}")


if __name__ == "__main__":
    main()
