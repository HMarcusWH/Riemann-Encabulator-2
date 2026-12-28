"""Fresh integral questions for the post-#64 solver. Print a single JSON report.

python -IB companions/solver/tests/new_problem_campaign.py /path/to/encabulator-solver

The default linear CLI lives beside the solver. Only the finite questions have
a hand-written baseline, using the Smith primitive. For a second run of each
baseline, pass --alpha9-linear /path/to/old/encabulator-linear built with
cargo build --locked --release --manifest-path companions/mcp/native/Cargo.toml
--bin encabulator-linear in a separate v2.0.0-alpha.9 checkout. This compares
certificate bytes and objective outcomes, not binary speed or build provenance.

The generator uses the #64 merge as its default deterministic seed. These are
designed challenges, not a random population or a preregistered blind trial.
"""
import argparse
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from itertools import combinations, product
import json
from math import prod
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
import tempfile
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parents[3]
ALPHA9 = "d6bd63f748196c6728807f4a00d954a2ed86b5ff"
SEED = 0x218F24FC
LIMITS = dict(max_nodes=16, max_depth=8, max_attempts=24, construct_work=10_000_000,
              replay_work=100_000, max_bits=65536, max_request_bytes=262144, max_result_bytes=524288)


def need(test, reason):
    if not test:
        raise ValueError(reason)


