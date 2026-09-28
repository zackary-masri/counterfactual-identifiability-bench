"""Check whether a local model's July run was at temperature 0.

run_scenarios_local.sh reruns the first 100 code problems at temperature 0 for
Gemma 4 31B (a control that every record says ran at temperature 0) and for
GPT-OSS-20B, writing recheck_<model>.jsonl. This compares those answers with
the logged July answers. Greedy decoding reproduces most answers word for
word, while sampling at a default temperature almost never does.

Usage (from scenarios/):  python3 recheck_sampling.py --code_dir ../runs_main
"""
import argparse, glob, json, os, re


def load(path):
    ans = {}
    for line in open(path):
        r = json.loads(line)
        if r.get("model_answer"):
            ans[r["idx"]] = r["model_answer"]
    return ans


def final_line(text):
    f = re.findall(r"(?i)final\s*[:\-]\s*([^\n]+)", text)
    return f[-1].strip() if f else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--code_dir", default="../runs_main")
    args = ap.parse_args()
    rates = {}
    for f in sorted(glob.glob("recheck_*.jsonl")):
        tag = os.path.basename(f)[len("recheck_"):-len(".jsonl")]
        july = load(os.path.join(args.code_dir, f"answers_{tag}__eval_10k.jsonl"))
        now = load(f)
        common = sorted(set(now) & set(july))
        same_text = sum(now[i] == july[i] for i in common)
        same_final = sum(final_line(now[i]) == final_line(july[i]) for i in common)
        rates[tag] = same_text / max(1, len(common))
        print(f"{tag:28s} rechecked {len(common):3d}: identical answer text {same_text:3d}, "
              f"identical FINAL line {same_final:3d}")
    g, o = rates.get("google_gemma-4-31B-it"), rates.get("openai_gpt-oss-20b")
    if g is None or o is None:
        print("\nNeed recheck files for both Gemma and GPT-OSS to compare.")
    elif g < 0.3:
        print("\nInconclusive: the Gemma control does not reproduce either, so this pod "
              "differs from the July setup (e.g. vLLM version).")
    elif o >= 0.5 * g:
        print("\nGPT-OSS-20B reproduces about as well as the control: its July run was at "
              "temperature 0.")
    else:
        print("\nGPT-OSS-20B does not reproduce while the control does: its July run used "
              "sampling, not temperature 0.")


if __name__ == "__main__":
    main()
