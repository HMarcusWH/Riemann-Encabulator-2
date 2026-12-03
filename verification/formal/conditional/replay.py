"""Replay only the optional typed conditional spectral rules and their adversarial controls."""

import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys


HERE = Path(__file__).resolve().parent
COMMON = runpy.run_path(str(HERE.parent / "replay.py"))


def replay(out):
    out.mkdir()
    registry_path = out / "registry.json"
    shutil.copyfile(HERE / "registry.json", registry_path)
    registry = json.loads(registry_path.read_bytes())
    compiler = subprocess.check_output(["lean", "--githash"], text=True).strip()
    if compiler != COMMON["COMPILER"]:
        raise ValueError(f"Incorrect Lean compiler: {compiler}")
    env = dict(os.environ)
    paths = [str(out), *(str(Path(p).resolve()) for p in env["LEAN_PATH"].split(os.pathsep) if p)]
    env["LEAN_PATH"] = os.pathsep.join(paths)
    digest = COMMON["digest"]
    report = {"schema": registry["schema"], "compiler": compiler, "kernelTrust": 0,
              "registrySha256": digest(registry_path), "rules": registry["rules"],
              "assumptions": registry["assumptions"], "scope": registry["scope"], "modules": {}}
    rules = sorted({registry["certificate"], registry["validGoal"], registry["sequent"],
                    *registry["rules"].values()})
    for module, names in [("ConditionalSpectral", rules), ("ConditionalControls", registry["controls"])]:
        source = out / f"{module}.lean"
        shutil.copyfile(HERE / source.name, source)
        with source.open("a", encoding="utf-8", newline="\n") as f:
            f.writelines(f"\n#print axioms {name}\n" for name in names)
        result = subprocess.run(["lean", "--trust=0", "-DwarningAsError=true", f"--root={out}",
                                 "-o", f"{module}.olean", source.name], env=env, cwd=out,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=300)
        log = out / f"{module}.log"
        data = result.stdout.replace(b"\r\n", b"\n")
        log.write_bytes(data)
        if result.returncode:
            raise RuntimeError(f"Lean rejected {module}:\n{data.decode('utf-8')}")
        report["modules"][module] = {
            "sourceSha256": digest(HERE / source.name), "checkedInputSha256": digest(source),
            "kernelLogSha256": digest(log),
            "declarations": {name: COMMON["reported_axioms"](data.decode("utf-8"), name) for name in names},
        }
    (out / "conditional-spectral-receipt.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Kernel replayed {len(registry['rules'])} optional conditional rules and their controls.")


if __name__ == "__main__":
    replay(Path(sys.argv[1]).resolve())
