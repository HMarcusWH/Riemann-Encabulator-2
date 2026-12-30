"""Fresh Lean research checks and portable proof-v1 evidence."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from typing import Annotated, Literal

from pydantic import Field, StrictInt, StrictStr

from . import proofs
from .discovery import check_recurrence
from .failures import Code, ToolFailure
from .registry import ROOT, tool

Group = Literal["local", "ring", "spectral", "rule14", "orbit", "composition", "slot-sum", "gain"]
Index = Annotated[StrictInt, Field(ge=0, le=23)]
Integer = Annotated[StrictStr, Field(pattern=r"^(0|-?[1-9][0-9]{0,5})$")]
Vector = Annotated[list[Integer], Field(max_length=8)]
Matrix = Annotated[list[Vector], Field(min_length=1, max_length=8)]
_COMPILER = re.compile(r"Lean \(version 4\.37\.1, [^,]+, commit 6be762c4573d467cf3159beda61a8e74cc269a36, Release\)")
_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
_REPORT = re.compile(r"^'([^'\n]+)' (?:depends on axioms: \[([^\]]*)\]|does not depend on any axioms)$", re.M)
_RULE14 = "CA Relax Comparison Segments Counts Reduction Bounds Improved Obstruction Optimize Variants"
_RESEARCH = {
    "local": ("stability/Local", "Stability", "coding budget cuts obstruction"),
    "ring": ("scale/Ring", "Ring", "conservation output maximality"),
    "spectral": ("spectral/Gap", "DifferenceGram", "overlap_gap two_site"),
}
_DISCOVERY = {
    "gain": ("gain-lean", "EncabulatorGain",
             "commonTail eventualNoExcess excludeFrequent substitutionSolves substitutionUnique "
             "Trials.smallExcess Trials.disjointScales Trials.differentPrices Trials.movingBudget Trials.signedPrimitive"),
    "composition": ("analysis/composition-lean", "EncabulatorComposition",
                    "noCycles inheritsTransitiveAssumptions conditionalSound closedSound"),
    "slot-sum": ("strategy/slot-sum-lean", "EncabulatorSlotSum",
                 "slotSumSound mixFirstSound stateSumSound stateCheckSound denseSplitSound "
                 "splitEnumerationSound Trials.stateTrial Trials.denseTrial Trials.noncommutation"),
}
# SHA-256 of LF-normalized input bytes, joined by NUL in compilation order.
# Only these shipped programs and the integer-only generator may feed Lean.
_DIGESTS = {
    "gain": "02a2e4ea661876a0141547a4f43d82e3e4f7a883f08e1085a5f36449f9ae686f",
    "local": "5988fa13e33d77768296f1bf60c2ee8d6741476da11b92091b683e219d56148e",
    "ring": "bcbf7bcce4e731d1998e14821fb98af92c5c41346514b9a6916d3cecc7685d9b",
    "spectral": "d5ece35f336aa12574ddf6ef21ed1b94b6d5c43760349586bda465328522ba19",
    "rule14": "47bcdc05aa76894dc2f0228531410919bcba148fdd5b6195905d14e055c14765",
    "orbit": "5d9ef8a4cc967300cb5c2ddb3fb7bc07360c1f5953917be84185c23e9e91afc8",
    "composition": "69b5eec92d4f5565bd24621aa56fa10090a4d4522a39e27d15879a9dab09e0c3",
    "slot-sum": "593750cd6b115a79a28a6f408261e8f7910ee5a87e63597adc59c55faf6f1abc",
    "generator": "a646e3864a338151d98add03ecde777f84bb359a41cd97dcd27940c36209a803",
}


def _source():
    root = Path(os.environ.get("ENCABULATOR_SOURCE", ""))
    if not root.is_absolute() or not root.is_dir():
        raise ToolFailure(Code.UNAVAILABLE, "The full installation with ENCABULATOR_SOURCE is required")
    return root


def _inputs(key, *paths):
    try:
        parts = [(_source() / path).read_text(encoding="utf-8") for path in paths]
    except OSError as exc:
        raise ToolFailure(Code.UNAVAILABLE, "Required Lean sources missing. Reinstall the full server.") from exc
    if sha256("\0".join(parts).encode()).hexdigest() != _DIGESTS[key]:
        raise ValueError("Lean source digest mismatch. Reinstall from a matching checkout.")
    return parts


def _axioms(log, required):
    found = {}
    for name, line in _REPORT.findall(log):
        names = [item.strip() for item in line.split(",")] if line else []
        if name in found or not set(names) <= _AXIOMS:
            raise ValueError("Lean reported a duplicate declaration or unauthorized axiom")
        found[name] = names
    if set(found) != required:
        raise ValueError("Missing or unexpected Lean axiom reports")
    return found


def _compile(files, declarations):
    compiler = Path(os.environ.get("ENCABULATOR_LEAN", ""))
    if not compiler.is_absolute() or not compiler.is_file():
        raise ToolFailure(Code.UNAVAILABLE, "Install the full server or set ENCABULATOR_LEAN to the official Lean 4.37.1 compiler")
    with TemporaryDirectory() as work:
        env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR") if k in os.environ}
        env.update(PATH=str(compiler.parent), LEAN_PATH=work, TEMP=work, TMP=work, TMPDIR=work)

        def run(*flags):
            try:
                result = subprocess.run([compiler, *flags], cwd=work, env=env, encoding="utf-8",
                                        stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
            except subprocess.TimeoutExpired as exc:
                raise ToolFailure(Code.TIMEOUT, "Lean timed out") from exc
            except OSError as exc:
                raise ToolFailure(Code.UNAVAILABLE, "Lean failed to start") from exc
            log = result.stdout + result.stderr
            if result.returncode or "warning:" in log or "sorryAx" in log:
                raise ValueError(f"Lean could not certify {flags[-1]}. No proof was established.")
            return log

        version = run("--version").strip()
        if not _COMPILER.fullmatch(version):
            raise ToolFailure(Code.UNAVAILABLE, "Lean 4.37.1 official release required for research replay")
        logs, hashes = [], {}
        for file, text in files.items():
            raw = text.encode()
            (Path(work) / file).write_bytes(raw)
            hashes[file] = sha256(raw).hexdigest()
            logs.append(run("-j1", "--trust=0", "-DwarningAsError=true", "-o", Path(file).stem + ".olean", file))
        return {"status": "verified", "kernel_checked": True, "compiler": version, "trust": 0,
                "source_sha256": hashes, "axioms": _axioms("\n".join(logs), declarations)}


def _group(group, index):
    if type(index) is not int or not 0 <= index < 24 or (group != "orbit" and index):
        raise ToolFailure(Code.INVALID, "Only orbit accepts a nonzero index, from 0 through 23")
    if group == "orbit":
        source, = _inputs("orbit", "research/theorems/formal/Orbits.lean")
        head, *blocks = source.split("theorem orbit_")
        declaration = "orbit_" + blocks[index].split()[0]
        return {"Orbit.lean": head + "theorem orbit_" + blocks[index]}, {declaration}
    if group in _RESEARCH:
        path, namespace, names = _RESEARCH[group]
        text, = _inputs(group, f"research/theorems/{path}.lean")
        files = {Path(path).name + ".lean": text}
    elif group == "rule14":
        namespace = "Stability"
        names = ("relax compare8 critical padded_bound stability128 stability100 original "
                 "width_lower local_global budget_bound stability58 stability_opt one_length")
        modules = [name + ".lean" for name in _RULE14.split()]
        parts = _inputs(group, *("research/accumulation/lean/" + name for name in modules))
        files = dict(zip(modules, parts, strict=True))
    elif group in _DISCOVERY:
        path, namespace, names = _DISCOVERY[group]
        modules = ["Targets.lean", "Proofs.txt"] + (["Controls.txt"] if group in {"slot-sum", "gain"} else [])
        parts = _inputs(group, *(f"companions/discovery/{path}/{name}" for name in modules))
        files = {"Proof.lean": "\n\n".join(part.rstrip() for part in parts) + "\n"}
    else:
        raise ValueError("Unknown Lean group")
    return files, {f"{namespace}.{name}" for name in names.split()}


def ready():
    """Probe the exact compiler and pinned inputs without compiling any declarations."""
    try:
        for group in (*_RESEARCH, *_DISCOVERY, "rule14", "orbit"):
            _group(group, 0)
        _inputs("generator", "research/theorems/formalize.py")
        compiler = Path(os.environ["ENCABULATOR_LEAN"])
        with TemporaryDirectory() as work:
            version = subprocess.run([compiler, "--version"], env={"PATH": str(compiler.parent)},
                                     stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                     timeout=8, cwd=work, check=True)
        return bool(_COMPILER.fullmatch(version.stdout.strip()))
    except (OSError, ValueError, subprocess.SubprocessError):
        return False


@tool
def lean_replay(group: Group, index: Index = 0) -> dict:
    """Compile a named research or discovery group in a fresh Lean 4.37.1 process.
    For orbit select one of 24 integer matrix proofs by zero-based index. Other groups
    require index zero. Returns the actual axiom dependencies of the audited declarations.
    """
    return {"group": group, "index": index, **_compile(*_group(group, index))}


@tool
def lean_recurrence(matrix: Matrix, output: Vector, coefficients: Vector) -> dict:
    """Prove an oldest-first integer recurrence for every trajectory of a supplied matrix.
    Use canonical integer strings up to six digits, dimension 1–8 and order 0–8.
    An empty coefficient list tests zero output. The theorem concerns validity, not minimality.
    """
    if not 1 <= len(matrix) <= 8 or len(coefficients) > 8:
        raise ValueError("Expected dimension 1–8 and order 0–8")
    if any(not re.fullmatch(r"0|-?[1-9][0-9]{0,5}", x) for row in [*matrix, output, coefficients] for x in row):
        raise ValueError("Expected canonical integer strings up to six digits")
    check = check_recurrence(matrix, output, coefficients)
    if check["status"] != "verified":
        return {**check, "kernel_checked": False}
    # Reuse the repository's theorem generator with parsed integers only.
    generator, = _inputs("generator", "research/theorems/formalize.py")
    with TemporaryDirectory() as folder:
        script = Path(folder) / "formalize.py"
        script.write_bytes(generator.encode())
        formalize = proofs._load("_encabulator_formalize", str(script))
    model = {"A": [list(map(int, row)) for row in matrix], "c": list(map(int, output))}
    law = [-int(x) for x in coefficients] + [1]
    key = sha256(json.dumps([model, law]).encode()).hexdigest()[:24]
    theorem = formalize.theorem(key, model, law)
    # A zero row can close an intermediate equality during dsimp.
    theorem = theorem.replace("    simp only", "    all_goals simp only").replace(
        "    omega", "    all_goals omega")
    source = ("import Init\nset_option maxHeartbeats 4000000\n"
              "set_option linter.unusedSimpArgs false\nset_option linter.unusedVariables false\n" + theorem)
    return {"source": source, "scope": "all_integer_trajectories", "coefficients": coefficients,
            **_compile({"Recurrence.lean": source}, {"orbit_" + key})}


# The CLI exposes two of the three adapters. Call the runtime's public functions
# directly with immutable code on stdin and JSON bytes in separate temporary files.
_ADAPTER = b"""
import { readFileSync } from 'node:fs';
const [moduleUrl, mode, proof, goal] = process.argv.slice(2);
const runtime = await import(moduleUrl);
const generate = {
  'default': runtime.generateLeanConsumer,
  'spectral-checker': runtime.generateLeanSpectralCheckerConsumer,
  'signed-gram-checker': runtime.generateLeanSignedGramCheckerConsumer
}[mode];
process.stdout.write(JSON.stringify(generate(readFileSync(proof), readFileSync(goal))));
"""


@tool
def lean_export(proof: proofs.Document, goal: proofs.Document,
                adapter: Literal["default", "spectral-checker", "signed-gram-checker"] = "default") -> dict:
    """Generate a portable Lean consumer and independent expected statement for proof-v1.
    Requires a closed proof accepted against the caller's retained goal. Returns source
    and dependency pins only. No Mathlib kernel replay is performed.
    """
    verdict = proofs.verify_proof(proof, goal)
    if verdict["status"] != "established":
        return {**verdict, "kernel_checked": False}
    if adapter not in ("default", "spectral-checker", "signed-gram-checker"):
        raise ValueError("Unknown Lean adapter")
    version = proofs._node("--version").strip().split(b".")[0]
    if not version.startswith(b"v") or not version[1:].isdigit() or int(version[1:]) < 22:
        raise ToolFailure(Code.UNAVAILABLE, "Node.js 22+ required to generate Lean proof consumers")
    with TemporaryDirectory() as folder:
        work = Path(folder)
        for key, value in (("proof", proof), ("goal", goal)):
            (work / key).write_bytes(proofs._wire(value))
        runtime = ROOT / "companions/proof-runtime/lean-adapter.mjs"
        try:
            raw = proofs._node("--jitless", "--max-old-space-size=96", "--input-type=module", "-",
                               runtime.as_uri(), adapter, str(work / "proof"), str(work / "goal"),
                               data=_ADAPTER)
        except ValueError as exc:
            raise ValueError("Lean adapter failed. Check the rule, goal and adapter selection.") from exc
    if len(raw) > 224 * 1024:
        raise ValueError("Lean export too large for MCP")
    result = json.loads(raw)
    manifest = result["manifest"]
    if any(manifest.get(key) != verdict[key] for key in ("proofSha256", "goalSha256")):
        raise ValueError("Lean export digest mismatch")
    return {"status": "generated", "kernel_checked": False, "manifest": manifest,
            "files": {"EncabulatorExpected.lean": result["expected"],
                      "EncabulatorConsumer.lean": result["consumer"]}}


RECEIPTS = ["lean_instance_receipts.json"] + [
    f"lean_{key}_instance_receipt.json" for key in (
        "affine_quadratic", "linear_inconsistency", "lp_infeasible", "lp_optimal", "lp_unbounded",
        "positive_ldl", "singular_schur", "spectral", "stopping_cover", "strict_high_path", "sum_of_squares")] + [
    "lean_checker_refinement_receipt.json"]


@tool
def lean_receipts() -> dict:
    """Inspect archived portable checker records and verify kernel report hashes.
    Returns proof and goal digests for comparison. No fresh compilation is performed.
    """
    base = _source() / "verification"
    reports = {}
    pins = {}
    for path in RECEIPTS:
        record = json.loads((base / path).read_bytes())
        expected = {key: record[key] for key in ("leanCompilerCommit", "mathlibExpectedCommit", "zetaCommit")}
        if pins and pins != expected:
            raise ValueError("Inconsistent archived Lean dependency pins")
        pins = expected
        if "checker" in record:
            reports["signed-gram-checker-kernel"] = record["instance"]
            reports["signed-gram-checker-soundness"] = {
                "kernelOutputSha256": record["checker"]["theoremReportSha256"],
                "declaration": record["checker"]["soundness"]}
        else:
            for instance in record["instances"]:
                key = instance["id"]
                if not re.fullmatch("[a-z-]+", key) or key in reports:
                    raise ValueError("Invalid Lean receipt identifier")
                reports[key] = instance
    for name, row in reports.items():
        raw = (base / "lean_instance_reports" / f"{name}-receipt.txt").read_bytes()
        if sha256(raw).hexdigest() != row["kernelOutputSha256"]:
            raise ValueError("Archived Lean report digest mismatch")
        row["report"] = raw.decode()
    registry = json.loads((base / "formal/registry.json").read_bytes())
    return {"status": "archive_only", "kernel_checked": False, "pins": pins,
            "reports": reports, "registry": registry}


EXAMPLES = {
    "lean_replay": {"group": "local"},
    "lean_recurrence": {"matrix": [["1", "1"], ["1", "0"]], "output": ["1", "0"],
                        "coefficients": ["1", "1"]},
    "lean_export": proofs.EXAMPLES["verify_proof"],
    "lean_receipts": {},
}
OPTIONAL = {"lean_replay": "lean", "lean_recurrence": "lean",
            "lean_export": "Node.js 22+", "lean_receipts": "source"}
