"""Independent, producer-free checks for finite solver questions (issue #63).

This file is usable from a packed research case without MCP, Cargo or a native
binary. Source identity, verified conclusion and the caller's objective differ.
"""
from fractions import Fraction
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
CATALOGUE = HERE.parent / "companions/solver/data/catalogue.json"
ROUTES = json.loads(CATALOGUE.read_bytes())["routes"]
LABEL = re.compile(r"[a-z][a-z0-9_-]{0,63}")


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def raw(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()


def digest(obj):
    return sha256(raw(obj) + b"\n").hexdigest()


def exact(obj, names):
    need(type(obj) is dict and set(obj) == set(names.split()), "expected " + names)


from functools import lru_cache


@lru_cache(maxsize=8)
def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def provider(goal, route=None):
    need(goal.get("format") == "encabulator/solver-goal-v1", "unknown solver schema")
    candidates = [r for r in ROUTES if r["goal"] == goal.get("kind")]
    method = goal.get("method")
    if goal["kind"].startswith("relation."):
        if goal.get("ring") == "Z":
            allowed = {"integral_transform"}
        elif "rank" in goal:
            allowed = {"q_prepared"}
        elif goal["kind"] == "relation.batch":
            allowed = {"shared_reduction"}
        else:
            allowed = {"q_components", "q_sparse"}
        candidates = [r for r in candidates if r["id"] in allowed]
    if goal.get("kind") == "chain.exact" and "method" not in goal and "shape" in goal:
        which = route or "minor_pair"
        need(which in ("minor_pair","gap_witness"), "ineligible exactness method")
        candidates = [r for r in candidates if r["id"] == which]
    elif candidates and candidates[0]["family"] in ("homological","elliptic","boardman"):
        need("method" in goal, "method required")
    elif candidates and candidates[0]["family"] in ("zeta","calculus"):
        need("method" not in goal, "method not allowed")
    if "method" in goal:
        candidates = [r for r in candidates if r["id"] == method]
    if route is not None:
        candidates = [r for r in candidates if r["id"] == route]
    need(candidates and (len(candidates) == 1 or goal["kind"] == "relation.member") and len({r["scope"] for r in candidates}) == 1, "unknown or ambiguous solver method")
    return candidates[0]


def rational(s, integral=False, bits=65536):
    need(type(s) is str and 0 < len(s) <= 2050, "coefficient must be text")
    need(re.fullmatch(r"-?[1-9][0-9]*(?:/[1-9][0-9]*)?",s), "bad rational token")
    q = Fraction(s)
    need(str(q) == s and q != 0 and (not integral or q.denominator == 1), "noncanonical coefficient")
    need(max(q.numerator.bit_length(), q.denominator.bit_length()) <= bits, "coefficient width")
    return q


def compile_rows(goal, bits=65536):
    batch = goal["kind"] == "relation.batch"
    z = goal["ring"] == "Z"
    need(goal["ring"] == "Q" or z and not batch, "wrong ring")
    exact(goal, "kind format variables ring blocks" + (" method" if "method" in goal else "")
          + (" rank" if "rank" in goal else ""))
    variables = goal["variables"]
    n = len(variables)
    need(type(variables) is list and 0 < n <= 40000 and all(LABEL.fullmatch(s) for s in variables)
         and len(set(variables)) == n, "invalid variables")
    blocks = goal["blocks"]
    need(type(blocks) is list and 0 < len(blocks) <= 64, "invalid blocks")
    k = len(blocks[0]["targets"]) if batch else 1
    need(1 <= k <= 64, "target count")
    ids, labels, coeffs = set(), set(), {}
    total = 0
    for block in blocks:
        exact(block, "id columns " + ("targets" if batch else "target"))
        ident = block["id"]
        need(LABEL.fullmatch(ident) and ident not in ids, "invalid or repeated block")
        ids.add(ident)
        columns = block["columns"]
        targets = block["targets"] if batch else [block["target"]]
        need(type(columns) is list and type(targets) is list and len(columns) == n and len(targets) == k,
             "variable or target order mismatch")
        for j, terms in enumerate(columns + targets):
            need(type(terms) is list, "terms must be lists")
            total += len(terms)
            need(total <= 1_000_000, "too many terms")
            for pair in terms:
                need(type(pair) is list and len(pair) == 2, "invalid term")
                label, scalar = pair
                need(LABEL.fullmatch(label), "invalid label")
                row = ident, label
                labels.add(row)
                q = coeffs.get((row, j), 0) + rational(scalar, z, bits)
                need(max(q.numerator.bit_length(), q.denominator.bit_length()) <= bits, "sum width")
                coeffs[row, j] = q
    h = len(labels)
    need(h <= 40000 and h * (n + k) <= 4_040_000 and (not z or max(n, h) <= 384), "oversized shape")
    keys = sorted(labels)
    pos = {key:i for i,key in enumerate(keys)}
    entries = [[pos[row], j, str(q)] for (row,j),q in sorted(coeffs.items()) if q and j < n]
    A = dict(format="encabulator/sparse-matrix-v1", rows=h, columns=n, entries=entries)
    rhs = [[str(coeffs.get((row, n + j), 0)) for row in keys] for j in range(k)]
    return keys, A, rhs, total + 1 + n + len(ids) + h*k


def vector(v, n, z, bits):
    need(type(v) is list, "sparse vector required")
    out = {}
    last = -1
    for i, t in v:
        need(type(i) is int and last < i < n, "unordered or invalid index")
        out[i] = rational(t, z, bits)
        last = i
    return out


def integral(A, b, leaf, bits):
    m, n = A["rows"], A["columns"]
    if "solution" in leaf:
        exact(leaf, "solution")
        x = vector(leaf["solution"], n, True, bits)
        result = [0]*m
        for i,j,t in A["entries"]:
            result[i] += int(t)*x.get(j, 0)
        need(result == list(map(int,b)), "integral substitution failed")
        return True
    exact(leaf, "witness modulus")
    d = int(leaf["modulus"])
    need(d >= 0 and str(d) == leaf["modulus"] and d.bit_length() <= bits, "bad modulus")
    y = vector(leaf["witness"], m, True, bits)
    def zero(q):
        return q % d == 0 if d else q == 0
    products = [0]*n
    for i,j,t in A["entries"]:
        products[j] += int(t)*y.get(i, 0)
    need(all(map(zero,products)) and not zero(sum(c*int(b[i]) for i,c in y.items())), "invalid obstruction")
    return False


def rank_check(A, rank, bits):
    """Check a nonzero minor and spanning of every omitted column over Q."""
    exact(rank, "rows columns coefficients")
    rows, cols = rank["rows"], rank["columns"]
    h, w, r = A["rows"], A["columns"], len(rows)
    for indices, n in ((rows, h), (cols, w)):
        need(type(indices) is list and len(indices) == r and all(type(i) is int and 0 <= i < n
             for i in indices) and len(set(indices)) == r, "invalid basis")
    work = (r+1)*(h+1)*(w+1)
    need(h*w <= 250000 and work <= 1_000_000_000, "oversized minor")
    tokens = rank["coefficients"]
    need(type(tokens) is list and len(tokens) == r*(w-r), "expected rank × nullity coefficients")
    def small(t):
        q = rational(t, False, min(bits,128)) if t != "0" else Fraction()
        need(-(1<<127) <= q.numerator < 1<<127 and q.denominator < 1<<127, "wide rank data")
        return q
    v = [small(t) for t in tokens]
    data = {(i,j):small(t) for i,j,t in A["entries"]}
    def at(i,j):
        return data.get((i,j), Fraction())
    minor = [[at(i,j) for j in cols] for i in rows]
    for k in range(r):
        pivot = next((i for i in range(k,r) if minor[i][k]), None)
        need(pivot is not None, "singular selected minor")
        minor[k], minor[pivot] = minor[pivot], minor[k]
        for i in range(k+1, r):
            if minor[i][k]:
                a = minor[i][k]/minor[k][k]
                for j in range(k+1, r):
                    minor[i][j] -= a*minor[k][j]
    free = sorted(set(range(w))-set(cols))
    for j,key in enumerate(free):
        for i in range(h):
            need(at(i,key) == sum(at(i,t)*v[k*len(free)+j] for k,t in enumerate(cols)), "wrong span")
    return work


def relation(goal, ev, bits):
    keys, A, targets, cost = compile_rows(goal, bits)
    batch = goal["kind"] == "relation.batch"
    exact(ev, "format goal_sha256 row_keys_sha256 leaf")
    need(ev["row_keys_sha256"] == digest(keys) and
         ev["format"] == "encabulator/relation-" + ("batch" if batch else "member") + "-v1", "changed row map")
    if "rank" in goal:
        cost += rank_check(A, goal["rank"], bits)
    if goal.get("method"):
        need(select_relation(goal, A, "direct") == goal["method"], "inapplicable proof route")
    linear = load("check_linear")
    leaves = ev["leaf"] if batch else [ev["leaf"]]
    need(type(leaves) is list and len(leaves) == len(targets), "incomplete target coverage")
    members = []
    for leaf,b in zip(leaves,targets,strict=True):
        cost += len(A["entries"]) + A["rows"]
        if goal["ring"] == "Z":
            members.append(integral(A, b, leaf, bits))
            continue
        exact(leaf, "format kind certificate matrix_sha256 rhs_sha256")
        need(leaf["kind"] == "solve" and leaf["format"] == "encabulator/linear-certificate-v1", "wrong leaf kind")
        c = leaf["certificate"]
        exact(c, "witness solution")
        for name, size in (("solution", A["columns"]), ("witness", A["rows"])):
            if c[name] is not None:
                vector(c[name], size, False, bits)
        verdict = linear.check(leaf, matrix=A, rhs=b)["verdict"]
        members.append(verdict == "solution")
    if batch:
        return dict(type="relation_batch", decided=True, members=members), cost
    return dict(type="relation_member", decided=True, member=members[0]), cost


class ReplayLimit(ValueError):
    """A bounded checker ran out of resources before deciding the claim."""


def check(goal, evidence, bits=65536, *, max_work=100_000):
    """Return only facts that survived a source-bound replay, plus case units."""
    try:
        need(evidence["goal_sha256"] == digest(goal), "evidence belongs to another question")
        entry = provider(goal)
        if entry["family"] == "relation":
            return relation(goal, evidence, bits)
        exact(evidence, "format goal_sha256 result")
        need(evidence["format"] == "encabulator/solver-evidence-v1", "unknown solver evidence")
        result = evidence["result"]
        if goal.get("kind") == "chain.exact" and "method" not in goal:
            entry = provider(goal, result["route"])
            goal = dict(goal, method=entry["id"])
        exact(result, "scope route proof conclusion")
        need(result["route"] == entry["id"] and result["scope"] == entry["scope"] and
             type(result["conclusion"]["type"]) is str, "route, scope or statement mismatch")
        family = entry["family"]
        need(family in ("elliptic","homological","zeta","boardman","calculus"), "unsupported checker")
        module = load("check_solver_" + family)
        if family == "calculus":
            need(type(max_work) is int and max_work > 0, "positive replay budget required")
            cost = module.check(goal, result, bits, max_work=max_work, limit_error=ReplayLimit)
            return result["conclusion"], cost
        if family == "homological" and entry["id"] in ("flag_joint", "filtered_page_ranks"):
            need(type(max_work) is int and max_work > 0, "positive replay budget required")
            size = len(raw(goal)) + len(raw(evidence))
            cost = 1 + size // 64
            budget = min(max_work, 100_000)
            if size > 4 * 1024 * 1024 or cost >= budget:
                raise ReplayLimit("flag replay exceeds byte or work limit")
            work = module.check(goal, result, bits, max_work=budget - cost, limit_error=ReplayLimit)
            return result["conclusion"], cost + work
        if family == "boardman":
            need(bits >= (65536 if goal["data"].get("family",{}).get("kind") in ("matrix","diagram") else 4096), "bit budget")
        if family in ("elliptic", "homological"):
            module.check(goal, result, bits)
        else:
            module.check(goal, result)
        return result["conclusion"], 1 + (len(raw(goal)) + len(raw(evidence)))//64
    except (KeyError, TypeError, IndexError, ArithmeticError, AssertionError, AttributeError) as exc:
        raise ValueError(f"invalid solver evidence: {exc}") from exc



def select_relation(goal, A, mode):
    if goal["ring"] == "Z":
        return "integral_transform"
    if goal["kind"] == "relation.batch":
        return "shared_reduction"
    if "rank" in goal:
        return "q_prepared"
    groups = list(range(A["rows"]+A["columns"]))
    def root(i):
        while groups[i] != i:
            groups[i] = groups[groups[i]]
            i = groups[i]
        return i
    for i,j,_ in A["entries"]:
        groups[root(i)] = root(A["rows"] + j)
    if goal.get("method") == "q_components":
        need(len({root(i) for i in range(len(groups))}) > 1, "connected system")
        return "q_components"
    if not goal.get("method") and mode == "auto" and len({root(i) for i,_,_ in A["entries"]}) > 1:
        return "q_components"
    return "q_sparse"
