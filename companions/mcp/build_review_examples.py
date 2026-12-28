"""Rebuild check-only examples from the installed contracts and a matching native solver.

Only computational siblings are generated. Never weaken a submitted formal request.
Use --check in CI to compare the examples, then replay each as a separate base client.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import tempfile

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("composition", ROOT/"companions/discovery/composition.py")
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)
EX = ROOT/"companions/solver/examples"
DEFAULT = ROOT/"companions/mcp/src/encabulator_mcp/reviews.json"


def examples(binary):
    native = c.backend(binary.resolve(strict=True))
    for file in [EX/"composition.json", *sorted((EX/"composition").glob("*.json"))]:
        q = c.read(file)
        kind = q["objects"][q["subject"]]["kind"]
        if q["objective"].get("formal"):
            # A distinct computational question supplied for checker testing only.
            q["objective"]["formal"] = False
        out = c.solve(q, native)
        if out["status"] != "checked":
            raise ValueError(f"{kind} computational example incomplete")
        proof = out["proof"]
        receipt = c.v.check(q, proof)
        if receipt["formal"] or receipt != out["verification"]:
            raise ValueError("unexpected review")
        yield kind, dict(arguments=dict(request=q, action="check", proof=proof),
                         expected_sha256=c.v.digest(receipt))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("solver", type=Path)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--out", type=Path, default=DEFAULT)
    args = parser.parse_args()
    rows = dict(examples(args.solver))
    if rows.keys() != c.v.REGISTRY["contracts"].keys():
        raise ValueError("missing composition fixtures")
    raw = c.v.raw(rows)
    if args.check:
        if raw != args.out.read_bytes():
            raise SystemExit("refresh computational review examples")
    else:
        with tempfile.NamedTemporaryFile(dir=args.out.parent, delete=False) as f:
            f.write(raw)
        Path(f.name).chmod(0o644)
        Path(f.name).replace(args.out)
    print("Validated", len(rows), "review examples,", len(raw), "bytes")
