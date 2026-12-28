"""Reproduce the two all-degree instances and compare seven finite blocks.

python3 -IB companions/boardman/tests/test_composition_lean.py /absolute/path/to/lean
"""

from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "verification" / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


formal = load("check_composition_formal")
finite = load("check_solver_homological")
bars = load("check_boardman_couples")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def rejects(f, *args, **kwargs):
    try:
        f(*args, **kwargs)
    except ValueError:
        return
    raise ValueError(f"{f.__name__} accepted changed evidence")


def compare_blocks(source, couple):
    # Source matrices in this request have output rows. The older finite
    # filtered-complex checker takes columns. Compare actual representatives.
    matrix = [[str(c) for c in col] for col in zip(*source["differential"])]
    lifts = finite.dump(finite.eye(3))
    count = 0
    for n in (-8, -2, -1, 0, 1, 2, 7):
        levels = [a + b*n + c*abs(n) for a, b, c in source["levels"]]
        degrees = [a + b*n for a, b in source["degrees"]]
        data = dict(grading="cochain", degrees=degrees, d=matrix)
        k, start = (n, 0) if n >= 0 else (-n-1, 2)
        for r in range(1, abs(n)+3):
            goal = dict(complex=data, filtration=levels, method="filtered_lifts", page=r)
            page, following, _, _ = finite.filtered(goal, None, return_page=True)
            probes = [dict(bar=start+int(i == 2), n=k, s=t, page=r, depth=r)
                      for i, t in enumerate(levels)]
            obs = bars.certify(dict(couple, probes=probes))
            require(obs["crossing_bounds"] == [[1, 0, 0], [2, 0, 0]], "wrong uniform cutoff")
            require(obs["uniform_stable_from"] is None, "spuriously bounded pages")
            cells = obs["probes"]
            require([c["E1"] for c in cells] == degrees, "wrong generator degree")
            for p, tag in ((page, "E_r"), (following, "E_next")):
                live = [i for i in (0, 2, 1) if cells[i][tag]]
                positions = [(levels[i], degrees[i]-levels[i]) for i in live]
                require(p["bidegrees"] == positions, "wrong filtration or grading")
                require(p["lifts"] == [lifts[i] for i in live], "wrong source representative")
            live = [i for i in (0, 2, 1) if cells[i]["E_r"]]
            expected = [[str(cells[i]["d_r"] if j == 1 else 0) for j in live] for i in live]
            require(page["d"] == expected, "page differential coefficient or sign")
            require(cells[0]["d_r"] == int(r == abs(n)+1), "wrong delay")
            require([c["E_infty"] for c in cells] == [False, False, True], "wrong survivor")
            count += 1
    return count


def controls(lean, question, receipt):
    for path, replacement in (
        ((0, "levels", 1, 2), -1), ((0, "degrees", 0, 0), 1),
        ((0, "basis"), ["y", "x", "z"]), ((0, "differential", 1, 0), -1),
        ((0, "differential", 1, 0), True), ((0, "domain"), "N"),
        ((1, "bars", 2, "left", 0), 1), ((1, "bars", 3, "right", 1), 0),
        ((1, "grading"), "homological"), ((2,), "limit"), ((3,), "7.1"), ((4,), "omit"),
    ):
        changed = deepcopy(question)
        part = changed
        for key in path[:-1]:
            part = part[key]
        part[path[-1]] = replacement
        rejects(formal.check, *changed, receipt, lean=lean)
    forged = dict(receipt, proof=receipt["proof"].replace("8.2", "7.1"))
    forged["proof_sha256"] = sha256(forged["proof"].encode()).hexdigest()
    rejects(formal.check, *question, forged, lean=lean)
    rejects(formal.check, *question, dict(receipt, theorem="7.1"), lean=lean)
    rejects(formal.check, *question, dict(receipt, modules={}), lean=lean)
    rejects(formal.check, *question, dict(receipt, scope="ungraded_sum"), lean=lean)


# These substitutions exercise Lean independently of the Python shape gate.
# Only this test's fixed strings are compiled, never modified case contents.
KERNEL_MUTATIONS = (
    ('"colimit"', '"limit"'),
    ('"8.2"', '"7.1"'),
    ('((0,0,0),(1,0,0),(0,0,0))', '((0,0,0),(-1,0,0),(0,0,0))'),
    ('(1,1,1)', '(1,1,0)'),
    ('some (0,-1,0)', 'some (1,-1,0)'),
    ('certified .direct', 'certified .crossing'),
    ('∀ m : Int, DegreeStrong input bars m', '∀ m : Int, DegreeStrong input bars (m+1)'),
)


def qualify(lean):
    data = ROOT / "companions/solver/data/composition.json"
    registry = json.loads(data.read_bytes())
    source, couple = registry["source"], registry["couple"]
    count = compare_blocks(source, couple)
    prefix = [source, couple, "colimit", "8.2"]
    proofs = {}
    for route in ("direct", "crossing"):
        question = prefix + [route]
        r = formal.certify(*question, lean=lean)
        proofs[route] = r
        formal.check(*question, json.loads(json.dumps(r)), lean=lean)
        reports = list(r["checked"].values())
        require(sum(x["theorems"] for x in reports) == 127, "wrong theorem inventory")
        require(sum(x["declarations"] for x in reports) == 219, "wrong declaration inventory")
        print(f"PASS formal {route} {r['proof_sha256']}")
    rejects(formal.check, *prefix, "direct", proofs["crossing"], lean=lean)
    controls(lean, prefix + ["direct"], proofs["direct"])
    module = formal.render(*prefix, "direct")
    for before, after in KERNEL_MUTATIONS:
        require(before in module, f"obsolete negative control {before}")
        changed = module.replace(before, after)
        try:
            formal._run(lean, changed)
        except ValueError as exc:
            if "failed Lean check for Instance" not in str(exc):
                raise
        else:
            raise ValueError(f"Lean accepted change {after}")
    print(f"PASS {count} finite pages in seven blocks, 17 receipt/input controls, "
          f"{len(KERNEL_MUTATIONS)} kernel controls, 219 declarations including 127 theorems per route")


if __name__ == "__main__":
    qualify(sys.argv[1] if len(sys.argv) > 1 else "lean")
