"""Independent finite certificates for statements about all natural levels.

No native dependencies. The checker derives the predicates and validates
witnesses. It never trusts a parameter search or a sampled prefix as proof.
"""
from collections import Counter, defaultdict, deque
from hashlib import sha256
import json
import re
from pathlib import Path
import tempfile


def need(test, message="malformed family or evidence"):
    if not test:
        raise ValueError(message)


def raw(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                       allow_nan=False) + "\n").encode()


def fields(obj, names):
    need(type(obj) is dict and obj.keys() == set(names.split()), "expected " + names)


def seq(obj, lo, hi=None):
    need(type(obj) is list and lo <= len(obj) <= (lo if hi is None else hi))
    return obj


class Budget:
    def __init__(self, bits, work):
        self.bits = min(63, bits)
        self.work = min(2_000_000, work)

    def pay(self, n=1):
        self.work -= n
        if self.work < 0:
            raise OverflowError("condition work exhausted")

    def num(self, x):
        self.pay()
        need(type(x) is int)
        if x.bit_length() > self.bits:
            raise OverflowError("condition arithmetic exhausted")
        return x

    def dot(self, row, col):
        y = 0
        for a, b in zip(row, col, strict=True):
            y = self.num(y + self.num(a*b))
        return y


def parse(s, budget):
    fields(s, "kind ring index grading assembly filtration target variables law")
    need((s["kind"], s["ring"], s["index"], s["grading"], s["filtration"]) ==
         ("parametric", "Z", "N", "cochain", "tail"))
    names = seq(s["variables"], 0, 8)
    need(all(type(v) is str and v != "n" and re.fullmatch("[a-z][a-z0-9_]{0,31}", v)
             for v in names) and len(set(names)) == len(names))
    law = s["law"]
    need(type(law) is dict)
    kind = law.get("type")
    targets = dict(shift="ordinary_cohomology", polynomial="ordinary_cohomology",
                   shear="ML", affine="exactness", crossing="chain_bound", differential="chain_bound")
    need(type(kind) is str and kind in targets and targets[kind] == s["target"])
    need(s["assembly"] == "product" or
         (s["assembly"] == "sum" and s["target"] == "ordinary_cohomology"))
    used = set()

    def small(x):
        need(abs(budget.num(x)) <= 10**6)
        return x

    def indices(xs, size):
        seq(xs, 0, 64)
        need(all(0 <= budget.num(i) < size for i in xs) and xs == sorted(set(xs)))

    def poly(terms):
        value = defaultdict(int)
        for t in ([[terms, []]] if type(terms) is int else seq(terms, 0, 16)):
            x, factors = seq(t, 2)
            for name in seq(factors, 0, 8):
                need(type(name) is str)
                if name != "n":
                    used.add(name)
            key = tuple(sorted(factors))
            value[key] = budget.num(value[key] + small(x))
        return {k: v for k, v in value.items() if v}

    blocks = []
    if kind == "shift":
        fields(law, "type successor weights q d block")
        n = len(seq(law["successor"], 1, 32))
        need(law["block"] in ("pivot", "torsion"))
        need(all(0 <= budget.num(i) < n for i in law["successor"]))
        for key in ("q", "d"):
            need(all(small(x) > 0 for x in seq(law[key], n)), "level must strictly increase")
        for weight in seq(law["weights"], n):
            if type(weight) is str:
                used.add(weight)
            else:
                small(weight)
    elif kind == "polynomial":
        fields(law, "type head tails")
        tails = seq(law["tails"], 1, 8)
        n = len(seq(tails[0], 1, 6))
        for matrix in seq(law["head"], 0, 16):
            for row in seq(matrix, n):
                for x in seq(row, n):
                    small(x)
        for matrix in tails:
            blocks.append([[poly(x) for x in seq(row, n)] for row in seq(matrix, n)])
    elif kind == "shear":
        fields(law, "type zeros shear")
        poly(law["shear"])
        z = law["zeros"]
        need(type(z) is dict)
        if z.get("kind") == "finite":
            fields(z, "kind levels")
            indices(z["levels"], 1_000_001)
        else:
            fields(z, "kind")
            need(z["kind"] == "squares")
    elif kind == "affine":
        fields(law, "type incoming outgoing")
        need(len(names) <= 4)
        used.update(names)
        for key in ("incoming", "outgoing"):
            group = seq(law[key], len(names) + 1)
            rows = len(seq(group[0], 1, 4))
            width = len(seq(group[0][0], 1, 4))
            for matrix in group:
                for row in seq(matrix, rows):
                    for x in seq(row, width):
                        small(x)
        incoming, outgoing = law["incoming"], law["outgoing"]
        need(len(outgoing[0][0]) == len(incoming[0]))
        # Collect the *commutative* coefficients of the full composite.
        coeffs = defaultdict(int)
        for i, d in enumerate(outgoing):
            for j, b in enumerate(incoming):
                for r, row in enumerate(d):
                    for c, col in enumerate(zip(*b)):
                        index = (min(i, j), max(i, j), r, c)
                        coeffs[index] = budget.num(coeffs[index] + budget.dot(row, col))
        need(not any(coeffs.values()), "affine chain identity")
    elif kind=="differential":
        fields(law, "type degrees matrix")
        degree=list(map(small,seq(law["degrees"],1,12)))
        n=len(degree)
        d=[list(map(small,seq(row,n))) for row in seq(law["matrix"],n)]
        blocks=[]
        for j,col in enumerate(zip(*d)):
            targets=[i for i,x in enumerate(col) if x]
            need(all(degree[i]==degree[j]+1 for i in targets),"differential grading")
            need(all(budget.dot(row,col)==0 for row in d),"differential square")
            blocks.append(targets)
    else:
        fields(law, "type successors")
        graph = seq(law["successors"], 1, 64)
        for row in graph:
            indices(row, len(graph))
    need(used == set(names), "unbound or unused variable")
    return blocks


