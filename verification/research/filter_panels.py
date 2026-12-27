"""Replay the two field experiments on generated inputs. Requires NumPy and SciPy."""
import argparse
from fractions import Fraction as Q
import hashlib
import json
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "companions/discovery"), str(ROOT / "verification")]

from check_proof_v1 import replay
from qa.integration.filter import regenerate
from research.panel_replay import MATRICES
from strategy.check import admit
from strategy.engine import solve
from analysis.positive_real import BOUNDS, encode_filter, encode_optimum
from analysis.positive_real_lp import recover

# Require every previously certified instance. Extra successful searches are welcome.
# The historical 9/8 targets come directly from the independent pinned inventory.
RATIOS = {
    (33, 32): {16: "0", 32: "0", 128: "19", 256: "0", 512: "1", 1024: "24"},
    (17, 16): {16: "0", 32: "0", 64: "1", 512: "2", 1024: "21", 4096: "2798522/6367"},
    (13, 12): {16: "0", 32: "0"},
    (9, 8): {},
    (7, 6): {16: "4", 32: "37/2", 64: "313/6", 128: "55290/493"},
    (6, 5): {16: "1", 32: "47/4", 64: "75/11", 512: "16985119367/1233414"},
    (5, 4): {16: "0", 32: "0", 64: "0", 128: "4", 256: "9", 512: "467/5",
             1024: "24542/43", 2048: "5331257/1592"},
}


def check(condition, case):
    if not condition:
        raise ValueError(f"field regression at {case}")


def verify(problem, witness, value):
    goal = dict(type="positiveRealFilterOptimum", value=value,
                problemSha256=hashlib.sha256(regenerate.wire(problem)).hexdigest())
    packet = encode_optimum(problem, witness, goal)
    check(replay(json.loads(packet), goal, allow_filter=True) == goal, goal)
    return hashlib.sha256(packet).hexdigest()


def small():
    rng = random.Random(20261215)
    proofs = hashlib.sha256()
    for i in range(1000):
        matrix = [(rng.randint(-25, 25), rng.randint(-25, 25)) for _ in range(rng.randint(3, 16))]
        # The degree-one feasible set is [-1,1]. Check every affine breakpoint.
        x = {Q(-1), Q(1)} | {Q(-c, m) for c, m in matrix if m and abs(c) <= abs(m)}
        value = min(sum(max(0, s*(c+m*t)) for c, m in matrix) for s in (-1, 1) for t in x)
        p = regenerate.problem(matrix)
        request = dict(p, dimension=2)
        result = solve(request, "auto", 2_000_000, 12_288, policy="research")
        check(result["status"] == "verified" and result["result"]["value"] == str(value), i)
        evidence = result["evidence"]
        check(admit(request, evidence)["result"] == result["result"], i)
        proofs.update(bytes.fromhex(verify(p, evidence["proof"]["certificate"], str(value))))
    check(proofs.hexdigest() == "800ba51bec38b539ba40ee566a3bed87112172c9ed09eff38d3528452932ed38",
          "seeded proof bytes changed")
    return dict(seed=20261215, verified=1000, orderedProofDigestsSha256=proofs.hexdigest())


