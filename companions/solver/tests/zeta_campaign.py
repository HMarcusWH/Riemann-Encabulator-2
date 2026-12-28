"""Replay P09, P10 and P15 through the public CLI and independent checker.

Usage: python3 -IB companions/solver/tests/zeta_campaign.py BIN [--full]
Optional --sources MAIN PORT checks the file pins for the endpoint inventory.
"""

import argparse
import json
import subprocess
import sys
import tempfile
import time
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0, str(HERE.parents[2] / "verification"))
import check_solver

if not __debug__:
    raise RuntimeError("Run with Python assertions enabled")
F = "encabulator/solver-goal-v1"
ROOTS = {
    "main": "c60de92bdcee566dcf9436fc26fecb2dc8ed09ad",
    "port": "0edfc51d70ac5873c35b46bb1721d469bc357e93",
}

# The rounded columns are the seven published finite controls at PR 346.
WINDOWS = {
    2: ("0.003604", "0.003604", "0.000000", "0.003604"),
    3: ("0.016897", "0.024852", "-0.007955", "0.074077"),
    4: ("0.018307", "0.053593", "-0.035286", "0.301490"),
    5: ("0.019095", "0.074369", "-0.055274", "0.545455"),
    6: ("0.017271", "0.082166", "-0.064895", "0.799826"),
    8: ("0.013594", "0.079003", "-0.065409", "1.221226"),
    10: ("0.010658", "0.067999", "-0.057341", "1.452291"),
}


def read(p):
    return json.loads(p.read_bytes())


def fixture(name):
    return read(BASE / "examples" / "zeta" / (name + ".json"))


def source_check(paths):
    manifest = read(HERE / "zeta_sources.json")
    pins = {
        row["id"]: row["source_sha256"]
        for row in fixture("supplier_audit")["declarations"]
    }
    assert manifest.keys() == pins.keys()
    folders = dict(zip(ROOTS, paths, strict=True))
    for k, path in folders.items():
        rev = subprocess.check_output(
            ["git", "-C", path, "rev-parse", "HEAD"], text=True
        ).strip()
        assert rev == ROOTS[k], (rev, ROOTS[k])
    for key, (source, path) in manifest.items():
        assert sha256((folders[source] / path).read_bytes()).hexdigest() == pins[key], (
            key
        )
    print("checked", len(manifest), "pinned Lean files", flush=True)
    audit_archive(folders["port"])


def audit_archive(port):
    """Cross-check the archived inventories without executing imported code."""
    checked = {}
    for path, digest in {
        "research/S5Transfer/port.json": "837ed21d879bd11e9cfea660a30f7b8fac52608fe88ec3ba255340cf30023c5d",
        "research/NativeTensorStep4/c1-port.json": "d59f13e110455f1cac76c3a7e29f8d669b63cbea91ea6cba2bafce685267fd7b",
        "research/NativeTensorStep4/audit/Audit.lean": "11c6b606f6d71f5a898bcc7c118a8ae173fc1003e53ad03dcb2445b75079d6cb",
        "verification/native-tensor-step4/archive/index.json": "36cb77115b9f4ddfcfc68f1d28d74421e8bdb9fb05f8423129a96dc0e715416d",
    }.items():
        data = (port / path).read_bytes()
        assert sha256(data).hexdigest() == digest, path
        checked[path] = data
    directory = port / "verification/native-tensor-step4/archive"
    index = json.loads(checked["verification/native-tensor-step4/archive/index.json"])

    def checked_zip(run):
        blob = (directory / str(run["run"]) / run["file"]).read_bytes()
        assert sha256(blob).hexdigest() == run["sha256"]
        return ZipFile(BytesIO(blob))

    def modules(z, run):
        rows = [json.loads(row) for row in z.open("build/modules.jsonl")]
        objects = {row["module"]: row["objects"] for row in rows}
        assert len(rows) == len(objects) == run["modules"]
        assert sum(row["cached"] for row in rows) == run["reused"]
        assert all(row["exit"] == 0 for row in rows)
        return objects

    with checked_zip(index["first"]) as first:
        original = modules(first, index["first"])
    run = index["ordered"]
    with checked_zip(run) as z:
        ordered = modules(z, run)
        assert original.items() <= ordered.items()
        assert len(original) == index["identical_s5_objects"] == 1391
        receipt = json.loads(z.read("checks/receipt.json"))
        for key in ("commit", "tree", "reused"):
            assert receipt[key] == run[key]
        assert receipt["verdict"] == "PASS" and receipt["run_id"] == str(run["run"])
        assert receipt["mathlib"] == index["mathlib"]
        assert receipt["tools"]["source"]["version"] == index["compiler"]
        assert receipt["tools"]["judge"]["version"] == index["judge"]
        assert index["judge"] != index["compiler"]
        assert receipt["statements"] == index["targets"]
        assert receipt["accepted_by"] == index["accepted_by"]
        statements = {"Zeta23.NativeTensor." + name for name in index["targets"]}
        assert statements == set(receipt["targets"])
        internal = {
            "Zeta23.NativeTensor." + name
            for name in ("incompatible", "matchedEnergy", "prepare")
        }
        assert receipt["axioms"] == dict.fromkeys(
            statements | internal, index["axioms"]
        )
        for role, digest in index["export_sha256"].items():
            assert receipt["exports"][role]["sha256"] == digest
        controls = z.read("checks/controls.json")
        assert sha256(controls).hexdigest() == receipt["controls_sha256"]
        controls = json.loads(controls)
        assert controls["accepted"] == "clean"
        assert set(controls["rejected"]) == {
            "wrong-statement",
            "extra-axiom",
            "tampered",
        }
        common = []
        for stage, record in zip(("s5", "c1", "finish"), index["roots"], strict=True):
            root = record["root"]
            trace = z.read(f"build/audit/{root}.jsonl")
            assert sha256(trace).hexdigest() == record["trace_sha256"]
            entries = trace.splitlines()
            deps = {name: origin for origin, name in map(json.loads, entries)}
            assert len(entries) == len(deps) == record["declarations"]
            assert root in deps
            observed = set(deps.values()) & ordered.keys()
            report = json.loads(z.read(f"build/{stage}-audit.json"))
            assert len(observed) == record["project_modules"]
            assert observed == set(report["project_origins"])
            assert {
                "Zeta23.Poisson.PaperFT",
                "Zeta23.ZetaReflect",
                "NativeTensor.Compare",
                "NativeTensor.Witness",
            } <= observed
            assert ("NativeTensor.S5" in observed) == (stage == "s5")
            assert ("NativeTensor.C1" in observed) == (stage != "s5")
            common.append(
                {name for name, origin in deps.items() if origin.startswith("OAI.")}
            )
        count = len(set.intersection(*common))
        assert count == index["shared_oai_declarations"] == 21497
        print(
            "checked archived receipts, controls and three traces,",
            count,
            "shared OAI declarations",
            flush=True,
        )