def validate(s):
    parse(s, Budget(63, 2_000_000))


def zero(names=()):
    return dict(test="zero", terms=[[1, list(names)]])


def shift(law, direct_sum):
    # Peel indegree-zero vertices. The surviving permutation is exactly the
    # obstruction on finite support, independently of all incoming trees.
    successor, weights = law["successor"], law["weights"]
    degree = Counter(successor)
    pending = deque(i for i in range(len(successor)) if not degree[i])
    while pending:
        j = successor[pending.popleft()]
        degree[j] -= 1
        if not degree[j]:
            pending.append(j)
    cycles, tests = [], []
    for i in range(len(successor)):
        if not degree[i]:
            continue
        cycle = []
        while degree[i]:
            cycle.append(i)
            degree[i] = 0
            i = successor[i]
        cycles.append(cycle)
        values = {weights[j] for j in cycle}
        if direct_sum and 0 not in values:
            tests.append(zero(sorted(v for v in values if type(v) is str)))
    torsion = law["block"] == "torsion"
    cert = dict(cycles=cycles, pivot_formula=tests, residual=2 if torsion else None)
    return ([zero()] if torsion and direct_sum else tests), cert


def determinant(matrix, budget):
    # Multilinearity in columns. Expand the first available column down its
    # rows, representing each remaining submatrix by its set of rows.
    if any(not any(line) for line in matrix) or any(not any(line) for line in zip(*matrix)):
        return {}
    minors = {0: {(): 1}}
    for mask in range(1, 1 << len(matrix)):
        col = len(matrix) - mask.bit_count()
        value = defaultdict(int)
        sign = 1
        for i, row in enumerate(matrix):
            if not mask & (1 << i):
                continue
            for a, x in row[col].items():
                budget.pay()
                for b, y in minors[mask ^ (1 << i)].items():
                    budget.pay(len(a) + len(b))
                    key = tuple(sorted(a + b))
                    value[key] = budget.num(value[key] + budget.num(sign*x*y))
                    if not value[key]:
                        del value[key]
                    if len(value) > 1024:
                        raise OverflowError("too many terms")
            sign *= -1
        minors[mask] = value
    return minors[(1 << len(matrix)) - 1]