def load(path):
    spec = spec_from_file_location(Path(path).stem, ROOT / path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def wire(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n").encode()


def digest(value):
    return sha256(wire(value)).hexdigest()


def strings(matrix):
    return [[str(v) for v in row] for row in matrix]


def mul(a, b):
    return [[sum(x*y for x, y in zip(row, col, strict=True)) for col in zip(*b, strict=True)] for row in a]


def add(a, b):
    return [[x+y for x, y in zip(row, col, strict=True)] for row, col in zip(a, b, strict=True)]


def mv(a, x):
    return [sum(int(v)*w for v, w in zip(row, x, strict=True)) for row in a]


def unimodular(n):
    return [[n, n+1], [n+1, n+2]]  # determinant -1


def diagonal(m, n):
    return [[m, 0], [0, n]]


def interacting(seed):
    """Build D = [[I,0],[L,I]] [[A,B],[0,S]]. The oracle needs no Schur search.

    A = R [[1,t z],[0,1+a z²]]. For the ordinary pivots R is unimodular.
    L is itself causal, so row subtraction recovers S exactly on every assembly.
    A nonzero a prevents a finite-support inverse. Even then a surviving tail
    in coker S obstructs completeness: lift its finite partial sums to the lower
    output coordinates. A finite-support limit would project to one in coker S.

    The optional residual shear I+zE12 has polynomial filtered inverse I-zE12.
    Thus both target invariants and completeness follow from the known diagonal.
    """
    t, m, n = 2+seed % 5, 2+seed//5 % 7, 2+seed//35 % 5
    zero = diagonal(0, 0)
    torsion = (m, m*n)
    # name, assembly, tail a, invariant factors, delay, objective, variation
    settings = [
        ("hidden_torsion", "product", -t, torsion, 3, "strong", ""),
        ("mixed_target", "completion", t, (m, 0), 6, "strong", ""),
        ("infinite_inverse", "direct_sum", -t, torsion, 3, "compression", ""),
        ("sum_after_failed_pivot", "direct_sum", -t, torsion, 3, "strong", ""),
        ("finite_head", "direct_sum", 0, (1, 1), 4, "strong", ""),
        ("torsion_tail", "direct_sum", 0, torsion, 4, "strong", ""),
        ("free_tail", "direct_sum", 0, (1, 0), 5, "strong", ""),
        ("sheared_product", "product", -t, torsion, 3, "strong", "shear"),
        ("sheared_sum", "direct_sum", 0, torsion, 4, "strong", "shear"),
        ("no_scalar_unit", "completion", t, (m, 0), 6, "compression", "auto"),
        ("permuted_unit", "direct_sum", 0, (1, 1), 4, "compression", "swap"),
        ("index_two_pivot", "product", 0, (1, 1), 4, "compression", "nonunit"),
    ]
    for name, assembly, a, factors, delay, objective, mode in settings:
        r = {"nonunit": [[2, 3], [4, 7]], "swap": [[1, 4], [4, 17]]}.get(mode, unimodular(t))
        pivot = [r, mul(r, [[0, t], [0, 0]]), mul(r, diagonal(0, a))]
        b = [unimodular(n), [[-1, 0], [t, 1]], [[0, m], [1, -2]]]
        left = [unimodular(m), [[-n, 1], [1, 0]], [[0, 1], [-t, 2]]]
        hidden = mul(mul(unimodular(m), diagonal(*factors)), unimodular(n))
        bands = []
        for j in range(max(5, delay+1+int(mode == "shear"))):
            residual = hidden if j == delay else zero
            if mode == "shear" and j == delay+1:
                residual = mul([[0, 1], [0, 0]], hidden)
            top = [u+v for u, v in zip(pivot[j] if j < 3 else zero, b[j] if j < 3 else zero)]
            bottom = [u+v for u, v in zip(zero, residual)]
            for i in range(3):
                if 0 <= j-i < 3:
                    bottom = add(bottom, mul(left[i], bands[j-i][:2] if i else top))
            bands.append(top + bottom)
        if mode == "swap":
            for band in bands:
                band[0], band[3] = band[3], band[0]
                for row in band:
                    row[0], row[2] = row[2], row[0]
        auto = mode in ("auto", "swap")
        cells = [[0, 1, 3], [0, 3, 1]] if auto else [[1, 2, 0], [1, 0, 2]]
        q = dict(kind="causal_complex", objective=objective, assembly=assembly, cells=cells,
                 bands=list(map(strings, bands)))
        invertible = mode != "nonunit" and (a == 0 or assembly != "direct_sum")
        complete = assembly != "direct_sum" or factors == (1, 1)
        oracle = dict(answer=invertible if objective == "compression" else complete)
        if objective == "strong":
            ds = [x for x in factors if x]
            oracle.update(smith=list(map(str, ds)), delay=delay, head_free=2*delay,
                          kernel_free=2-len(ds), cokernel_free=2-len(ds),
                          torsion=[str(x) for x in ds if x > 1])
        if mode == "swap":
            oracle["selected"] = [3, 2]
        yield name, q, oracle


def quotients(seed):
    """Exhaust the finite source. A section needs a lift of each target
    generator with order dividing that generator's order. Product coordinates
    are hidden from the solver by changing the two ambient bases independently.
    """
    a, b = 2+seed % 4, 2+seed//4 % 5
    u, v = unimodular(a), unimodular(b)
    ui = [[-a-2, a+1], [a+1, -a]]
    cases = [
        ("split", (10, 21), (5, 7), diagonal(1, 2), (1, 1), "section"),
        ("nonsplit", (25, 21), (5, 7), diagonal(1, 2), (1, 1), "section"),
        ("mixed_split", (15, 42), (3, 6), [[1, 1], [2, 1]], (1, 0), "section"),
        ("mixed_nonsplit", (12, 24), (3, 6), [[1, 1], [2, 1]], (1, 0), "section"),
        ("lift", (12, 18), (6, 9), [[2, 2], [0, 1]], (2, 1), "member"),
        ("no_lift", (12, 18), (6, 9), [[2, 2], [0, 1]], (1, 1), "member"),
        ("primitive", (12, 18), (6, 9), [[1, 1], [3, 2]], (2, 1), "primitive"),
        ("imprimitive", (12, 18), (6, 9), [[2, 2], [0, 1]], (2, 1), "primitive"),
    ]
    for name, src, dst, f, rhs, objective in cases:
        def reduce(x):
            return tuple(y % d for y, d in zip(mv(f, x), dst))
        need(all(reduce(x) == (0, 0) for x in diagonal(*src)), name)
        pairs = [(x, reduce(x)) for x in product(*map(range, src))]
        image = {y for _, y in pairs}
        split = all(any(y == tuple(unit) and all(order*v % d == 0 for v, d in zip(x, src))
                        for x, y in pairs) for unit, order in zip(diagonal(1, 1), dst))
        facts = dict(member=rhs in image, section_exists=split, primitive=len(image) == prod(dst),
                     image_index=str(prod(dst)//len(image)), kernel_order=prod(src)//len(image))
        q = dict(kind="presented_map", objective=objective,
                 source_relations=strings(mul(u, diagonal(*src))),
                 target_relations=strings(mul(v, diagonal(*dst))),
                 map=strings(mul(v, mul(f, ui))), rhs=list(map(str, mv(v, rhs))))
        yield name, q, dict(answer=facts["section_exists" if objective == "section" else objective], **facts)


def towers(seed):
    """The image in each cyclic primary component shrinks until the power
    of the multiplier kills that component. A coprime component survives.
    Over Z the alternating difference (1,0,...) forces (1-p²)x=1 for |p|>1.
    """
    k = 54 + seed % 8
    unit = (-1)**(seed % 2) * (1 + 462*(seed % 17))  # coprime to 2,3,7,11
    for name, modulus, word, stable, order in [
        ("long_descent", (2**k)*7, [-unit, 2, 3, 5], k, 7),
        ("two_rates", (2**30)*(3**5)*121, [-3, 5, -8, -unit], 10, 121),
        ("free_defect", 0, [-(2**52+1), 13, -17, unit], None, 1),
        ("zero_period", 0, [-2, 3, 0, 13, -17, unit], 1, 1),
    ]:
        q = dict(kind="integral_tower", objective="derived_zero", modulus=str(modulus), period=list(map(str, word)))
        yield name, q, dict(answer=stable is not None, stable_after_periods=stable, limit_order=str(order))


def request(subject):
    examples = ROOT / "companions/solver/examples/composition"
    q = json.loads((examples / (subject["kind"]+".json")).read_bytes())
    # Reuse only the public envelope. Give the planner no prescribed rule.
    need(q["objects"][q["subject"]] != subject, "duplicate shipped example")
    q["objects"][q["subject"]] = subject
    q["objective"]["required_rule"] = None
    q["limits"] = LIMITS
    return q


def alternate(name, s, solver):
    """External diagnostics. Each returns a NEW subject and an explanation.

    Neither the planner nor the checker is asked to trust these reductions.
    """
    bands = [[[int(v) for v in row] for row in band] for band in s["bands"]]
    if name == "no_scalar_unit":
        need(all(abs(v) > 1 for row in bands[0] for v in row), name)
        # The leading 2x2 submatrix is unimodular(t), of determinant -1.
        return dict(s, cells=[[2, 0, 0], [0, 2, 2]]), (
            "There is no scalar unit at lag zero. Declare the leading 2x2 block "
            "as the pivot explicitly, retaining every band.")
    if name.startswith("sheared_"):
        def shear(coeffs, sign):
            out = deepcopy(coeffs) + [[[0]*4 for _ in range(4)]]
            for j, prev in enumerate(coeffs):
                out[j+1][2] = [v+sign*w for v, w in zip(out[j+1][2], prev[3], strict=True)]
            while not any(any(row) for row in out[-1]):
                out.pop()
            return out
        reduced = shear(bands, -1)
        need(shear(reduced, 1) == bands, name)
        return dict(s, bands=list(map(strings, reduced))), (
            "The residual has two lags. Subtract the previous period's last "
            "output from the penultimate output. The opposite filtered shear "
            "recovers every coefficient, since E12 squared is zero.")

    need(name == "sum_after_failed_pivot", name)
    # No alternative 2x2 coordinate minor is a unit in Z[z]. Every determinant
    # has degree at most 2*(len(bands)-1), so these evaluations suffice.
    for (a, b), (u, v) in product(combinations(range(4), 2), repeat=2):
        def det(z):
            def at(i, j):
                return sum(z**k*m[i][j] for k, m in enumerate(bands))
            return at(a, u)*at(b, v)-at(a, v)*at(b, u)
        need(abs(det(0)) != 1 or any(det(z) != det(0) for z in range(1, 2*len(bands)-1)), name)
    # A product prefix suggests H = -L. Check [C F] + H[A B] = [0 S]
    # over all polynomial coefficients, including beyond the final input lag.
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder)/"prefix.json"
        path.write_bytes(wire(dict(subject=dict(s, assembly="product"), levels=3)))
        raw = subprocess.check_output([solver, "integral-prefix", "--request", path], timeout=30)
    h = [[[int(v) for v in row] for row in m] for m in json.loads(raw)["projection_correction"]]
    reduced = []
    for j in range(len(bands)+len(h)-1):
        lower = bands[j][2:] if j < len(bands) else [[0]*4 for _ in range(2)]
        for i, block in enumerate(h):
            if 0 <= j-i < len(bands):
                lower = add(lower, mul(block, bands[j-i][:2]))
        need(all(row[:2] == [0, 0] for row in lower), name)
        reduced.append([[int(j == 0), 0, 0]] + [[0]+row[2:] for row in lower])
    while not any(any(row) for row in reduced[-1]):
        reduced.pop()
    return dict(s, cells=[[1, 2, 2]], bands=list(map(strings, reduced))), (
        "The pivot needs an infinite inverse and no 2x2 coordinate minor is a "
        "polynomial unit. Use a product prefix only to propose the polynomial "
        "row correction. Check the full identity, then test diag(1,S). A tail "
        "in coker S lifts via lower coordinates. Any finite-support limit for "
        "the lift would project to one for that tail.")


def smith_problem(s):
    """Manual reduction to a single integer matrix question per finite map.

    Member and primitive use [F Q]. Section asks for simultaneous integral
    solutions of FX+QY=I and XQ+PZ=0. Columns below are images of matrix units.
    """
    p, q, f = ([[int(x) for x in row] for row in s[k]] for k in ("source_relations", "target_relations", "map"))
    if s["objective"] != "section":
        return [row+rel for row, rel in zip(f, q)], list(map(int, s["rhs"]))
    columns = []
    for i in range(12):
        blocks = [[[int(i == 4*j+k) for k in (0, 1)], [int(i == 4*j+k) for k in (2, 3)]] for j in range(3)]
        x, y, z = blocks
        rows = add(mul(f, x), mul(q, y)) + add(mul(x, q), mul(p, z))
        columns.append([t for row in rows for t in row])
    return list(zip(*columns)), [1, 0, 0, 1, 0, 0, 0, 0]


def manual(s, binary, checker):
    matrix, rhs = smith_problem(s)
    data = dict(format="encabulator/sparse-matrix-v1", rows=len(matrix), columns=len(matrix[0]),
                entries=[[i, j, str(v)] for i, row in enumerate(matrix) for j, v in enumerate(row) if v])
    with tempfile.TemporaryDirectory() as folder:
        src, out = Path(folder)/"input.json", Path(folder)/"proof.json"
        src.write_bytes(wire(data))
        subprocess.run([binary, "smith", src, "--out", out], check=True, stdout=subprocess.DEVNULL, timeout=30)
        certificate = out.read_bytes()
        cert = json.loads(certificate)
    need(cert["kind"] == "smith", "expected Smith certificate")
    rank = checker.check(cert, matrix=data)["rank"]
    body = cert["certificate"]
    ds = list(map(int, body["invariants"]))
    if s["objective"] == "primitive":
        answer = all(d == 1 for d in ds)
    else:
        shifted = mv(body["u"], rhs)
        answer = not any(shifted[rank:]) and all(x % d == 0 for x, d in zip(shifted, ds))
    return dict(answer=answer, dimensions=[data["rows"], data["columns"]], certificate_sha256=sha256(certificate).hexdigest())


def changed(proof):
    """Alter arithmetic, then bind all parents afresh to exclude stale-edge failures."""
    bad = deepcopy(proof)
    nodes = bad["candidate"]["nodes"]
    local, reduced = (n["evidence"] for n in nodes[:2])
    if "projection" in reduced:
        entry = reduced["projection"]["correction"][0][0]
        entry[0] = str(int(entry[0])+1)
    elif "shears" in reduced:
        step = reduced["shears"][0]
        step[-1] = str(-int(step[-1]))
    elif isinstance(local.get("selected"), dict):
        local["selected"]["rows"].reverse()
    elif "descent" in local:
        local["descent"][0][0] = str(int(local["descent"][0][0])+1)
    elif "product" in local:
        local["product"] = str(int(local["product"])+1)
    elif "det" in local:
        local["det"][0] = str(int(local["det"][0])+1)
    else:
        need(local == {"selected": None}, "missing mutation target")
        local["selected"] = [0, 0]
    pins = {}
    for node in nodes:
        for edge in node["parents"]:
            edge["receipt_sha256"] = pins[edge["id"]]
        pins[node["id"]] = digest(node)
    return bad


def replay(batch):
    """Fresh checker-only process. No planner, native solver or expected answers."""
    v = load("verification/check_composition.py")
    results = []
    for i, (q, proof) in enumerate(batch):
        started = perf_counter_ns()
        receipt = v.check(q, proof)
        elapsed = perf_counter_ns()-started
        for req, candidate in ((q, changed(proof)), (batch[i-1][0], proof)):
            try:
                v.check(req, candidate)
            except ValueError:
                continue
            raise ValueError(f"case {i} accepted an altered proof or a different question")
        results.append([digest(receipt), elapsed])
    return results


def compare(name, s, oracle, answer):
    receipt = answer["verification"]
    claim = receipt["conclusion"]
    status = claim["status"]
    need(receipt["status"] == "verified" and not receipt["formal"] and not receipt["assumptions"], name)
    need(receipt["objective_met"] is answer["objective_met"] is (status == "certified"), name)
    need(status in ("certified", "obstructed", "unknown"), name)
    if status != "unknown":
        need(oracle["answer"] is (status == "certified"), (name, oracle, claim))
    if s["kind"] == "causal_complex":
        if s["objective"] == "strong":
            if "projected_target" in claim:
                need(status == "obstructed" and s["assembly"] == "direct_sum" and
                     claim["compression"] is False and claim["convergence"] is None and
                     claim["pivot_obstruction"] == "infinite_inverse" and
                     claim["obstruction"] == "incomplete_target", name)
                facts = claim["projected_target"]
                need(facts["cokernel_free"] or facts["torsion"], name)
            elif claim["convergence"] is None:
                need(status == "unknown", name)
                return status
            else:
                facts = claim["convergence"]
            need(facts["strong"] is facts["complete"] is oracle["answer"], name)
            need(facts["re_zero"] is True and facts["w_zero"] is True, name)
        else:
            need(status == "unknown" or claim["compression"] is oracle["answer"], name)
            facts = claim
    elif s["kind"] == "presented_map":
        need(claim["kernel"]["free_rank"] == 0, name)
        facts = dict(claim, kernel_order=prod(map(int, claim["kernel"]["torsion"])))
    else:
        need(claim["derived_zero"] is claim["mittag_leffler"] is oracle["answer"], name)
        facts = claim
    for key, value in oracle.items():
        if key != "answer":
            need(wire(facts[key]) == wire(value), (name, key, value, facts[key]))
    return status


def campaign(args):
    coordinator = load("companions/discovery/composition.py")
    solver = args.solver.resolve(strict=True)
    native = coordinator.backend(solver)
    linear = (args.linear or solver.with_name("encabulator-linear"+solver.suffix)).resolve(strict=True)
    old = args.alpha9_linear.resolve(strict=True) if args.alpha9_linear else None
    if old:
        need(not old.samefile(linear), "provide separate old and current binaries")
    checker = load("verification/check_linear.py")
    cases = [item for make in (interacting, quotients, towers) for item in make(args.seed)]
    requests = [request(s) for _, s, _ in cases]
    need(len(cases) == len(set(map(digest, requests))) == 24, "repeated challenge")
    if args.export:
        args.export.mkdir(parents=True, exist_ok=False)
    rows, batch, times = [], [], []
    counts = Counter(certified=0, obstructed=0, unknown=0)
    for (name, s, oracle), q in zip(cases, requests, strict=True):
        if args.export:
            (args.export/(name+".json")).write_bytes(wire(q))
        row = dict(name=name, kind=s["kind"], objective=s["objective"], request_sha256=digest(q), oracle=oracle)
        if s["kind"] == "presented_map":
            row["manual_smith"] = manual(s, linear, checker)
            need(row["manual_smith"]["answer"] is oracle["answer"], (name, "manual baseline"))
            if old:
                old_run = manual(s, old, checker)
                need(old_run == row["manual_smith"], (name, "alpha.9 and current Smith baselines differ"))
                row["alpha9_smith_sha256"] = old_run["certificate_sha256"]
        samples = []
        for _ in range(args.samples):
            t = perf_counter_ns()
            answer = coordinator.solve(deepcopy(q), native)
            samples.append(perf_counter_ns()-t)
            need(answer["status"] == "checked", (name, answer["missing"]))
            receipt, proof = answer["verification"], answer["proof"]
            status = compare(name, s, oracle, answer)
            need(receipt["request_sha256"] == digest(q) and receipt["proof_sha256"] == digest(proof), name)
            need(row.setdefault("proof_sha256", digest(proof)) == digest(proof), "nonreproducible proof")
        native_check = native("composition", "check", dict(request=q, candidate=proof["candidate"]))
        need(native_check["status"] == "checked" and native_check["conclusion"] == receipt["conclusion"], name)
        row.update(status=status, conclusion=receipt["conclusion"], receipt_sha256=digest(receipt),
                   proof_bytes=len(wire(proof)), solve_ns=samples, solve_median_ns=median(samples))
        counts[status] += 1
        times.extend(samples)
        rows.append(row)
        batch.append([q, proof])
    diagnostics = []
    for row, (name, s, oracle) in zip(rows, cases, strict=True):
        if row["status"] != "unknown" or name not in (
                "no_scalar_unit", "sheared_product", "sheared_sum", "sum_after_failed_pivot"):
            continue
        alt, reason = alternate(name, s, solver)
        q = request(alt)
        need(q not in requests, name)
        answer = coordinator.solve(deepcopy(q), native)
        need(answer["status"] == "checked", name)
        status = compare(name, alt, oracle, answer)
        receipt, proof = answer["verification"], answer["proof"]
        need(status != "unknown" and receipt["request_sha256"] == digest(q), name)
        need(receipt["proof_sha256"] == digest(proof), name)
        diagnostics.append(dict(name=name, explanation=reason, status=status,
                                request_sha256=digest(q), proof_sha256=digest(proof),
                                receipt_sha256=digest(receipt), conclusion=receipt["conclusion"]))
        batch.append([q, proof])
    env = {k: v for k, v in os.environ.items() if not k.startswith("ENCABULATOR_")}
    result = subprocess.run([sys.executable, "-IB", Path(__file__).resolve(), "--check-batch"],
                            env=env, input=wire(batch), stdout=subprocess.PIPE, timeout=120, check=True)
    for row, (pin, elapsed) in zip(rows + diagnostics, json.loads(result.stdout), strict=True):
        need(pin == row["receipt_sha256"], row["name"])
        row["replay_ns"] = elapsed
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True)
    by_kind = {kind: dict(Counter(r["status"] for r in rows if r["kind"] == kind))
               for kind in sorted({r["kind"] for r in rows})}
    return dict(
        revision=sha.stdout.strip() if not sha.returncode else None, by_kind=by_kind,
        format="encabulator/new-problem-campaign-v1", seed=args.seed, samples=args.samples,
        platform=platform.platform(), python=platform.python_version(),
        campaign_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
        solver_sha256=sha256(solver.read_bytes()).hexdigest(), linear_sha256=sha256(linear.read_bytes()).hexdigest(),
        registry_sha256=digest(coordinator.v.REGISTRY), corpus_sha256=digest(requests),
        alpha9=dict(revision=ALPHA9, composition_route="absent",
                    supplied_binary_sha256=sha256(old.read_bytes()).hexdigest() if old else None,
                    matching_certificates=sum("alpha9_smith_sha256" in r for r in rows) if old else None,
                    scope="Smith primitive plus manual translation for the finite objectives only. "
                          "No historical binary timing or infinite baseline."),
        methodology="One solve includes planning, fresh native CLI subprocesses and independent acceptance. "
                    "Replay uses one fresh Python checker process per batch and excludes startup. "
                    "Each proof is also challenged by a resealed arithmetic mutation and a different request.",
        totals=dict(**counts, correct_decisions=len(rows)-counts["unknown"], incorrect_decisions=0,
                    manual_smith_matches=sum("manual_smith" in r for r in rows),
                    independent_replays=len(rows), rejected_mutations=len(rows), rejected_substitutions=len(rows),
                    proof_bytes=sum(r["proof_bytes"] for r in rows), solve_median_ns=median(times),
                    replay_median_ns=median(r["replay_ns"] for r in rows)),
        diagnostics=dict(scope="New questions under external reductions, excluded from all primary scores. "
                               "Each has its own replay and negative controls. Original receipts are unchanged.",
                         cases=diagnostics),
        cases=rows)


if __name__ == "__main__":
    if sys.argv[1:] == ["--check-batch"]:
        report = replay(json.load(sys.stdin))
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("solver", type=Path)
        parser.add_argument("--linear", type=Path, help="encabulator-linear CLI, defaults to sibling of solver")
        parser.add_argument("--alpha9-linear", type=Path, help="separate alpha.9 linear binary for replay")
        parser.add_argument("--samples", type=int, default=3)
        parser.add_argument("--seed", type=int, default=SEED)
        parser.add_argument("--export", type=Path, help="new directory for the original requests")
        args = parser.parse_args()
        need(args.samples > 0, "positive sample count required")
        report = campaign(args)
    sys.stdout.buffer.write(wire(report))
