"""Sparse v1 oracle, dense equivalence tests and an explicit cross-runtime replay gate."""

import argparse
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import tracemalloc
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "verification"))
import check_sparse_linear as sp

encode = sp.canonical
POLICY = encode(sp.DEFAULT_POLICY)
D5 = ROOT / "qa/integration/beilinson-soule/obstruction-d5"


def pair(s, witness):
    return (encode({"format": sp.PROOF, "statement": s, "witness": witness}),
            encode({"format": sp.GOAL, "statement": s}), POLICY)


def contradiction(n, erase=False):
    a = {"rows": n, "columns": n, "entries": [[i, max(0, i - 1), "1"] for i in range(n)]}
    s = {"variables": n, "matrix": a, "rhs": ["1", "1" if erase else "2"] + ["1"] * (n - 2)}
    return pair({"type": sp.SYSTEM, "system": s}, {"left": ["1", "-1"] + ["0"] * (n - 2)})


def identity(n):
    z = ["0"] * n
    a = {"rows": n, "columns": n, "entries": [[i, i, "1"] for i in range(n)]}
    p = {"objective": ["1"] * n, "rhs": z, "constraints": a}
    return pair({"type": sp.OPTIMAL, "problem": p, "point": z, "value": "0"},
                {"kind": "optimal", "primal": z, "dual": z})


def transport():
    raw = json.loads((ROOT / "qa/integration/linear-program/transport-360.json").read_bytes())
    p = {k: raw[k] for k in ("constraints", "rhs", "objective")}
    a, cert = p["constraints"], raw["certificate"]

    def full(items, n):
        out = ["0"] * n
        for i, v in items:
            out[i] = v
        return out

    point = full(cert["primal"], a["columns"])
    return pair({"type": sp.OPTIMAL, "problem": p, "point": point, "value": cert["value"]},
                {"kind": "optimal", "primal": point, "dual": full(cert["dual"], a["rows"])})


def d5():
    return (*sp.from_dense((D5 / "proof.json").read_bytes(), (D5 / "goal.json").read_bytes(), POLICY), POLICY)


def positives():
    for n in (179, 180, 1024):
        yield f"contradiction-{n}", contradiction(n)
    yield "LP-identity-180", identity(180)
    yield "transport-360", transport()
    yield "obstruction-d5", d5()
    p = {"objective": ["-1"], "constraints": {"rows": 1, "columns": 1, "entries": []}, "rhs": ["0"]}
    yield "unbounded", pair({"type": sp.UNBOUNDED, "problem": p},
                            {"kind": "unbounded", "primal": ["0"], "ray": ["1"]})
    p["rhs"] = ["-1"]
    yield "infeasible", pair({"type": sp.INFEASIBLE, "problem": p}, {"kind": "infeasible", "dual": ["1"]})


