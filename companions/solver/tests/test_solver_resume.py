"""Offline continuation with independent receipts and caller-owned budgets."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

BASE = Path(__file__).resolve().parents[1]


def raw(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode() + b"\n"


def read(path):
    return json.loads(path.read_bytes())


def run(cli, root):
    sys.path.insert(0, str(BASE.parents[1] / "verification"))
    import check_solver

    def replay(case, request):
        question = read(request)
        node, = read(case / "replay.json")["nodes"]
        assert node["goal"] == question["goal"] and node["objective"] == question["objective"]
        conclusion, _ = check_solver.check(question["goal"], node["evidence"], question["limits"]["max_bits"])
        assert raw(conclusion) == raw(read(case / "answer.json")["conclusion"])

    def call(*args, reject=False):
        p = subprocess.run([cli, *args], cwd=root, capture_output=True, timeout=30)
        if reject:
            if p.returncode != 2 or not json.loads(p.stderr)["error"]:
                raise RuntimeError(f"expected rejection of {args}")
            return
        if p.returncode:
            raise RuntimeError((args, p.stderr))
        return json.loads(p.stdout)

    def save(path, doc):
        path.write_bytes(raw(doc))
        return path

    fixture = read(next((BASE / "fixtures/examples").glob("07-*.json")))
    req = fixture["solve_call"]["params"]["arguments"]
    small = save(root / "small.json", req)
    full = BASE / "examples/request.json"
    assert call("solve", "--request", small) == fixture["expected_solve"]
    first = root / "first"
    receipt = call("solve", "--request", small, "--out", first)
    digest = sha256((first / "checkpoint.json").read_bytes()).hexdigest()
    assert receipt == dict(fixture["expected_solve"], checkpoint_sha256=digest)
    assert read(first / "request.json") == req
    assert {p.name for p in first.iterdir()} == {"request.json", "checkpoint.json"}
    independent = save(root / "receipt.json", receipt)
    moved = first.rename(root / "moved")
    snapshot = {p.name: p.read_bytes() for p in moved.iterdir()}
    call("check", "--case", moved, "--expect", small, reject=True)
    call("solve", "--request", small, "--out", moved, reject=True)

    def resume(source=moved, pin=independent, request=full, out=root / "rejected", reject=True):
        result = call("resume", "--case", source, "--receipt", pin, "--request", request,
                      "--out", out, reject=reject)
        if reject and out != moved:
            assert not out.exists()
        return result

    resume(out=moved)
    resume(out=moved / "child")
    resume(pin=save(root / "bad-pin.json", dict(receipt, missing=["check_leaf"])))
    resume(pin=save(root / "bad-pin.json", dict(receipt, checkpoint_sha256="0" * 64)))
    # Neither a changed goal nor a less demanding objective may inherit this checkpoint.
    for key, value in (("mode", "auto"), ("goal", dict(req["goal"], variables=["v"])),
                       ("goal", dict(req["goal"], ring="Z")),
                       ("objective", dict(req["objective"], conclusion={"decided": True, "member": False})),
                       ("limits", dict(req["limits"], max_attempts=33))):
        resume(request=save(root / "bad-request.json", dict(read(full), **{key: value})))

    altered = root / "damaged"
    altered.mkdir()
    record = read(moved / "checkpoint.json")
    save(altered / "request.json", read(full))  # Valid request but edited old budget.
    save(altered / "checkpoint.json", record)
    resume(source=altered)
    save(altered / "request.json", req)
    for change in (dict(stop={"status": "checked"}), dict(extra=True), dict(catalogue_sha256="0" * 64)):
        changed = save(altered / "checkpoint.json", dict(record, **change))
        resume(source=altered)
        # Rehashing a stale provider binding cannot make it eligible.
        pin = dict(receipt, checkpoint_sha256=sha256(changed.read_bytes()).hexdigest())
        resume(source=altered, pin=save(root / "changed.json", pin))
    (altered / "checkpoint.json").write_bytes(b'{"stop":null,' + raw(record)[1:])
    resume(source=altered)

    # A second open stop keeps the first run intact. The original pin does not fit the second.
    low_replay = read(full)
    low_replay["limits"]["replay_work"] = 1
    second = root / "another"
    again = resume(request=save(root / "low-replay.json", low_replay), out=second, reject=False)
    assert again["status"] == "open" and again["missing"] == ["check_leaf"]
    resume(source=second)
    done = root / "done"
    result = resume(second, save(root / "second.json", again), full, done, False)
    assert result["status"] == "checked" and result["objective_met"]
    assert call("check", "--case", done, "--expect", full)["verified"]
    replay(done, full)
    assert read(done / "answer.json") == call("solve", "--request", full)
    assert snapshot == {p.name: p.read_bytes() for p in moved.iterdir()}

    # An inconclusive minor changes to a checked gap witness on an explicit second attempt.
    gap = read(BASE / "examples/homological/gap_witness.json")
    del gap["method"]
    request = deepcopy(req)
    request.update(goal=gap, mode="auto", limits=dict(read(full)["limits"], max_attempts=1),
                   objective=dict(scope="finite_complex", conclusion={"exact": False, "gap": 1},
                                  allowed_assumptions=[]))
    partial = root / "inconclusive"
    stop = call("solve", "--request", save(root / "one.json", request), "--out", partial)
    assert stop["reason"] == "inconclusive" and stop["missing"] == ["gap_witness"]
    request["limits"]["max_attempts"] = 2
    enough = save(root / "two.json", request)
    final = root / "gap"
    assert resume(partial, save(root / "gap-pin.json", stop), enough, final, False)["objective_met"]
    assert call("check", "--case", final, "--expect", enough)["verified"]
    assert read(final / "answer.json")["route"] == "gap_witness"
    replay(final, enough)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions for qualification")
    with tempfile.TemporaryDirectory() as work:
        run(Path(sys.argv[1]).resolve(), Path(work))
    print("PASS open checkpoints, relocation, changed inputs, stale receipts, repeated stops and checked retries")
