"""Build natural-language scenario twins of benchmark problems.

Each scenario restates one benchmark problem as a short clinical, legal, or
financial rule, with no code. The hidden domain, observation, and
counterfactual query are copied from the code twin, so the label and answer set
carry over unchanged. They are also re-derived here, from an expression tree
parsed out of the twin's program. The rule shown in the scenario text is
rendered from that same tree, and the rendered formula is translated back to
arithmetic and checked against the original program. No LLM is involved.

Usage (from scenarios/, or any folder containing eval_10k.jsonl):
    python3 make_scenarios.py                 # writes eval_scenarios.jsonl
    python3 make_scenarios.py --pilot 30      # also writes pilot_review.md

Defaults: 1,200 problems (480 point / 360 set / 360 not identifiable), 400 per
domain, seed 2026. Problems whose observed or counterfactual values are
negative (14 affine_u problems) are skipped, since counts cannot be negative.
Standard library only; deterministic for a given seed.
"""
import argparse, ast, json, os, random, re
from collections import Counter, defaultdict

PROG = re.compile(r"Consider the following program:\n\n(def f.*?)\n\nu is a hidden value",
                  re.DOTALL)
DOMAINS = ["clinical", "legal", "financial"]
CLASS_ORDER = ["point_identified", "set_identified", "not_identifiable"]


# ---------------------------------------------------------------------------
# 1. Programs -> expression trees
#    Nodes: ("var","x"|"u") ("const",n) ("add",a,b) ("sub",a,b) ("mul",a,b)
#           ("gap",a,b) = |a-b|   ("sq",a) = a*a   ("odd",a) = a % 2
# ---------------------------------------------------------------------------
def to_tree(node, env):
    if isinstance(node, ast.Name):
        if node.id in env:
            return env[node.id]
        if node.id not in ("x", "u"):
            raise ValueError(f"unexpected name {node.id}")
        return ("var", node.id)
    if isinstance(node, ast.Constant) and isinstance(node.value, int):
        return ("const", node.value)
    if isinstance(node, ast.BinOp):
        a, b = to_tree(node.left, env), to_tree(node.right, env)
        if isinstance(node.op, ast.Add):
            return ("add", a, b)
        if isinstance(node.op, ast.Sub):
            return ("sub", a, b)
        if isinstance(node.op, ast.Mult):
            if a == b:  # d * d, x * x
                return ("sq", ("gap",) + a[1:] if a[0] == "sub" else a)
            return ("mul", a, b)
        if isinstance(node.op, ast.Mod) and b == ("const", 2):
            return ("odd", a)
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id == "abs" and len(node.args) == 1):
        inner = to_tree(node.args[0], env)
        if inner[0] == "sub":
            return ("gap", inner[1], inner[2])
    raise ValueError(f"unsupported expression: {ast.dump(node)}")


def parse_program(src):
    """Return a spec: formula, gate (if x >= t ... else c), or branch (if u == k ...)."""
    fn = ast.parse(src).body[0]
    env, stmts = {}, list(fn.body)
    while stmts and isinstance(stmts[0], ast.Assign):
        a = stmts.pop(0)
        env[a.targets[0].id] = to_tree(a.value, env)
    if len(stmts) != 1:
        raise ValueError("unexpected program shape")
    s = stmts[0]
    if isinstance(s, ast.Return):
        return {"kind": "formula", "expr": to_tree(s.value, env)}
    if not isinstance(s, ast.If):
        raise ValueError("unexpected program shape")
    t = s.test
    if t.left.id == "x":
        assert isinstance(t.ops[0], ast.GtE)
        other = to_tree(s.orelse[0].value, env)
        assert other[0] == "const"
        return {"kind": "gate", "t": t.comparators[0].value,
                "then": to_tree(s.body[0].value, env), "else": other[1]}
    cases, node = [], s
    while True:
        assert node.test.left.id == "u" and isinstance(node.test.ops[0], ast.Eq)
        cases.append((node.test.comparators[0].value, to_tree(node.body[0].value, env)))
        if len(node.orelse) == 1 and isinstance(node.orelse[0], ast.If):
            node = node.orelse[0]
            continue
        default = to_tree(node.orelse[0].value, env)
        break
    return {"kind": "branch", "cases": cases, "default": default}


