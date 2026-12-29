"""Bind replay pins to source and recheck all solver transfer declarations.

python3 -IB companions/solver/tests/test_lean.py /absolute/path/to/lean
"""

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import os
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
    research = {
        "FlagPages": "1be9da7c0d5291c4b7b2606dd0c7c1e859eeb55321f4a06a9200148dfa7c1eaa",
        "FlagBands": "8ab5bcf01831257d4812bc160af92cef1d09aabd471c20dc2eaf88ce4537cca1",
        "FlagReduction": "a7b0d195e5faa299320ece1ee801c1d6c2a9d62585f2a9dd54062ec5a016872f",
        "FlagDivision": "6dc038d53073e705b369eaeb70ce17f53844e742c1cb6824aabcfc0a5a0c0825",
        "FlagTransport": "dc99aef79fbc45ba0df1c7bcf6408b2b497e99ed380f980da4d0f8fc4b705e85",
        "FlagSchedule": "b6e01ab342ba816970c714f1965ea3edbb496c964f142b20939eddcee91a1ab5",
        "Advanced": "40d7a90e224eb3c5766f4919706f1c6c3c7f62ba19dfb3e357a853d4a0aedf0d",
        "Integrated": "5af18f89c08a85b6b2a9205eaf7be56d4141b6abcbdd2c85b4b4478abfbece3e",
    }
    with TemporaryDirectory() as output:
        check_sources(lean, kit, research, Path(output))


def check_sources(lean, kit, research, build):
    for mod, expected in {**LEAN_SOURCES, **research}.items():
        path = (kit if mod in research else HERE / "lean") / f"{mod}.lean"
        if sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"wrong theorem source for {mod}")
        declared = set(re.findall(r"^#print axioms (\w+)$", path.read_text(), re.M))
        args = [lean, "-DwarningAsError=true"]
        if mod in ("FlagPages", "FlagReduction"):
            args.extend(["-o", str(build / f"{mod}.olean")])
        output = subprocess.check_output(
            [*args, str(path)], text=True, cwd=path.parent,
            env=dict(os.environ, LEAN_PATH=str(build))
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
