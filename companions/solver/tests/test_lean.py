"""Bind replay pins to source and recheck all solver transfer declarations.

python3 -IB companions/solver/tests/test_lean.py /absolute/path/to/lean
"""

from hashlib import sha256
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parents[1] / "verification"))
from check_solver_homological import LEAN_SOURCES


def qualify(lean):
    version = subprocess.check_output([lean, "--version"], text=True)
    if "version 4.37.1," not in version:
        raise ValueError(f"wrong Lean version: {version}")
    kit = HERE.parents[1] / "research/kits/shtuka"
    subprocess.run([sys.executable, "-IBS", str(kit / "run.py"), "--re2", str(HERE.parents[1])],
                   check=True)
    sources = {**LEAN_SOURCES, "FlagPages": "4b4fab78e2add88dd93632f05bc23e678ceb0816a4a4683ecce06910470b5a6e"}
    for mod, expected in sources.items():
        path = (kit if mod == "FlagPages" else HERE / "lean") / f"{mod}.lean"
        if sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"wrong theorem source for {mod}")
        declared = set(re.findall(r"^#print axioms (\w+)$", path.read_text(), re.M))
        output = subprocess.check_output(
            [lean, "-DwarningAsError=true", str(path)], text=True, cwd=path.parent
        )
        checked = set()
        for line in output.splitlines():
            match = re.fullmatch(
                rf"'RE2\.{mod}\.(\w+)' (?:does not depend on any axioms|depends on axioms: \[(.*?)\])",
                line,
            )
            if match is None:
                raise ValueError(line)
            if match[2]:
                extra = set(match[2].split(", ")) - {
                    "propext",
                    "Classical.choice",
                    "Quot.sound",
                }
                if extra:
                    raise ValueError(f"unexpected axioms: {extra}")
            checked.add(match[1])
        if not checked or checked != declared:
            raise ValueError(f"declarations differ: {checked ^ declared}")
        print(f"PASS {mod}: {len(checked)} checked declarations, source {expected}")


if __name__ == "__main__":
    qualify(sys.argv[1] if len(sys.argv) > 1 else "lean")
