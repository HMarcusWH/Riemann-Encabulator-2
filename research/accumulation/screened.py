"""Minimum-degree recurrence search over the accumulation worker's 32 samples.

Use predict for proposals, solve for a checked source model. The recorded
study still imports policy.predict directly to reproduce its frozen decisions.
"""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if __name__ == "__main__":
    sys.path.insert(0, str(HERE))

from policy import Native, holds, predict as native_predict
from verify import canonical, det, digest, program, vector


def _matches(samples, law):
    # holds() assumes trusted coefficients. Python bool compares equal to 1.
    return (type(law) is list and 2 <= len(law) <= 17
            and all(type(x) is int and x.bit_length() <= 16384 for x in law)
            and holds(samples, law))


def predict(samples, state, worker, *, fallback=True):
    """Use a previously admitted state without mutating it or inspecting a model.

    Each native invocation has its own bounds. Only mathematical misses permit
    a second invocation. A resource error stops the search. Native operation
    counters exclude the host-side matching and exact determinant tests.
    """
    vector(samples, 32)
    if type(fallback) is not bool:
        raise TypeError("fallback must be a boolean")
    nonsingular = {}
    reads = skipped = 0

    def minimal(law):
        # A shorter law would give a nonzero null vector in this leading block.
        # Its determinant depends on the samples and degree alone.
        degree = len(law) - 1
        if degree not in nonsingular:
            block = [samples[i:i + degree] for i in range(degree)]
            nonsingular[degree] = det(block) != 0
        return nonsingular[degree]

    def finish(result):
        result.update(reads=reads, skipped=skipped, determinants=len(nonsingular))
        return result

    # No positive-degree leading block can be invertible on a zero prefix.
    if not any(samples):
        return finish(dict(v=[], via="miss", calls=[], ops=0, peak=0, rank=0,
                           kernels=0, trial=[], error="zero-sequence", fallback_used=False))

    for fact in state["facts"]:
        reads += 1
        law = fact["v"]
        if not _matches(samples, law):
            continue
        if minimal(law):
            return finish(dict(v=law[:], via=fact["id"], calls=[], ops=0, peak=0,
                               rank=0, kernels=0, trial=[], error=None,
                               fallback_used=False))
        skipped += 1

    def attempt(view, mode):
        result = native_predict(samples, view, worker, mode)
        # A ratio is a legitimate bounded result for a different objective.
        if result["error"] is not None:
            result.update(v=[], via="miss")
            return result
        if not result["v"]:
            return result
        law = result["v"]
        if not _matches(samples, law) or not minimal(law):
            result.update(v=[], via="miss", error="invalid-recurrence")
        return result

    # Bypass the historical first-match shortcut while keeping all programs,
    # learned priorities and counters available to the bounded worker.
    bounded = attempt(dict(state, facts=[]), "C")
    bounded["fallback_used"] = False
    misses = (None, "ratio-outside-objective", "invalid-recurrence")
    if bounded["v"] or not fallback or bounded["error"] not in misses:
        return finish(bounded)

    # The full 16 x 17 Hankel pass must receive neither facts nor programs.
    wide = attempt(dict(facts=[], programs=[]), "wide")
    wide.update(fallback_used=True, bounded_error=bounded["error"],
                bounded_kernels=bounded["kernels"], bounded_ops=bounded["ops"],
                rank=bounded["rank"], peak=max(bounded["peak"], wide["peak"]))
    for key in ("ops", "kernels", "calls", "trial"):
        wide[key] = bounded[key] + wide[key]
    return finish(wide)


def solve(model, state, worker, *, fallback=True):
    """Build and independently replay a certificate before exposing it."""
    from learn import judge

    prediction = predict(model["train"], state, worker, fallback=fallback)
    verdict, _ = judge(model, prediction)
    return dict(prediction=prediction, verified=verdict["ok"],
                certificate=verdict["proof"] if verdict["ok"] else None,
                reason=verdict["reason"] or prediction["error"])


def snapshot(generation):
    """Read only the recorded methods state, bound to its recorded digest."""
    if type(generation) is not int or not 0 <= generation <= 10:
        raise ValueError("generation must be 0 through 10")
    for guard in ("LOCK.sha256", "SEARCH.sha256"):
        for line in (HERE / guard).read_text(encoding="utf-8").splitlines():
            expected, path = line.split("  ", 1)
            if hashlib.sha256((HERE / path).read_bytes()).hexdigest() != expected:
                raise ValueError(f"study file changed: {path}")
    root = HERE / "run/original"
    states = json.loads((root / f"G{generation:02d}.json").read_bytes())
    events = json.loads((root / "timeline.json").read_bytes())
    expected, = [e[2] for e in events if e[:2] == ["snapshot", generation]]
    if digest(states) != expected:
        raise ValueError("snapshot digest mismatch")
    state = states["C"]
    for entry in state["programs"]:
        program(entry, state["sources"])
    return state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generation", type=int, choices=range(11), default=10)
    parser.add_argument("--bounded-only", action="store_true", help="omit the full Hankel pass")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--samples", type=json.loads, help="JSON array of 32 integers, proposal only")
    group.add_argument("--model", type=Path, help="JSON object with id, A, c, x and train")
    args = parser.parse_args()
    state = snapshot(args.generation)
    target = Path(os.environ.get("CARGO_TARGET_DIR", HERE / "engine/target"))
    os.environ.setdefault("ACC_BIN", str(target / "release/accumulate"))
    worker = Native()
    try:
        if args.model is not None:
            result = solve(json.loads(args.model.read_bytes()), state, worker,
                           fallback=not args.bounded_only)
        else:
            proposal = predict(args.samples, state, worker, fallback=not args.bounded_only)
            result = dict(prediction=proposal, verified=False, certificate=None)
    finally:
        worker.close()
    print(canonical(result))
    if args.model is not None and not result["verified"]:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