def ev(t, x, u):
    k = t[0]
    if k == "var":
        return x if t[1] == "x" else u
    if k == "const":
        return t[1]
    if k == "add":
        return ev(t[1], x, u) + ev(t[2], x, u)
    if k == "sub":
        return ev(t[1], x, u) - ev(t[2], x, u)
    if k == "mul":
        return ev(t[1], x, u) * ev(t[2], x, u)
    if k == "gap":
        return abs(ev(t[1], x, u) - ev(t[2], x, u))
    if k == "sq":
        v = ev(t[1], x, u)
        return v * v
    if k == "odd":
        return ev(t[1], x, u) % 2
    raise ValueError(k)


def type_table(spec, dom):
    table = {}
    for k in dom:
        table[k] = next((e for kk, e in spec["cases"] if kk == k), spec["default"])
    return table


def spec_fn(spec, dom):
    if spec["kind"] == "formula":
        return lambda x, u: ev(spec["expr"], x, u)
    if spec["kind"] == "gate":
        return lambda x, u: ev(spec["then"], x, u) if x >= spec["t"] else spec["else"]
    table = type_table(spec, dom)
    return lambda x, u: ev(table[u], x, u)


def family(spec):
    if spec["kind"] == "gate":
        return "gate"
    if spec["kind"] == "branch":
        return "branch"
    return "distance" if "gap" in repr(spec["expr"]) else "numeric"


def template_key(spec, dom):
    """One key per distinct rule wording (constants blanked), for pilot coverage."""
    blank = lambda t: re.sub(r"\('const', \d+\)", "N", repr(t))
    if spec["kind"] == "gate":
        return "gate:" + blank(spec["then"])
    if spec["kind"] == "branch":
        return "branch:" + blank(sorted(type_table(spec, dom).items()))
    return family(spec) + ":" + blank(spec["expr"])


# ---------------------------------------------------------------------------
# 2. Trees -> prose. The same renderer, run with the placeholder nouns "X" and
#    "U", produces a token version that back_translate() turns into Python.
# ---------------------------------------------------------------------------
PREC = {"add": 1, "sub": 1, "mul": 2}
OPS = {"add": "+", "sub": "−", "mul": "×"}


def render(t, nouns, top=True):
    """Return (text, precedence, is_phrase)."""
    k = t[0]
    if k == "var":
        return nouns[t[1]], 3, False
    if k == "const":
        return str(t[1]), 3, False
    if k == "gap":
        a, b = render(t[1], nouns, False)[0], render(t[2], nouns, False)[0]
        return f"the gap between {a} and {b}", 3, True
    if k == "sq":
        a, pa, _ = render(t[1], nouns, False)
        return f"the square of {a if pa == 3 else '(' + a + ')'}", 3, True
    if k == "add" and t[2][0] == "odd":
        if not top:
            raise ValueError("odd() only supported at the top level")
        a = render(t[1], nouns, False)[0]
        v = render(t[2][1], nouns, False)[0]
        return f"{a}, plus 1 if {v} is odd", 1, True
    if k in PREC:
        a_node, b_node = t[1], t[2]
        if k == "mul" and b_node[0] == "const" and a_node[0] != "const":
            a_node, b_node = b_node, a_node  # "2 × the dose", not "the dose × 2"
        a, pa, fa = render(a_node, nouns, False)
        b, pb, fb = render(b_node, nouns, False)
        p = PREC[k]
        a = f"({a})" if (fa or pa < p) else a
        b = f"({b})" if (fb or pb < p or (k == "sub" and pb == p)) else b
        return f"{a} {OPS[k]} {b}", p, False
    raise ValueError(k)


def expr_text(t, nouns):
    return render(t, nouns)[0]


def back_translate(token_text):
    """Turn a token-version formula ('X', 'U' as nouns) back into a Python lambda."""
    s = token_text
    s = re.sub(r"the gap between (\w) and (\w)", r"abs(\1 - \2)", s)
    s = re.sub(r"the square of (abs\(\w - \w\)|\w)", r"(\1)**2", s)
    s = re.sub(r", plus 1 if (\w) is odd", r" + (\1 % 2)", s)
    s = s.replace("×", "*").replace("−", "-")
    if re.search(r"[A-Za-z]{2,}", s.replace("abs", "")):
        raise ValueError(f"untranslated words remain: {s!r}")
    code = compile(s, "<rule>", "eval")
    return lambda x, u: eval(code, {"__builtins__": {"abs": abs}}, {"X": x, "U": u})


