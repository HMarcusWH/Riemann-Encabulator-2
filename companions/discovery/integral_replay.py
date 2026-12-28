"""Opt-in offline integral replay v2.

The caller supplies the original subject and an integral-solve certificate
separately. Canonical equivalence requires the trusted native solver. For
mathematical equivalence any *successful* automatic pivot can be proposed.
A failure to find a pivot is not evidence in this mode. This receipt is
separate from composition v1 and confers no formal verification status.
"""
import argparse
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SPEC = spec_from_file_location("composition", HERE/"composition.py")
c = module_from_spec(SPEC)
SPEC.loader.exec_module(c)
v = c.v


def canonical(subject, solver):
    v.need(solver is not None, "canonical replay needs a trusted solver executable")
    with tempfile.TemporaryDirectory() as work:
        path = Path(work)/"subject.json"
        path.write_bytes(v.raw(subject))
        status = subprocess.run([Path(solver).resolve(), "integral-solve", "--request", path],
                                cwd=work, capture_output=True, timeout=120)
        v.need(status.returncode == 0, "native solver rejected the subject")
        return c.decode(status.stdout)


def automatic(api, s, certificate):
    """Check a submitted coordinate permutation, without a pivot search."""
    p, x, y, _ = api.read_causal(s)
    v.need(p == 0, "prescribed pivot cannot be replaced")
    witness, claim = certificate["witness"], certificate["conclusion"]
    v.need(type(witness) is dict and type(claim) is dict, "malformed certificate")
    selected = witness.get("selected")
    if type(selected) is list:
        v.need(len(selected) == 2, "invalid scalar selection")
        i, j = selected
        v.need(type(i) is type(j) is int and 0 <= i < y and 0 <= j < x,
               "invalid scalar index")
        p = 1
    else:
        v.fields(selected, "rows columns")
        i, j = selected["rows"], selected["columns"]
        for indices, dim in ((i, y), (j, x)):
            v.need(type(indices) is list and 2 <= len(indices) <= 6
                   and all(type(k) is int and 0 <= k < dim for k in indices)
                   and indices == sorted(set(indices)), "invalid block indices")
        p = len(i)
        v.need(len(j) == p, "nonsquare pivot")
    rows, cols = api.pivot_order(i, y), api.pivot_order(j, x)
    reduced = dict(s, cells=[[p, x-p, y-p]], bands=[
        [[band[r][k] for k in cols] for r in rows] for band in s["bands"]])
    # Preserve support and objective. Check det, adjugate, bordered minors,
    # any shears and the target with the independent explicit-pivot checker.
    explicit = {k:a for k, a in witness.items() if k != "selected"}
    expected = api.causal(reduced, explicit)
    v.need(expected["compression"] is True, "the submitted pivot has no admitted inverse")
    expected["selected"] = selected
    api.same(claim, expected, "different conclusion or pivot")
    return expected


def review(subject, certificate, equivalence, *, solver=None):
    v.strict(subject)
    v.strict(certificate)
    v.fields(certificate, "witness conclusion")
    v.need(type(subject) is dict and subject.get("kind") in v.IC, "unknown integral subject")
    v.need(equivalence in ("canonical", "mathematical"), "explicit equivalence required")
    api = v.load(v.IC[subject["kind"]])
    pins = {p.name:sha256(p.read_bytes()).hexdigest() for p in
            (Path(__file__), Path(api.__file__), Path(v.__file__), Path(c.__file__))}
    if equivalence == "canonical":
        v.need(v.raw(canonical(subject, solver)) == v.raw(certificate), "noncanonical integral derivation")
        pins["native"] = sha256(Path(solver).read_bytes()).hexdigest()
    else:
        v.need(solver is None, "mathematical replay does not run a solver")
    if (equivalence == "mathematical" and subject["kind"] == "causal_complex"
            and all(cell[0] == 0 for cell in subject["cells"])):
        conclusion = automatic(api, subject, certificate)
    else:
        conclusion = api.check(subject, certificate)
    return dict(format="encabulator/integral-replay-v2", equivalence=equivalence,
                subject_sha256=v.digest(subject), certificate_sha256=v.digest(certificate),
                checker_sha256=v.digest(pins), conclusion=conclusion, formal=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--subject", required=True, type=Path)
    parser.add_argument("--certificate", required=True, type=Path)
    parser.add_argument("--equivalence", required=True, choices=["canonical", "mathematical"])
    parser.add_argument("--solver", type=Path, help="trusted encabulator-solver for canonical mode only")
    parser.add_argument("--expect", type=Path, help="independently saved v2 receipt to match")
    args = parser.parse_args()
    receipt = review(c.read(args.subject), c.read(args.certificate),
                     args.equivalence, solver=args.solver)
    if args.expect:
        v.need(v.raw(receipt) == v.raw(c.read(args.expect)), "different replay binding")
    return receipt


if __name__ == "__main__":
    try:
        sys.stdout.buffer.write(v.raw(main()))
    except (ValueError, KeyError, TypeError, IndexError, AttributeError,
            ArithmeticError, OSError, subprocess.SubprocessError) as exc:
        sys.exit(str(exc))
