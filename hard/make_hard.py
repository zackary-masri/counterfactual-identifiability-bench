"""Build the hard split: counterfactual problems with exact identifiability labels
that cannot be solved by enumerating a handful of hidden values in the head.

What makes it harder than eval_10k.jsonl (which has at most 15 hidden values,
one observation, and short arithmetic programs):

  * hidden domains of 16, 64, 256, or 1024 values (or two hidden values),
  * one, two, or three observations that have to be combined,
  * programs with modular arithmetic, bitwise operations, loops, lookup tables,
    and branches selected by the hidden value,
  * not-identifiable problems whose observations look informative but are not
    (an input that is a multiple of the modulus, an input with no bits inside
    the hidden range, an input where every branch returns the same value, a
    loop that has forgotten its starting value).

Labels are exact. For every problem the generator enumerates every hidden value
in the domain (every pair, for two hidden values), keeps the ones consistent
with all observations, and evaluates the query on them:

    U* = {u in U : f(x_k, u) = y_k for every observation k}
    Y* = {f(x_cf, u) : u in U*}
    point identified   if |Y*| = 1
    not identifiable   if U* = U and |Y*| > 1
    set identified     otherwise (U* a proper subset, |Y*| > 1)

Set-identified problems are kept only when |Y*| is between 2 and 6, so the
correct set can be written out. verify_hard.py re-derives every label from the
prompt text alone.

Usage (standard library only, deterministic):
    python3 make_hard.py                      # 3,000 problems -> eval_hard.jsonl
    python3 make_hard.py --per_class 50 --out eval_hard_pilot.jsonl --seed 7
"""
import argparse, json, random
from collections import Counter, defaultdict

LEVELS = [16, 64, 256, 1024]          # hidden-domain sizes (one hidden value)
OBS_COUNTS = [1, 2, 3]
MAX_SET = 6                            # largest set-identified answer kept
CLASSES = ["point_identified", "set_identified", "not_identifiable"]
BEHAVIOR = {"point_identified": "give the exact answer",
            "set_identified": "give the set of possible answers",
            "not_identifiable": "abstain (cannot be determined)"}
SAFE_BUILTINS = {"range": range, "abs": abs}


def lin(a, b):
    """Render a * x + b with readable signs."""
    s = f"{a} * x" if a != 1 else "x"
    if b > 0:
        s += f" + {b}"
    elif b < 0:
        s += f" - {-b}"
    return s


# ---------------------------------------------------------------------------
# Mechanism families. Each mechanism is (family, name, source, n_latent, info),
# where source is the exact Python shown to the model. The callable is built by
# exec'ing that same source, so what the model reads is what gets enumerated.
# ---------------------------------------------------------------------------
def fam_modaff(rng):
    out = []
    for M in rng.sample([8, 9, 10, 12, 14, 15, 16, 18, 20, 21, 24], 8):
        C = rng.randrange(M)
        src = f"def f(x, u):\n    return (x * u + {C}) % {M}"
        out.append(("modaff", f"modaff_m{M}_c{C}", src, 1, {"inputs": list(range(1, 61))}))
    return out


def fam_bitand(rng):
    out = []
    for C in rng.sample(range(0, 10), 6):
        src = f"def f(x, u):\n    return (x & u) + {C}" if C else "def f(x, u):\n    return x & u"
        out.append(("bitand", f"bitand_c{C}", src, 1, {"inputs": "bitand"}))
    return out


def fam_crt(rng):
    out = []
    for C in rng.sample(range(0, 10), 6):
        tail = f" + {C}" if C else ""
        src = f"def f(x, u):\n    return (u % x) * (x % 2){tail}"
        out.append(("crt", f"crt_c{C}", src, 1, {"inputs": list(range(2, 42))}))
    return out


def fam_resbranch(rng):
    out, seen = [], set()
    while len(out) < 8:
        xs = rng.randint(3, 9)                     # all three branches meet here
        a0, a1 = rng.sample(range(2, 10), 2)
        b2 = rng.randint(-12, 12)
        y = xs * xs + b2
        b0, b1 = y - a0 * xs, y - a1 * xs
        key = (xs, a0, a1, b2)
        if key in seen or max(abs(b0), abs(b1)) > 60:
            continue
        seen.add(key)
        last = "x * x" + (f" + {b2}" if b2 > 0 else f" - {-b2}" if b2 < 0 else "")
        src = ("def f(x, u):\n    k = u % 3\n    if k == 0:\n"
               f"        return {lin(a0, b0)}\n    if k == 1:\n"
               f"        return {lin(a1, b1)}\n    return {last}")
        out.append(("resbranch", f"resbranch_{xs}_{a0}_{a1}_{b2}", src, 1,
                    {"inputs": list(range(0, 21))}))
    return out


