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
ALLOWED = {"propext", "Classical.choice", "Quot.sound"}
COMPILER = "d8b18978322de05a8f3dba51ef03cf5461676c17"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def reported_axioms(log, name):
    prefix = f"'{name}' "
    lines = [line.removeprefix(prefix) for line in log.splitlines() if line.startswith(prefix)]
    if len(lines) == 1 and lines[0] == "does not depend on any axioms":
        return []
    match = re.fullmatch(r"depends on axioms: \[(.*)\]", lines[0]) if len(lines) == 1 else None
    if not match:
        raise ValueError(f"Missing axiom report for {name}")
    axioms = sorted(match[1].split(", ")) if match[1] else []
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


def replay(prior, out):
    out.mkdir()
    registry = json.loads((HERE / "registry.json").read_bytes())
    version = subprocess.check_output(["lean", "--version"], text=True).strip()
    if not re.fullmatch(r"Lean \(version 4\.33\.0-rc2, [\w-]+, commit " + COMPILER + r", Release\)", version):
        raise ValueError(f"Unexpected Lean compiler: {version}")
    report = {"schema": registry["schema"], "compiler": version, "trust": 0, "inputs": [],
              "registrySha256": digest(HERE / "registry.json"), "modules": {}}
    for mode, name in [
        ("linear-program-infeasible", "EncabulatorLinearProgram"),
        ("linear-program-optimal", "EncabulatorLinearProgramBounds"),
        ("linear-inconsistency", "EncabulatorLinearSystem"),
        ("affine-quadratic", "EncabulatorAffineQuadratic"),
    ]:
        report["inputs"].append(reuse_module(prior / mode / "instances" / mode, out, name))
    for mode, name in [
        ("stopping-cover", "Zeta23.OPICARound6.PrimeFactorPaths.StoppingAlgebra"),
        ("positive-ldl", "Zeta23.OPICARound4.ArithmeticFrontier.FiniteCertificateSoundness"),
    ]:
        report["inputs"].append(reuse_module(prior / mode / "zeta", out, name))
    env = dict(os.environ)
    env["LEAN_PATH"] = str(out) + os.pathsep + env["LEAN_PATH"]
    modules = {name: [row[2] for row in rows] for name, rows in registry["modules"].items()}
    modules["PortableCheckerControls"] = registry["controls"]
    for name, required in modules.items():
        src = out / (name + ".lean")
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


if __name__ == "__main__":
    replay(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
