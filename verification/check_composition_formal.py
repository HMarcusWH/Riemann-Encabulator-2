"""Offline compiler and replayer for the nonuniform_blocks_v1 proof.

Source basis x,y,z. A degree pair means a+b*n, a level triple a+b*n+c*|n|.
The differential is a matrix of output rows. Bar triples use 1,k,k² with k>=0.
The Python caller supplies the path to a trusted installed Lean executable.
Never take a compiler, module, filename or tactic from the request or proof.
"""

from functools import lru_cache
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

_spec = importlib.util.spec_from_file_location(
    "_composition_compiler", Path(__file__).with_name("check_composition_compiler.py"))
compiler_review = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(compiler_review)

ROOT = Path(__file__).resolve().parents[1] / "companions/boardman/lean"
VERSION = "4.37.1"
COMMIT = "6be762c4573d467cf3159beda61a8e74cc269a36"
PINS = {
    "Boardman": "e8a6f3a13a7c9e078d793952485d511af56cb69e27564cbd3b9a2ba6fcb348c5",
    "CompositionData": "032d016722bcb9fe17ccb8a37998de980098e07c10b0e047620cb3ed834e6d12",
    "Composition": "5c2e02037dae6b03611d002f610db9c4babf443a69926c54d494d3176009e499",
}
TRUSTED = {"propext", "Classical.choice", "Quot.sound"}


def source_family():
    return dict(model="nonuniform_blocks_v1", coefficients="Q", domain="Z",
                grading="cohomological", filtration="decreasing", basis=["x", "y", "z"],
                degrees=[[0, 2], [1, 2], [1, 2]],
                levels=[[0, 1, 0], [1, 1, 1], [0, 1, 0]],
                differential=[[0, 0, 0], [1, 0, 0], [0, 0, 0]])


def indexed_couple():
    def bar(degree, left, right):
        return dict(module="Q", domain="N", degree=degree, left=left, right=right)
    return dict(grading="cohomological", bars=[
        bar([1, 2, 0], [1, 1, 0], [1, 2, 0]),
        bar([1, 2, 0], None, [0, 1, 0]),
        bar([-1, -2, 0], [0, -1, 0], [1, 0, 0]),
        bar([-1, -2, 0], None, [-1, -1, 0]),
    ])


def _same(got, expected):
    if type(got) is not type(expected):
        return False
    if isinstance(expected, dict):
        return got.keys() == expected.keys() and all(
            _same(got[k], v) for k, v in expected.items()
        )
    if isinstance(expected, list):
        return len(got) == len(expected) and all(map(_same, got, expected))
    return got == expected


def validate(source, couple, target, theorem, route):
    """Check exact presentation and requested route. No proof is issued here."""
    for name, got, wanted in (("source", source, source_family()),
                              ("couple", couple, indexed_couple()),
                              ("target", target, "colimit"), ("theorem", theorem, "8.2")):
        if not _same(got, wanted):
            raise ValueError(f"unidentified nonuniform family {name}")
    if type(route) is not str or route not in ("direct", "crossing"):
        raise ValueError("unidentified obstruction route")


def _literal(x):
    if type(x) is int:
        return str(x)
    if type(x) is str:
        return json.dumps(x)
    if type(x) is list:
        return "(" + ",".join(map(_literal, x)) + ")"
    raise ValueError("unsupported Lean literal")


def render(source, couple, target, theorem, route):
    """Translate the closed input into typed data and a proof application."""
    validate(source, couple, target, theorem, route)
    keys = "model coefficients domain grading filtration basis degrees levels differential"
    src = "⟨" + ",".join(_literal(source[k]) for k in keys.split()) + "⟩"
    bars = [_literal(couple["grading"])]
    for b in couple["bars"]:
        args = [_literal(b[k]) for k in ("module", "domain", "degree")]
        args.append("none" if b["left"] is None else "some " + _literal(b["left"]))
        args.append(_literal(b["right"]))
        bars.append("⟨" + ",".join(args) + "⟩")
    indexed = "⟨" + ",".join(bars) + "⟩"
    return f"""import Composition

namespace RE2.Composition.Instance
def input : Source := {src}
def bars : Indexed := {indexed}
theorem evidence : Verified input bars {_literal(target)} {_literal(theorem)} .{route} :=
  certified .{route}
theorem strong : ∀ m : Int, DegreeStrong input bars m := evidence.convergence
end RE2.Composition.Instance
"""


def _digest(obj):
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return sha256((raw + "\n").encode()).hexdigest()