def negatives():
    for n in (179, 180, 1024):
        yield f"erased-{n}", contradiction(n, erase=True)
    p, g, a = contradiction(3)
    yield "mixed", (p, p, a)
    yield "policy", (p, g, encode(dict(sp.DEFAULT_POLICY, allowedTypes=[])))
    yield "duplicate-key", (p.replace(b'"witness":', b'"witness": null, "witness":'), g, a)
    yield "wrong-witness", (p.replace(b'"-1"', b'"-2"'), g, a)
    yield "stale", (p, contradiction(4)[1], a)
    yield "out-of-bounds", contradiction(1025)
    for name, row in [("signed-zero", [1, 0, "-0"]), ("explicit-zero", [1, 0, "0"]),
                      ("duplicate", [0, 0, "1"]), ("out-of-range", [1, 3, "1"]),
                      ("fraction", [1, 0, "2/2"]), ("float", [1.0, 0, "1"])]:
        doc = json.loads(p)
        doc["statement"]["system"]["matrix"]["entries"][1] = row
        yield name, pair(doc["statement"], doc["witness"])
    doc = json.loads(p)
    del doc["statement"]["system"]["matrix"]["columns"]
    yield "shape", pair(doc["statement"], doc["witness"])
    doc = json.loads(p)
    doc["witness"]["unused"] = True
    yield "unknown", pair(doc["statement"], doc["witness"])
    p, g, _ = identity(2)
    for name, value in [("point", ["0", "1"]), ("value", "1")]:
        doc = json.loads(p)
        doc["statement"][name] = value
        yield name, pair(doc["statement"], doc["witness"])
    doc = json.loads(p)
    doc["statement"]["problem"]["objective"][1] = "2"
    yield "objective", (encode(doc), g, a)
    doc = json.loads(p)
    doc["witness"]["dual"] = ["2", "0"]
    yield "dual", pair(doc["statement"], doc["witness"])
    doc = json.loads(identity(101)[0])
    doc["statement"]["problem"]["constraints"]["entries"] = [
        [i // 101, i % 101, "1"] for i in range(sp.MAX_NNZ + 1)]
    yield "nnz", pair(doc["statement"], doc["witness"])
    empty = {"objective": ["-1"], "constraints": {"rows": 1, "columns": 1, "entries": []}, "rhs": ["1"]}
    yield "ray-only", pair({"type": sp.UNBOUNDED, "problem": empty},
                           {"kind": "unbounded", "primal": ["0"], "ray": ["1"]})
    empty["rhs"] = ["0"]
    yield "bad-farkas", pair({"type": sp.INFEASIBLE, "problem": empty}, {"kind": "infeasible", "dual": ["1"]})
    yield "bad-ray", pair({"type": sp.UNBOUNDED, "problem": empty},
                          {"kind": "unbounded", "primal": ["0"], "ray": ["0"]})
    doc = json.loads(contradiction(64)[0])
    # Pairwise coprime denominators make the column accumulator grow past the cap.
    from math import factorial
    matrix = doc["statement"]["system"]["matrix"]
    matrix["entries"] = [[i, 0, f"1/{(i + 1) * factorial(100) + 1}"] for i in range(64)]
    doc["witness"]["left"] = ["1"] * 64
    yield "growth", pair(doc["statement"], doc["witness"])


class SparseReplay(unittest.TestCase):
    def test_mutations(self):
        for name, inputs in negatives():
            with self.subTest(name=name), self.assertRaises(ValueError) as error:
                sp.verify(*inputs)
            if name == "growth":
                self.assertIn("component limit", str(error.exception))

    def test_positive(self):
        for name, inputs in positives():
            with self.subTest(name=name):
                self.assertLessEqual(max(map(len, inputs)), 1 << 20)
                self.assertEqual(sp.verify(*inputs)["status"], "established")
        self.assertEqual(len(d5()[0]), 70730)
        self.assertLess(len(d5()[0]), (D5 / "proof.json").stat().st_size)

    def test_conversion_requires_original_goal(self):
        with self.assertRaises(ValueError):
            sp.from_dense((D5 / "proof.json").read_bytes(), contradiction(2)[1], POLICY)

    def test_dense_equivalence(self):
        # Reconstruct a retained dense goal and proof-v1 in the opposite direction
        # on each small shape. The production sparse path never allocates this grid.
        for name, docs in [("small-optimum", identity(2)), *positives()]:
            proof = json.loads(docs[0])
            s = copy.deepcopy(proof["statement"])
            is_lp = s["type"] != sp.SYSTEM
            data = s["problem" if is_lp else "system"]
            key = "constraints" if is_lp else "matrix"
            matrix = data[key]
            if matrix["rows"] * matrix["columns"] > 32400:
                continue
            data[key] = [["0"] * matrix["columns"] for _ in range(matrix["rows"])]
            for i, j, q in matrix["entries"]:
                data[key][i][j] = q
            packet = {"format": sp.dense.FORMAT, "conclusion": "c", "statement": s, "steps": [
                {"id": "p", "rule": "linearProgramProblem" if is_lp else "rationalLinearSystem",
                 "premises": [], "witness": data},
                {"id": "c", "rule": "linearProgramCertificate" if is_lp else "linearInconsistency",
                 "premises": ["p"], "witness": proof["witness"]}]}
            wire = encode(packet)
            if name in {"contradiction-180", "LP-identity-180"}:
                self.assertGreater(len(wire), sp.dense.MAX_BYTES)
                with self.assertRaises(ValueError):
                    sp.from_dense(wire, encode(s), POLICY)
            else:
                self.assertEqual(sp.from_dense(wire, encode(s), POLICY), docs[:2])


def measures():
    """Peak counts allocations while replaying from canonical bytes, including decoding."""
    for name, docs in positives():
        tracemalloc.start()
        result = sp.verify(*docs)
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        # Size a complete worker-style request with escaped canonical strings.
        # This is a measurement only. U8 is deliberately an offline operation.
        request = ["verify_sparse", {k: v.decode() for k, v in zip(("proof", "goal", "policy"), docs)}]
        print(json.dumps({"case": name, "proof": len(docs[0]), "goal": len(docs[1]), "policy": len(docs[2]),
                          "replay_request": len(json.dumps(request, separators=(",", ":")).encode()),
                          "work": result["work"], "python_peak": peak}))


def cross_check(binary, wasi):
    """Gate the same signed and adversarial packets in each explicitly selected runtime."""
    sys.path.insert(0, str(ROOT / "companions/python-sdk/src"))
    from encabulator_proof import ProofVerifier

    native = ProofVerifier(binary)
    if native.sparse_policy() != POLICY:
        raise ValueError("policy mismatch")
    node = ["node", "--input-type=module", "-e", """
        import {verifySparse} from './companions/proof-runtime/sparse-linear.mjs';
        import {readFileSync} from 'node:fs';
        const docs = process.argv.slice(1).map(p=>readFileSync(p,'utf8'));
        try { console.log(JSON.stringify(verifySparse(...docs))); }
        catch (error) { console.log(JSON.stringify({status:'rejected',message:error.message})); process.exitCode = 1; }
    """]
    wasm = ["node", "--disable-warning=ExperimentalWarning", "companions/proof-verifier/wasm.mjs",
            str(wasi.resolve()), "verify-sparse"]
    with tempfile.TemporaryDirectory() as folder, native.batch() as worker:
        paths = [Path(folder) / (k + ".json") for k in ("proof", "goal", "policy")]
        count = 0
        for positive, cases in ((True, positives()), (False, negatives())):
            for name, docs in cases:
                expected = sp.verify(*docs) if positive else None
                for path, data in zip(paths, docs, strict=True):
                    path.write_bytes(data)
                outputs = []
                for cmd in (node, wasm):
                    run = subprocess.run([*cmd, *paths], cwd=ROOT, capture_output=True, timeout=60)
                    if run.returncode != (0 if positive else 1):
                        raise ValueError(f"{name}, {cmd[1]}: {run.stdout!r} {run.stderr!r}")
                    outputs.append(json.loads(run.stdout))
                for client in (native, worker):
                    result = client.verify_sparse(docs[0], goal=docs[1], policy=docs[2])
                    if (result.receipt is not None) != positive:
                        raise ValueError(f"{name}: SDK verdict {result}")
                    if positive:
                        outputs.append(json.loads(result.receipt.canonical_bytes))
                if positive and (any(any(d.get(k) != v for k, v in expected.items()) for d in outputs)
                                 or outputs[1] != outputs[2] or outputs[2] != outputs[3]):
                    raise ValueError(f"{name}: receipt mismatch")
                count += 1
        print(f"{count} sparse cases agree across Python, Node, native, WASI and both SDK modes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--measure", action="store_true")
    parser.add_argument("--cross", nargs=2, type=Path, metavar=("VERIFIER", "WASM"))
    args = parser.parse_args()
    if args.measure:
        measures()
    if args.cross:
        cross_check(*args.cross)
    if not (args.measure or args.cross):
        unittest.main(argv=[sys.argv[0]])
