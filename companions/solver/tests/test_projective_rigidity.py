"""Recheck the geometry and sparse projection theorems with Lean core.

Run python -IB companions/solver/tests/test_projective_rigidity.py /absolute/path/to/lean
The finite orbit tables and certificate census have their own Python tests.
"""

from hashlib import sha256
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory


SOURCE = Path(__file__).resolve().parents[1] / "lean" / "ProjectiveRigidity.lean"
REQUIRED = {
    "determined_by_triple", "subline_transfer", "orbit_descent", "fixed_point_descent",
    "one_base_face", "disjoint_holes", "three_block_ceiling", "foreign_projection",
    "projection", "support_transfer", "collapse_criterion", "rigidity", "rank_criterion",
}
ALLOWED = {"propext", "Classical.choice", "Quot.sound"}
REPORT = re.compile(
    r"'RE2\.ProjectiveRigidity\.(\w+)' "
    r"(?:does not depend on any axioms|depends on axioms: \[(.*?)\])"
)


def qualify(lean):
    version = subprocess.check_output([lean, "--version"], text=True)
    if "version 4.37.1," not in version:
        raise ValueError(f"unexpected Lean version {version}")
    source = SOURCE.read_bytes()
    public = set(re.findall(r"^theorem (\w+)", source.decode("utf-8"), re.MULTILINE))
    if REQUIRED - public:
        raise ValueError(f"missing theorems {REQUIRED - public}")
    with TemporaryDirectory() as work:
        path = Path(work) / SOURCE.name
        path.write_bytes(source)
        for flags in ([], ["--trust=0"]):
            output = subprocess.check_output(
                [lean, *flags, "-DwarningAsError=true", path.name],
                cwd=work, text=True, env=dict(os.environ, LEAN_PATH=work),
            )
            checked = set()
            for line in output.splitlines():
                match = REPORT.fullmatch(line)
                if match is None or match[1] in checked:
                    raise ValueError(f"unexpected Lean output {line!r}")
                if match[2] and set(match[2].split(", ")) - ALLOWED:
                    raise ValueError(f"unexpected axiom in {line}")
                checked.add(match[1])
            if checked != public:
                raise ValueError(f"theorem inventory differs {checked ^ public}")
    print(f"PASS ProjectiveRigidity, {len(public)} theorems at default and zero trust, "
          f"source {sha256(source).hexdigest()}")


if __name__ == "__main__":
    qualify(sys.argv[1] if len(sys.argv) > 1 else "lean")