def polynomial(blocks, head_size, direct_sum, budget):
    def terms(p):
        return [[v, list(k)] for k, v in sorted(p.items())]

    tests, determinants = [], []
    for block in blocks:
        det = determinant(block, budget)
        determinants.append(terms(det))
        if direct_sum:
            # A polynomial taking only unit values eventually on an infinite
            # progression is a constant unit. Check each progression separately.
            coefficients = defaultdict(dict)
            for key, x in det.items():
                coefficients[key.count("n")][tuple(v for v in key if v != "n")] = x
            for d in sorted(coefficients):
                if d:
                    tests.append(dict(test="zero", terms=terms(coefficients[d])))
            tests.append(dict(test="unit", terms=terms(coefficients[0])))
    if sum(map(len, determinants)) > 2048:
        raise OverflowError("too many determinant terms")
    return tests, dict(determinants=determinants, head_levels=head_size)


def affine(s, cert, budget):
    fields(cert, "fixed_zero v v_inverse rank lifts")
    names = s["variables"]
    fixed = seq(cert["fixed_zero"], 0, len(names))
    need([v for v in names if v in fixed] == fixed)
    indices = [0] + [i for i, v in enumerate(names, 1) if v not in fixed]
    incoming, outgoing = s["law"]["incoming"], s["law"]["outgoing"]
    m = len(incoming[0])
    size = m*len(indices)
    for key in ("v", "v_inverse"):
        for row in seq(cert[key], size):
            for x in seq(row, size):
                budget.num(x)
    cols = list(zip(*cert["v"]))
    for i, row in enumerate(cert["v_inverse"]):
        for j, col in enumerate(cols):
            need(budget.dot(row, col) == int(i == j), "integral basis change")
    k = [[x for i in indices for x in outgoing[i][r]] for r in range(len(outgoing[0]))]
    rank = budget.num(cert["rank"])
    need(0 <= rank <= min(size, len(k)))
    image = [[budget.dot(row, col) for row in k] for col in cols]
    # Fraction-free elimination certifies independent leading columns. Together
    # with unimodularity this gives *integral* generation of the entire kernel.
    for i in range(rank):
        pivot = next((p for p, x in enumerate(image[i]) if x), None)
        need(pivot is not None, "false rank")
        a = image[i]
        for j in range(i+1, rank):
            b = image[j]
            image[j] = [budget.num(budget.num(a[pivot]*y) - budget.num(b[pivot]*x))
                        for x, y in zip(a, b)]
    for j, lift in enumerate(seq(cert["lifts"], size-rank), rank):
        need(not any(image[j]), "not a kernel vector")
        for x in seq(lift, len(incoming[0][0])):
            budget.num(x)
        for i in indices:
            expected = list(cols[j][:m]) if i == 0 else [0]*m
            need([budget.dot(row, lift) for row in incoming[i]] == expected, "invalid lift")
    return [zero([v]) for v in fixed], cert


def crossing(graph, cert, budget):
    fields(cert, "potential bound excluded_length")
    h = seq(cert["potential"], len(graph))
    for x in h:
        need(0 <= budget.num(x) < len(h))
    for x, edges in zip(h, graph):
        need(x == max((h[j]+1 for j in edges), default=0), "invalid crossing potential")
    b = max(h)
    return [], dict(potential=h, bound=b, excluded_length=budget.num(b+2))


def evaluate(formula, point, budget):
    for clause in formula:
        total = 0
        for x, names in clause["terms"]:
            for name in names:
                x = budget.num(x * budget.num(point[name]))
            total = budget.num(total + x)
        if abs(total) != int(clause["test"] == "unit"):
            return False
    return True


