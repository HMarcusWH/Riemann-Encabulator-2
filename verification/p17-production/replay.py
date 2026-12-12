"""Replay the frozen P17 Fraction oracles through the actual public Rust crate."""

from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
GRAM_RESPONSE = "13898e66bd21cf3da310db93a8204693ab59251e7d5f476e16af744ed7f56223"
COMPLETION_REQUEST = "437d9688c2089e5c9befb693fd441982f425052df6611f0529e2d839e98f0378"
COMPLETION_RESPONSE = "3872d1ddc0a2e9b514d85f02860ddc148745aab910eb5a8181e79c52249bc86b"


def load(label, relative):
    spec = spec_from_file_location(label, ROOT / relative)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def digest(raw):
    return sha256(raw).hexdigest()


def test_cases():
    gram = load("p17a_exact", "verification/p17a/replay.py")
    completion = load("p17b_exact", "verification/p17b/oracle.py")
    cases = list(gram.corpus())
    gram_requests = ("\n".join(map(gram.request, cases)) + "\n").encode("ascii")
    gram_response = ("\n".join(map(gram.reference, cases)) + "\n").encode("ascii")
    completion_requests, completion_response, completion_count = completion.fixtures()
    if (digest(gram_response) != GRAM_RESPONSE
            or digest(completion_requests) != COMPLETION_REQUEST
            or digest(completion_response) != COMPLETION_RESPONSE
            or len(cases) != 2472 or completion_count != 2254):
        raise ValueError("the independently authored P17 fixtures differ from their reviewed epoch")
    return [
        ("gram", len(cases), gram_requests, gram_response),
        ("completion", completion_count, completion_requests, completion_response),
    ]


def replay(work, profile, cases):
    target = Path(os.environ.get("ENCABULATOR_PROBE_TARGET") or work).resolve()
    optimized = profile == "release"
    flags = ["--release"] if optimized else []
    subprocess.run(
        ["cargo", "+1.85.1", "build", "--offline", "--locked", "--lib",
         "--target-dir", str(target), *flags],
        cwd=ROOT, check=True,
    )
    library = target / profile / "libriemann_encabulator.rlib"
    for label, count, requests, expected in cases:
        executable = work / (label + ".exe" if sys.platform == "win32" else label)
        subprocess.run(
            ["rustc", "+1.85.1", "--edition=2021", "-D", "warnings",
             "--extern", f"riemann_encabulator={library}",
             "-L", f"dependency={library.parent / 'deps'}",
             str(HERE / (label + "_probe.rs")), "-o", str(executable),
             *(["-O"] if optimized else [])],
            cwd=ROOT, check=True,
        )
        actual = subprocess.run(
            [str(executable)], input=requests, stdout=subprocess.PIPE, cwd=ROOT, check=True,
        ).stdout
        if actual != expected:
            for index, (observed, wanted) in enumerate(zip(actual.splitlines(), expected.splitlines()), 1):
                if observed != wanted:
                    raise ValueError(f"{label} {profile} row {index}: {observed!r} != {wanted!r}")
            raise ValueError(f"{label} {profile}: output length or line endings differ")
        print(f"P17 {label} {profile}: {count} exact cases, SHA-256 {digest(actual)}", flush=True)


def main():
    cases = test_cases()
    with TemporaryDirectory(prefix="encabulator-p17-production-") as directory:
        for profile in ("debug", "release"):
            replay(Path(directory), profile, cases)


if __name__ == "__main__":
    main()
