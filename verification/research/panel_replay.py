"""Pin every arithmetic matrix separately from the solver and exercise installed consumers."""
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from check_proof_v1 import canonical, read_wire, replay, require

ROOT = Path(__file__).resolve().parents[2]
# SHA-256 of the canonical {ratio-height: problemSha256} map for the seven
# ratios and nine heights. Never pin a numerical optimizer's active basis.
MATRICES = "78ee27abd7a986e3ac17413483253485aac02c662d2072daf49013b18fc5a7fd"
BOUNDS = "positiveRealFilterBoundsV1"


def check_matrix_inventory(directory):
    sources = {}
    exact = 0
    for u, v in [(33, 32), (17, 16), (13, 12), (9, 8), (7, 6), (6, 5), (5, 4)]:
        for j in range(4, 13):
            key = f"{u}-{v}-{2**j}"
            goal = read_wire(directory / key / "goal.json")
            sources[key] = goal["problemSha256"]
            if goal["type"] == BOUNDS:
                l, h = Fraction(goal["lower"]), Fraction(goal["upper"])
            else:
                require(goal["type"] == "positiveRealFilterOptimum", "unexpected panel rule")
                l = h = Fraction(goal["value"])
            require(0 <= l <= h and (h == l or (h-l)*10**7 < l), "panel precision drift")
            exact += l == h
    require(sha256(canonical(sources)).hexdigest() == MATRICES and exact >= 40, "panel coverage drift")
    return sources


def bind_report(directory, records):
    """Connect generated inputs and proofs to the actual installed replay."""
    path = directory / "filter-panels.json"
    data = read_wire(path)
    cases = data["scales"]
    require(len(cases) == len(records) == 63, "incomplete arithmetic panel")
    seen = set()
    for case, record in zip(cases, records, strict=True):
        key = case["ratio"].replace("/", "-") + "-" + str(case["height"])
        # Derive paths from the independently enumerated consumer inventory.
        require(record["id"] == "panel-" + key and key not in seen, "wrong or repeated case")
        seen.add(key)
        goal = read_wire(directory / key / "goal.json")
        exact = goal["type"] != BOUNDS or goal["lower"] == goal["upper"]
        fields = ("lower", "upper") if goal["type"] == BOUNDS else ("value",)
        require(case["proofSha256"] == record["proofSha256"] and
                record["goalSha256"] == sha256(canonical(goal)).hexdigest() and
                goal["problemSha256"] == case["problemSha256"] and case["exact"] is exact and
                all(case[k] == goal[k] for k in fields), "proposal and consumer reports disagree")
    return dict(count=len(records), generatorSha256=sha256(canonical(data)).hexdigest(),
                consumersSha256=sha256(canonical(records)).hexdigest())


def exercise(work, consumer, compare, policy, bounds, default, directory=None):
    """Two permanent controls also run when the optional LP environment is absent."""
    cases = {"strict": ROOT / "verification/formal/filters/bounds",
             "endpoint": ROOT / "qa/integration/filter/endpoint"}
    if directory:
        cases.update({key: directory / key for key in check_matrix_inventory(directory)})
    rows = []
    for key, path in cases.items():
        name = "panel-" + key
        p, g = work / (name + ".packet"), work / (name + ".goal")
        proof, goal = read_wire(path / "proof.json"), read_wire(path / "goal.json")
        interval = goal["type"] == BOUNDS
        require(replay(proof, goal, allow_bounds=interval, allow_filter=not interval) == goal,
                "interval oracle disagreement")
        p.write_bytes(canonical(proof))
        g.write_bytes(canonical(goal))
        selected = bounds if interval else policy
        good = compare(p, g, selected, "established")
        rows.append(dict(id=name, work=good["work"], goalSha256=good["goalSha256"],
                         proofSha256=good["proofSha256"]))
        # Reusing a different filter policy cannot grant this conclusion.
        compare(p, g, policy if interval else bounds, "rejected")
        compare(p, g, default, "rejected")
        if key in ("strict", "endpoint"):
            changed = work / (name + ".wrong")
            altered = dict(goal, upper="3" if key == "strict" else "200")
            changed.write_bytes(canonical(altered))
            compare(p, changed, selected, "rejected")
            cap = read_wire(selected)
            cap["limits"]["maxWork"] = good["work"] - 1
            limited = work / (name + ".limit")
            limited.write_bytes(canonical(cap))
            compare(p, g, limited, "resource_limit")
            witness = proof["steps"][1]["witness"]
            witness["boundary"]["residual"][0] = "-5"
            altered = work / (name + ".residual")
            altered.write_bytes(canonical(proof))
            compare(altered, g, selected, "rejected")
    (work / "panel-index.json").write_bytes(canonical([r["id"] for r in rows]))
    npm = json.loads(subprocess.check_output(["node", consumer, "panel", work]))
    require(npm == dict(count=len(rows), filters=rows), "installed Node interval replay mismatch")
    return rows[:2], rows[2:], 3*len(rows) + 6