def _compiler(lean):
    path = shutil.which(os.fspath(lean))
    if not path:
        raise ValueError("Lean 4.37.1 unavailable")
    path = Path(path).resolve()
    manager = path.with_name("elan.exe" if os.name == "nt" else "elan")
    if manager.is_file() and manager.samefile(path):
        raise ValueError("supply the installed Lean binary directly")
    version = subprocess.check_output([str(path), "--version"], encoding="utf-8", timeout=15).strip()
    if not (version.startswith(f"Lean (version {VERSION}, ") and
            version.endswith(f", commit {COMMIT}, Release)")):
        raise ValueError(f"wrong Lean compiler: {version}")
    return str(path)


def _inventory(source):
    stack, names = [], []
    for line in source.splitlines():
        if line.startswith("namespace "):
            stack.append(line.split()[1])
        elif line.startswith("end "):
            if stack.pop() != line.split()[1]:
                raise ValueError(f"unmatched namespace {line}")
        else:
            m = re.match(r"(?:noncomputable )?(theorem|abbrev|def|structure|class|inductive) ([\w.]+)", line)
            if m:
                names.append((".".join([*stack, m[2]]), m[1]))
    if stack or len(dict(names)) != len(names):
        raise ValueError("ambiguous proof inventory")
    return dict(names)


def _compile(compiler, work, name, source):
    decls = _inventory(source)
    audit = "".join(f"#print axioms {n}\n" for n in decls)
    path = work / (name + ".lean")
    path.write_bytes((source + "\n" + audit).encode())
    return compiler_review.audit(compiler, work, name, source,
                                 lambda text: _parse(name, decls, text))


def _parse(name, decls, text):
    names, axioms = set(), set()
    for line in text.splitlines():
        m = re.fullmatch(
            r"'([\w.]+)' (?:does not depend on any axioms|depends on axioms: \[(.*?)\])", line
        )
        if m is None or m[1] in names:
            raise ValueError(f"unexpected Lean output: {line}")
        names.add(m[1])
        if m[2]:
            axioms.update(m[2].split(", "))
    if not axioms <= TRUSTED:
        raise compiler_review.UntrustedAxioms(f"unexpected proof dependencies in {name}")
    if names != decls.keys():
        raise ValueError(f"unexpected proof dependencies in {name}")
    return len(decls), sum(k == "theorem" for k in decls.values()), tuple(sorted(axioms))


@lru_cache(maxsize=1)
def _dependencies(compiler, binary_hash, sources):
    """Reuse only in-process bytes built from identical trusted sources."""
    built = []
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        for name, raw in sources:
            report = _compile(compiler, work, name, raw.decode("utf-8"))
            built.append((name, (work / (name + ".olean")).read_bytes(), report))
    return tuple(built)


def _sources():
    sources = []
    for name, expected in PINS.items():
        raw = (ROOT / (name + ".lean")).read_bytes()
        if sha256(raw).hexdigest() != expected:
            raise ValueError(f"stale theorem source {name}")
        sources.append((name, raw))
    return tuple(sources)


def _run(lean, module):
    compiler = _compiler(lean)
    deps = _dependencies(compiler, sha256(Path(compiler).read_bytes()).digest(), _sources())
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        for name, raw, _ in deps:
            (work / (name + ".olean")).write_bytes(raw)
        instance = _compile(compiler, work, "Instance", module)
    return {**{name: report for name, _, report in deps}, "Instance": instance}


def certify(source, couple, target, theorem, route, *, lean="lean"):
    """Build fresh evidence with the installed compiler and pinned mathematics."""
    module = render(source, couple, target, theorem, route)
    reports = _run(lean, module)
    return dict(
        format="encabulator/nonuniform-lean-instance-v1",
        source_sha256=_digest(source), couple_sha256=_digest(couple),
        target=target, theorem=theorem, obstruction=route, scope="graded_filtered_family",
        quantifiers=["all_integer_degrees"], declaration="RE2.Composition.Instance.strong",
        compiler={"version": VERSION, "commit": COMMIT}, modules=dict(PINS),
        checked={name: dict(declarations=d, theorems=t, axioms=list(a))
                 for name, (d, t, a) in reports.items()},
        proof=module, proof_sha256=sha256(module.encode()).hexdigest(),
    )


def check(source, couple, target, theorem, route, receipt, *, lean="lean"):
    """Reconstruct the proof from the question. Never execute submitted code."""
    expected = render(source, couple, target, theorem, route)
    if type(receipt) is not dict or not _same(receipt.get("proof"), expected):
        raise ValueError("unexpected proof application")
    fresh = certify(source, couple, target, theorem, route, lean=lean)
    if not _same(receipt, fresh):
        raise ValueError("changed formal receipt")
    return fresh
