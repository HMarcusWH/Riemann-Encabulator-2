"""Offline Boardman proof audit.

python3 -IB companions/boardman/tests/test_lean.py /absolute/path/to/lean
"""

from hashlib import sha256
from pathlib import Path
import re
import subprocess
import sys
import tempfile

SOURCE = Path(__file__).resolve().parents[1] / "lean" / "Boardman.lean"
PIN = "e8a6f3a13a7c9e078d793952485d511af56cb69e27564cbd3b9a2ba6fcb348c5"
TRUSTED = {"propext", "Classical.choice", "Quot.sound"}

# Removing any typing barrier must break this test. Each attempt is checked
# in the same context as its successful counterpart.
CONTROLS = """
namespace RE2.Boardman
example {X Y T : Type} [Group X] [Group Y] [Group T]
    (C D : Couple X Y) (target other : C.Target T)
    (cond : C.Conditional target) (re : C.REZero) (w : C.WZero)
    (_alien : D.WZero) (_certificate : C.Certificate other) :
    C.Strong (C.Filtration target) := by
  fail_if_success exact C.boardman_strong_convergence target cond re _alien
  fail_if_success exact C.boardman_strong_convergence target cond re True.intro
  fail_if_success exact C.certificateSound _certificate
  exact C.certificateSound (.viaWhole cond re w)

example {X Y : Type} [Group X] [Group Y] (C D : Couple X Y)
    (gap : (-1:Int) < 1)
    (cap : ∀ n, C.Nested n (-1) 1 → n ≤ 2)
    (_other : ∀ n, D.Nested n (-1) 1 → n ≤ 2)
    (_prefix : ∀ n, n ≤ 2 → C.Nested n (-1) 1 → n ≤ 2) : C.WZero := by
  fail_if_success exact C.nested_gain_exclusion gap 2 _other
  fail_if_success exact C.nested_gain_exclusion gap 2 _prefix
  exact C.nested_gain_exclusion gap 2 cap

-- Instantiate the obstruction witness with the integral diagonal (1,1,...).
local instance : Group Int where
  diff := by intros; omega
  sub0 := by intros; omega
  swap := by intros; omega
  exch := by intros; omega

example : ¬ (Bars.couple
    (Bars.intervals (fun n => some (-(n:Int))) (fun n => some n)) Int).WZero :=
  Bars.symmetric_nonzero (1:Int) (by decide)
end RE2.Boardman
"""


def declarations(source):
    """Enumerate the flat and nested names used by this pinned module."""
    stack, names = [], []
    for line in source.splitlines():
        if line.startswith("namespace "):
            stack.append(line.split()[1])
        elif line.startswith("end "):
            if stack.pop() != line.split()[1]:
                raise ValueError(f"unmatched namespace {line}")
        else:
            match = re.match(r"(?:noncomputable )?(theorem|def|structure|class|inductive) ([\w.]+)", line)
            if match:
                names.append((".".join([*stack, match[2]]), match[1]))
    if stack or sum(kind == "theorem" for _, kind in names) != 60:
        raise ValueError("unexpected theorem inventory")
    return dict(names)


def qualify(lean):
    version = subprocess.check_output([lean, "--version"], text=True)
    if "version 4.37.1," not in version:
        raise ValueError(f"wrong Lean version: {version}")
    raw = SOURCE.read_bytes()
    if sha256(raw).hexdigest() != PIN:
        raise ValueError("wrong Boardman theorem source")
    source = raw.decode("utf-8")
    code = re.sub(r"/-.*?-/", "", source, flags=re.S)
    if re.search(r"\b(axiom|admit|sorry|unsafe|partial|import)\b", code):
        raise ValueError("unexpected declaration or dependency")
    declared = declarations(source)
    audit = "".join(f"#print axioms {name}\n" for name in declared)
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / SOURCE.name
        path.write_text(source + CONTROLS + audit, encoding="utf-8")
        check = subprocess.run(
            [lean, "-DwarningAsError=true", str(path)], cwd=work,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        )
        if check.returncode:
            raise ValueError(check.stdout)
    checked = set()
    for line in check.stdout.splitlines():
        match = re.fullmatch(
            r"'([\w.]+)' (?:does not depend on any axioms|depends on axioms: \[(.*?)\])",
            line,
        )
        if match is None or match[1] in checked:
            raise ValueError(f"unexpected Lean output: {line}")
        if match[2]:
            extra = set(match[2].split(", ")) - TRUSTED
            if extra:
                raise ValueError(f"unexpected axioms: {extra}")
        checked.add(match[1])
    if checked != declared.keys():
        raise ValueError(f"declarations differ: {checked ^ declared.keys()}")
    print(f"PASS Boardman: {len(checked)} declarations, 60 theorems, 5 negative controls, source {PIN}")


if __name__ == "__main__":
    qualify(sys.argv[1] if len(sys.argv) > 1 else "lean")
