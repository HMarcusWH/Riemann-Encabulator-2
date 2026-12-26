"""R2. Replay labelled enlargements and cold R1 certificates against external operands."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pivot_common import cli, embedded, fields, injection, labels, linear, matrix, require  # noqa: E402


def stage_data(current):
    fields(current, "rows relations targets S T")
    S, T = matrix(current["S"]), matrix(current["T"])
    require(S.rows == T.rows, "mismatched row space")
    for name, length in (("rows", S.rows), ("relations", S.columns), ("targets", T.columns)):
        labels(current[name], length, name)
    return S, T


def validate_step(old, new, mapping, A, B, S, T, previous):
    fields(mapping, "rows relations targets added_relations")
    for axis in ("rows", "relations", "targets"):
        injection(old[axis], new[axis], mapping[axis], axis)
    present = set(mapping["relations"])
    require(mapping["added_relations"] == [x for i, x in enumerate(new["relations"]) if i not in present],
            "added relations differ from allowed list")
    embedded(A, S, mapping["rows"], mapping["relations"], "S")
    embedded(B, T, mapping["rows"], mapping["targets"], "T")
    # Old dual rows extend by zero. A nonzero pairing invalidates reuse only.
    stale, hits = [], []
    for r, row in enumerate(linear.Matrix(previous["certificate"]["Y"]).by_row):
        pairings = {}
        for i, v in row:
            for j, a in S.by_row[mapping["rows"][i]]:
                pairings[j] = pairings.get(j, 0) + v*a
        if any(pairings.values()):
            stale.append(r)
            hits.extend({"dual": r, "relation": new["relations"][j], "pairing": str(value)}
                        for j, value in sorted(pairings.items()) if value)
    return stale, hits


def check_sequence(goal, evidence):
    fields(goal, "stages transitions stop_on_success")
    fields(evidence, "certificates")
    stages, transitions = goal["stages"], goal["transitions"]
    certs = evidence["certificates"]
    require(isinstance(stages, list) and 1 <= len(stages) <= 256
            and isinstance(transitions, list) and len(transitions) + 1 == len(stages)
            and isinstance(certs, list) and 0 < len(certs) <= len(stages)
            and type(goal["stop_on_success"]) is bool, "bad stage count or stop rule")
    results = []
    for i, cert in enumerate(certs):
        S, T = stage_data(stages[i])
        stale, hits = [], []
        if i:
            stale, hits = validate_step(stages[i-1], stages[i], transitions[i-1], A, B, S, T, certs[i-1])
        require(isinstance(cert, dict) and cert.get("kind") == "reduce", "expected R1 certificate")
        report = linear.check(cert, stages[i]["S"], stages[i]["T"])
        g = report["residual_dimension"]
        if i and T.columns == B.columns:
            require(g <= results[-1]["residual_dimension"], "residual dimension increased")
        results.append(dict(report, stale_duals=stale, obstruction_pairings=hits, S_sha256=S.digest(), T_sha256=T.digest()))
        if goal["stop_on_success"] and not g:
            require(i + 1 == len(certs), "steps after requested success")
        A, B = S, T
    require(len(certs) == len(stages) or (goal["stop_on_success"] and not g),
            "unchecked suffix without successful stop")
    return {"checked": True, "last_completed": len(results)-1, "stages": results}


if __name__ == "__main__":
    cli(check_sequence)
