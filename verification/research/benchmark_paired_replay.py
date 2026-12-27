"""Re-run the route and affine comparisons against a separate trusted checkout.

The affine benchmark requires ENCABULATOR_LINEAR pointing at the built CLI.
"""
import argparse
from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
import tempfile
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "verification"))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def require(ok, message):
    if not ok:
        raise ValueError(message)


def measure(arms, rounds, validate):
    clocks = {k: [] for k in arms}
    for i in range(-1, rounds):
        for name in list(arms)[::-1 if i % 2 else 1]:
            start = perf_counter_ns()
            answer = arms[name]()
            elapsed = perf_counter_ns() - start
            validate(answer)
            if i >= 0:
                clocks[name].append(elapsed)
    return clocks


def routes(base):
    driver = load("paired_driver", ROOT / "research/recurrence-benchmarks/route_selection.py")
    old = load("old_routes", base / "companions/discovery/recurrence_route.py")
    problems = list(driver.cases(20))
    report = {"cases_sha256": driver.solver.law.digest(problems), "per_scope": 20, "timing": {}}
    for scope in ("given_initial_state", "all_states", "samples"):
        panel = [p for p in problems if p["scope"] == scope]
        require(len(panel) == 20, "wrong case count")

        if scope == "samples":
            expected = [old.propose(p) for p in panel]
            report["sample_evidence_sha256"] = driver.solver.law.digest([r["evidence"] for r in expected])

        def validate(answers):
            if scope == "samples":
                require(answers == expected, "sample law, evidence or work accounting changed")
            for goal, row in zip(panel, answers, strict=True):
                require(row["checked"] and driver.control(goal, row), "route lost a check")
                require(driver.solver.judge.check(goal, row["evidence"])["checked"], "replay failed")

        clocks = measure({"baseline": lambda: [old.propose(p) for p in panel],
                          "current": lambda: [driver.solver.propose(p) for p in panel]}, 6, validate)
        report["timing"][scope] = {k: {"runs_ns": ts, "median_ns": median(ts)} for k, ts in clocks.items()}
    return report


def mutations(certificate, rhs, matrix):
    for key in ("objective", "lower_bound", "directions", "kernel", "minor", "singular"):
        altered = deepcopy(certificate)
        data = altered["certificate"]
        rank = data["kernel_certificate"]
        minor = rank["minor"]
        if key in ("objective", "lower_bound"):
            data[key] -= 1
        elif key == "directions":
            data[key]["entries"][0][2] = "10"
        elif key == "kernel":
            rank["kernel"]["vectors"][0][0][1] = "10"
        elif key == "minor":
            minor["rows"][0] = minor["rows"][1]
        else:
            # Remove the only selected row touching a leaf while preserving distinct indices.
            def touches(row):
                return any(j == leaf for j, _ in matrix.by_row[row])
            for leaf in minor["columns"]:
                ids = [i for i, row in enumerate(minor["rows"]) if touches(row)]
                extra = next((r for r in range(matrix.rows) if r not in minor["rows"] and not touches(r)), None)
                if len(ids) == 1 and extra is not None:
                    minor["rows"][ids[0]] = extra
                    break
            else:
                continue
        yield key, altered, rhs
    for i in (0, len(rhs)//2, len(rhs)-1):
        changed = rhs.copy()
        changed[i] = str(int(rhs[i])+1)
        yield f"rhs_{i}", certificate, changed


def affine(base):
    from test_affine_support import panels
    files = {k: root / "verification/check_linear.py" for k, root in (("base", base), ("candidate", ROOT))}
    modules = {k: load(k, path) for k, path in files.items()}
    exe = Path(os.environ["ENCABULATOR_LINEAR"]).resolve()
    results = []
    for n in range(3, 7):
        source, signs = panels(n)
        matrix = modules["candidate"].Matrix(source)
        rhs = list(map(str, matrix.apply([i*s for i, s in enumerate(signs)])))
        with tempfile.TemporaryDirectory() as tmp:
            j, b, cert = [Path(tmp)/name for name in ("j", "b", "cert")]
            j.write_text(json.dumps(source))
            b.write_text(json.dumps(rhs))
            subprocess.run([exe, "affine-support", j, b, "--out", cert], check=True, stdout=subprocess.PIPE)
            proof = json.loads(cert.read_bytes())
            row = {"n": n, "shape": [matrix.rows, matrix.columns],
                   "certificate_sha256": sha256(cert.read_bytes()).hexdigest()}
            for mode, count in (("warm", 16), ("cold", 8)):
                if mode == "warm":
                    arms = {k: (lambda m=m: m.check(proof, matrix=source, rhs=rhs)) for k, m in modules.items()}
                else:
                    arms = {k: (lambda p=p: subprocess.check_output([sys.executable, "-IB", p, cert, j, b]))
                            for k, p in files.items()}
                reference = arms["base"]()
                replay = reference if mode == "warm" else json.loads(reference)["replay"]
                require(replay["objective"] == replay["lower_bound"] == matrix.columns-1, "wrong objective")
                clocks = measure(arms, count, lambda answer: require(answer == reference, "changed replay"))
                ratios = [a/b for a, b in zip(clocks["base"], clocks["candidate"], strict=True)]
                row[mode] = {"wall_ns": clocks, "wall_ns_paired_speedup": median(ratios),
                             "wall_ns_wins": sum(r > 1 for r in ratios)}
            row["rejections"] = {}
            for key, altered, wrong in mutations(proof, rhs, matrix):
                errors = []
                for m in modules.values():
                    try:
                        m.check(altered, matrix=source, rhs=wrong)
                    except m.Rejected as exc:
                        errors.append(str(exc))
                require(len(errors) == 2 and errors[0] == errors[1], "changed refusal")
                row["rejections"][key] = errors[0]
            results.append(row)
    return {"results": results, "native_sha256": sha256(exe.read_bytes()).hexdigest(),
            "checker_sha256": {k: sha256(p.read_bytes()).hexdigest() for k, p in files.items()}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arm", choices=("routes", "affine"))
    parser.add_argument("--baseline", type=Path, required=True)
    args = parser.parse_args()
    base = args.baseline.resolve()
    require(base != ROOT, "supply another checkout")
    report = (routes if args.arm == "routes" else affine)(base)
    report["baseline"] = subprocess.check_output(["git", "-C", base, "rev-parse", "HEAD"], text=True).strip()
    report["python"] = platform.python_version()
    print(json.dumps(report, indent=2))
