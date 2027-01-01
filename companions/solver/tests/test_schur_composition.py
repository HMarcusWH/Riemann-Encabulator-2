"""Cross-check integral composition using closed-form 2-by-2 lattice oracles.

Run with a path to encabulator-solver. No Lean installation is required.
"""

from collections import Counter
from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import gcd
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
SPEC = spec_from_file_location("composition", ROOT / "companions/discovery/composition.py")
c = module_from_spec(SPEC)
SPEC.loader.exec_module(c)
v = c.v
EXAMPLE = c.read(ROOT / "companions/solver/examples/composition/integral_schur.json")
if not __debug__:
    raise RuntimeError("Enable assertions for qualification")


def rejects(func, *args):
    try:
        func(*args)
    except OverflowError as exc:
        assert "budget" in str(exc)
        return
    except (ValueError, RuntimeError) as exc:
        # A crash is not a successful refusal.
        assert str(exc) and "panicked" not in str(exc), exc
        return
    raise AssertionError(f"invalid change accepted by {func.__name__}")


def request(**changes):
    q = deepcopy(EXAMPLE)
    q["objective"]["formal"] = False
    q["objects"][q["subject"]].update(changes)
    return q


def replay(native, q, proof):
    check = v.check(q, proof)
    candidate = proof["candidate"]
    rust = native("composition", "check", dict(request=q, candidate=candidate))
    assert rust["status"] == "checked" and check["status"] == "verified"
    assert rust["request_sha256"] == check["request_sha256"] == v.digest(q)
    assert rust["candidate_sha256"] == v.digest(candidate)
    assert not rust["formal"] and not check["formal"] and not rust["requires_lean"]
    assert v.raw(rust["conclusion"]) == v.raw(check["conclusion"])
    return check


def run(native, q):
    answer = c.solve(q, native)
    assert answer["status"] == "checked", answer
    proof = answer["proof"]
    check = replay(native, q, proof)
    assert check == answer["verification"]
    conclusion = check["conclusion"]
    assert check["objective_met"] is answer["objective_met"] is (conclusion["cancelled"] > 0)
    return conclusion, proof