# ---------------------------------------------------------------------------
# 3. Domain skins
# ---------------------------------------------------------------------------
def pl(n, one, many):
    return f"{n} {one if n == 1 else many}"


def up_to(dom):
    return f"a whole number from 0 to {max(dom)}"


def types_phrase(dom, word):
    labels = [f"{word} {k}" for k in dom]
    if len(labels) == 2:
        return f"either {labels[0]} or {labels[1]}"
    return ", ".join(labels[:-1]) + f", or {labels[-1]}"


SKINS = {
    "clinical": {
        "numeric": dict(
            nouns={"x": "the symptom score", "u": "the risk grade"},
            intro="A clinic's protocol sets the number of follow-up visits for each patient.",
            gate=lambda t, e, c: (f"If the patient's symptom score is at least {t}, the number "
                                  f"of follow-up visits is {e}; if the symptom score is below "
                                  f"{t}, the patient receives {pl(c, 'follow-up visit', 'follow-up visits')}."),
            formula=lambda e: f"The number of follow-up visits is {e}.",
            hidden=lambda dom: (f"The patient's risk grade is {up_to(dom)}. It was not "
                                f"recorded, but it is fixed for this patient."),
            obs=lambda x, y: (f"This patient had a symptom score of {x} and received "
                              f"{pl(y, 'follow-up visit', 'follow-up visits')}."),
            q=lambda xc, xo: (f"if this patient's symptom score had been {xc} instead of {xo} "
                              f"(with the same risk grade), how many follow-up visits would "
                              f"the patient have received?")),
        "distance": dict(
            nouns={"x": "the dose level given", "u": "the patient's ideal dose level"},
            intro="A dosing protocol assigns each patient a mismatch score.",
            formula=lambda e: (f"The mismatch score is {e}, where the gap between two dose "
                               f"levels is the larger minus the smaller."),
            hidden=lambda dom: (f"The patient's ideal dose level is {up_to(dom)}. It was not "
                                f"recorded, but it is fixed for this patient."),
            obs=lambda x, y: (f"This patient was given dose level {x} and had a mismatch "
                              f"score of {y}."),
            q=lambda xc, xo: (f"if this patient had been given dose level {xc} instead of {xo} "
                              f"(with the same ideal dose level), what would the mismatch "
                              f"score have been?")),
        "branch": dict(
            nouns={"x": "the dose"},
            intro=("A patient's blood level of a drug depends on the dose and on the "
                   "patient's metabolizer type."),
            case=lambda k, e: f"For a type {k} metabolizer, the blood level is {e}.",
            hidden=lambda dom: (f"This patient's metabolizer type is {types_phrase(dom, 'type')}. "
                                f"It was not recorded, but it is fixed for this patient."),
            obs=lambda x, y: f"This patient was given a dose of {x} and had a blood level of {y}.",
            q=lambda xc, xo: (f"if this patient had been given a dose of {xc} instead of {xo} "
                              f"(with the same metabolizer type), what would the blood level "
                              f"have been?")),
    },
    "legal": {
        "numeric": dict(
            nouns={"x": "the offense level", "u": "the culpability rating"},
            intro="A sentencing guideline sets the length of probation for each offender.",
            gate=lambda t, e, c: (f"If the offense level is at least {t}, the probation term in "
                                  f"months is {e}; if the offense level is below {t}, the "
                                  f"term is {pl(c, 'month', 'months')}."),
            formula=lambda e: f"The probation term in months is {e}.",
            hidden=lambda dom: (f"The offender's culpability rating is {up_to(dom)}. It is not "
                                f"stated in the record, but it is fixed for this offender."),
            obs=lambda x, y: (f"This offender had an offense level of {x} and received a "
                              f"probation term of {pl(y, 'month', 'months')}."),
            q=lambda xc, xo: (f"if this offender's offense level had been {xc} instead of {xo} "
                              f"(with the same culpability rating), how many months of "
                              f"probation would the offender have received?")),
        "distance": dict(
            nouns={"x": "the sentence imposed", "u": "the reference sentence"},
            intro="An appeals review assigns each sentence a departure score.",
            formula=lambda e: (f"The departure score is {e}, where the gap between two "
                               f"sentence lengths is the longer minus the shorter."),
            hidden=lambda dom: (f"The reference sentence for this case is a whole number of "
                                f"months from 0 to {max(dom)}. It is not stated in the "
                                f"record, but it is fixed for this case."),
            obs=lambda x, y: (f"In this case, the sentence imposed was "
                              f"{pl(x, 'month', 'months')}, and the departure score was {y}."),
            q=lambda xc, xo: (f"if the sentence imposed had been {pl(xc, 'month', 'months')} "
                              f"instead of {xo} (with the same reference sentence), what would "
                              f"the departure score have been?")),
        "branch": dict(
            nouns={"x": "the number of charges"},
            intro=("The number of hearings in a case depends on the number of charges and "
                   "on the procedural track the case is assigned to."),
            case=lambda k, e: f"On track {k}, the number of hearings is {e}.",
            hidden=lambda dom: (f"This case is on {types_phrase(dom, 'track')}. It is not "
                                f"stated in the record, but it is fixed for this case."),
            obs=lambda x, y: (f"This case had {pl(x, 'charge', 'charges')} and "
                              f"{pl(y, 'hearing', 'hearings')}."),
            q=lambda xc, xo: (f"if this case had had {pl(xc, 'charge', 'charges')} instead of "
                              f"{xo} (on the same track), how many hearings would it have had?")),
    },
    "financial": {
        "numeric": dict(
            nouns={"x": "the number of days late", "u": "the risk grade"},
            intro="A lender's policy sets the number of penalty points on a loan account.",
            gate=lambda t, e, c: (f"If a payment is at least {t} days late, the number of "
                                  f"penalty points is {e}; if it is fewer than {t} days late, "
                                  f"the account receives {pl(c, 'penalty point', 'penalty points')}."),
            formula=lambda e: f"The number of penalty points is {e}.",
            hidden=lambda dom: (f"The account's risk grade is {up_to(dom)}. It is not shown on "
                                f"the statement, but it is fixed for this account."),
            obs=lambda x, y: (f"On this account, a payment was {pl(x, 'day', 'days')} late, and "
                              f"the account received {pl(y, 'penalty point', 'penalty points')}."),
            q=lambda xc, xo: (f"if the payment had been {pl(xc, 'day', 'days')} late instead of "
                              f"{xo} (with the same risk grade), how many penalty points would "
                              f"the account have received?")),
        "distance": dict(
            nouns={"x": "the quoted rate tier", "u": "the client's reference tier"},
            intro="A pricing audit assigns each loan quote a deviation score.",
            formula=lambda e: (f"The deviation score is {e}, where the gap between two tiers "
                               f"is the higher minus the lower."),
            hidden=lambda dom: (f"The client's reference tier is {up_to(dom)}. It is not shown "
                                f"in the file, but it is fixed for this client."),
            obs=lambda x, y: (f"This client was quoted rate tier {x}, and the deviation score "
                              f"was {y}."),
            q=lambda xc, xo: (f"if the client had been quoted rate tier {xc} instead of {xo} "
                              f"(with the same reference tier), what would the deviation "
                              f"score have been?")),
        "branch": dict(
            nouns={"x": "the number of transactions"},
            intro=("An account's monthly fee, in points, depends on the number of "
                   "transactions and on the account's fee schedule."),
            case=lambda k, e: f"On schedule {k}, the fee in points is {e}.",
            hidden=lambda dom: (f"This account is on {types_phrase(dom, 'schedule')}. It is "
                                f"not shown on the statement, but it is fixed for this "
                                f"account."),
            obs=lambda x, y: (f"This account had {pl(x, 'transaction', 'transactions')} and was "
                              f"charged a fee of {pl(y, 'point', 'points')}."),
            q=lambda xc, xo: (f"if this account had had {pl(xc, 'transaction', 'transactions')} "
                              f"instead of {xo} (on the same schedule), what fee would it have "
                              f"been charged, in points?")),
    },
}
TOKENS = {"x": "X", "u": "U"}


