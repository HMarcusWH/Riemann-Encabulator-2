"""Cross-check policy version 2 in the Rust, Node.js and Python proof verifiers.

    python3 -B verification/check_linear_policy.py RUST_VERIFIER

Every verifier must establish the degree-5 Beilinson-Soule obstruction packet
and a 360-column linear program under the version 2 policy, refuse both under
version 1, and reject the same mutated and oversized packets. Requires Node.js
22+ on PATH.

The boundary corpus (issue #52, U4) then tightens each limit alone on a two-row
inconsistent system. It finds the least value Rust accepts and compares the outcome,
refusal category, limit name and phase of every runtime at that value and one unit
on either side. Each runtime's outcome must follow its declared capability:
`check_proof_v1.LINEAR_CAPABILITIES`, the Node.js `LINEAR_CAPABILITIES` export, and
Rust, which meters every limit. A restriction a runtime cannot enforce is refused
there as `unsupported`, so strict admission goes to Rust. No runtime reports the
rule at which a refusal happened, so the corpus compares phases instead.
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
  console.log(JSON.stringify({{ error: error.code ?? 'ERROR', limit: error.limit ?? null, phase: error.phase ?? null }}));
}}
"""
NODE_CAPABILITIES = f"""
import {{ LINEAR_CAPABILITIES }} from '{RUNTIME}';
console.log(JSON.stringify(LINEAR_CAPABILITIES));
"""
# Rust meters every limit; maxDimension bounds only rules version 2 does not admit.
RUST_CAPABILITIES = dict.fromkeys(python_checker.LINEAR_LIMITS, "enforced") | {"maxDimension": "not_applicable"}
CATEGORY = {"RESOURCE_LIMIT": "resource_limit", "UNSUPPORTED_LIMIT": "unsupported"}
# Where an enforced limit fires at a different phase than in Rust. Rust bounds the goal's
# dimensions while reading it; Node.js and Python apply the same ceiling during replay.
OTHER_PHASES = {("maxLinearDimension", "node"): "replay", ("maxLinearDimension", "python"): "replay"}


def wire(value):
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode()


def run_all(binary, work, proof, goal, policy):
    """Return one verdict per verifier: True when established."""
    return {name: row["outcome"] == "established" for name, row in outcomes(binary, work, proof, goal, policy).items()}


def outcomes(binary, work, proof, goal, policy, runtimes=("rust", "node", "python")):
    """One record per verifier: outcome, and for a refusal its category's limit and phase."""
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
    out = {}
    if "rust" in runtimes:
        rust = subprocess.run([binary, "verify", files["proof"], files["goal"], files["policy"]],
                              capture_output=True, check=False)
        reply = json.loads(rust.stdout)
        status = reply["status"] if rust.returncode in (0, 1) else "error"
        out["rust"] = {"outcome": status if status in ("established", "resource_limit") else "rejected",
                       "limit": None, "phase": reply.get("phase")}
    if "node" in runtimes:
        node = subprocess.run(["node", "--input-type=module", "-e", NODE, files["proof"], files["goal"], node_policy],
                              capture_output=True, check=True)
        reply = json.loads(node.stdout)
        out["node"] = ({"outcome": "established", "limit": None, "phase": None} if "ok" in reply else
                       {"outcome": CATEGORY.get(reply["error"], "rejected"), "limit": reply["limit"],
                        "phase": reply["phase"]})
    if "python" in runtimes:
        try:
            python_checker.replay(proof, goal, linear_policy=None if policy == "v1" else policy)
            out["python"] = {"outcome": "established", "limit": None, "phase": None}
        except python_checker.PolicyRefusal as error:
            out["python"] = {"outcome": error.category, "limit": error.limit, "phase": error.phase}
        except python_checker.ReplayError:
            out["python"] = {"outcome": "rejected", "limit": None, "phase": None}
    return out


