"""Regression tests for the Beilinson–Soulé workspace. Run: python3 -I tests/test_workspace.py"""
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]


def run(script, *args):
    out = subprocess.run([sys.executable, "-I", str(ROOT / "adapters" / script), *args],
                         check=True, capture_output=True, text=True).stdout
    return json.loads(out)


def test_unconditional_frontier():
    t = run("devissage.py", "unconditional")["table"]
    # positive controls (literature): number fields and K(t) all weights
    assert all(t["NF"][str(q)] == "BS" for q in range(1, 6))
    assert all(t["PT1"][str(q)] == "BS" for q in range(1, 6))
    # Theorem A: weight 2 for k(t1..tm) and finite subfields, all m tracked
    for c in ("PT2", "PT3", "FS2", "FS3"):
        assert t[c]["2"] == "BS" and t[c]["3"] == "open", c
    # first genuine obstruction: general delta=2 fields from weight 2
    assert t["FG2"]["1"] == "BS" and t["FG2"]["2"] == "open"


def test_conditional_reductions():
    t = run("devissage.py", "assume-h1-delta1")["table"]
    assert all(t["FG2"][str(q)] == "BS" for q in range(1, 6))
    assert t["FG3"]["2"] == "open"
    t = run("devissage.py", "assume-h1-all")["table"]
    assert all(v == "BS" for row in t.values() for v in row.values())


def test_weight3_needs_only_weak_h1():
    first = run("devissage.py", "unconditional")["first_open"]["PT2,q=3"]
    assert first and all("q=2" in a and "p=0" not in a for a in first), first


def test_coniveau_support():
    d = run("coniveau.py")
    assert d["failures"] == [] and d["cases"] == 80


def test_lean_sources_clean():
    for f in (ROOT / "lean").glob("*.lean"):
        s = f.read_text()
        assert "sorry" not in s.replace("sorryAx", "") and "admit" not in s, f
        assert not any(line.startswith("axiom") for line in s.splitlines()), f


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn(); print("ok", name)
