"""Replay and challenge presented-map certificates produced by the Rust CLI."""
from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
EXAMPLES = ROOT / "companions/solver/examples/integral"
spec = spec_from_file_location("presented", ROOT / "verification/check_ic_presented.py")
review = module_from_spec(spec)
spec.loader.exec_module(review)


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def refused(q, proof):
    try:
        review.check(q, proof)
    except ValueError:
        return
    raise AssertionError("checker accepted a changed mathematical claim")


def run(cli, tmp):
    counter = 0

    def solve(q, invalid=False):
        nonlocal counter
        path = tmp / "subject.json"
        path.write_text(json.dumps(q), encoding="utf-8")
        result = subprocess.run([cli, "integral-solve", "--request", path], capture_output=True,
                                cwd=tmp, timeout=30)
        require((result.returncode != 0) == invalid, repr((q, result.stderr[:300])))
        if invalid:
            return
        proof = json.loads(result.stdout)
        require(review.check(q, proof) == proof["conclusion"], "independent replay")
        counter += 1
        return proof

    q = json.loads((EXAMPLES / "presented.json").read_bytes())
    extension = json.loads((EXAMPLES / "extension.json").read_bytes())
    cert, ext = solve(q), solve(extension)
    require(cert["conclusion"]["retained_columns"] == [0, 1], "redundant column modulo 6")
    require(ext["conclusion"]["member"] and ext["conclusion"]["section_status"] == "nonsplit",
            "epimorphism without a section")
    require(ext["conclusion"]["kernel"]["torsion"] == ["2"], "nonsplit kernel")
    split = dict(extension, source_relations=[["6", "-12"]], target_relations=[["2", "0", "4"]])
    split_cert = solve(split)
    require(split_cert["conclusion"]["section_status"] == "split", "split epimorphism")
    require(split_cert["conclusion"]["kernel"]["torsion"] == ["3"], "redundant relations")
    free = dict(q, source_relations=[[]], target_relations=[[], []], map=[["2"], ["0"]],
                rhs=["0", "1"], objective="primitive")
    free_cert = solve(free)
    require(free_cert["witness"]["response"]["modulus"] == "0", "exact separation")
    require(free_cert["conclusion"]["cokernel"] == {"free_rank": 1, "torsion": ["2"]},
            "mixed free and torsion cokernel")
    require(solve(dict(free, rhs=["1", "0"]))["witness"]["response"]["modulus"] == "2",
            "torsion separation")
    huge = str(2**256 - 1)
    for x in ("0", "1", huge, "-" + huge):
        solve(dict(free, map=[[x], ["0"]]))
    # An irredundant subset need not have the minimal number of abstract image generators.
    two = dict(free, source_relations=[[], []], target_relations=[[]], map=[["2", "3"]], rhs=["1"])
    pair = solve(two)["conclusion"]
    require(pair["retained_columns"] == [0, 1] and pair["image_index"] == "1", "Bézout example")
    # These are independent ambient columns but become equal modulo (1,-1).
    equal = dict(two, map=[["1", "0"], ["0", "1"]], target_relations=[["1"], ["-1"]], rhs=["3", "7"])
    require(solve(equal)["conclusion"]["retained_columns"] == [0], "only redundant in quotient")
    for p in range(1, 8):
        for d in range(1, 8):
            for a in range(d):
                if a * p % d:
                    continue
                request = dict(extension, source_relations=[[str(p)]], target_relations=[[str(d)]],
                               map=[[str(a)]])
                c = solve(request)["conclusion"]
                # Direct exhaustive oracle, independent of all matrix computations.
                lifts = [x for x in range(p) if (a * x - 1) % d == 0]
                kernel = [x for x in range(p) if (a * x) % d == 0]
                require(c["member"] is bool(lifts), "cyclic membership")
                require(c["section_exists"] is any((d * x) % p == 0 for x in lifts), "cyclic splitting")
                require(int(c["image_index"]) * p == d * len(kernel), "cyclic quotient order")

    changes = [
        (q, cert, ["conclusion", "member"], 1),
        (q, cert, ["conclusion", "status"], "unknown"),
        (q, cert, ["conclusion", "kernel", "torsion"], []),
        (q, cert, ["conclusion", "retained_columns"], [0]),
        (q, cert, ["witness", "descent", 0, 0], "999"),
        (q, cert, ["witness", "kernel_generators", 0, 0], "999"),
        (q, cert, ["witness", "kernel_relations", 0, 0], "999"),
        (q, cert, ["witness", "reverse_deletion", 0, "solution", 0], "999"),
        (q, cert, ["witness", "response", "solution", 0], "999"),
        (q, cert, ["witness", "source", "u_inverse", 0, 0], "999"),
        (q, cert, ["witness", "image", "diagonal", 0], "999"),
        (extension, ext, ["witness", "section_lifts", 0, "row"], ["0", "0"]),
        (extension, ext, ["witness", "section_lifts", 0, "modulus"], "1"),
        (extension, ext, ["conclusion", "section_status"], "split"),
        (split, split_cert, ["witness", "section_lifts", 0, "solution", 0], "998"),
        (free, free_cert, ["witness", "response", "row"], ["0", "0"]),
    ]
    for request, proof, trail, value in changes:
        bad = deepcopy(proof)
        sub = bad
        for key in trail[:-1]:
            sub = sub[key]
        sub[trail[-1]] = value
        refused(request, bad)
    for request in [
        dict(extension, source_relations=[["3"]]), dict(extension, map=[[True]]),
        dict(extension, rhs=["-0"]), dict(extension, map=[["1", "0"]]),
        dict(extension, objective="irrelevant"), dict(extension, rhs=[str(2**256)]),
        dict(extension, unexpected=1), dict(extension, target_relations=[[]] * 7),
    ]:
        solve(request, invalid=True)
        refused(request, ext)
    # Genuine alternate representatives modulo a source relation are valid.
    alt = deepcopy(ext)
    x = alt["witness"]["response"]["solution"]
    x[:] = [str(int(x[0]) + 4), str(int(x[1]) - 2)]
    review.check(extension, alt)
    print(f"PASS {counter} presented maps, {len(changes)} witness mutations, 8 invalid requests, alternative lift")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        run(Path(sys.argv[1]).resolve(), Path(work))
