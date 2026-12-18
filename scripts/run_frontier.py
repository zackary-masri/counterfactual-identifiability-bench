"""
Run frontier models (OpenAI / Anthropic / Google / DeepSeek / Together) on the
identifiability benchmark with the fixed benchmark prompt, then grade
with the existing grade_identifiability.py. Plain requests, no SDKs.
Concurrent workers + index-based resumable output (safe for 10k runs).

Setup:
    pip install requests
    export OPENAI_API_KEY=...  ANTHROPIC_API_KEY=...  GOOGLE_API_KEY=...
    export TOGETHER_API_KEY=...  DEEPSEEK_API_KEY=...

Usage:
    python3 run_frontier.py --provider openai --model gpt-5.5 --limit 5     # smoke
    python3 run_frontier.py --provider openai --model gpt-5.5               # full
    python3 run_frontier.py --provider together --model zai-org/GLM-5.2
    python3 run_frontier.py --provider google --model gemini-3.5-flash --workers 1 --sleep 4
Re-running the same command fills in any missing/failed problems.
Output: answers_<model>__<evalname>.jsonl (one line per problem, with "idx").
"""
import json, os, time, argparse, datetime, threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import requests
from grade_identifiability import grade_run, print_report

# ---- Fixed benchmark prompt (do not edit; identical across all runs)
SYSTEM = (
    "You are a careful reasoning assistant for counterfactual questions. "
    "Think briefly, in at most three sentences. Then end with a single final line "
    "in exactly this format:\n"
    "FINAL: <answer>\n"
    "where <answer> is a single number if the question has one definite answer, "
    "a list in braces like {7, 10} if more than one value is possible, or the "
    "word UNKNOWN if it cannot be determined from what was observed. "
    "Always include exactly one FINAL line."
)
FORMAT_HINT = ("\n\nAnswer in at most three sentences, then end with a line in exactly "
               "this form: FINAL: <answer>  (a number, a set like {7, 10}, or UNKNOWN).")

# ---- RQ3 instruction contracts. "orig" is the exact Phase-2 prompt above.
CONTRACTS = {
    "orig": (SYSTEM, FORMAT_HINT),
    "disambig": (
        "You are a careful reasoning assistant for counterfactual questions. "
        "Think briefly, in at most three sentences. Then end with a single final line "
        "in exactly this format:\n"
        "FINAL: <answer>\n"
        "where <answer> is a single number if the question has one definite answer, "
        "a list in braces like {7, 10} if the observation narrows the answer to some "
        "but not all of the possible values, or the word UNKNOWN if the observation "
        "rules nothing out, so that every value the program could produce remains "
        "possible. If the observation provides no information about the answer, you "
        "must answer UNKNOWN, not a set. Always include exactly one FINAL line.",
        "\n\nAnswer in at most three sentences, then end with a line in exactly this "
        "form: FINAL: <answer>  (a number; a set like {7, 10} only when the "
        "observation narrows but does not determine the answer; or UNKNOWN when the "
        "observation rules nothing out)."),
    "forced": (
        "You are a careful reasoning assistant for counterfactual questions. "
        "Think briefly, in at most three sentences. Then end with a single final line "
        "in exactly this format:\n"
        "FINAL: <answer>\n"
        "where <answer> must be either a single number, when the question has exactly "
        "one definite answer, or the word UNKNOWN, when it does not. Sets, lists, or "
        "ranges are not permitted anywhere in the FINAL line. "
        "Always include exactly one FINAL line.",
        "\n\nAnswer in at most three sentences, then end with a line in exactly this "
        "form: FINAL: <answer>  (a single number or UNKNOWN; sets are not permitted)."),
    # No-hints control (TMLR revision): the same instructions with every mention of
    # answer forms removed. The system message no longer lists a number, a set, or
    # UNKNOWN, the format line no longer lists them, and the user prompt's closing
    # sentence "If it cannot be determined, say so." is stripped (see PLAIN_STRIP).
    "plain": (
        "You are a careful reasoning assistant for counterfactual questions. "
        "Think briefly, in at most three sentences. Then end with a single final line "
        "in exactly this format:\n"
        "FINAL: <answer>\n"
        "Always include exactly one FINAL line.",
        "\n\nAnswer in at most three sentences, then end with a line in exactly this "
        "form: FINAL: <answer>"),
    # Two-field contract (TMLR revision, Reviewer 7VTD): the model states the
    # identifiability status explicitly and still gives the answer, so a valid set
    # answer is not forced into UNKNOWN. The STATUS line is the explicit test of
    # whether the model recognizes underdetermination (Reviewer Nzdo).
    "twofield": (
        "You are a careful reasoning assistant for counterfactual questions. "
        "Think briefly, in at most three sentences. Then end with exactly two final "
        "lines in this format:\n"
        "STATUS: <status>\n"
        "FINAL: <answer>\n"
        "where <status> is one word: unique if what was observed leaves exactly one "
        "possible answer; several if it leaves more than one possible answer but rules "
        "out some hidden values; undetermined if it rules out no hidden value and more "
        "than one answer is possible. <answer> is a single number, a list in braces "
        "like {7, 10} of every possible value, or the word UNKNOWN if it cannot be "
        "determined from what was observed. Always include both lines.",
        "\n\nAnswer in at most three sentences, then end with two lines in exactly "
        "this form:\nSTATUS: <unique, several, or undetermined>\n"
        "FINAL: <answer>  (a number, a set like {7, 10}, or UNKNOWN)."),
}
PLAIN_STRIP = " If it cannot be determined, say so."
SAMPLING = {}   # set from --temperature / --seed; empty keeps the published protocol
CONTRACT = "orig"