def assignment(s, point, budget):
    need(type(point) is dict and point.keys() == set(s["variables"]), "expected full assignment")
    for x in point.values():
        budget.num(x)


def check(s, root, bits, work):
    fields(root, "family_sha256 conditions")
    need(root["family_sha256"] == sha256(raw(s)).hexdigest(), "changed source family")
    budget = Budget(bits, work)
    blocks = parse(s, budget)
    a = root["conditions"]
    fields(a, "formula satisfying refuting equivalence certificate obligations")
    law = s["law"]
    kind = law["type"]
    exact = kind not in ("affine", "crossing", "differential")
    obligations = ["differential_coverage"] if kind == "crossing" else []
    direct_sum = s["assembly"] == "sum"
    if kind == "shift":
        tests, cert = shift(law, direct_sum)
    elif kind == "polynomial":
        tests, cert = polynomial(blocks, len(law["head"]), direct_sum, budget)
    elif kind == "shear":
        z = law["zeros"]
        if z["kind"] == "squares":
            tests, cert = [], dict(image=[[1, 0]], cutoff="ceil_sqrt(n)^2+1")
        else:
            start = budget.num(max(z["levels"], default=-1)+1)
            tests, cert = [zero()], dict(start=start, rhs=[1, 0], modulus_base=4)
    elif kind == "affine":
        tests, cert = affine(s, a["certificate"], budget)
    else:
        tests, cert = crossing(blocks if kind=="differential" else law["successors"], a["certificate"], budget)
    need(raw(a["certificate"]) == raw(cert) and raw(a["formula"]) == raw(tests)
         and a["equivalence"] is exact and a["obligations"] == obligations, "altered derivation")
    # Constant contradictions prove emptiness. Other uninstantiated formulas
    # cannot count as a successful nonvacuous discovery.
    empty = any(all(not xs for _, xs in t["terms"]) and not evaluate([t], {}, budget)
                for t in tests)
    need(a["satisfying"] is not None or empty, "no nonvacuity witness")
    for name in ("satisfying", "refuting"):
        point = a[name]
        if point is not None:
            need(name == "satisfying" or exact, "failed sufficiency is not a counterexample")
            assignment(s, point, budget)
            need(evaluate(tests, point, budget) == (name == "satisfying"), "invalid assignment")
    return dict(status="empty" if empty else "conditional" if obligations else "certified",
                target=s["target"], variables=s["variables"], family_sha256=root["family_sha256"],
                law=kind, **a), True


def specialize(s, conclusion, point, bits, work):
    """Apply a *replayed* family implication to one specified assignment."""
    budget = Budget(bits, work)
    assignment(s, point, budget)
    ok = evaluate(conclusion["formula"], point, budget)
    status = ("satisfied" if ok else "refuted" if conclusion["equivalence"] else "open")
    return dict(assignment=point, family_sha256=conclusion["family_sha256"], target=s["target"],
                status=status, obligations=conclusion["obligations"])


# These digests are part of the installed translator, never sent by a client.
PINS = {
    "CausalSchur": "637556c7a231819f49cbc7a42b5e766a6d4a9c5cd60b4efa09779a64b5a0120e",
    "CausalTarget": "c0f749f56e4fa69bbbc7865a6e8ba6a365e8c8a4f0473e456c086f831b06e565",
    "CausalSupport": "56e08b97742c162ccd9430c7bfd2903ea73ef7a0f853ef7a09ac131d2dcdff2d",
    "WeightedShift": "f30aa485d0b2c58e068851788c3a9d0a489ed4eaa8bf43ef4f86dbed0bf28b8f",
    "Stabilization": "c0319945e41cc3303f7fb0dab0f05923ea01014923c473ba4998ada4d4c1ffd3",
    "Nonperiodic": "8629c1dc1ef053d89c145c7b6052a9c2a6637b3f38f162f9872bef530c7082eb",
}


