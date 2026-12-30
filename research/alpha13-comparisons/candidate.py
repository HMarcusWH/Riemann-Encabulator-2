"""Replay the 17 identical questions through the actual RE2 composition contracts.

The peer file is comparison data only. No peer proof or executable is supplied
to a constructor. Use separate processes for build and replay. Meter the full
offline graph without substituting an online success for a routing response.
"""
from pathlib import Path
from fractions import Fraction as Q
import argparse
import importlib.util
import json
import os
import platform
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
KINDS = {"B07":"parameter_energy", "B11":"lag_tail", "C06":"common_window"}


def load(path):
    spec = importlib.util.spec_from_file_location("_matched_"+path.stem, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def example(tag):
    return json.loads((ROOT/"companions/solver/examples/composition"/(KINDS[tag]+".json")).read_bytes())


def need(ok, what):
    if not ok:
        raise ValueError(what)


def request(name, q):
    tag = name[:3]
    req = example(tag)
    subject = req["objects"][req["subject"]]
    data = subject["data"]
    if tag == "B07":
        f = q["family"]
        need(f["operator"] == "I-T" and all(data["family"][k] == f[k] for k in ("ring","index","variables","filtration"))
             and all(data["family"]["law"][k] == f[k] for k in ("successor","weights","q","d"))
             and q["moment"] == dict(affine_factor=[1,0], amplitude="a", interval=[1,2], measure="Lebesgue", upper=1),
             "different parameter family")
        data["family"]["assembly"] = f["assembly"]
        data["assignment"] = q["assignment"]
    elif tag == "B11":
        for key in ("input_base","weight_base","start","stop"):
            data[key] = q[key]
        for key in ("diagonal","slope","offset","divisor"):
            data["operator"][key] = q[key] if key=="divisor" else str(q[key])
        subject["target"]["value"] = str(Q(32,9*2**q["start"]))
    elif tag == "C06":
        data.update(selection={k:q[k] for k in ("origin","stride","after_X","cap")},
                    n=q["n"], delta=q["delta"], epsilon=str(Q(1,q["epsilon_den"])),
                    rank_one=str(q["rank_one"]), shift=str(Q(q["shift_100"],100)))
        need(q["source"] in ("synthetic","canonical"), "source")
        if q["source"] == "canonical":
            # The operator supplied by the problem is still synthetic. The
            # requested stronger objective is deliberately not established.
            subject["target"] = dict(field="canonical",relation="eq",value=True)
        req["limits"].update(construct_work=100_000_000, replay_work=60_000_000,
                             max_request_bytes=16<<20, max_result_bytes=16<<20)
    return req


def score(name, peer, verification):
    tag = name[:3]
    reference = peer["review"]
    if name in ("C06-no-hit", "B11-missing"):
        need(verification is None, "missing premise became a proof")
        return "open"
    c = verification["conclusion"]
    if tag == "B07":
        fields = ["admissible","within","energy","assembly"]
        need(all(c[k] == reference[k] for k in fields) and c["assignment"] == reference["point"]
             and c["accepted"] is verification["objective_met"] is reference["objective_met"], "point mismatch")
    elif tag == "B11":
        a,b = map(Q,reference["worst_case_interval"])
        x,y = map(Q,c["worst_case"])
        need(c["coarse"] == reference["upper"] and c["upper"] == str(y)
             and c["prefix"] == str(a) and c["prefix_majorant"] == str(b)
             and a < x < y < b < Q(c["coarse"]) and verification["objective_met"], "lag interval mismatch")
        return "strictly_tighter"
    else:
        green = next(n for n in peer["proof"].values() if type(n) is dict and "short_squared" in n)
        need(c["source_kind"] == "synthetic_rank_one" and c["level"] == reference["level"]
             and not c["canonical"] and "canonical_source" in c["open_obligations"]
             and c["checks"]["common_energy"] and c["checks"]["c1"] is reference["synthetic_C1"]
             and c["checks"]["s5"] is reference["S5_one_plus_q"]
             and c["upper"] == reference["q"] and Q(c["upper"]) == Q(green["q"],green["grid"])
             and verification["objective_met"] is reference["objective_met"], "common-window mismatch")
        q = peer["question"]
        need((Q(c["upper"])**q["epsilon_den"] <= c["X"]) is reference["S5_q"], "ordinary S5 mismatch")
    return "same_decision"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("build","replay"))
    parser.add_argument("--peer", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--samples", type=int, default=1)
    parser.add_argument("--only", nargs="+")
    parser.add_argument("--solver", default=os.environ.get("ENCABULATOR_SOLVER"), type=Path)
    parser.add_argument("--lean", default=os.environ.get("ENCABULATOR_LEAN"))
    args = parser.parse_args()
    check = load(ROOT/"verification/check_composition.py")
    build = args.action == "build"
    if build:
        producer = load(ROOT/"companions/discovery/composition.py")
        native = producer.backend(args.solver.resolve())
        args.out.mkdir(exist_ok=True, parents=True)
    reference = json.loads(args.peer.read_bytes())
    need(reference["protocol"] == "peer-panel/v1" and len(reference["cases"]) == 17, "peer panel")
    need(1 <= args.samples <= 100, "sample count")
    report = dict(format="matched-offline-compositions/v1", action=args.action, samples=args.samples,
                  platform=platform.platform(), python=platform.python_version(), cases={})
    for name, peer in sorted(reference["cases"].items()):
        if args.only and name not in args.only:
            continue
        path = args.out/(name+".json")
        req = request(name, peer["question"])
        row = dict(request_sha256=check.digest(req), ns=[])
        if not build:
            bundle = json.loads(path.read_bytes())
            need(check.raw(bundle["request"]) == check.raw(req), "changed matched question")
        for _ in range(args.samples):
            before = time.perf_counter_ns()
            if build:
                result = producer.solve(req, native, lean=args.lean)
                verified = result["verification"]
            else:
                verified = None if bundle["proof"] is None else check.check(req, bundle["proof"], lean=args.lean)
            duration = time.perf_counter_ns()-before
            if build:
                bundle = dict(request=req, proof=result["proof"], verification=verified, missing=result["missing"])
                row.update(work=result["work"], status=result["status"])
            need(check.raw(verified) == check.raw(bundle["verification"]), "unstable verification")
            if verified is None:
                need(bundle["missing"] == ["input_base" if name == "B11-missing" else "no_common_hit"]
                     and (not build or result["status"] == "open"), "unaccounted open call")
                row["missing"] = bundle["missing"]
            else:
                row.update(proof_sha256=verified["proof_sha256"], objective_met=verified["objective_met"],
                           conclusion=verified["conclusion"], proof_bytes=len(check.raw(bundle["proof"])))
            row["comparison"] = score(name, peer, verified)
            if build or verified is not None:
                row["ns"].append(duration)
        if build:
            path.write_bytes(check.raw(bundle))
        report["cases"][name] = row
        print(name, row["comparison"], row.get("objective_met"), row["ns"], flush=True)
    need(args.only or len(report["cases"]) == 17, "missing observations")
    (args.out/(args.action+".json")).write_bytes(check.raw(report))


if __name__ == "__main__":
    main()
