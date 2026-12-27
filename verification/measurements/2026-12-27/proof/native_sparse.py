"""Cross-check the sparse pilot on a host without a WASI target.

Run with Python -IB from the RE2 source root, passing the trusted native
encabulator-proof-verifier executable as the only argument.
"""

import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path[:0] = [str(Path("verification").resolve()), str(Path("companions/python-sdk/src").resolve())]
from encabulator_proof import ProofVerifier
import test_sparse_linear as cases

NODE = """
import { verifySparse } from './companions/proof-runtime/sparse-linear.mjs';
import { readFileSync } from 'node:fs';
const docs = process.argv.slice(1).map(p => readFileSync(p, 'utf8'));
try {
  console.log(JSON.stringify(verifySparse(...docs)));
} catch (error) {
  console.log(JSON.stringify({status:'rejected', message:error.message}));
  process.exitCode = 1;
}
"""


def compare(binary):
    native = ProofVerifier(binary)
    if native.sparse_policy() != cases.POLICY:
        raise ValueError("policy mismatch")
    commands = (["node", "--input-type=module", "-e", NODE], [binary, "verify-sparse"])
    counts = {}
    with tempfile.TemporaryDirectory() as folder, native.batch() as worker:
        paths = [Path(folder) / (k + ".json") for k in ("proof", "goal", "policy")]
        for accept, rows in ((True, cases.positives()), (False, cases.negatives())):
            count = 0
            for name, docs in rows:
                expected = cases.sp.verify(*docs) if accept else None
                for path, data in zip(paths, docs, strict=True):
                    path.write_bytes(data)
                outputs = []
                for command in commands:
                    run = subprocess.run([*command, *paths], capture_output=True, timeout=60)
                    if run.returncode != (0 if accept else 1):
                        raise ValueError(f"{name} returned {run.returncode} in {command[1]}")
                    outputs.append(json.loads(run.stdout))
                for client in (native, worker):
                    result = client.verify_sparse(docs[0], goal=docs[1], policy=docs[2])
                    if (result.receipt is not None) != accept:
                        raise ValueError(f"{name} SDK verdict")
                    if accept:
                        outputs.append(json.loads(result.receipt.canonical_bytes))
                if accept and (any(any(d.get(k) != v for k, v in expected.items()) for d in outputs)
                               or outputs[1] != outputs[2] or outputs[2] != outputs[3]):
                    raise ValueError(f"{name} receipt mismatch")
                count += 1
            counts["accepted" if accept else "rejected"] = count
    return counts


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1]).resolve(strict=True))))