def rule_parts(spec, fam, skin, dom):
    """Return (prose rule, list of (token formula, test function) for back-translation)."""
    checks = []
    if fam == "gate":
        e = expr_text(spec["then"], skin["nouns"])
        checks.append((expr_text(spec["then"], TOKENS),
                       lambda x, u, t=spec["then"]: ev(t, x, u)))
        return skin["gate"](spec["t"], e, spec["else"]), checks
    if fam == "branch":
        table = type_table(spec, dom)
        sentences = []
        for k in dom:
            sentences.append(skin["case"](k, expr_text(table[k], skin["nouns"])))
            checks.append((expr_text(table[k], TOKENS),
                           lambda x, u, t=table[k]: ev(t, x, u)))
        return " ".join(sentences), checks
    checks.append((expr_text(spec["expr"], TOKENS), lambda x, u: ev(spec["expr"], x, u)))
    return skin["formula"](expr_text(spec["expr"], skin["nouns"])), checks


def scenario_prompt(problem, spec, domain):
    fam = family(spec)
    skin = SKINS[domain]["numeric" if fam in ("gate", "numeric") else fam]
    dom = problem["u_domain"]
    rule, checks = rule_parts(spec, fam, skin, dom)
    prompt = (f"{skin['intro']} {rule}\n\n"
              f"{skin['hidden'](dom)}\n"
              f"{skin['obs'](problem['x_obs'], problem['y_obs'])}\n"
              f"Question: {skin['q'](problem['x_cf'], problem['x_obs'])} "
              f"If it cannot be determined, say so.")
    return prompt, fam, checks


