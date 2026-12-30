"""Reproduce the native Boardman comparison with Python 3.11+, Git and a trusted RE2 solver."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

if not __debug__ or len(sys.argv) != 3:
    raise SystemExit("usage: python -IBS replay.py RE2_CHECKOUT SOLVER_BINARY")
repo, solver = [Path(p).resolve() for p in sys.argv[1:]]
pin = "312cd70ce7b1c7e50c802fd6eb198ad41b45606b"
sha = lambda b: hashlib.sha256(b).hexdigest()
raw = lambda obj: json.dumps(obj, sort_keys=True, separators=(",", ":")).encode() + b"\n"


def source(path):
    return subprocess.check_output(["git", "-C", repo, "show", f"{pin}:{path}"])


paths = ["docs/BOARDMAN-CERTIFICATES.md", "companions/solver/tests/test_boardman.py",
         "docs/BOARDMAN-COUPLES.md", "companions/solver/examples/boardman/convergence_boardman.json"]
sources = {p: source(p) for p in paths}
request = json.loads(sources[paths[0]].split(b"```json")[1].split(b"```")[0])
data = request["goal"]["data"]
grid = data["couple"]["bars"][0]
assert grid == dict(model="recurrence_grid", prime=5, u=[1], v=[0, 0], seed=[[1, 2]], degree=0)
assert request["objective"]["conclusion"] == dict(strong_convergence=True, boardman_applied=True)
assert data["target"] == json.loads(sources[paths[3]])["data"]["target"] == "colimit"
transposed = dict(grid, u=[0, 0], v=[1], seed=[[1], [2]])
unbounded = dict(grid, v=[1], seed=[[1]])
fold = dict(model="boardman_fold", completion="product")
flat = dict(module="Q", degree=[0, 0, 0], domain="N", left=[0, 0, 0], right=[0, 1, 0])
# Each expected tuple records status, conditional convergence, RE_zero, W_zero and missing premises.
passed = ("proved", True, True, True, [])
cycle = ("inconclusive", True, False, True, ["RE_infty_zero"])
cases = [
    ("grid_colimit", grid, "colimit", passed),
    ("grid_limit", grid, "limit", passed),
    ("transpose", transposed, "limit", cycle),
    ("full_quadrant", unbounded, "limit",
     ("inconclusive", True, False, False, ["RE_infty_zero", "crossing_bound"])),
    ("fold_product", fold, "colimit", ("disproved", True, True, False, ["W_zero"])),
    ("fold_sum", dict(fold, completion="sum"), "colimit",
     ("inconclusive", False, True, False, ["RA_infty_zero", "W_zero"])),
    ("fixed_left", flat, "limit", cycle),
    ("receding_left", dict(flat, left=[0, -1, 0]), "limit", ("inconclusive", True, True, False, ["W_zero"])),
]


def evaluate(name, bar, target, expected):
    goal = json.loads(raw(request))
    d = goal["goal"]["data"]
    d.update(target=target, theorem="8.10" if bar.get("model") == "boardman_fold" else "8.2",
             obstruction="crossing" if bar.get("model") == "recurrence_grid" else "direct")
    d["couple"]["bars"] = [bar]
    with tempfile.TemporaryDirectory() as work:
        def run(*args, check=True):
            return subprocess.run([solver, *args], cwd=work, capture_output=True, timeout=30, check=check)

        q, out = Path(work)/"question.json", Path(work)/"result"
        q.write_bytes(raw(goal))
        run("solve", "--request", q, "--out", out)
        answer = json.loads((out/"answer.json").read_bytes())
        assert q.read_bytes() == raw(goal)
        review = json.loads(run("check", "--case", out, "--expect", q).stdout)
        assert review["verified"] is True and review["conclusion"] == answer["conclusion"]
        c = review["conclusion"]
        b = answer["evidence"]["result"]["proof"]["facts"]["couple"]
        assert (c["status"], c["conditional"], b["RE_zero"], b["W_zero"], c["missing"]) == expected, name
        assert c["target"] == target and c["theorem"] == d["theorem"]
        assert review["objective_met"] is answer["objective_met"] is (expected[0] == "proved")
        cap = b["rows"][0].get("nested_crossing_cap")
        if name in ("grid_colimit", "grid_limit", "transpose"):
            assert cap == 2
        # The same saved case must fail against a different, valid target request.
        other = json.loads(raw(goal))
        other["goal"]["data"]["target"] = "limit" if target == "colimit" else "colimit"
        alt = Path(work)/"changed.json"
        alt.write_bytes(raw(other))
        bad = run("check", "--case", out, "--expect", alt, check=False)
        assert bad.returncode == 2 and json.loads(bad.stderr)["error"] == "subject changed", name
        return dict(case=name, bar=bar, request_sha256=sha(raw(goal)), review=review,
                    nested_crossing_cap=cap, RE_zero=b["RE_zero"], W_zero=b["W_zero"],
                    derived_limit_zero=b["derived_limit_zero"], changed_target_rejected=True)


print(json.dumps(dict(source_pin=pin, solver_sha256=sha(solver.read_bytes()),
                      sources_sha256={k: sha(v) for k, v in sources.items()},
                      cases=[evaluate(*row) for row in cases]), indent=2))