def exhaustive(native):
    # Over Z, elementary divisors in dimension two are determined by the
    # gcds of entries and of maximal minors. Test a prescribed right-hand
    # side using Cramer's rule or primitive line membership in rank one.
    counts, members = Counter(), Counter()
    for a, b, d, e in product(range(-2, 3), repeat=4):
        det, scale = a * e - b * d, gcd(a, b, d, e)
        diag = [scale] if scale else []
        if det:
            diag.append(abs(det) // scale)
        u, w = 1, 2
        minors = (u * e - b * w, a * w - d * u)
        if det:
            member = all(m % det == 0 for m in minors)
        elif scale:
            member = not any(minors) and gcd(u, w) % scale == 0
        else:
            member = u == w == 0
        matrix = [[str(a), str(b)], [str(d), str(e)]]
        q = request(
            weights=[[0, 0], [0, 0]], index=None, pivot=None, differentials=[matrix], rhs=[str(u), str(w)]
        )
        root, _ = run(native, q)
        assert root["smith_diagonal"] == list(map(str, diag)), matrix
        assert root["image_member"] is member, matrix
        assert root["cancelled"] == diag.count(1), matrix
        residual = root["reduced"]["differentials"][0]
        if root["cancelled"] == 2:
            assert residual == []
        if root["cancelled"] == 1:
            assert residual == [[str(abs(det))]]
        counts[root["cancelled"]] += 1
        members[member] += 1
    assert sum(counts.values()) == 625
    print(
        "PASS 625 integral matrices, cancellations",
        sorted(counts.items()),
        "image members",
        members[True],
        "nonmembers",
        members[False],
        flush=True,
    )


def reseal(q, proof):
    """Refresh all hashes after a substitution, including every dependency."""
    s = v.validate(q)
    candidate = proof["candidate"]
    choice = v.selected(q, s, candidate["rule"], candidate["strategy"])
    goals = v.questions(q, s, choice)
    proof.update(request_sha256=v.digest(q), subject_sha256=v.digest(s), plan_sha256=v.digest(choice))
    pins = {}
    for node in candidate["nodes"]:
        node["goal_sha256"] = v.digest(goals[node["id"]])
        for parent in node["parents"]:
            parent["receipt_sha256"] = pins[parent["id"]]
        pins[node["id"]] = v.digest(node)


def refused(native, q, proof):
    rejects(v.check, q, proof)
    rejects(native, "composition", "check", dict(request=q, candidate=proof["candidate"]))


def edit(obj, path, value):
    for key in path[:-1]:
        obj = obj[key]
    assert v.raw(obj[path[-1]]) != v.raw(value), path
    obj[path[-1]] = value


def attacks(native):
    q = request()
    root, proof = run(native, q)
    assert root["smith_diagonal"] == ["1", "2"] and root["cancelled"] == 1
    assert root["image_member"] is False
    assert root["reduced"]["differentials"] == [[["2"]]]
    # Valid different image obstruction passes when every dependency is resealed.
    alternate = deepcopy(proof)
    ev = alternate["candidate"]["nodes"][0]["evidence"]["response"]
    ev["obstruction"] = [str(-int(x)) for x in ev["obstruction"]]
    refused(native, q, alternate)
    reseal(q, alternate)
    assert replay(native, q, alternate)["conclusion"] == root
    changes = [
        ((0, "smith", "u_inverse", 0, 0), "0"),
        ((0, "smith", "v_inverse", 1, 1), "0"),
        ((0, "smith", "rank"), 1),
        ((0, "smith", "diagonal", 1), "1"),
        ((0, "response", "modulus"), "0"),
        ((0, "response", "obstruction"), ["0", "0"]),
        ((0, "response"), {"solution": ["-1/2", "1/2"]}),
        ((0, "response"), {"solution": ["0", "1"]}),
        ((1, "blocks", 0, "smith", "diagonal", 0), "2"),
        ((1, "blocks", 0, "weight"), False),
        ((1, "columns", 0), 1),
        ((1, "rows", 0), False),
        ((1, "cancelled"), True),
        ((1, "inverse", 0, 0), "-1"),
        ((1, "projection", 1, 0, 0), "0"),
        ((1, "inclusion", 0, 0, 0), "0"),
        ((1, "homotopy", 0, 0, 0), "0"),
        ((1, "reduced", "weights", 1, 0), 0),
        ((1, "reduced", "differentials", 0, 0, 0), "1"),
        ((2, "direction"), "surjection"),
        ((2, "transport"), ["exact_couple", "pages", "RE_infinity"]),
        ((2, "image_member"), 0),
        ((2, "reduced", "index", "absolute", 1, 0), 0),
        ((2, "reduced", "index", "assembly"), "product"),
    ]
    for (node, *path), value in changes:
        bad = deepcopy(proof)
        edit(bad["candidate"]["nodes"][node]["evidence"], path, value)
        reseal(q, bad)
        refused(native, q, bad)
    substitutions = [
        (("index", "assembly"), "completion"),
        (("index", "linear"), [[-1, -1], [-1, -1]]),
        (("pivot", "columns"), [1]),
        (("rhs",), ["1", "1"]),
        (("differentials", 0, 1, 1), "5"),
        (("weights", 1, 0), 1),
    ]
    for path, value in substitutions:
        changed, bad = request(), deepcopy(proof)
        edit(changed["objects"][changed["subject"]], path, value)
        reseal(changed, bad)
        refused(native, changed, bad)
    for attack in ("swap", "hint", "duplicate", "orphan"):
        bad = deepcopy(proof)
        edges = bad["candidate"]["nodes"][2]["parents"]
        if attack == "swap":
            edges.reverse()
        elif attack == "hint":
            edges[0]["role"] = "hint"
        elif attack == "duplicate":
            edges[1] = edges[0]
        else:
            edges.pop()
        refused(native, q, bad)
    print(
        "PASS",
        len(changes),
        "resealed evidence attacks,",
        len(substitutions),
        "source substitutions, stale parent, alternate valid witness and 4 edge attacks",
        flush=True,
    )


def indexed(native):
    for assembly in ("product", "completion", "direct_sum"):
        idx = dict(assembly=assembly, absolute=[[-4, -4], [-4, -1]], linear=[[-1, -1], [-1, -4]])
        result, _ = run(native, request(index=idx))
        assert result["cancelled"] == 1
        assert result["reduced"]["index"] == dict(
            assembly=assembly, absolute=[[-4], [-1]], linear=[[-1], [-4]]
        )
        # Although D preserves filtration, the inverse of the initial
        # unit would lower it away from n = 0. No strict cancellation.
        new = dict(idx, absolute=[[-4, -4], [-3, -1]])
        result, _ = run(native, request(index=new))
        assert result["cancelled"] == 0
    # Rank order alone cannot detect a failure on one ray. The bad
    # inequality below first appears beyond a billion indices.
    for slope in (-1, 1):
        idx = dict(assembly="direct_sum", absolute=[[0, 0], [0, 1]], linear=[[0, 0], [slope, 0]])
        q = request(weights=[[0, 0], [10**9, 1]], index=idx)
        rejects(v.validate, q)
        rejects(native, "composition", "plan", q)
    # The joint inverse can have nontrivial off-weight entries. Verify
    # its reconstruction in the original coordinates and test bit growth.
    large = str(10**100 + 1)
    q = request(
        index=None, weights=[[-1, 3], [-1, 3]], pivot=None, differentials=[[["1", "0"], [large, "1"]]]
    )
    root, proof = run(native, q)
    assert root["cancelled"] == 2 and root["image_member"]
    assert proof["candidate"]["nodes"][1]["evidence"]["homotopy"] == [[["1", "0"], ["-" + large, "1"]]]
    print("PASS all 3 assemblies, both late crossings, unequal slopes and a 333-bit inverse", flush=True)


def complexes(native):
    # The degree-one differential is flanked by nonzero maps. The Schur
    # reduction must change the neighboring source and target coordinates.
    q = request(
        weights=[[0], [0, 0], [0, 0], [0]],
        index=None,
        degree=1,
        differentials=[[["-1"], ["1"]], [["1", "1"], ["2", "2"]], [["2", "-1"]]],
        rhs=["3", "6"],
    )
    root, proof = run(native, q)
    assert root["image_member"] and root["cancelled"] == 1
    assert root["reduced"]["differentials"] == [[["1"]], [["0"]], [["-1"]]]
    for k in (0, 2):
        bad = deepcopy(proof)
        bad["candidate"]["nodes"][1]["evidence"]["reduced"]["differentials"][k] = [["1" if k else "-1"]]
        reseal(q, bad)
        refused(native, q, bad)
        changed = deepcopy(q)
        changed["objects"][q["subject"]]["differentials"][k][0][0] = "0"
        rejects(v.validate, changed)
        rejects(native, "composition", "plan", changed)
    # No individual entry is a unit. The Bézout combination is essential.
    q = request(
        weights=[[0] * 3, [0] * 2],
        index=None,
        pivot=None,
        differentials=[[["2", "3", "4"], ["4", "6", "8"]]],
        rhs=["1", "2"],
    )
    root, _ = run(native, q)
    assert root["image_member"] and root["cancelled"] == 1
    assert root["reduced"]["differentials"] == [[["0", "0"]]]
    q["objects"][q["subject"]]["pivot"] = dict(rows=[0], columns=[0])
    root, _ = run(native, q)
    assert root["cancelled"] == 0 and root["image_member"]
    q["objects"][q["subject"]].update(rhs=["0", "2"], pivot=None)
    root, proof = run(native, q)
    assert not root["image_member"] and root["cancelled"] == 1
    assert proof["candidate"]["nodes"][0]["evidence"]["response"]["modulus"] == "0"
    for w, matrix, rhs, member in [
        ([[], []], [], [], True),
        ([[], [0]], [[]], ["1"], False),
        ([[0], []], [], [], True),
        ([[0], [0]], [["-2"]], None, None),
    ]:
        root, _ = run(native, request(index=None, weights=w, differentials=[matrix], rhs=rhs, pivot=None))
        assert root["image_member"] is member and root["cancelled"] == 0
    print(
        "PASS neighboring degrees, rectangular pivots, free obstruction, empty maps and omitted RHS",
        flush=True,
    )


def budget_refused(native, q, proof):
    rejects(v.check, q, proof)
    try:
        native("composition", "check", dict(request=q, candidate=proof["candidate"]))
    except OverflowError as exc:
        assert "budget" in str(exc)
    else:
        raise AssertionError("native replay missed the bit limit")


def bit_limits(native):
    # All submitted factors fit in two bits but the residual has a -5.
    q = request(
        weights=[[0] * 3, [0] * 3],
        index=None,
        rhs=None,
        differentials=[[["1", "2", "2"], ["2", "0", "-1"], ["1", "0", "0"]]],
    )
    root, proof = run(native, q)
    assert root["reduced"]["differentials"][0][0][1] == "-5"
    q["limits"]["max_bits"] = 2
    reseal(q, proof)
    budget_refused(native, q, proof)
    # A pure Smith replay may use an internal U D containing 4 although
    # every witness, pivot operation and result fits in two bits.
    q = request(weights=[[0, 0], [0, 0]], index=None, rhs=None, differentials=[[["1", "0"], ["2", "2"]]])
    q["limits"]["max_bits"] = 2
    root, proof = run(native, q)
    f, g = [["1", "0"], ["2", "1"]], [["1", "0"], ["-2", "1"]]
    smith = proof["candidate"]["nodes"][0]["evidence"]["smith"]
    smith.update(u=f, v=g, u_inverse=g, v_inverse=f)
    reseal(q, proof)
    assert replay(native, q, proof)["conclusion"] == root
    # The same growth during a change of cochain coordinates is charged,
    # even with an empty set of Smith units.
    q = request(
        weights=[[0, 0], [0, 0]], index=None, rhs=None, pivot=None, differentials=[[["2", "0"], ["2", "2"]]]
    )
    root, proof = run(native, q)
    u, ui = [["1", "0"], ["1", "1"]], [["1", "0"], ["-1", "1"]]
    data = proof["candidate"]["nodes"][1]["evidence"]
    data["blocks"][0]["smith"].update(u=u, v=g, u_inverse=ui, v_inverse=f)
    data.update(projection=[f, u], inclusion=[g, ui])
    reseal(q, proof)
    assert replay(native, q, proof)["conclusion"] == root
    q["limits"]["max_bits"] = 2
    reseal(q, proof)
    budget_refused(native, q, proof)
    print("PASS bit limits for residuals, Smith scratch arithmetic and pivot coordinates", flush=True)


def guards(native):
    for path, value in [
        (("pivot", "columns"), [0, 0]),
        (("pivot", "rows"), [0, 1]),
        (("pivot", "rows"), [2]),
        (("index", "absolute", 0), [0]),
        (("index", "linear", 1, 0), True),
        (("index", "linear", 0, 0), 10**9 + 1),
        (("index", "assembly"), "unspecified"),
        (("degree",), True),
        (("weights", 1, 0), -1),
        (("differentials", 0, 0, 0), "01"),
        (("differentials", 0, 0, 0), 1),
        (("rhs", 0), "-0"),
        (("rhs", 0), str(1 << 4096)),
        (("ring",), "Q"),
    ]:
        q = request()
        edit(q["objects"][q["subject"]], path, value)
        rejects(v.validate, q)
        rejects(native, "composition", "plan", q)
    for k in ("max_nodes", "max_depth", "max_attempts", "construct_work", "replay_work", "max_bits"):
        q = request()
        q["limits"][k] = 1
        opened = c.solve(q, native)
        assert opened["status"] == "open" and opened["proof"] is None, k
    for op in EXAMPLE["policy"]["allowed_operations"]:
        q = request()
        q["policy"]["allowed_operations"].remove(op)
        opened = c.solve(q, native)
        assert opened["status"] == "open" and op in opened["missing"]
    # A valid proof can outlive a tighter independent-review budget. Give
    # the last case enough structural work to reach integral arithmetic.
    q = request()
    _, proof = run(native, q)
    for key, limit, cause in [
        ("max_result_bytes", len(v.raw(proof)) - 1, "proof byte limit"),
        ("replay_work", 1, "structural"),
        ("replay_work", 7 + len(v.raw(proof)) // 64, "integral replay work"),
    ]:
        tight = deepcopy(q)
        tight["limits"][key] = limit
        reseal(tight, proof)
        try:
            v.check(tight, proof)
        except OverflowError as exc:
            assert cause in str(exc), exc
        else:
            raise AssertionError("independent review exceeded its allocation")
    print("PASS 14 malformed inputs, six resource interruptions and three disabled operations", flush=True)
    print("PASS byte, structural and arithmetic review limits remain distinguishable", flush=True)



def peeled(rows, cols, diagonal):
    """Synthetic unit lower triangular shear of a rectangular Smith form."""
    data = [
        [str(z) if j <= i and not (i == 58 and j < 7) else "0"
         for j, z in enumerate(diagonal + [0] * (cols - len(diagonal)))]
        for i in range(rows)
    ]
    return dict(kind="integral_schur", ring="Z", degree=0, index=None, rhs=None,
                differentials=[data], weights=[[0]+[1]*(n-1) for n in (cols, rows)],
                pivot=dict(rows=[0], columns=[0]))


def source_request(source):
    q = c.read(ROOT / "companions/solver/examples/composition/contracted_convergence.json")
    q["objects"][q["subject"]]["source"] = source
    q["objective"]["formal"] = False
    q["limits"].update(construct_work=10**7, replay_work=10**7, max_result_bytes=8 << 20)
    return q


def adjacent(*ranks):
    """Two nonzero differentials with disjoint middle coordinates."""
    maps = [[["0"] * n for _ in range(m)] for n, m in zip(ranks, ranks[1:])]
    maps[0][1][0] = "3"
    maps[1][0][0], maps[1][1][2] = "1", "2"
    return request(weights=[[0] * n for n in ranks], index=None, rhs=None,
                   degree=1, differentials=maps)


def schur_limits(native, binary):
    import subprocess
    import tempfile

    binary = Path(binary).resolve()
    for rows, cols in [(32, 1), (33, 1), (65, 1), (128, 26), (128, 128)]:
        q = request(**peeled(rows, cols, [1]))
        v.validate(q)
        assert native("composition", "plan", q)["missing"] == []
    full = adjacent(128, 128, 128)
    v.validate(full)
    assert native("composition", "plan", full)["missing"] == []
    for q in (request(**peeled(129, 1, [1])), request(**peeled(1, 129, [1])),
              adjacent(128, 128, 128, 1)):
        rejects(v.validate, q)
        rejects(native, "composition", "plan", q)

    # Reproduce the reported 267-generator shape, including a CLI budget stop.
    q = adjacent(37, 115, 115)
    q["limits"].update(construct_work=200_000_000, replay_work=100_000_000,
                       max_result_bytes=8 << 20)
    low = deepcopy(q)
    low["limits"].update(construct_work=50_000_000, replay_work=20_000_000)
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        tool = [sys.executable, "-IB", c.__file__]
        (work / "low.json").write_bytes(v.raw(low))
        (work / "full.json").write_bytes(v.raw(q))
        receipt = subprocess.check_output(
            [*tool, "solve", "--solver", binary, "--request", "low.json", "--out", "open"],
            cwd=work, timeout=120)
        assert c.decode(receipt)["format"] == "encabulator/composition-resume-v1"
        stopped = c.read(work / "open/result.json")
        assert stopped["trace"][-1]["limit"] == "replay_work"
        (work / "receipt.json").write_bytes(receipt)
        checked = subprocess.check_output(
            [*tool, "resume", "--solver", binary, "--request", "full.json", "--case", "open",
             "--receipt", "receipt.json", "--out", "resumed"], cwd=work, timeout=120)
        spent = c.read(work / "resumed/result.json")["work"]
        assert spent["replay"] > stopped["work"]["replay"] > 0
        proof = c.read(work / "resumed/proof.json")
        result = replay(native, q, proof)
        assert result == c.decode(checked)
        root = result["conclusion"]
        assert root["cancelled"] == 1 and root["smith_diagonal"] == ["1", "2"]
        assert list(map(len, root["reduced"]["weights"])) == [37, 114, 114]
        first, second = root["reduced"]["differentials"]
        assert first[0][0] == "3" and second[0][1] == "2"
    print("PASS 37/115/115 Schur CLI interruption, resume and independent replay", flush=True)

    factors = [1]*16 + [2]*8 + [6, 9549401004022358018676]
    core = peeled(59, 26, factors)
    assert sum(x != "0" for row in core["differentials"][0] for x in row) == 1202
    q = source_request(core)
    direct = request(**core)
    direct["limits"].update(q["limits"])
    claim, _ = run(native, direct)
    assert claim["cancelled"] == 1 and claim["smith_diagonal"] == list(map(str, factors))
    answer = c.solve(q, native)
    assert answer["status"] == "checked" and answer["objective_met"]
    proof = answer["proof"]
    root = replay(native, q, proof)["conclusion"]
    assert root["torsion"] == list(map(str, factors[16:]))
    bad = deepcopy(proof)
    bad["candidate"]["nodes"][-1]["evidence"]["torsion"].pop()
    rejects(v.check, q, bad)
    rejects(native, "composition", "check", dict(request=q, candidate=bad["candidate"]))
    print("PASS synthetic 59x26, 1202 entries, both 3-primary factors", answer["work"], flush=True)

    small = source_request(peeled(31, 27, [1]*17 + [2]*8))
    for key, limit in [("construct_work", 1000), ("max_bits", 1), ("replay_work", 10**6)]:
        low = deepcopy(small)
        low["limits"][key] = limit
        stop = native("composition", "solve", low)
        assert stop["status"] == "open" and stop["candidate"] is None
        assert stop["missing"] == ["budget"] and any(
            t.get("limit") == key for t in stop["trace"] if t["event"] == "interrupted"
        ), stop["trace"]
    leaf, = stop["checkpoint"]["leaves"].values()
    src = small["objects"][small["subject"]]["source"]
    assert v.load("check_integral_schur").check(src, leaf, 4096, 10**6)[1]
    fresh = c.solve(small, native)
    resumed, _ = c.run(small, native, None, stop["checkpoint"])
    assert fresh["status"] == resumed["status"] == "checked"
    assert fresh["proof"] == resumed["proof"]
    assert fresh["verification"]["conclusion"]["torsion"] == ["2"]*8
    print("PASS 31x27 leaf, budget diagnostics, fresh and resumed proof", fresh["work"], flush=True)

    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "subject.json"
        path.write_bytes(v.raw(core))
        proc = subprocess.run([binary, "integral-solve", "--request", path],
                              capture_output=True, timeout=30)
        assert proc.returncode == 2 and not proc.stdout
        error = c.decode(proc.stderr)["error"]
        assert all(k in error for k in (*v.IC, "integral_schur", "compose-solve",
                                       "encabulator/composition-request-v1"))
    print("PASS Schur size boundaries and integral-solve guidance", flush=True)


if __name__ == "__main__":
    backend = c.backend(sys.argv[1])
    schur_limits(backend, sys.argv[1])
    attacks(backend)
    indexed(backend)
    complexes(backend)
    bit_limits(backend)
    guards(backend)
    exhaustive(backend)
