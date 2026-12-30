"""Compare every byte of 50 mixed native batch frames with fresh one-shot replays."""
import argparse
from collections import Counter
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "verification"))
import test_sparse_linear as sparse

COMMANDS = ("verify", "verify-conditional", "verify-sparse")


def require(ok, label):
    if not ok:
        raise ValueError(label)


def canonical(obj):
    return (json.dumps(obj, indent=2, sort_keys=True) + "\n").encode()


def packet(mode, documents):
    return bytes([mode]) + b"".join(len(d).to_bytes(4, "big") + d for d in documents)


def requests(binary):
    runtime = ROOT / "companions/proof-runtime"
    example = runtime / "examples/affine-quadratic.input.json"
    proof = subprocess.check_output(["node", runtime/"cli.mjs", "plan", "affine-quadratic", example])
    goal = json.loads((runtime / "examples/affine-quadratic.goal.json").read_bytes())
    policy = subprocess.check_output([binary, "policy"])
    yield 0, (proof, canonical(goal), policy), 0
    goal["value"] = "0"
    yield 0, (proof, canonical(goal), policy), 1

    examples = ROOT / "companions/proof-verifier/examples"
    proof, goal = [(examples / ("conditional-" + name + ".json")).read_bytes() for name in ("proof","goal")]
    policy = subprocess.check_output([binary, "conditional-policy"])
    authorized = dict(json.loads(policy), allowedAssumptions=json.loads(goal)["antecedents"])
    yield 1, (proof, goal, policy), 1
    yield 1, (proof, goal, canonical(authorized)), 0
    require(subprocess.check_output([binary, "sparse-policy"]) == sparse.POLICY, "sparse policy drift")
    for n in range(2, 25):
        good = sparse.contradiction(n)
        changed = sparse.contradiction(n, erase=True)
        yield 2, good, 0
        yield 2, (good[0], changed[1], good[2]), 1


def compare(binary):
    cases = list(requests(binary))
    # Alternate ordinary and conditional requests with the longer sparse run.
    order = [0, 4, 2, *range(5, 27), 1, 3, *range(27, 50)]
    cases = [cases[i] for i in order]
    frames = [packet(mode, docs) for mode, docs, _ in cases]
    require(len(set(frames)) == len(cases) == 50, "missing or repeated input")
    raw = subprocess.check_output([binary, "batch"], input=b"".join(frames), timeout=30)
    stream = io.BytesIO(raw)
    rows = []
    with tempfile.TemporaryDirectory() as work:
        paths = [Path(work) / (k + ".json") for k in ("proof", "goal", "policy")]
        for frame, (mode, docs, expected) in zip(frames, cases, strict=True):
            for path, data in zip(paths, docs, strict=True):
                path.write_bytes(data)
            one = subprocess.run([binary, COMMANDS[mode], *paths], capture_output=True, timeout=30)
            status = stream.read(1)
            length = stream.read(4)
            require(status == bytes([expected]) and len(length) == 4 and one.returncode == expected,
                    (mode, expected, status, one.returncode, one.stdout[:220]))
            n = int.from_bytes(length, "big")
            reply = stream.read(n)
            require(0 < n == len(reply) and one.stdout == reply, (mode, "response mismatch"))
            rows.append(dict(mode=mode, status=expected, outcome=json.loads(reply)["status"],
                             input_sha256=sha256(frame).hexdigest(), bytes=n, response_sha256=sha256(reply).hexdigest()))
    require(stream.read() == b"", "unexpected response")
    for invalid in (b"\x03", frames[0][:-1], b"\x02"+(2**20+1).to_bytes(4, "big")):
        failed = subprocess.run([binary, "batch"], input=invalid, capture_output=True, timeout=30)
        require(failed.returncode == 2 and json.loads(failed.stdout)["status"] == "input_error",
                "invalid frame accepted")
    return dict(binary_sha256=sha256(binary.read_bytes()).hexdigest(), rows=rows,
                batch_response_sha256=sha256(raw).hexdigest(), invalid_streams_refused=3)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--out", type=Path)
    opts = parser.parse_args()
    evidence = compare(opts.binary.resolve())
    if opts.out:
        with opts.out.open("xb") as out:
            out.write(canonical(evidence))
    print("Matched 50 frames", Counter((r["mode"], r["status"]) for r in evidence["rows"]))