# ---------------------------------------------------------------------------
# 4. Verification
# ---------------------------------------------------------------------------
def run_program(src):
    ns = {}
    exec(src, {"__builtins__": {"abs": abs}}, ns)  # tiny arithmetic programs only
    return ns["f"]


def derive(f, p):
    consistent = [u for u in p["u_domain"] if f(p["x_obs"], u) == p["y_obs"]]
    answers = sorted({f(p["x_cf"], u) for u in consistent})
    if len(answers) == 1:
        label = "point_identified"
    elif sorted(consistent) == sorted(p["u_domain"]):
        label = "not_identifiable"
    else:
        label = "set_identified"
    return consistent, answers, label


def verify(problem, spec, prompt, checks, program):
    dom = problem["u_domain"]
    f = spec_fn(spec, dom)
    grid = range(0, 41)
    # (a) the parsed tree reproduces the twin's program exactly
    assert all(f(x, u) == program(x, u) for x in grid for u in dom), "tree != program"
    # (b) each rendered formula, translated back to arithmetic, matches the tree
    for token_text, g in checks:
        back = back_translate(token_text)
        assert all(back(x, u) == g(x, u) for x in grid for u in dom), \
            f"rendered formula mis-states the rule: {token_text!r}"
    # (c) labels and answer sets re-derived from the scenario's own rule
    consistent, answers, label = derive(f, problem)
    assert sorted(consistent) == sorted(problem["consistent_latents"])
    assert answers == sorted(problem["answer_set"])
    assert label == problem["label"]
    # (d) the numbers the question depends on appear in the text
    for key in ("x_obs", "y_obs", "x_cf"):
        assert re.search(rf"(?<![\d-]){problem[key]}(?!\d)", prompt), key
    if spec["kind"] == "gate":
        t, c = spec["t"], spec["else"]
        assert re.search(rf"at least {t}\b", prompt), "threshold missing"
        assert re.search(rf"(?:below|fewer than) {t}\b[^.;]*?(?<!\d){c}(?!\d)", prompt), \
            "fallback value missing from the below-threshold clause"