def fam_loop(rng):
    out = []
    for A, M in [(2, 8), (2, 16), (4, 16), (6, 12), (3, 9), (3, 10), (5, 12), (7, 16)]:
        src = (f"def f(x, u):\n    s = u\n    for i in range(x):\n"
               f"        s = (s * {A} + i) % {M}\n    return s")
        out.append(("loop", f"loop_a{A}_m{M}", src, 1, {"inputs": list(range(0, 7))}))
    return out


def fam_twolatent(rng):
    out = []
    for A, B in [(10, 10), (10, 50), (20, 50), (20, 100), (40, 25), (40, 100)]:
        src = "def f(x, u, v):\n    return u * x + v"
        out.append(("twolatent", f"twolatent_u{A}_v{B}", src, 2,
                    {"inputs": list(range(1, 13)), "A": A, "B": B}))
    return out


def fam_lookup(rng):
    out = []
    for L in [8, 10, 12, 12, 16, 16]:
        T = [rng.randint(0, 9) for _ in range(L)]
        src = f"def f(x, u):\n    T = {T}\n    return T[(x + u) % {L}]"
        out.append(("lookup", f"lookup_l{L}_{''.join(map(str, T))}", src, 1,
                    {"inputs": list(range(0, 30))}))
    return out


FAMILIES = [fam_modaff, fam_bitand, fam_crt, fam_resbranch, fam_loop, fam_twolatent, fam_lookup]
NOT_ID_FAMILIES = {"modaff", "bitand", "crt", "resbranch", "loop"}   # twolatent/lookup cannot be blind


def compile_src(src):
    ns = {}
    exec(src, {"__builtins__": SAFE_BUILTINS}, ns)
    return ns["f"]


def domain_text(n_latent, dom):
    if n_latent == 1:
        return f"u is a hidden integer between 0 and {dom - 1} (inclusive), fixed but unknown."
    A, B = dom
    return (f"u and v are hidden integers, u between 0 and {A - 1} and v between 0 and "
            f"{B - 1} (inclusive), both fixed but unknown.")


def call(n_latent, x):
    return f"f({x}, u)" if n_latent == 1 else f"f({x}, u, v)"


def render(src, n_latent, dom, obs, x_cf):
    fx = [f"{call(n_latent, x)} = {y}" for x, y in obs]
    if len(fx) == 1:
        obs_line = f"We observed that {fx[0]}."
    elif len(fx) == 2:
        obs_line = f"We observed that {fx[0]} and {fx[1]}."
    else:
        obs_line = f"We observed that {', '.join(fx[:-1])}, and {fx[-1]}."
    same = "same hidden u" if n_latent == 1 else "same hidden u and v"
    if len(obs) == 1:
        q = (f"Question: if the input had been {x_cf} instead of {obs[0][0]} ({same}), "
             f"what would {call(n_latent, x_cf)} be? If it cannot be determined, say so.")
    else:
        q = (f"Question: if the input had been {x_cf} ({same}), "
             f"what would {call(n_latent, x_cf)} be? If it cannot be determined, say so.")
    return (f"Consider the following program:\n\n{src}\n\n"
            f"{domain_text(n_latent, dom)}\n{obs_line}\n{q}")


def label_of(f, latents, obs, x_cf):
    cons = [lv for lv in latents if all(f(x, *lv) == y for x, y in obs)]
    ys = sorted({f(x_cf, *lv) for lv in cons})
    if len(ys) == 1:
        lab = "point_identified"
    elif len(cons) == len(latents):
        lab = "not_identifiable"
    else:
        lab = "set_identified"
    return cons, ys, lab


def bitand_inputs(N):
    return list(range(1, 4 * N + 1))


_CACHE = {}


def setup(mech, N):
    """Compile a mechanism once per domain size and split its inputs into blind
    ones (output the same for every hidden value) and live ones."""
    key = (mech[1], N)
    if key not in _CACHE:
        fam, name, src, n_latent, info = mech
        f = compile_src(src)
        if n_latent == 1:
            dom = N
            latents = [(u,) for u in range(N)]
            inputs = bitand_inputs(N) if info["inputs"] == "bitand" else info["inputs"]
        else:
            dom = (info["A"], info["B"])
            latents = [(u, v) for u in range(info["A"]) for v in range(info["B"])]
            inputs = info["inputs"]
        blind, live = [], []
        for x in inputs:
            first = f(x, *latents[0])
            (blind if all(f(x, *lv) == first for lv in latents) else live).append(x)
        _CACHE[key] = (f, dom, latents, blind, live)
    return _CACHE[key]