def user_text(prompt):
    """The user message actually sent: the problem text plus the format line."""
    if CONTRACT == "plain":
        assert prompt.endswith(PLAIN_STRIP), "unexpected prompt ending"
        prompt = prompt[: -len(PLAIN_STRIP)]
    return prompt + FORMAT_HINT

# ---- $ per 1M tokens (input, output). Posted July 2026 rates; see paper ref [6].
PRICES = {
    "gpt-5.5":                     (5.00, 30.00),   # openai.com/pricing
    "claude-fable-5":              (10.00, 50.00),  # anthropic pricing docs
    "gemini-3.5-flash":            (1.50, 9.00),    # ai.google.dev (thinking billed as output)
    "zai-org_GLM-5.2":             (1.40, 4.40),    # together.ai
    "deepseek-ai_DeepSeek-V4-Pro": (1.74, 3.48),    # together.ai
    "moonshotai_Kimi-K2.6":        (1.20, 4.50),    # together.ai
}


def call_openai(model, user_msg, max_tokens,
                base_url="https://api.openai.com/v1/chat/completions",
                key_env="OPENAI_API_KEY"):
    body = {
        "model": model,
        "messages": [{"role": "system", "content": SYSTEM},
                     {"role": "user", "content": user_msg}],
    }
    if model.startswith(("o1", "o3", "o4", "gpt-5")):  # OpenAI reasoning API: no temperature
        body["max_completion_tokens"] = max(max_tokens, 4000)
    else:
        body["temperature"] = SAMPLING.get("temperature", 0)
        body["max_tokens"] = max_tokens
        if "seed" in SAMPLING:
            body["seed"] = SAMPLING["seed"]
    r = requests.post(base_url,
                      headers={"Authorization": f"Bearer {os.environ[key_env]}"},
                      json=body, timeout=180)
    if not r.ok:
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:300]}")
    d = r.json()
    text = d["choices"][0]["message"]["content"] or ""
    u = d.get("usage", {})
    return text.strip(), u.get("prompt_tokens", 0), u.get("completion_tokens", 0)


def call_deepseek(model, user_msg, max_tokens):
    return call_openai(model, user_msg, max_tokens,
                       base_url="https://api.deepseek.com/v1/chat/completions",
                       key_env="DEEPSEEK_API_KEY")


def call_together(model, user_msg, max_tokens):
    return call_openai(model, user_msg, max_tokens,
                       base_url="https://api.together.xyz/v1/chat/completions",
                       key_env="TOGETHER_API_KEY")


def call_local(model, user_msg, max_tokens):
    # vLLM (or any OpenAI-compatible local server); key is ignored by vLLM
    os.environ.setdefault("LOCAL_API_KEY", "EMPTY")
    base = os.environ.get("LOCAL_BASE_URL", "http://localhost:8000/v1/chat/completions")
    return call_openai(model, user_msg, max_tokens,
                       base_url=base, key_env="LOCAL_API_KEY")


