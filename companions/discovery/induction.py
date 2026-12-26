"""U9c finite path template extraction and optional offline Lean kernel replay."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "verification"))
from check_induction import (FORMAT, GOAL, NODES, RULE, STATEMENT, check_obligations,  # noqa: E402
                             check_trace, path_goal, require)

LEAN_COMMIT = "d8b18978322de05a8f3dba51ef03cf5461676c17"
SOURCE = """import Init
def pathDelta (j i : Nat) : Int := if j = i then 1 else 0

def pathStatement (w : Nat) : Prop :=
  ∀ i : Nat, ((List.range w).map (fun j => pathDelta (j+1) i - pathDelta j i)).sum = pathDelta w i - pathDelta 0 i

theorem pathStep (n : Nat) (ih : pathStatement n) : pathStatement (n+2) := by
  intro i
  have h := ih i
  rw [List.range_succ, List.range_succ]
  simp only [List.map_append, List.map_cons, List.map_nil, List.sum_append,
             List.sum_cons, List.sum_nil]
  rw [show n + 2 = n + 1 + 1 from rfl]
  omega

theorem pathAll : ∀ w : Nat, pathStatement w
  | 0 => by intro i; simp
  | 1 => by intro i; simp [List.range_succ]
  | n+2 => pathStep n (pathAll n)

theorem pathChecked : ∀ w i : Nat, ((List.range w).map (fun j => pathDelta (j+1) i - pathDelta j i)).sum = pathDelta w i - pathDelta 0 i := pathAll
#print axioms pathChecked
"""


def extract(seeds, revision):
    """Infer an end-extension from consecutive independently replayed traces."""
    require(isinstance(seeds, list) and 4 <= len(seeds) <= 64, "need 4..64 seeds")
    answers = []
    transitions = set()
    for w, item in enumerate(seeds):
        result = check_trace(path_goal(w), item["proof"])
        current = dict(result["coefficients"])
        if w >= 2:
            old = answers[-2]
            require(all(current.get(i) == v for i,v in old.items()), "unsupported coefficient change")
            transitions.add(tuple((i-(w-2),v) for i,v in current.items() if i not in old))
        answers.append(current)
    require(len(transitions) == 1, "odd and even extensions disagree")
    tail = transitions.pop()
    evidence = dict(format=FORMAT, rule=RULE, source=revision, measure="w:Nat", encoding="original",
                    bases=[0,1], branch=dict(guard="n+2", child="n", pad=2, shifts=[i for i,v in tail],
                    coefficients=[v for i,v in tail], decrease=2, direction="equality"),
                    obligations=[dict(id=k, goal=s, parents=p) for k,(s,p) in NODES.items()], seeds=seeds)
    check_obligations(GOAL, evidence)
    return evidence


def seeds(count):
    return [dict(width=w, proof=dict(steps=[dict(phase="tail", coefficients=[[j,"1"]], children=[])
            for j in reversed(range(w))], base=[], children={})) for w in range(count)]


def kernel(lean, source, expected):
    require(source == SOURCE and expected == STATEMENT and
            f"theorem pathChecked : {expected} := pathAll" in source, "unreviewed theorem source or statement")
    version = subprocess.check_output([lean, "--version"], text=True, timeout=10).strip()
    require(version.startswith("Lean (version 4.33.0-rc2,") and f"commit {LEAN_COMMIT}," in version,
            "wrong Lean environment")
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "Path.lean"
        path.write_text(SOURCE, encoding="utf-8")
        run = subprocess.run([lean, str(path)], cwd=work, text=True, capture_output=True,
                             timeout=60, check=True, env={})
    output = run.stdout.strip()
    match = re.fullmatch(r"'pathChecked' (?:does not depend on any axioms|depends on axioms: \[(.*?)\])",
                         output, re.DOTALL)
    require(match and not run.stderr, "missing or ambiguous axiom audit")
    axioms = [] if match[1] is None else [x.strip() for x in match[1].split(",")]
    require(set(axioms) <= {"propext","Classical.choice","Quot.sound"}, "unexpected axiom")
    return dict(lean=version, dependencies=["Init"], statement=expected,
                axioms=axioms, hypotheses=[], kernel_general_closed=True, open=[])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--lean", type=Path)
    args = parser.parse_args()
    revision = subprocess.check_output(["git","rev-parse","HEAD"], text=True).strip()
    evidence = extract(seeds(8), revision)
    report = check_obligations(GOAL, evidence)
    args.out.mkdir()
    (args.out/"Path.lean").write_text(SOURCE, encoding="utf-8")
    (args.out/"goal.json").write_text(json.dumps(GOAL), encoding="utf-8")
    (args.out/"evidence.json").write_text(json.dumps(evidence), encoding="utf-8")
    report.update(source_generated=True, source_sha256=hashlib.sha256(SOURCE.encode()).hexdigest())
    if args.lean:
        report.update(kernel(str(args.lean.resolve()), SOURCE, STATEMENT))
    print(json.dumps(report))