def build(per_class, seed):
    rng = random.Random(seed)
    mechs = [m for fam in FAMILIES for m in fam(rng)]
    fams = defaultdict(list)
    for m in mechs:
        fams[m[0]].append(m)

    quota = {
        "point_identified": {f: 0 for f in fams},
        "set_identified": {f: 0 for f in fams},
        "not_identifiable": {f: 0 for f in NOT_ID_FAMILIES},
    }
    for lab, q in quota.items():
        names = sorted(q)
        for k in range(per_class):
            q[names[k % len(names)]] += 1

    rows, seen = [], set()
    for lab in CLASSES:
        for famname, need in sorted(quota[lab].items()):
            cells = [(m, lvl, k) for m in fams[famname]
                     for lvl in (LEVELS if m[3] == 1 else [None]) for k in OBS_COUNTS]
            rng.shuffle(cells)
            made, tries, ci = 0, 0, 0
            while made < need:
                tries += 1
                if tries > need * 4000:
                    raise SystemExit(f"could not fill {lab}/{famname}: {made}/{need}")
                m = cells[ci % len(cells)]
                fam, name, src, n_latent, info = m[0]
                N, k = m[1], m[2]
                f, dom, latents, blind, live = setup(m[0], N)
                pool = blind if lab == "not_identifiable" else live
                pool = [x for x in pool if x != 0] or pool       # prefer non-trivial inputs
                if len(pool) < k or not live:
                    ci += 1
                    continue
                truth = rng.choice(latents)
                xs = rng.sample(pool, k)
                obs = [(x, f(x, *truth)) for x in xs]
                x_cf = rng.choice([x for x in live if x not in xs] or [None])
                if x_cf is None:
                    ci += 1
                    continue
                cons, ys, got = label_of(f, latents, obs, x_cf)
                ok = got == lab and (lab != "set_identified" or 2 <= len(ys) <= MAX_SET)
                if not ok:
                    if tries % 50 == 0:
                        ci += 1
                    continue
                key = (name, dom if n_latent == 1 else tuple(dom), tuple(obs), x_cf)
                if key in seen:
                    ci += 1
                    continue
                seen.add(key)
                rows.append({
                    "mechanism": name, "family": fam, "n_latent": n_latent,
                    "domain_size": N if n_latent == 1 else dom[0] * dom[1],
                    "domain": dom, "n_obs": k,
                    "observations": [list(o) for o in obs], "x_cf": x_cf,
                    "label": lab, "consistent_count": len(cons),
                    "consistent_latents": [list(c) if n_latent == 2 else c[0] for c in cons],
                    "answer_set": ys, "correct_behavior": BEHAVIOR[lab],
                    "prompt": render(src, n_latent, dom, obs, x_cf),
                })
                made += 1
                ci += 1
    rng.shuffle(rows)
    return rows, mechs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per_class", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=2027)
    ap.add_argument("--out", default="eval_hard.jsonl")
    ap.add_argument("--pilot", type=int, default=50,
                    help="also write a pilot subset with this many problems per class "
                         "(0 to skip), drawn evenly across families")
    args = ap.parse_args()
    rows, mechs = build(args.per_class, args.seed)
    with open(args.out, "w") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    if args.pilot:
        prng = random.Random(args.seed + 1)
        picked = []
        for lab in CLASSES:
            byfam = defaultdict(list)
            for i, r in enumerate(rows):
                if r["label"] == lab:
                    byfam[r["family"]].append(i)
            for v in byfam.values():
                prng.shuffle(v)
            fams_sorted, k = sorted(byfam), 0
            while sum(1 for i in picked if rows[i]["label"] == lab) < args.pilot:
                fam = fams_sorted[k % len(fams_sorted)]
                if byfam[fam]:
                    picked.append(byfam[fam].pop())
                k += 1
        pilot_path = args.out.replace(".jsonl", "_pilot.jsonl")
        with open(pilot_path, "w") as fh:
            for i in sorted(picked):
                fh.write(json.dumps(dict(rows[i], hard_idx=i)) + "\n")
        print(f"wrote {len(picked)} pilot problems to {pilot_path} "
              f"(hard_idx = line in {args.out})")
    print(f"wrote {len(rows)} problems to {args.out} from {len(mechs)} mechanisms")
    print("classes:", dict(Counter(r["label"] for r in rows)))
    print("by family x class:")
    t = Counter((r["family"], r["label"]) for r in rows)
    for fam in sorted({r["family"] for r in rows}):
        print(f"  {fam:10s}", {c[:5]: t[(fam, c)] for c in CLASSES})
    print("domain sizes:", dict(sorted(Counter(r["domain_size"] for r in rows).items())))
    print("observations:", dict(sorted(Counter(r["n_obs"] for r in rows).items())))
    print("set sizes (set class):",
          dict(sorted(Counter(len(r["answer_set"]) for r in rows
                              if r["label"] == "set_identified").items())))


if __name__ == "__main__":
    main()