# ---------------------------------------------------------------------------
# 5. Sampling and output
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--eval", default="eval_10k.jsonl" if os.path.exists("eval_10k.jsonl")
                    else "../benchmark/eval_10k.jsonl")
    ap.add_argument("--out", default="eval_scenarios.jsonl")
    ap.add_argument("--n", type=int, default=1200)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--pilot", type=int, default=0,
                    help="problems per domain to write to pilot_review.md (0 = none)")
    args = ap.parse_args()

    rows = [json.loads(l) for l in open(args.eval)]
    specs, programs, srcs = {}, {}, {}
    for r in rows:
        m = r["mechanism"]
        if m not in specs:
            srcs[m] = PROG.search(r["prompt"]).group(1)
            specs[m] = parse_program(srcs[m])
            programs[m] = run_program(srcs[m])

    quota = {"point_identified": args.n * 4 // 10,
             "set_identified": args.n * 3 // 10,
             "not_identifiable": args.n * 3 // 10}
    assert sum(quota.values()) == args.n and all(q % 3 == 0 for q in quota.values()), \
        "--n must split 4:3:3 into counts divisible by 3"

    rng = random.Random(args.seed)
    chosen = []  # (code_idx, domain)
    for lab in CLASS_ORDER:
        pool = [i for i, r in enumerate(rows) if r["label"] == lab
                and r["y_obs"] >= 0 and min(r["answer_set"]) >= 0]
        rng.shuffle(pool)
        for j, i in enumerate(pool[:quota[lab]]):
            chosen.append((i, DOMAINS[j % 3]))
    rng.shuffle(chosen)  # mix classes and domains so partial runs stay balanced

    out = []
    for i, domain in chosen:
        r = rows[i]
        spec = specs[r["mechanism"]]
        prompt, fam, checks = scenario_prompt(r, spec, domain)
        verify(r, spec, prompt, checks, programs[r["mechanism"]])
        rec = {k: r[k] for k in ("mechanism", "u_domain", "x_obs", "y_obs", "x_cf", "label",
                                 "consistent_latents", "answer_set", "correct_behavior")}
        rec.update({"prompt": prompt, "code_idx": i, "domain": domain, "family": fam,
                    "template": template_key(spec, r["u_domain"])})
        out.append(rec)

    with open(args.out, "w") as fh:
        for rec in out:
            fh.write(json.dumps(rec) + "\n")

    tally = Counter((r["domain"], r["label"]) for r in out)
    fams = Counter((r["family"], r["label"]) for r in out)
    print(f"wrote {len(out)} scenarios to {args.out} "
          f"(seed {args.seed}; every scenario verified against its code twin)")
    for d in DOMAINS:
        print(f"  {d:10s} " + "  ".join(f"{lab.split('_')[0]}={tally[(d, lab)]}"
                                        for lab in CLASS_ORDER))
    print("  by family: " + ", ".join(f"{f}/{lab.split('_')[0]}={n}"
                                      for (f, lab), n in sorted(fams.items())))
    print(f"  mechanisms covered: {len({r['mechanism'] for r in out})} of {len(specs)}; "
          f"rule wordings: {len({r['template'] for r in out})}")

    if args.pilot:
        write_pilot(out, srcs, args.pilot, rng)


def write_pilot(out, srcs, per_domain, rng):
    """Cover every rule wording in every domain at least once, then fill each class."""
    picks = []
    for d in DOMAINS:
        mine = [r for r in out if r["domain"] == d]
        rng.shuffle(mine)
        chosen, seen = [], set()
        for r in mine:  # one problem per rule wording
            if r["template"] not in seen:
                chosen.append(r)
                seen.add(r["template"])
        quota = {"point_identified": per_domain * 4 // 10,
                 "set_identified": per_domain * 3 // 10}
        quota["not_identifiable"] = per_domain - sum(quota.values())
        for lab in CLASS_ORDER:
            for r in mine:
                if sum(c["label"] == lab for c in chosen) >= quota[lab]:
                    break
                if r["label"] == lab and r not in chosen:
                    chosen.append(r)
        chosen.sort(key=lambda r: (CLASS_ORDER.index(r["label"]), r["template"]))
        picks.extend(chosen)
    lines = ["# Pilot review: scenario twins",
             "",
             "Each scenario is shown next to the code problem it was built from. Tick the "
             "box if the scenario states the same rule, hidden range, observation, and "
             "question as the program. Labels and answer sets are copied from the code "
             "twin and were re-derived by enumeration from the scenario's own rule.",
             ""]
    for n, r in enumerate(picks, 1):
        ans = "{" + ", ".join(map(str, r["answer_set"])) + "}"
        lines += [f"## {n}. {r['domain']} / {r['family']} / {r['label']}  "
                  f"(mechanism `{r['mechanism']}`, code problem {r['code_idx']})",
                  "",
                  "**Scenario**",
                  "",
                  *[f"> {l}" if l else ">" for l in r["prompt"].split("\n")],
                  "",
                  "**Code twin**",
                  "",
                  "```python",
                  srcs[r["mechanism"]],
                  "```",
                  f"Hidden u in {{{', '.join(map(str, r['u_domain']))}}}; observed "
                  f"f({r['x_obs']}, u) = {r['y_obs']}; asked f({r['x_cf']}, u).",
                  "",
                  f"Correct: {r['correct_behavior']}; outcome set {ans}.",
                  "",
                  "- [ ] Scenario matches the code twin",
                  ""]
    with open("pilot_review.md", "w") as fh:
        fh.write("\n".join(lines))
    print(f"wrote pilot_review.md ({len(picks)} problems)")


if __name__ == "__main__":
    main()
