"""Recheck generic Lean acceptance implications against the prepared pinned sources."""

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys


HERE = Path(__file__).resolve().parent
RUNTIME = HERE.parents[1] / "companions/proof-runtime"
ALLOWED = {"propext", "Classical.choice", "Quot.sound"}
COMPILER = "d8b18978322de05a8f3dba51ef03cf5461676c17"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def reported_axioms(log, name):
    prefix = rf"^'{re.escape(name)}' "
    if len(re.findall(prefix, log, re.MULTILINE)) != 1:
        raise ValueError(f"Missing or duplicated axiom report for {name}")
    if re.search(prefix + r"does not depend on any axioms$", log, re.MULTILINE):
        return []
    match = re.search(prefix + r"depends on axioms: \[([^\]]*)\]$", log, re.MULTILINE)
    if not match:
        raise ValueError(f"Missing axiom report for {name}")
    axioms = sorted(item.strip() for item in match[1].split(",")) if match[1] else []
    if set(axioms) - ALLOWED:
        raise ValueError(f"Unexpected axiom for {name}: {axioms}")
    return axioms


def reuse_module(source_root, destination_root, module):
    rel = Path(*module.split("."))
    src = source_root / rel.with_suffix(".lean")
    obj = source_root / rel.with_suffix(".olean")
    dst = destination_root / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst.with_suffix(".lean"))
    shutil.copyfile(obj, dst.with_suffix(".olean"))
    return {"module": module, "sourceSha256": digest(src), "objectSha256": digest(obj)}


def replay_compact_spectral(fixture, out, env):
    compact = out / "compact-spectral"
    subprocess.run(["node", str(RUNTIME / "lean-adapter-cli.mjs"), "--spectral-checker",
                    str(fixture / "proof.json"), str(fixture / "goal.json"), str(compact)], check=True)
    module = "EncabulatorSpectralReplay.lean"
    shutil.copyfile(RUNTIME / "lean" / module, compact / module)
    env = {**env, "LEAN_PATH": str(compact) + os.pathsep + env["LEAN_PATH"]}
    flags = ["lean", "--trust=0", "-DwarningAsError=true", f"--root={compact}"]
    for source in (module, "EncabulatorExpected.lean", "EncabulatorConsumer.lean"):
        # The generated consumer keeps `ring` as a fallback when `norm_num` leaves goals.
        mode = (["-Dlinter.unusedTactic=false", "-Dlinter.unreachableTactic=false"]
                if source == "EncabulatorConsumer.lean" else
                ["-o", Path(source).with_suffix(".olean").name])
        result = subprocess.run([*flags, *mode, source], cwd=compact, env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=300)
        output = result.stdout.replace(b"\r\n", b"\n")
        (compact / Path(source).with_suffix(".log")).write_bytes(output)
        if result.returncode:
            raise RuntimeError(f"Compact spectral kernel replay failed in {source}:\n{output.decode()}")
    names = ("Encabulator.SpectralReplay.sound", "EncabulatorConsumer.premiseAccepted", "EncabulatorConsumer.checked")
    receipt = {"goalSha256": digest(fixture / "goal.json"), "trust": 0,
               "declarations": {name: reported_axioms(output.decode(), name) for name in names}}
    (compact / "compact-spectral-receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")


def replay(prior, out):
    out.mkdir()
    registry = json.loads((HERE / "registry.json").read_bytes())
    shutil.copyfile(HERE / "registry.json", out / "registry.json")
    version = subprocess.check_output(["lean", "--version"], text=True).strip()
    if not re.fullmatch(r"Lean \(version 4\.33\.0-rc2, [\w-]+, commit " + COMPILER + r", Release\)", version):
        raise ValueError(f"Unexpected Lean compiler: {version}")
    report = {"schema": registry["schema"], "evidenceKind": "typed_lean_checker_refinement",
              "compiler": version, "trust": 0, "inputs": [],
              "registrySha256": digest(HERE / "registry.json"), "modules": {}}
    for mode, name in [
        ("linear-program-infeasible", "EncabulatorLinearProgram"),
        ("linear-program-optimal", "EncabulatorLinearProgramBounds"),
        ("linear-inconsistency", "EncabulatorLinearSystem"),
        ("affine-quadratic", "EncabulatorAffineQuadratic"),
        ("singular-schur", "EncabulatorSingularSchur"),
        ("spectral-core-shift", "EncabulatorSpectralCore"),
    ]:
        report["inputs"].append(reuse_module(prior / mode / "instances" / mode, out, name))
    for mode, name in [
        ("stopping-cover", "Zeta23.OPICARound6.PrimeFactorPaths.StoppingAlgebra"),
        ("positive-ldl", "Zeta23.OPICARound4.ArithmeticFrontier.FiniteCertificateSoundness"),
        ("spectral-core-shift", "Zeta23.OPICARound4.ArithmeticFrontier.SourceColumnCore"),
    ]:
        report["inputs"].append(reuse_module(prior / mode / "zeta", out, name))
    env = dict(os.environ)
    env["LEAN_PATH"] = str(out) + os.pathsep + env["LEAN_PATH"]
    modules = {name: [row[2] for row in rows] for name, rows in registry["modules"].items()}
    modules.update(registry["controls"])
    if set(modules) != {src.stem for src in HERE.glob("*.lean")}:
        raise ValueError("Registry and formal source modules differ")
    rules = [row[0] for rows in registry["modules"].values() for row in rows]
    names = [decl for group in modules.values() for decl in group]
    if len(set(rules)) != len(rules) or len(set(names)) != len(names):
        raise ValueError("Duplicate generic rule or audited declaration")
    report["coveredRules"] = sorted(rules)
    subprocess.run(["node", str(HERE / "fixture_controls.mjs"), str(prior.parent / "fixtures"), str(out)], check=True)
    bindings = json.loads((out / "portable-checker-bindings.json").read_bytes())
    report["portableFixtures"] = bindings
    modules["PortableFixtureControls"] = [row[key] for row in bindings for key in ("declaration", "conclusion")]
    for name, required in modules.items():
        src = out / (name + ".lean")
        if name != "PortableFixtureControls":
            shutil.copyfile(HERE / src.name, src)
        run = subprocess.run(["lean", "--trust=0", "-DwarningAsError=true", f"--root={out}",
                              "-o", name + ".olean", src.name], cwd=out, env=env,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=300)
        output = run.stdout.replace(b"\r\n", b"\n")
        log = out / (name + ".log")
        log.write_bytes(output)
        if run.returncode:
            raise RuntimeError(f"Lean failed in {name}:\n{output.decode()}")
        report["modules"][name] = {
            "sourceSha256": digest(src), "kernelOutputSha256": digest(log),
            "declarations": {decl: reported_axioms(output.decode(), decl) for decl in required},
        }
    (out / "generic-refinement-receipt.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Kernel rechecked {sum(len(rows) for rows in registry['modules'].values())} generic acceptance theorems.")
    replay_compact_spectral(prior.parent / "fixtures/spectral-core-shift", out, env)
    print("Kernel rechecked the optional compact spectral consumer on the pinned original goal.")


if __name__ == "__main__":
    replay(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