def tiny_system():
    """Two rows [10] with right sides 1 and 2: inconsistent, with left witness [1, -1]."""
    system = {"variables": 1, "matrix": [["10"], ["10"]], "rhs": ["1", "2"]}
    goal = {"type": "linearSystemInconsistent", "system": system}
    proof = {"format": "riemann-encabulator/proof-v1", "statement": goal, "conclusion": "no", "steps": [
        {"id": "s", "rule": "rationalLinearSystem", "premises": [], "witness": system},
        {"id": "no", "rule": "linearInconsistency", "premises": ["s"], "witness": {"left": ["1", "-1"]}},
    ]}
    return proof, goal


def tightened(policy, limit, value):
    out = copy.deepcopy(policy)
    out["limits"][limit] = value
    if limit == "maxLinearDimension":
        out["limits"]["maxDimension"] = min(out["limits"]["maxDimension"], value)
    return out


def expected(capability, value, boundary, ceiling, rust_phase):
    """The outcome a runtime with this capability must give at one tightened value."""
    if capability == "not_applicable" or (value >= boundary and (capability == "enforced" or value == ceiling)):
        return "established", None
    if capability in ("ceiling_only", "unsupported"):
        return "unsupported", "policy"
    return "resource_limit", rust_phase


def boundary_corpus(binary, work, policy):
    """Rows (limit, value, runtime, outcome, limit name, phase); raises on any disagreement."""
    node = subprocess.run(["node", "--input-type=module", "-e", NODE_CAPABILITIES], capture_output=True,
                          check=True, text=True)
    declared = {"rust": RUST_CAPABILITIES, "node": json.loads(node.stdout),
                "python": dict(python_checker.LINEAR_CAPABILITIES)}
    for name, table in declared.items():
        if set(table) != set(policy["limits"]):
            raise SystemExit(f"{name} declares capabilities for {sorted(table)}, not the policy limits")
    proof, goal = tiny_system()
    rows = []
    for limit in sorted(policy["limits"]):
        ceiling = policy["limits"][limit]
        rust = lambda v: outcomes(binary, work, proof, goal, tightened(policy, limit, v), ("rust",))["rust"]  # noqa: E731
        low, high = 1, ceiling
        if rust(high)["outcome"] != "established":
            raise SystemExit(f"{limit}: Rust refuses the packet even at the ceiling")
        while low < high:
            mid = (low + high) // 2
            low, high = (low, mid) if rust(mid)["outcome"] == "established" else (mid + 1, high)
        boundary = low
        refused = rust(boundary - 1) if boundary > 1 else None
        phase = refused["phase"] if refused else None
        for value in (boundary - 1, boundary, boundary + 1):
            if not 1 <= value <= ceiling:
                continue
            got = outcomes(binary, work, proof, goal, tightened(policy, limit, value))
            for runtime, record in got.items():
                want, want_phase = expected(declared[runtime][limit], value, boundary, ceiling,
                                            OTHER_PHASES.get((limit, runtime), phase))
                named = record["limit"] if runtime != "rust" else (limit if want != "established" else None)
                if record["outcome"] != want or (want != "established" and (
                        record["phase"] != want_phase or named != limit)):
                    raise SystemExit(f"{limit}={value} ({runtime}, {declared[runtime][limit]}): got {record}, "
                                     f"expected {want} at phase {want_phase}")
                rows.append((limit, value, runtime, record["outcome"], named, record["phase"]))
        print(f"{limit}: boundary {boundary}; " + "; ".join(
            f"{v}: " + ", ".join(f"{r} {o}" for lim, v2, r, o, _, _ in rows if lim == limit and v2 == v)
            for v in (boundary - 1, boundary, boundary + 1) if 1 <= v <= ceiling))
    return rows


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
        for label, p, g, pol, established in cases:
            verdicts = run_all(binary, Path(temporary), p, g, pol)
            if set(verdicts.values()) != {established}:
                raise SystemExit(f"{label}: verifiers disagree or differ from {established}: {verdicts}")
            print(f"{label}: {'established' if established else 'refused'} by Rust, Node.js and Python")
        boundary_corpus(binary, Path(temporary), policy)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