def scales(out_dir=None, *, refine=False):
    pinned = json.loads((ROOT / "qa/integration/filter/expected.json").read_bytes())
    check(set(pinned) == set(map(str, range(4, 13))), "historical cases")
    records = []
    sources = {}
    tables = regenerate.cell_tables(4096, RATIOS)
    for (u, v), expected in RATIOS.items():
        table = tables[u, v]
        for exponent in range(4, 13):
            h = 1 << exponent
            matrix = regenerate.coefficients(table, exponent)
            problem = regenerate.problem(matrix)
            answer = recover(matrix, allow_bounds=True)
            if refine and answer["status"] == "bounded":
                from analysis.positive_real_refinement import tighten
                original = answer["goal"]
                packet = encode_filter(problem, answer["witness"], original)
                check(replay(json.loads(packet), original, allow_bounds=True) == original, (u, v, h))
                answer = tighten(problem, answer)
                candidate = answer["goal"]
                check(Q(original["lower"]) <= Q(candidate["lower"]) <= Q(candidate["upper"])
                      <= Q(original["upper"]), (u, v, h))
            case = dict(height=h, ratio=f"{u}/{v}", status=answer["status"], attempts=answer["attempts"])
            required = pinned[str(exponent)]["goal"]["value"] if (u, v) == (9, 8) else expected.get(h)
            check(answer["status"] in ("verified", "bounded"), case)
            goal = answer["goal"]
            check(goal["problemSha256"] == hashlib.sha256(regenerate.wire(problem)).hexdigest(), case)
            case.update(problemSha256=goal["problemSha256"], referenceOptimum=required is not None)
            sources[f"{u}-{v}-{h}"] = goal["problemSha256"]
            packet = encode_filter(problem, answer["witness"], goal)
            if answer["status"] == "verified":
                check(goal["type"] == "positiveRealFilterOptimum", case)
                check(replay(json.loads(packet), goal, allow_filter=True) == goal, case)
                case["value"] = goal["value"]
                if required is not None:
                    check(goal["value"] == required, case)
                lo = hi = Q(goal["value"])
            else:
                check(required is None and goal["type"] == BOUNDS, case)
                check(replay(json.loads(packet), goal, allow_bounds=True) == goal, case)
                lo, hi = Q(goal["lower"]), Q(goal["upper"])
                case.update(lower=goal["lower"], upper=goal["upper"])
            precision = 10**13 if refine else 10**7
            check(0 <= lo <= hi and (lo == hi or (hi-lo)*precision < lo), case)
            if (u, v, h) == (6, 5, 128):
                check(lo == hi == Q(1505746, 12959), case)
            case.update(exact=lo == hi, proofSha256=hashlib.sha256(packet).hexdigest())
            if out_dir is not None:
                dest = out_dir / f"{u}-{v}-{h}"
                dest.mkdir()
                (dest / "goal.json").write_bytes(regenerate.wire(goal))
                (dest / "proof.json").write_bytes(packet)
                if "contacts" in answer:
                    (dest / "contacts.json").write_bytes(regenerate.wire(answer["contacts"]))
            records.append(case)
    check(len(sources) == 63 and hashlib.sha256(regenerate.wire(sources)).hexdigest() == MATRICES,
          "arithmetic matrix inventory")
    check(sum(r["referenceOptimum"] for r in records) == 39 and sum(r["exact"] for r in records) >= 40,
          "arithmetic exact coverage")
    return records


def compare_packets(records):
    """Report LP basis changes independently of exact verification on all original problems."""
    # The 37 original packets and the first two contact optima in fixed panel order.
    reference = "27b02098855436081a8cf8406dd4df64fc20566178148f5a24013a0148f299b6"
    known = [bytes.fromhex(r["proofSha256"]) for r in records if r["referenceOptimum"]]
    digest = hashlib.sha256(b"".join(known)).hexdigest()
    return dict(count=len(known), orderedProofDigestsSha256=digest, matchesReference=digest == reference)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out-dir", type=Path, help="new directory for all arithmetic goals and portable packets")
    cli.add_argument("--refine", action="store_true",
                     help="also replay the original intervals and require a relative gap below 1e-13")
    args = cli.parse_args()
    target = args.out_dir
    if target is not None:
        target.mkdir(parents=True)
    seeded = small()
    records = scales(target, refine=args.refine)
    report = dict(small=seeded, scales=records, lpReference=compare_packets(records))
    if args.refine:
        report["refinement"] = dict(tightened=sum(
            any(step.get("method") == "active-set" for step in row["attempts"]) for row in records),
            relativeGapBelow="1e-13")
    if target is not None:
        (target / "filter-panels.json").write_bytes(regenerate.wire(report))
    print(json.dumps(report, indent=2, sort_keys=True))
