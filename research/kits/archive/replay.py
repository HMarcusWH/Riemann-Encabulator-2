"""Recompute historical judgments and next-value sets with the standard library."""
from collections import Counter, defaultdict
from copy import deepcopy
import csv
from fractions import Fraction
import hashlib
import json
from math import prod
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import prefixes


def check(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def table(path):
    with (ROOT / path).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def sources():
    manifest = json.loads((HERE / "inputs.json").read_text(encoding="utf-8"))
    check(len(manifest) == 16, "archive input count")
    for path, digest in manifest.items():
        # Git may expand line endings on checkout.
        original = (ROOT / path).read_bytes().replace(b"\r\n", b"\n")
        check(hashlib.sha256(original).hexdigest() == digest, f"source changed: {path}")


def structure():
    rows = table("research/autonomous/cases.csv")
    orders = read("research/autonomous/order-results.json")
    key = lambda row: (row["bank"], row["id"])
    oracle = {key(o): o for o in orders}
    check(len(oracle) == len(rows) == len(orders) == 144 and
          set(oracle) == {key(r) for r in rows}, "query inventory")
    counts = defaultdict(Counter)
    for row in rows:
        bank, task = key(row)
        order = oracle[bank, task]
        equal = order["written"] == order["chronological"]
        compressed = int(row["rank"]) < int(row["n"])
        both = row["raw_answers_ok"] == "1"
        check(equal == order["equal"] and both == (bank != "control" or equal),
              "operator order mismatch")
        check(row["both_orders_ok"] == row["rank_ok"] == "1" and
              int(row["compressed"]) == compressed and
              int(row["strict_success"]) == (compressed and both), "rank or strict flag")
        counts[bank].update(total=1, eligible=compressed, strict=compressed and both)
    for bank, total, eligible, strict in [("control", 56, 46, 31), ("science", 16, 15, 15),
                                          ("confirm-control", 56, 46, 46),
                                          ("confirm-science", 16, 15, 15)]:
        check(counts[bank] == Counter(total=total, eligible=eligible, strict=strict), bank)
    print("Structure: 144 records, strict reductions 46/61 original and 61/61 confirmation")


def dot(a, b):
    return sum(x*y for x, y in zip(a, b, strict=True))


def polynomial(p, n):
    return sum(c*n**i for i, c in enumerate(p))


def convolution(a, b):
    c = [0] * (len(a)+len(b)-1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            c[i+j] += x*y
    return c


def failure(terms, candidate):
    taps = list(map(int, candidate["v"]))
    if candidate["form"] == "rec":
        check(2 <= len(taps) <= 33 and taps[-1], "invalid recurrence")
        for i in range(len(taps)-1, len(terms)):
            r = dot(taps, terms[i-len(taps)+1:i+1])
            if r:
                return [i, str(r)]
    else:
        d = len(taps)//2
        check(candidate["form"] == "ratio" and 1 <= d <= 4 and len(taps) == 2*d
              and taps[d] > 0 and min(taps[d:]) >= 0, "invalid ratio denominator")
        for i, (x, y) in enumerate(zip(terms, terms[1:])):
            r = x*polynomial(taps[:d], i)+y*polynomial(taps[d:], i)
            if r:
                return [i+1, str(r)]
    return None


def sequence(model, proposal):
    law = model["law"]
    terms = model["terms"]
    taps = list(map(int, proposal["v"]))
    if law["type"] == "matrix" and proposal["form"] == "rec":
        x, A, c = law["x"], law["A"], law["c"]
        length = len(A) + len(taps)-1
        check(len(x) == len(c) == len(A) > 0, "state dimensions")
        orbit = []
        for _ in range(max(length, len(terms))):
            orbit.append(dot(c, x))
            x = [dot(row, x) for row in A]
        check(orbit[:len(terms)] == terms and not failure(orbit, proposal), "model orbit")
        return {"rule": "Cayley-Hamilton", "orbit": list(map(str, orbit[:length]))}
    if law["type"] == "ratio" and proposal["form"] == "ratio":
        p, q = law["p"], law["q"]
        check(q[0] > 0 and min(q) >= 0, "source denominator")
        check(all(polynomial(p, i)*x == polynomial(q, i)*y
                  for i, (x, y) in enumerate(zip(terms, terms[1:]))), "source ratio")
        k = len(taps)//2
        a, b = convolution(taps[:k], q), convolution(taps[k:], p)
        check(all(x == -y for x, y in zip(a+[0]*len(b), b+[0]*len(a))), "ratio identity")
        return {"rule": "polynomial", "left": list(map(str, a)), "right": list(map(str, b))}
    return None


def ode(task, proposal):
    field = task["f"]
    n, den = len(field), int(proposal["den"])
    poly, deriv = Counter(), Counter()
    check(proposal["form"] == "poly" and den > 0, "polynomial normalization")
    for c, exp in proposal["terms"]:
        check(len(exp) == n and min(exp) >= 0 and sum(exp) <= 3, "polynomial degree")
        poly[tuple(exp)] += int(c)
    check(any(c and sum(exp) for exp, c in poly.items()), "constant polynomial")
    for exp, coeff in poly.items():
        for j, power in enumerate(exp):
            if power:
                for a, e in field[j]:
                    term = tuple(exp[h]+e[h]-(h == j) for h in range(n))
                    deriv[term] += coeff * power * a
    if task["goal"] == "separate":
        def evaluate(x):
            return sum(c*prod(t**k for t, k in zip(x, exp, strict=True))
                       for exp, c in poly.items())
        u, v = evaluate(task["u"]), evaluate(task["v"])
        check(not any(deriv.values()) and u != v, "integral or separation")
        return {"rule": "first-integral", "numerators": [str(u), str(v)]}
    check(task["goal"] == "decay" and all(sum(e) == 2 for e, c in poly.items() if c),
          "homogeneous quadratic required")
    check(all(sum(a for a, e in row if not any(e)) == 0 for row in field), "equilibrium")
    H = []
    for i in range(n):
        def power(j):
            return tuple(int(h == i)+int(h == j) for h in range(n))
        deriv[power(i)] += den
        H.append([(1+(i == j))*poly[power(j)] for j in range(n)])
    minors = [prefixes.det([row[:j] for row in H[:j]]) for j in range(1, n+1)]
    check(not any(deriv.values()) and min(minors) > 0, "decay or positive definiteness")
    return {"rule": "Lyapunov", "minors": list(map(str, minors))}


def judge(task, model, item):
    proposal = item["candidate"]
    proof = counterexample = None
    if proposal is not None:
        if task["kind"] == "ode":
            proof = ode(task, proposal)
        else:
            terms = model["terms"]
            check(len(terms) == 80 and task["train"] == terms[:32], "disclosed terms")
            counterexample = failure(terms, proposal)
            if not counterexample:
                proof = sequence(model, proposal)
    status = ("unresolved" if proposal is None else "falsified" if counterexample
              else "proved" if proof else "supported")
    check((status, proof, counterexample) == (item["status"], item["proof"], item["witness"]),
          f"judgment mismatch on {item['id']}/{item['arm']}")
    return status


def theorem_registry():
    base = "research/theorems/data/"
    tasks = {r["id"]: r for r in read(base+"public.json")}
    models = {r["id"]: r for r in read(base+"private.json")}
    check(tasks.keys() == models.keys() and len(tasks) == 71, "task IDs")
    scores, native, rules = Counter(), Counter(), Counter()
    for key, row in read(base+"registry.json").items():
        name, arm = row["id"], row["arm"]
        task, model = tasks[name], models[name]
        check(key == name+"/"+arm and row["kind"] == task["kind"], "task binding")
        result = judge(task, model, row)
        scores[result] += 1
        if arm == "native":
            native[result] += 1
        if result == "proved":
            rule = row["proof"]["rule"]
            rules[rule] += 1
            changed = deepcopy(row)
            field = next(field for field in changed["proof"] if field != "rule")
            changed["proof"][field][0] = str(int(changed["proof"][field][0])+1)
            try:
                judge(task, model, changed)
            except ValueError:
                continue
            raise ValueError(f"altered proof survived on {key}")
    check(scores == Counter(proved=270, falsified=39, supported=6, unresolved=69),
          "all-arm results")
    check(native == Counter(proved=50, falsified=6, supported=1, unresolved=14),
          "recursive results")
    check(rules == {"Cayley-Hamilton": 138, "polynomial": 35, "first-integral": 75,
                    "Lyapunov": 22}, "proof inventory")
    print("Theorems: 384 judgments, 270 proof mutations rejected, native 50/71")


def accumulation():
    base = "research/accumulation/analysis/"
    by_run = defaultdict(dict)
    for row in table(base+"decisions.csv"):
        run = by_run[row["run"]]
        check(row["id"] not in run, "repeated decision")
        run[row["id"]] = row
    transfers = Counter()
    for row in table(base+"transfers.csv"):
        check(by_run[row["run"]][row["id"]]["via"] == row["via"], "transfer route")
        if row["source_domain"] != row["target_domain"] and row["same_law"] == "False":
            transfers[row["run"]] += 1
    def wins(name, omit=None):
        return {i for i, row in by_run[name].items()
                if row["verified"] == "1" and row["family"] != omit}
    ref = wins("f00-A")
    main = table(base+"growth.csv")
    controls = table(base+"controls.csv")
    check(len(main) == 44 and len(controls) == 20, "comparison count")
    for row in main + controls:
        name = row["run"]
        now = wins(name)
        check(by_run[name].keys() == by_run["f00-A"].keys() and len(by_run[name]) == 50,
              "final-bank identity")
        check((len(now), len(now-ref), len(ref-now)) ==
              tuple(int(row[k]) for k in ("verified", "gains", "losses")), name)
        if "arm" in row:
            check(int(row["cross_domain"]) == transfers[name], "cross-domain tally")
    check([len(wins("f10-"+a)) for a in "ABCD"] == [29, 27, 34, 47], "G10")
    check(len(wins("BM")) == len(wins("wide")) == 50, "full baselines")
    check(len(wins("f10-C", "Late feedback")) == len(wins("f10-A", "Late feedback")) == 29,
          "family deletion")
    target = "4439d495135cd7110e23d0fb"
    check(target not in wins("f07-C") and target in wins("f08-C")
          and by_run["f08-C"][target]["via"] == "62d884a295c642a1", "support chain")
    print("Accumulation: 44 snapshots and 20 controls, G10 29/27/34/47, full solves 50/50")


def controls():
    base = "research/recurrence-benchmarks/controls/"
    for row in read(base+"sparse.json").values():
        v = row["taps"]
        a = [1, -1, 0]*3
        check(all(dot(v, a[i:i+len(v)]) == 0 for i in range(3)) and row["verified"]
              and row["terms"] == sum(map(bool, v)) and row["minimum_degree"] == (len(v) == 3),
              "degree and support")
    for case, methods in read(base+"corruption.json").items():
        values = [1]*32
        if case.startswith("first_changed"):
            values[0] = 2
        elif case == "last_changed":
            values[-1] = 2
        alternate = case.endswith("alternate_source")
        true_values = [1+int(alternate)] + [1]*31
        true_law = [0, -1, 1] if alternate else [-1, 1]
        for record in methods.values():
            v = record["taps"]
            fits = all(dot(v, w) == 0 for w in prefixes.windows(values, len(v))) if v else None
            check(fits == record["fits_all_windows"] and
                  record["verified"] == (v == true_law and values == true_values),
                  "sample fit and model acceptance")
    base = "qa/integration/filter/"
    for name, expected in [("tie", [1, 1]), ("positive", [7, 3]), ("negative", [4, 9])]:
        p = read(base+name+".json")
        check(p["signs"] == ["-1", "1"] and p["rows"] == p["columns"] == 2, "filter shape")
        it = iter(map(Fraction, p["rowMajor"]))
        rows = list(zip(it, it, strict=True))
        points = {-1, 1} | {-a/b for a, b in rows if b and abs(a) <= abs(b)}
        minima = [min(sum(max(0, s*(a+x*b)) for a, b in rows) for x in points)
                  for s in (-1, 1)]
        check(minima == expected, name)
    receipt = read(base+"receipts.json")
    jobs = len(receipt["backends"])*len(receipt["records"])
    check(jobs == 27 == receipt["established"] == receipt["changedGoalsRejected"]
          and receipt["corruptionsRejected"] == 2*jobs, "filter delivery counts")
    print("Controls: sparse law, 12 corruption cases and three exact filter optima")


if __name__ == "__main__":
    sources()
    structure()
    theorem_registry()
    accumulation()
    controls()
    prefixes.replay(read("research/recurrence-benchmarks/short/ambiguous.json"))
