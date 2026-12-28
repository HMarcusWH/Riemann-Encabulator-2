"""Exercise the actual CLI and independently replay all finite cochain cases.

Run python3 -IB companions/solver/tests/test_homological.py /path/to/encabulator-solver
"""

from pathlib import Path
import copy
import json
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "verification"))
import check_solver_homological as replay


def cases():
    sources = ROOT / "companions/solver/examples/homological"
    goals = {p.stem: json.loads(p.read_bytes()) for p in sources.glob("*.json")}
    yield from goals.values()
    named = dict(
        goals["grothendieck_smith"],
        generators=["a", "b", "z"],
        dimensions=[1, 2, 1],
        exact=[
            dict(
                left="a",
                middle="b",
                right="z",
                inclusion=[["1", "1"]],
                projection=[["1"], ["-1"]],
            )
        ],
        isomorphisms=[{"from": "z", "to": "a", "matrix": [["3"]]}],
    )
    del named["relations"]
    yield named
    yield dict(
        goals["higher_interface"],
        arrows=[[["1", "1"]], [["0", "1", "0"], ["1", "2", "3"]]],
    )
    for matrix in [
        [["0", "1"], ["1", "0"]],
        [["2", "3"], ["7", "11"]],
        [["1/2", "3", "0"], ["5", "4/7", "1"], ["1", "7", "7/9"]],
        [],
    ]:
        yield dict(goals["field_classes"], matrix=matrix)
    yield dict(
        goals["based_homology"],
        ring="Z",
        complex={
            "degrees": [0, 1],
            "grading": "cochain",
            "d": [["0", "2"], ["0", "0"]],
        },
    )
    yield dict(
        goals["based_homology"], complex={"degrees": [], "grading": "chain", "d": []}
    )
    yield dict(goals["symbol_derivation"], symbols=[[1, "2", "5"]], steps=[])
    yield dict(
        goals["symbol_derivation"],
        symbols=[[1, "6", "2"], [-1, "2", "2"], [-1, "3", "2"]],
        steps=[["left", 1, "2", "3", "2"]],
    )
    yield dict(goals["bounded_barratt_eccles"], ring="F2")
    # Cochains of a directed interval with cup-one(e,e)=e.
    interval = {
        "grading": "cochain",
        "degrees": [0, 0, 1],
        "d": [["0", "0", "-1"], ["0", "0", "1"], ["0", "0", "0"]],
    }
    zero = ["0"] * 3
    e = ["0", "0", "1"]
    cup = [["1", "0", "0"], zero, e, zero, ["0", "1", "0"], zero, zero, e, zero]
    yield dict(
        goals["bounded_barratt_eccles"],
        arity=2,
        degree=1,
        page=0,
        complex=interval,
        filtration=[0] * 3,
        operations=[cup, [zero] * 8 + [e]],
    )
    yield dict(goals["bounded_barratt_eccles"], page=3)
    f = goals["filtered_lifts"]
    yield dict(
        f,
        complex=dict(f["complex"], grading="chain", degrees=[0, -1]),
        filtration={"increasing": [0, -2]},
    )
    yield dict(
        f,
        page=1,
        map=[["2", "0"], ["0", "2"]],
        target=dict(complex=f["complex"], filtration=f["filtration"]),
    )
    yield dict(goals["filtered_lifts"], page=0)
    yield dict(goals["filtered_lifts"], page=1)
    yield dict(goals["filtered_lifts"], page=3)
    yield dict(goals["parity_sequence"], cutoff=4)
    yield dict(goals["parity_sequence"], cutoff=16)
    singleton = {"grading": "cochain", "degrees": [0], "d": [["0"]]}
    yield dict(
        goals["homotopy_equations"],
        source=singleton,
        target=singleton,
        f=[["1"]],
        g=[["0"]],
    )
    yield dict(
        kind="chain.exact",
        format="encabulator/solver-goal-v1",
        method="minor_pair",
        ring="Q",
        left=dict(singleton, degrees=[1]),
        middle=goals["filtered_lifts"]["complex"],
        right=singleton,
        inclusion=[["0", "1"]],
        projection=[["1"], ["0"]],
    )
    yield dict(
        kind="k.field",
        format="encabulator/solver-goal-v1",
        method="field_classes",
        degree=0,
        ring="Q",
        shape=[1, 2, 1],
        inclusion=[["1", "0"]],
        projection=[["0"], ["1"]],
    )


def execute(cli, goal, scope):
    request = dict(
        goal=goal,
        mode="auto",
        objective=dict(
            scope=scope, conclusion={"type": goal["method"]}, allowed_assumptions=[]
        ),
        limits=dict(
            construct_work=100000, replay_work=100000, max_bits=1024, max_attempts=1
        ),
    )
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "req.json"
        path.write_text(json.dumps(request))
        return json.loads(
            subprocess.check_output([cli, "solve", "--request", str(path)])
        )["evidence"]["result"]