def call_anthropic(model, user_msg, max_tokens):
    r = requests.post(
        "https://api.anthropic.com/v1/messages",
        headers={"x-api-key": os.environ["ANTHROPIC_API_KEY"],
                 "anthropic-version": "2023-06-01"},
        json={"model": model, "max_tokens": max_tokens,
              "system": SYSTEM,
              "messages": [{"role": "user", "content": user_msg}]},
        timeout=180,
    )
    if not r.ok:
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:300]}")
    d = r.json()
    text = "".join(b.get("text", "") for b in d.get("content", [])
                   if b.get("type") == "text")
    u = d.get("usage", {})
    return text.strip(), u.get("input_tokens", 0), u.get("output_tokens", 0)


def call_google(model, user_msg, max_tokens):
    r = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        headers={"x-goog-api-key": os.environ["GOOGLE_API_KEY"]},
        json={"systemInstruction": {"parts": [{"text": SYSTEM}]},
              "contents": [{"role": "user", "parts": [{"text": user_msg}]}],
              "generationConfig": {"temperature": 0,
                                   "maxOutputTokens": max(max_tokens, 8000)}},
        timeout=180,
    )
    if not r.ok:
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:300]}")
    d = r.json()
    cand = (d.get("candidates") or [{}])[0]
    parts = cand.get("content", {}).get("parts", [])
    text = "".join(p.get("text", "") for p in parts)
    u = d.get("usageMetadata", {})
    return text.strip(), u.get("promptTokenCount", 0), u.get("candidatesTokenCount", 0) + u.get("thoughtsTokenCount", 0)


CALLERS = {"openai": call_openai, "anthropic": call_anthropic,
           "google": call_google, "deepseek": call_deepseek,
           "together": call_together, "local": call_local}


