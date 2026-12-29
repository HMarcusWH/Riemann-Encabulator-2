"""Bind recorded artifacts to questions. This structural check does not invoke Lean."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import json
import math
import runpy
import statistics

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ROOT = HERE.parents[2]
TESTS = ROOT / "companions/solver/tests/alpha11"
gate = runpy.run_path(str(TESTS / "stdio_gate.py"))
corpus = runpy.run_path(str(HERE / "corpus.py"))
qualify = runpy.run_path(str(HERE / "qualify.py"))
digest, wire = gate["digest"], gate["wire"]
LANES = corpus["LANES"]


def read(name):
    return json.loads((RESULTS / name).read_bytes())


def lines(name):
    return [json.loads(line) for line in (RESULTS / name).read_bytes().splitlines()]


def campaigns():
    seed = (HERE / "holdout.seed").read_bytes()
    assert sha256(seed).hexdigest() == (HERE / "commitment.txt").read_text().strip()
    seen = set()
    for group, value in (("development", corpus["DEV"]), ("holdout", seed.decode())):
        cases = corpus["generate"](value)
        data = (HERE / (group + ".jsonl")).read_bytes()
        assert data == b"".join(map(corpus["raw"], cases))
        current = read(group + ".measurements.json")
        first = read("first/" + group + ".json")
        for meta in (first, current):
            assert meta["corpus_sha256"] == sha256(data).hexdigest()
            assert meta["counts"] == {"proved": 72, "refuted": 24, "open": 24}
            assert meta["mutations"] == 384
        counts = {lane: Counter() for lane in LANES}
        for q, item, row, old in zip(cases, lines(group + ".proofs.jsonl"),
                                     current["results"], first["results"], strict=True):
            pin = digest(q["request"])
            assert pin not in seen
            seen.add(pin)
            answer = item["result"]
            assert item["id"] == old["id"] == row["id"] == q["id"]
            assert item["request_sha256"] == old["request"] == row["request"] == pin
            assert answer["request_sha256"] == pin and digest(answer) == row["receipt"]
            assert answer["work"] == row["attempts"]
            label = q["expected"]
            assert row["actual"] == row["expected"] == old["actual"] == old["expected"] == label
            counts[q["stratum"]][label] += 1
            if label == "open":
                assert answer["status"] == "open" and not answer["proof"] and not answer["verification"]
                assert row["missing"] == answer["missing"] and answer["missing"]
                assert row["controls"] == old["controls"] == []
                continue
            assert row["controls"] == old["controls"] == ["arithmetic", "premise", "scope", "declaration"]
            verification = answer["verification"]
            assert answer["status"] == "checked" and verification["formal"] is True
            assert verification["request_sha256"] == pin
            proof = answer["proof"]
            assert row["proof_sha256"] == verification["proof_sha256"] == digest(proof)
            assert row["proof_bytes"] == len(wire(proof))
            assert row["replay_sha256"] == digest(verification)
            assert row["theorem"] == proof["formal_receipt"]["declaration"]
            assert qualify["decision"](q, verification) == label
        assert all(c == Counter(proved=6, refuted=2, open=2) for c in counts.values())
    assert len(seen) == 240
    return {row["id"]: row for row in read("development.measurements.json")["results"]}


def clients():
    fixed = gate["read"]("expectations.json")
    fixed.append(dict(id="IF2-P", status="obstructed", strong_convergence=False, reason="incomplete_target"))
    launch = sorted(lines("launch.jsonl"), key=lambda x: x["case"])
    assert len(launch) == len(fixed) == 13
    for expected, row in zip(sorted(fixed, key=lambda x: x["id"]), launch, strict=True):
        assert row["case"] == expected["id"]
        assert row["request"] == gate["request"](row["case"])
        assert row["plan"]["request_sha256"] == digest(row["request"])
        gate["verify"](expected, row["request"], row["result"])
        if row["case"] == "F2":
            assert row["resume"]["proof"] == row["result"]["proof"]
            assert row["linked"]["verification"] == row["result"]["verification"]
    installed = lines("installed.jsonl")
    tasks = runpy.run_path(str(TESTS / "test_installed.py"))["cases"]()
    items = {row["case"]: row for row in installed}
    assert len(items) == len(installed) == 26
    linked = items.pop("tensor-to-split")
    assert linked["prefix"]["pending"] == ["relation"]
    assert linked["full"]["finite_comparison"] and linked["full"]["status"] == "stopped"
    assert linked["full"]["obligations"] == ["quotient_comparison", "overlap", "global_vanishing"]
    assert linked["evidence"]["tensor"] == items["joint_tensor_lift"]["result"]["proof"]
    restarts = Counter()
    for name, request, positive in tasks:
        row = items.pop(name)
        result = row["result"]
        assert row["request"] == request
        assert row["plan"]["request_sha256"] == result["request_sha256"] == digest(request)
        assert row["independent"] == result["verification"] and row["independent"]["formal"]
        assert row["independent"]["objective_met"] is result["objective_met"] is positive
        assert digest(result["proof"]) == row["independent"]["proof_sha256"]
        assert row["restarted"]["proof"] == result["proof"]
        stop = row["stop"]
        if stop:
            assert stop["status"] == "open" and not stop["proof"]
            if stop.get("checkpoint"):
                assert any(t["event"] == "restored" for t in row["restarted"]["trace"])
                restarts["resume"] += 1
            else:
                assert stop["work"]["attempts"] == 0
                restarts["retry"] += 1
        else:
            restarts["repeat"] += 1
    assert not items and restarts == Counter(retry=22, resume=2, repeat=1)


def stats(values, unit):
    assert all(t >= 0 and math.isfinite(t) for t in values)
    return {"median_" + unit: statistics.median(values),
            "p95_" + unit: sorted(values)[math.ceil(.95 * len(values)) - 1]}


def timings(index):
    prior = json.loads((HERE.parent / "pr64/results/proofs.json").read_bytes())
    match = read("comparison.json")
    cases = match["cases"]
    assert len(cases) == len(prior) == 48 and match["rounds"] == 23
    for i, (row, (q, _)) in enumerate(zip(cases, prior, strict=True)):
        assert row["index"] == i and row["request"] == digest(q)
        assert row["kind"] == q["objects"][q["subject"]]["kind"]
        assert len(row["samples_us"]) == 2
        for pair in row["samples_us"]:
            assert len(pair) == 2 and all(len(xs) == match["rounds"] for xs in pair)
    assert set(match["summary"]) == {"all"} | {c["kind"] for c in cases}
    for kind, by_phase in match["summary"].items():
        for phase, key in enumerate(("solve", "check")):
            for j in range(2):
                times = [t for r in cases if kind in ("all", r["kind"]) for t in r["samples_us"][j][phase]]
                assert by_phase[key][j] == stats(times, "us")
    for lane in LANES:
        timing = read("latency/" + lane + ".json")
        assert timing["id"] == lane + "-0"
        row = index[timing["id"]]
        blocks = timing["processes"]
        assert [len(r["samples"]) for r in blocks] == [1, 1, 21]
        for r in blocks:
            assert (r["request_sha256"], r["proof_sha256"]) == (row["request"], row["proof_sha256"])
            assert r["proof_bytes"] == row["proof_bytes"] and r["work"] == row["attempts"]
            assert r["check_payload_bytes"] + r["payload_headroom"] == 262144
            assert r["child_max_kib"] > 0 and r["self_peak_kib"] > 0
        assert timing["summary"]["init"] == stats([r["initialize_ms"] for r in blocks], "ms")
        for mode, samples in (("cold", [r["samples"][0] for r in blocks]), ("warm", blocks[-1]["samples"][1:])):
            assert timing["summary"][mode] == {
                key: stats([s[key] for s in samples], "ms")
                for key in ("native_solve_ms", "native_review_ms", "formal_review_ms", "mcp_plan_ms")
            }


def manifest():
    pins = {}
    for path in sorted(HERE.rglob("*")):
        if path.is_file() and path.suffix in (".json", ".jsonl", ".py", ".txt", ".seed") and path.name != "manifest.json":
            pins[path.relative_to(HERE).as_posix()] = sha256(path.read_bytes()).hexdigest()
    return dict(sha256=pins, baseline="ad6b7a45c85e1c9db1aa1e51b7caf12da0b6ffee",
                commitment="c836dc3291885523944cf45cc42102e169acbb46",
                first_freeze="f6d121c8769ecd058e6e67e621ebcbd16dd706b9",
                replay_source="9f087b2c1016b33d548adc44a5838f6f65032107",
                compiler="Lean 4.37.1", rust="1.100.1", python="3.12.16", mcp="0.9.0")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run evidence checks with assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-manifest", action="store_true")
    args = parser.parse_args()
    timings(campaigns())
    clients()
    pin = HERE / "manifest.json"
    if args.write_manifest:
        pin.write_text(json.dumps(manifest(), indent=2, sort_keys=True) + "\n")
    assert manifest() == json.loads(pin.read_bytes()), "archive manifest drift"
    print("240 requests, 768 control records, 39 client records and 12 timing series agree")