def catalogue_controls():
    catalogue = read(BASE / "data/catalogue.json")
    rows = catalogue["routes"]
    assert len({r["id"] for r in rows}) == catalogue["route_count"] == len(rows)
    assert len({r["goal"] for r in rows}) == catalogue["goal_count"]
    fixtures = []
    wanted = set()
    for r in rows:
        wanted.update((r["family"], r["phase"]))
        path = BASE / "examples" / r["family"] / (r["id"] + ".json")
        payload = read(path)
        assert payload["kind"] == r["goal"] and r["negative_control"] and r["scope"]
        assert check_solver.provider(payload)["id"] == r["id"], (r["id"], path)
        fixtures.append({"id": r["id"], "covers": [r["family"], r["phase"]]})
    return {
        "format": F,
        "kind": "audit.coverage",
        "requirements": sorted(wanted),
        "fixtures": fixtures,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--sources", nargs=2, type=Path)
    options = parser.parse_args()
    if options.sources:
        source_check(options.sources)

    def test(name, g, objective, *, negative=False, large=False):
        scope = check_solver.provider(g)["scope"]
        req = {
            "goal": g,
            "mode": "auto",
            "objective": {
                "scope": scope,
                "conclusion": objective,
                "allowed_assumptions": [],
            },
            "limits": {
                "construct_work": 300_000_000,
                "replay_work": 300_000_000,
                "max_bits": 65536,
                "max_attempts": 1,
            },
        }
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "req.json"
            p.write_text(json.dumps(req))
            t0 = time.perf_counter()
            cmd = [options.binary, "solve", "--request", p]
            run = subprocess.run(
                cmd, check=False, capture_output=True, text=True, timeout=300
            )
            if negative:
                assert run.returncode == 2 and "error" in json.loads(run.stderr), name
                return
            assert run.returncode == 0, (name, run.stderr)
            answer = json.loads(run.stdout)
            assert answer["status"] == "checked" and answer["objective_met"] is True, (
                name,
                answer,
            )
            proof = answer["evidence"]
            t1 = time.perf_counter()
            conclusion, _ = check_solver.check(g, proof)
            t2 = time.perf_counter()
            assert answer["conclusion"] == conclusion
            if not large:
                altered = deepcopy(proof)
                altered["result"]["proof"]["unbound"] = True
                try:
                    check_solver.check(g, altered)
                except ValueError:
                    pass
                else:
                    raise AssertionError(name + " accepted a changed proof")
            print(
                json.dumps(
                    {
                        "case": name,
                        "conclusion": conclusion,
                        "solve_and_replay_s": round(t1 - t0, 5),
                        "python_replay_s": round(t2 - t1, 5),
                    },
                    sort_keys=True,
                ),
                flush=True,
            )
            return proof["result"]

    q = fixture("frequent_eventual")
    test("joint", q, {"first": 52})
    q["eventual"][0]["family"] = "unrelated"
    test("family mismatch", q, {"first": 52}, negative=True)
    s = fixture("frequent_eventual")
    s.update(
        threshold=100,
        receiver={
            "kind": "S5",
            "horizon": 101,
            "growth": 10,
            "epsilon_num": 1,
            "epsilon_den": 2,
        },
    )
    test(
        "S5-power-only",
        s,
        {"receiver": {"type": "S5", "absolute": True, "contraction": False}},
    )
    s["receiver"]["growth"] = 9
    test(
        "S5-both",
        s,
        {"receiver": {"type": "S5", "absolute": True, "contraction": True}},
    )
    s["receiver"]["horizon"] = 102
    test("mixed horizon", s, {"first": 101}, negative=True)
    p = {"aperture": 52, "cutoff": 52**4, "error": "1/12"}
    c = fixture("frequent_eventual")
    c["receiver"] = {"kind": "C1", "delta": "1/3", "n": 12, "even": p, "odd": dict(p)}
    r = test("same-aperture", c, {"first": 52})
    assert (
        r["conclusion"]["receiver"]["both"]
        and r["conclusion"]["receiver"]["margin"] == "1/4"
    )
    c["receiver"]["odd"]["cutoff"] -= 1
    test("wrong quartic", c, {"first": 52}, negative=True)
    window = fixture("frequent_eventual")
    window["frequent"].update(origin=0, stride=1)
    for row, name, onset in zip(
        window["eventual"], ("S5", "C1"), (2000, 2048), strict=True
    ):
        row.update(id=name, **{"from": onset})
    window["receiver"] = {
        "kind": "shared_window",
        "level": 2048,
        "n": 12,
        "full": "2",
        "positive": "1/2",
        "delta": "1",
        "epsilon": "1/16",
    }
    r = test("conditional-window", window, {"first": 2048})
    assert r["conclusion"]["receiver"]["exponent"] == "1/16"
    for key, value in (("positive", "3"), ("full", "8"), ("level", 2049), ("n", 24)):
        alt = deepcopy(window)
        alt["receiver"][key] = value
        test("window-" + key, alt, {"first": 2048}, negative=True)
    q = fixture("gain_contradiction")
    test("compare", q, {"bounds_incompatible": True, "scale": 52})
    for path in ["prices", "context", "request"]:
        alt = deepcopy(q)
        if path == "prices":
            alt["lower"][path]["H"] = "other"
        elif path == "context":
            alt["upper"][path]["automorphism"] = "other"
        else:
            alt["lower"][path] = "7/2"
        test("changed-" + path, alt, {"scale": 52}, negative=True)
    q = fixture("supplier_audit")
    r = test(
        "seven-endpoints", q, {"origins": ["alpoge-claude", "openai"], "root_count": 7}
    )
    assert "S5" not in r["proof"]["suppliers"]["Finish"]["ancestors"]
    six = dict(q, roots=q["roots"][:-1])
    test(
        "six-endpoints", six, {"origins": ["alpoge-claude", "openai"], "root_count": 6}
    )
    for k in ("types", "body", "structural"):
        alt = deepcopy(q)
        alt["declarations"][0][k] = ["Finish"]
        test("stale-" + k, alt, {"root_count": 7}, negative=True)
    alt = deepcopy(q)
    alt["declarations"][0]["body"] = ["compact_windows"]
    test("cycle", alt, {"root_count": 7}, negative=True)
    c = catalogue_controls()
    test("catalogue", c, {"complete": True})
    c["fixtures"] = [f for f in c["fixtures"] if "P10" not in f["covers"]]
    test("disabled-P10", c, {"complete": False, "missing": ["P10"]})
    total_samples = total_pairs = 0
    for level in WINDOWS if options.full else (2, 3, 4):
        goal = {"format": F, "kind": "energy.signed_window", "level": level}
        objective = dict(
            zip(
                ("energy", "diagonal", "cross", "positive_signs"),
                WINDOWS[level],
                strict=True,
            )
        )
        ans = test("L=" + str(level), goal, objective, large=level >= 5)["conclusion"]
        total_samples += ans["samples"]
        total_pairs += ans["pairs"]
        assert ans["s5_subwindow"] == "outside"
    if options.full:
        assert (total_samples, total_pairs) == (1698, 126705)
    for n in range(2, 8 if options.full else 4):
        goal = {"format": F, "kind": "energy.prefix", "n": n}
        objective = {"mass": "-2", "reciprocal_moment": "0", "zero_through": 4**n}
        if n == 7:
            objective.update(tests=98, max_abs="6.889741", argmax=[0, 2])
        test("n=" + str(n), goal, objective, large=n >= 4)
    print("PASS", total_samples, "window samples", total_pairs, "signed pairs")


if __name__ == "__main__":
    main()
