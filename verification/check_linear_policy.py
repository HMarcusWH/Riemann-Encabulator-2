"""Cross-check policy version 2 in the Rust, Node.js and Python proof verifiers.

    python3 -B verification/check_linear_policy.py RUST_VERIFIER

Every verifier must establish the degree-5 Beilinson-Soule obstruction packet
and a 360-column linear program under the version 2 policy, refuse both under
version 1, and reject the same mutated and oversized packets. Requires Node.js
22+ on PATH.
"""
import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PACKET = ROOT / "qa/integration/beilinson-soule/obstruction-d5"
PROGRAM = ROOT / "qa/integration/linear-program/transport-360.json"
RUNTIME = (ROOT / "companions/proof-runtime/verify.mjs").as_uri()
_SPEC = importlib.util.spec_from_file_location("check_proof_v1", ROOT / "verification/check_proof_v1.py")
python_checker = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(python_checker)

NODE = f"""
import {{ readFileSync }} from 'node:fs';
import {{ decodeProof, verifyLinearProof, verifyProof }} from '{RUNTIME}';
const [proof, goal, policy] = process.argv.slice(1).map(path => readFileSync(path, 'utf8'));
try {{
  const parsed = decodeProof(proof);
  const statement = policy === 'v1' ? verifyProof(parsed, JSON.parse(goal))
    : verifyLinearProof(parsed, JSON.parse(goal), JSON.parse(policy));
  console.log(JSON.stringify({{ ok: statement.type }}));
}} catch (error) {{
  console.log(JSON.stringify({{ error: error.code ?? 'ERROR' }}));
}}
"""


def wire(value):
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode()


def run_all(binary, work, proof, goal, policy):
    """Return one verdict per verifier: True when established."""
    files = {}
    for name, value in (("proof", proof), ("goal", goal)):
        files[name] = work / f"{name}.json"
        files[name].write_bytes(wire(value))
    if policy == "v1":
        files["policy"] = work / "v1-policy.json"
        files["policy"].write_bytes(subprocess.check_output([binary, "policy"]))
        node_policy = work / "v1-marker"
        node_policy.write_text("v1")
    else:
        files["policy"] = work / "policy.json"
        files["policy"].write_bytes(wire(policy))
        node_policy = files["policy"]
    rust = subprocess.run([binary, "verify", files["proof"], files["goal"], files["policy"]],
                          capture_output=True, check=False)
    rust_ok = rust.returncode == 0 and json.loads(rust.stdout)["status"] == "established"
    node = subprocess.run(["node", "--input-type=module", "-e", NODE, files["proof"], files["goal"], node_policy],
                          capture_output=True, check=True)
    node_ok = "ok" in json.loads(node.stdout)
    try:
        python_checker.replay(proof, goal, linear_policy=None if policy == "v1" else policy)
        python_ok = True
    except python_checker.ReplayError:
        python_ok = False
    return {"rust": rust_ok, "node": node_ok, "python": python_ok}


def oversized(n):
    row = ["1"] * n
    system = {"variables": n, "matrix": [row, row], "rhs": ["1", "2"]}
    goal = {"type": "linearSystemInconsistent", "system": system}
    proof = {"format": "riemann-encabulator/proof-v1", "statement": goal, "conclusion": "no", "steps": [
        {"id": "s", "rule": "rationalLinearSystem", "premises": [], "witness": system},
        {"id": "no", "rule": "linearInconsistency", "premises": ["s"], "witness": {"left": ["1", "-1"]}},
    ]}
    return proof, goal


def program_packet():
    """Build the dense proof-v1 packet for the pinned transportation program."""
    fixture = json.loads(PROGRAM.read_bytes())
    m = fixture["constraints"]
    dense = [["0"] * m["columns"] for _ in range(m["rows"])]
    for i, j, v in m["entries"]:
        dense[i][j] = v
    program = {"objective": fixture["objective"], "constraints": dense, "rhs": fixture["rhs"]}

    def full(entries, length):
        out = ["0"] * length
        for i, v in entries:
            out[i] = v
        return out

    body = fixture["certificate"]
    point = full(body["primal"], m["columns"])
    statement = {"type": "linearProgramOptimal", "problem": program, "point": point, "value": body["value"]}
    proof = {"format": "riemann-encabulator/proof-v1", "statement": statement, "conclusion": "certificate",
             "steps": [{"id": "problem", "rule": "linearProgramProblem", "premises": [], "witness": program},
                       {"id": "certificate", "rule": "linearProgramCertificate", "premises": ["problem"],
                        "witness": {"kind": "optimal", "primal": point, "dual": full(body["dual"], m["rows"])}}]}
    return proof, statement


def main(binary):
    binary = Path(binary).resolve(strict=True)
    policy = json.loads(subprocess.check_output([binary, "linear-policy"]))
    stored = json.loads((PACKET / "policy.json").read_bytes())
    if stored != policy:
        raise SystemExit("the stored packet policy differs from linear-policy")
    proof = json.loads((PACKET / "proof.json").read_bytes())
    goal = json.loads((PACKET / "goal.json").read_bytes())
    changed_witness = copy.deepcopy(proof)
    left = changed_witness["steps"][1]["witness"]["left"]
    k = next(i for i, v in enumerate(left) if v != "0")
    left[k] = "0" if left[k] != "0" else "1"
    changed_goal = copy.deepcopy(goal)
    changed_goal["system"]["rhs"][0] = "7" if changed_goal["system"]["rhs"][0] != "7" else "8"
    tight = copy.deepcopy(policy)
    tight["limits"]["maxLinearDimension"] = 159
    nonlinear = copy.deepcopy(policy)
    nonlinear["allowedRules"] = sorted(nonlinear["allowedRules"] + ["positiveByLdl"])
    lp = program_packet()
    lp_wrong = copy.deepcopy(lp[0])
    dual = lp_wrong["steps"][1]["witness"]["dual"]
    dual[0] = str(int(dual[0]) + 1) if dual[0].lstrip("-").isdigit() else "1"
    cases = [
        ("degree-5 packet, version 2", proof, goal, policy, True),
        ("degree-5 packet, version 1", proof, goal, "v1", False),
        ("changed witness", changed_witness, goal, policy, False),
        ("changed goal", proof, changed_goal, policy, False),
        ("policy ceiling below 160", proof, goal, tight, False),
        ("nonlinear rule in version 2", proof, goal, nonlinear, False),
        ("360-column program, version 2", *lp, policy, True),
        ("360-column program, version 1", *lp, "v1", False),
        ("360-column program, changed dual", lp_wrong, lp[1], policy, False),
        ("1,024 variables", *oversized(1024), policy, True),
        ("1,025 variables", *oversized(1025), policy, False),
    ]
    with tempfile.TemporaryDirectory(prefix="encab-linear-policy-") as temporary:
        for label, p, g, pol, expected in cases:
            verdicts = run_all(binary, Path(temporary), p, g, pol)
            if set(verdicts.values()) != {expected}:
                raise SystemExit(f"{label}: verifiers disagree or differ from {expected}: {verdicts}")
            print(f"{label}: {'established' if expected else 'refused'} by Rust, Node.js and Python")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
