"""Recheck the filter and weighted stream workloads on two trusted source trees.

Pass --baseline ROOT --candidate ROOT --panels DIR. Generate DIR beforehand with
verification/research/filter_panels.py --out-dir DIR. Run with NumPy and SciPy,
using one numerical backend thread. The process CPU samples exclude I/O to read
the arithmetic packets, inputs and answer comparisons. The dense solve includes
reading its weight stream. This script never modifies either checkout.
"""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
from time import process_time

RATIOS = [(33, 32), (17, 16), (13, 12), (9, 8), (7, 6), (6, 5), (5, 4)]


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def measure(root, packets, dense):
    sys.path[:0] = [str(root), str(root / "companions/discovery"), str(root / "verification")]
    from qa.integration.filter import regenerate
    import check_proof_v1 as oracle
    results = {}
    start = process_time()
    cells = regenerate.cell_tables(4096, RATIOS)
    results["cells"] = process_time() - start
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    outcomes = {"cell_hash": digest([cells[key] for key in RATIOS]),
                "cell_count": sum(map(len, cells.values()))}
    meters = []

    class Meter(oracle.FilterBudget):
        def __init__(self):
            super().__init__()
            meters.append(self)

    oracle.FilterBudget = Meter
    files = sorted(packets.glob("*/proof.json"))
    require(len(files) == 63, "unexpected packet count")
    replay_cpu = 0
    charges = []
    for path in files:
        proof = json.loads(path.read_bytes())
        goal = json.loads(path.with_name("goal.json").read_bytes())
        start = process_time()
        actual = oracle.replay(proof, goal, allow_filter=True, allow_bounds=True)
        replay_cpu += process_time() - start
        require(actual == goal and len(meters) == 1, "failed packet replay")
        charges.append(1_000_000 - meters.pop().left)
    results["replay"] = replay_cpu
    outcomes["work_hash"] = digest(charges)

    from analysis.positive_real_lp import recover
    import scipy.optimize
    from strategy.common import MAX_BITS
    from strategy.engine import solve
    for u, v in ((7, 6), (33, 32), (9, 8)):
        matrix = regenerate.coefficients(cells[u, v], 12)
        name = f"{u}-{v}-4096"
        start = process_time()
        reply = recover(matrix, allow_bounds=True)
        results[name] = process_time() - start
        require(reply["status"] in ("bounded", "verified"), name)
        outcomes[name] = digest([reply["goal"], reply["witness"]])
    scales = {}
    for value in (10**18, Fraction(1, 10**8), Fraction(1, 10**10)):
        probe = recover([[2 * value, value], [-2 * value, value]])
        scales[str(value)] = probe["status"]
        if probe["status"] == "verified":
            require(probe["goal"]["value"] == str(value), "incorrect scaled objective")
    stream = json.loads((dense / "stream.json").read_bytes())
    start = process_time()
    checked = solve(stream, "auto", 10_000_000, MAX_BITS, policy="research",
                    weights_file=dense / "weights.txt")
    results["dense"] = process_time() - start
    require(checked["status"] == "verified" and checked["result"]["value"] == ["117973", "33861"],
            "dense result differs")
    outcomes["dense"] = checked["result"]["value"]
    return dict(cpu_seconds=results, rss_kib_after_cells=rss, outcomes=outcomes, scale_probes=scales)


def compare(args):
    with tempfile.TemporaryDirectory() as work:
        dense = Path(work) / "weighted"
        subprocess.run([sys.executable, "-IB", args.candidate /
                        "companions/discovery/strategy/examples/weighted_words.py", dense], check=True,
                       stdout=subprocess.DEVNULL)
        pairs, expected = [], None
        for index in range(3):
            pair = {}
            order = ("baseline", "candidate")
            for label in (order if index % 2 == 0 else order[::-1]):
                command = [sys.executable, "-IB", __file__, "--worker", getattr(args, label),
                           args.panels, dense]
                row = json.loads(subprocess.check_output(command))
                expected = expected or row["outcomes"]
                require(row["outcomes"] == expected, "different checked answers, charges or inputs")
                pair[label] = row
            pairs.append(pair)
        return pairs


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        print(json.dumps(measure(*map(Path, sys.argv[2:]))))
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        for arg in ("baseline", "candidate", "panels"):
            parser.add_argument("--" + arg, type=Path, required=True)
        print(json.dumps(compare(parser.parse_args()), indent=2))