def journeys(cli, scopes):
    """Reuse the actual maps and complexes across the route boundaries."""
    sources = ROOT / "companions/solver/examples/homological"

    def goal(method):
        return json.loads((sources / (method + ".json")).read_bytes())

    def solve(g):
        result = execute(cli, g, scopes[g["method"]])
        replay.check(g, result)
        return result

    def reject(g, r):
        try:
            replay.check(g, r)
        except ValueError:
            return
        raise AssertionError(f"replayed invalid {g['method']} claim")

    def concentrated(n):
        return dict(grading="cochain", degrees=[0] * n, d=[["0"] * n for _ in range(n)])

    # The odd-to-even map is a list of columns. Center is one row.
    parity = solve(goal("parity_sequence"))
    dims = parity["conclusion"]
    maps = parity["proof"]
    left = concentrated(dims["odd"])
    middle = concentrated(dims["even"])
    right = concentrated(1)
    pair = dict(
        kind="chain.exact",
        format="encabulator/solver-goal-v1",
        method="minor_pair",
        ring="Q",
        left=left,
        middle=middle,
        right=right,
        inclusion=maps["shift"],
        projection=[[v] for v in maps["center"][0]],
    )
    replay.need(solve(pair)["conclusion"]["connecting_rank"] == 0)
    identity = solve(
        dict(
            goal("cone_comparison"),
            source=middle,
            target=middle,
            f=replay.dump(replay.eye(dims["even"])),
        )
    )
    replay.need(identity["conclusion"]["quasi_isomorphism"])

    delayed = goal("filtered_lifts")
    page = solve(delayed)
    exact = solve(goal("derived_couple"))
    replay.same(page["proof"]["source"]["d"], exact["proof"]["d"])
    replay.same(page["proof"]["target"]["d"], exact["proof"]["next_d"])
    reject(dict(delayed, filtration=[0]), page)
    bounded = goal("bounded_filtration")
    bounded.update(complex=delayed["complex"], filtration=delayed["filtration"])
    stable = solve(bounded)
    replay.same(stable["proof"]["stable"], page["proof"]["target"])
    replay.need(stable["conclusion"]["strong"])

    # Use the same Q triple as a K0 relation and as the underlying
    # filtered algebra Q[e]/(e^2) with F^1=Qe, F^2=0.
    triple = dict(
        kind="k.field",
        format=pair["format"],
        method="field_classes",
        degree=0,
        ring="Q",
        shape=[1, 2, 1],
        inclusion=[["0", "1"]],
        projection=[["1"], ["0"]],
    )
    scalar = solve(triple)
    presentation = dict(
        kind="k.presentation",
        method="grothendieck_smith",
        ring="Z",
        format=pair["format"],
        generators=["line", "dual"],
        dimensions=[1, 2],
        isomorphisms=[],
        exact=[
            dict(
                left="line",
                middle="dual",
                right="line",
                inclusion=triple["inclusion"],
                projection=triple["projection"],
            )
        ],
    )
    group = solve(presentation)
    replay.same(group["proof"]["splittings"], [scalar["proof"]])
    replay.same(group["proof"]["relations"], [["-2", "1"]])
    unsupported = copy.deepcopy(group)
    unsupported["conclusion"]["unrestricted"] = True
    reject(presentation, unsupported)
    one = scalar["proof"]["section"][0]
    epsilon = triple["inclusion"][0]
    zero = ["0", "0"]
    cup = [one, epsilon, epsilon, zero]
    action = dict(
        goal("bounded_barratt_eccles"),
        degree=1,
        complex=middle,
        filtration=[0, 1],
        page=1,
        operations=[cup, [], [one, epsilon, epsilon, zero, epsilon, zero, zero, zero]]
        + [[]] * 5,
    )
    checked = solve(action)
    product = checked["proof"]["page_product"]
    independent = solve(
        dict(delayed, complex=middle, filtration=action["filtration"], page=1)
    )
    replay.same(product["page"], independent["proof"]["source"])
    replay.same(product["binary"], cup)
    reject(dict(action, filtration=[1, 1]), checked)
    reject(dict(action, operations=action["operations"][:-1]), checked)
    print("PASS parity through convergence and K0 through filtered page product")


def run(cli):
    scopes = {
        d["id"]: d["scope"]
        for d in json.loads(
            (ROOT / "companions/solver/data/catalogue.json").read_bytes()
        )["routes"]
    }
    journeys(cli, scopes)
    total = 0
    for goal in cases():
        name = goal["method"]
        result = execute(cli, goal, scopes[name])
        replay.check(goal, result)
        for key in ["proof", "conclusion"]:
            altered = copy.deepcopy(result)
            del altered[key][next(iter(altered[key]))]
            try:
                replay.check(goal, altered)
            except ValueError:
                continue
            raise AssertionError(f"accepted altered {key} for {name}")
        total += 1
    print(f"PASS {total} homological goals and {2*total} mutations")


if __name__ == "__main__":
    run(str(Path(sys.argv[1]).resolve()))