def certify(s, evidence, lean, load):
    """Compile the reviewed statement in a fresh directory, ignoring any submitted text."""
    runtime = load("check_composition_schur")
    compiler = runtime.formal._compiler(lean)
    kind = s["law"]["type"]
    need(kind in ("shift", "shear","differential"), "no formal translator for this law")
    translator = (Differential if kind=="differential" else
                  load("check_composition_weighted" if kind == "shift" else "check_composition_shear"))
    pins = {**runtime.PINS, **PINS}
    sources = []
    for name in translator.MODULES:
        data = (runtime.formal.ROOT / (name + ".lean")).read_bytes()
        need(sha256(data).hexdigest() == pins[name], "unqualified theorem source " + name)
        sources.append((name, data))
    instance = translator.source(s, evidence)
    deps = runtime._dependencies(compiler, sha256(Path(compiler).read_bytes()).digest(), tuple(sources))
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        reports = {}
        for name, data, report in deps:
            (work / (name + ".olean")).write_bytes(data)
            reports[name] = report
        reports["Submitted"] = runtime.audit(compiler, work, "Submitted", instance)
    if kind in ("shear","differential"):
        theorem = translator.THEOREM
    else:
        theorem = "RE2.ConditionInstance." + ("torsion" if s["law"]["block"] == "torsion" else
                                                   "strong_iff" if s["variables"] else "specialized")
    return dict(format="encabulator/conditions-lean-v1",
                compiler=dict(version=runtime.formal.VERSION, commit=runtime.formal.COMMIT),
                source_sha256=sha256(raw(s)).hexdigest(), evidence_sha256=sha256(raw(evidence)).hexdigest(),
                modules={k: pins[k] for k in translator.MODULES},
                checked={k: dict(declarations=n, theorems=t, axioms=list(a)) for k, (n,t,a) in reports.items()},
                declaration=theorem, proof=instance, proof_sha256=sha256(instance.encode()).hexdigest())

class Differential:
    """The repeated finite cochain matrix is the only source of edges."""
    THEOREM = "RE2.ConditionInstance.no_long_chain"
    MODULES = ()

    @staticmethod
    def source(s, evidence):
        law = s["law"]
        n = len(law["matrix"])
        cert = evidence["certificate"]
        return f"""namespace RE2.ConditionInstance
set_option maxHeartbeats 8000000
abbrev State := Fin {n}
def data : List (List Int) := {law["matrix"]}
def d (i j : State) := ((data[i.val]?).getD [])[j.val]?.getD (0 : Int)
def degree (i : State) := (({law["degrees"]} : List Int)[i.val]?).getD 0
def height (i : State) := (({cert["potential"]} : List Nat)[i.val]?).getD 0
def bound : Nat := {cert["bound"]}

theorem square : ∀ i j : State, (List.ofFn (fun k : State => d i k * d k j)).sum = 0 := by
  decide
theorem covers : ∀ i j : State, d j i ≠ 0 → degree j = degree i + 1 ∧ height j < height i := by
  decide
theorem bounded : ∀ i : State, height i ≤ bound := by decide

theorem length_bound (p : Nat → State) (k : Nat)
    (edges : ∀ i, i < k → d (p (i+1)) (p i) ≠ 0) : height (p k) + k ≤ height (p 0) := by
  induction k with
  | zero => exact Nat.le_refl _
  | succ k ih =>
    have prev := ih fun i h => edges i (by omega)
    have step := (covers _ _ (edges k (by omega))).2
    omega

theorem no_long_chain (p : Nat → State) :
    ¬ (∀ i, i < bound+1 → d (p (i+1)) (p i) ≠ 0) := by
  intro edges
  have a := length_bound p _ edges
  have b := bounded (p 0)
  omega
end RE2.ConditionInstance
"""