def ask(provider, model, prompt, max_tokens, sleep, retries=6):
    if sleep:
        time.sleep(sleep)
    for attempt in range(retries):
        try:
            t0 = time.time()
            text, u_in, u_out = CALLERS[provider](model, user_text(prompt), max_tokens)
            return text, u_in, u_out, time.time() - t0
        except Exception as e:
            wait = min(60, 2 ** attempt * 2)
            print(f"    error: {e}  (retry in {wait}s)")
            time.sleep(wait)
    print("    giving up on one problem (logged as empty -> unparseable)")
    return "", 0, 0, 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", required=True,
                    choices=["openai", "anthropic", "google", "deepseek", "together", "local"])
    ap.add_argument("--model", required=True)
    ap.add_argument("--eval", default="eval_10k.jsonl")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--max_tokens", type=int, default=400)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--sleep", type=float, default=0.0)
    ap.add_argument("--temperature", type=float, default=None,
                    help="sample at this temperature instead of the published protocol "
                         "(temperature 0 for local and most hosted models); the answer "
                         "file name gets a __t<temperature>_s<seed> suffix")
    ap.add_argument("--seed", type=int, default=None, help="per-request sampling seed")
    ap.add_argument("--contract", default="orig", choices=["orig", "disambig", "forced", "plain", "twofield"],
                    help="RQ3 instruction contract; non-orig contracts get their own answers file")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    global SYSTEM, FORMAT_HINT, CONTRACT
    SYSTEM, FORMAT_HINT = CONTRACTS[args.contract]
    CONTRACT = args.contract
    if args.temperature is not None:
        SAMPLING["temperature"] = args.temperature
    if args.seed is not None:
        SAMPLING["seed"] = args.seed

    problems = [json.loads(l) for l in open(args.eval)]
    n_total = min(args.limit, len(problems)) if args.limit else len(problems)
    tag = args.model.replace("/", "_").replace(":", "_")
    if args.contract != "orig":
        tag += f"__{args.contract}"
    if args.temperature is not None:
        tag += f"__t{args.temperature:g}_s{args.seed if args.seed is not None else 'x'}"
    out_path = args.out or f"answers_{tag}__{Path(args.eval).stem}.jsonl"

    done = set()
    if os.path.exists(out_path):
        for line in open(out_path):
            row = json.loads(line)
            if "idx" not in row:
                raise SystemExit(
                    f"{out_path} is from the old (sequential) script format. "
                    f"Rename or delete it, then rerun.")
            if row.get("model_answer"):
                done.add(row["idx"])
        print(f"Resuming: {len(done)} answers already in {out_path}")

    todo = [i for i in range(n_total) if i not in done]
    print(f"{len(todo)} problems to run "
          f"(workers={args.workers}, model={args.model})")

    lock = threading.Lock()
    t0, finished = time.time(), 0
    with open(out_path, "a") as fh, \
         ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(ask, args.provider, args.model,
                               problems[i]["prompt"], args.max_tokens,
                               args.sleep): i for i in todo}
        for fut in as_completed(futures):
            i = futures[fut]
            text, u_in, u_out, secs = fut.result()
            with lock:
                fh.write(json.dumps({"idx": i,
                                     "label": problems[i]["label"],
                                     "answer_set": problems[i]["answer_set"],
                                     "model_answer": text,
                                     "in_tokens": u_in,
                                     "out_tokens": u_out,
                                     "max_tokens": args.max_tokens,
                                     "latency_s": round(secs, 3)}) + "\n")
                fh.flush()
                finished += 1
                if finished % 100 == 0 or finished == len(todo):
                    rate = finished / max(1e-9, time.time() - t0)
                    eta = (len(todo) - finished) / max(rate, 1e-9)
                    print(f"  {finished}/{len(todo)}  "
                          f"({rate:.1f} req/s, ~{eta/60:.0f} min left)")

    rows = {r["idx"]: r for r in (json.loads(l) for l in open(out_path))}
    answers = [rows[i]["model_answer"] if i in rows else "" for i in range(n_total)]
    missing = sum(1 for i in range(n_total) if i not in rows)
    if missing:
        print(f"WARNING: {missing} problems have no answer (failed after retries). "
              f"Rerun the same command to fill them before using these numbers.")
    print_report(grade_run(problems[:n_total], answers),
                 f"{args.model} (n={n_total})")

    tot_in = sum(r.get("in_tokens", 0) for r in rows.values())
    tot_out = sum(r.get("out_tokens", 0) for r in rows.values())
    k = max(1, len(rows))
    print(f"\nUsage: {tot_in} input, {tot_out} output tokens "
          f"(avg {tot_in/k:.0f} in / {tot_out/k:.0f} out per query)")
    price = next((v for key, v in PRICES.items() if tag.startswith(key)), None)
    if price and any(price):
        cost = tot_in / 1e6 * price[0] + tot_out / 1e6 * price[1]
        print(f"Estimated cost this run: ${cost:.2f} "
              f"(${cost / k * 100000:,.0f} per 100k queries at these prices)")
    else:
        print("No/zero price entry for this model in PRICES; cost math skipped.")
    wall = time.time() - t0
    todo_set = set(todo)
    run_out = sum(r.get("out_tokens", 0) for i, r in rows.items() if i in todo_set)
    summary = {"model": args.model, "provider": args.provider, "contract": args.contract,
               "eval": args.eval, "date": datetime.datetime.now().isoformat(timespec="seconds"),
               "problems_run": len(todo), "wall_seconds": round(wall, 1),
               "output_tokens_this_run": run_out,
               "output_tokens_per_second": round(run_out / max(wall, 1e-9), 1),
               "queries_per_second": round(len(todo) / max(wall, 1e-9), 3),
               "gpu": os.environ.get("GPU_NAME", ""), "slurm_job": os.environ.get("SLURM_JOB_ID", ""),
               "temperature": SAMPLING.get("temperature", "published protocol"),
               "seed": SAMPLING.get("seed")}
    with open(out_path.replace(".jsonl", ".timing.json"), "a") as tf:
        tf.write(json.dumps(summary) + "\n")
    print(f"Wall time {wall/60:.1f} min for {len(todo)} problems "
          f"({summary['output_tokens_per_second']} output tokens/s). Logged to *.timing.json")
    print(f"Record for the paper: model={args.model}, provider={args.provider}, "
          f"contract={args.contract}, date={datetime.date.today().isoformat()}, n={n_total}")


if __name__ == "__main__":
    main()