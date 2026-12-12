"""Bounded v3 campaign records and independent replay. No constructor imports."""
import gzip
from hashlib import sha256
from itertools import product
import json
import os
from pathlib import Path
import tempfile

import verify
from strategy import check
from strategy.common import Budget
from campaign_cases import ADMISSION, BITS, CAPS, LANES, PROTOCOL, digest, generate, require, wire

HERE = Path(__file__).resolve().parent
LIMIT = 16 * 1024 * 1024
ATTEMPTS = tuple(product(CAPS, LANES))
COMMITMENTS = {
    "development": "dd833b24b7ba2cfc8d1e06d37d0dddf8ad099636bcc8cc1809c917cf39402f02",
    "heldout": "da2720419f88f4e4bc8b849f77ed04b99e4a1443facf323e21913d064ef252fa",
}


def sources():
    files = [*HERE.glob("campaign_*.py"), *HERE.glob("strategy/*.py"),
             HERE / "discover.py", HERE / "verify.py", HERE / "synthetic_width_benchmark.py",
             HERE / "synthetic_fixtures.py"]
    return {p.relative_to(HERE).as_posix(): sha256(p.read_bytes()).hexdigest()
            for p in files if not p.name.startswith("test_")}


def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        try:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
            stream.close()
            os.replace(stream.name, path)
        finally:
            Path(stream.name).unlink(missing_ok=True)


def unique(pairs):
    result = dict(pairs)
    require(len(pairs) == len(result), "duplicate receipt key")
    return result


def read(path, compressed=False):
    require(not path.is_symlink() and path.is_file() and path.stat().st_size <= LIMIT, "invalid file")
    with (gzip.open if compressed else open)(path, "rb") as stream:
        data = stream.read(LIMIT + 1)
    require(len(data) <= LIMIT, "oversized record")
    return json.loads(data.decode("ascii"), object_pairs_hook=unique)


def manifest(commit, split, keys):
    require(digest(PROTOCOL) == "b47534fcf0276202b0cdb9bbd0309fd9c83c4fbee4cc7c8f4ab44b884788ae0e",
            "protocol changed, create a new campaign")
    identity = dict(commit=commit, source=sources(), protocol=PROTOCOL, split=split)
    identity["id"] = digest(identity)
    inventory = {digest([identity["id"], key]): list(key) for key in keys}
    require(len(keys) == len(inventory), "repeated group")
    return dict(identity, groups=inventory)


def admission(problem, expected, lane, evidence, auxiliary=None):
    """Use a separate fresh meter for each primary and recomputed subgoal."""
    def replay(goal, proof):
        require(type(proof) is dict and len(wire(proof)) <= verify.MAX_EVIDENCE_BYTES,
                "invalid evidence envelope")
        meter = Budget(ADMISSION, BITS)
        if lane in LANES[:3]:
            verify.fields(proof, "problem_sha256", "certificate")
            require(proof["problem_sha256"] == digest(goal), "wrong evidence binding")
            parsed = verify.parse_problem(goal, meter)
            cert = proof["certificate"]
            if parsed[0] == "observable":
                kind = verify.verify_observable(parsed, cert, meter)
                result = dict(kind=kind, value=cert.get("value"))
            else:
                result = dict(kind=verify.verify_quotient(parsed, cert, meter))
        else:
            result = check.admit(goal, proof, meter)["result"]
        return result, meter.work, meter.peak_bits

    result, work, bits = replay(problem, evidence)
    require(result == {"kind": "forced", "value": expected}, "accepted result differs from oracle")
    aux_work = aux_bits = 0
    if auxiliary is not None:
        subgoal = dict(kind="quotient", dimension=problem["dimension"],
                       operators=problem["operators"], outputs=[problem["target"]])
        aux, aux_work, aux_bits = replay(subgoal, auxiliary)
        require(aux["kind"] == "quotient", "invalid auxiliary result")
    return dict(work=work, peak_bits=bits, auxiliary_work=aux_work, auxiliary_bits=aux_bits)


def accounting(record):
    metrics = record["metrics"]
    legacy = record["lane"] in LANES[:3]
    stages = record["trace"] if legacy else record["stages"]
    sums = {}
    for step in stages:
        meter = step.get("meter", "search")
        units = step.get("operations", 0)
        require(type(units) is int and units >= 0, "negative stage charge")
        sums[meter] = sums.get(meter, 0) + units
    require(sums.get("search") == record["work"] == metrics["operations" if legacy else "work"]
            and metrics["peak_bits"] <= BITS, "construction stage mismatch")
    if not legacy:
        require(sums.get("fresh", 0) == metrics["fresh_admission_work"]
                and sums.get("auxiliary", 0) == metrics["auxiliary_work"]
                and metrics["verified_work"] >= metrics["fresh_admission_work"],
                "admission stage mismatch")
    if record["status"] == "open":
        require(record["reason"] in ("rational operation budget", "work cap reached")
                and record["route"] == "unfinished" and record["work"] == record["cap"]
                and metrics["evidence_bytes"] == 0, "unexplained stop")
    else:
        require(record["route"] in ("direct", "quotient"), "unknown actual route")
        if not legacy:
            require(metrics["fresh_admission_work"] == record["admission"]["work"],
                    "fresh admission mismatch")


def attempt_id(group, goal, cap, lane):
    return digest([group, goal, cap, lane, 0])


def store(path, body, samples, origin):
    payload = dict(body=body, samples=samples, origin=origin)
    raw = wire(dict(payload=payload, sha256=digest(payload)))
    require(len(raw) < LIMIT, "case too large")
    atomic(path, gzip.compress(raw, compresslevel=3, mtime=0))


def validate(path, group, key):
    """Rebuild the caller's problem, replay every proof and reject extra records."""
    archive = read(path, True)
    data = archive["payload"]
    require(archive["sha256"] == digest(data), "receipt digest mismatch")
    problem, expected = generate(key)
    body = data["body"]
    goal = digest(problem)
    require(body["group"] == group and body["goal"] == goal and
            len(body["attempts"]) == len(data["samples"]) == len(ATTEMPTS), "inventory mismatch")
    proofs, used = body["proofs"], set()
    for name, value in proofs.items():
        require(value is not None and digest(value) == name, "misnamed evidence")
    for (cap, lane), record, timing in zip(ATTEMPTS, body["attempts"], data["samples"], strict=True):
        require(record["id"] == attempt_id(group, goal, cap, lane)
                and record["lane"] == lane and record["cap"] == cap, "unexpected attempt")
        require(all(type(timing[k]) is int and timing[k] >= 0
                    for k in ("wall_ns", "cpu_ns", "check_ns", "rss")), "bad timing")
        require(type(record["work"]) is int and 0 <= record["work"] <= cap, "work mismatch")
        accounting(record)
        if record["status"] == "open":
            require(record["reason"] and all(k not in record for k in ("primary", "aux", "admission"))
                    and cap == CAPS[0] and record["bytes"] == [0, 0], "invalid resource stop")
            continue
        require(record["status"] == "verified" and record["reason"] is None, "unexpected outcome")
        primary = proofs[record["primary"]]
        aux = proofs[record["aux"]] if "aux" in record else None
        used.add(record["primary"])
        if aux is not None:
            used.add(record["aux"])
        require(record["bytes"] == [len(wire(primary)), len(wire(aux)) if aux else 0]
                and (record["route"] == "quotient") == (aux is not None), "proof inventory mismatch")
        require(admission(problem, expected, lane, primary, aux) == record["admission"],
                "replay metrics mismatch")
    require(used == set(proofs), "unreferenced proof")
    return data, digest((problem, expected))
