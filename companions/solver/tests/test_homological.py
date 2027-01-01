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
    # Strict multiplication and its normalized augmentation. The other
    # positive-degree control uses a nontrivial cup-one on an interval.
    for ring in ("Q","F2"):
        for top,cap in ((4,1),(2,3)):
            from math import factorial
            table=[]
            for arity in range(2,top+1):
                table.append([["1"]])
                for k in range(1,cap+1):
                    table.extend([[]]*(factorial(arity)-1)**k)
            yield dict(goals["bounded_barratt_eccles"],arity=top,degree=cap,ring=ring,
                       filtration=[0],complex=dict(grading="cochain",degrees=[0],d=[["0"]]),operations=table)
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

    # Eliminating the lower component of dx requires division by 2.
    # The corrected lift x - u/2 has a nonzero d3, even though dx itself
    # has no component in level 3.
    for prime in (3, 5, 65521):
        c = dict(grading="chain", degrees=[0, 0, -1, -1],
                 d=[["0", "0", "2", "-1"], ["0", "0", "1", "0"], ["0"]*4, ["0"]*4])
        base = dict(complex=c, filtration={"increasing": [-1, 0, -1, -3]})
        modular = dict(goal("filtered_lifts"), **base, ring="F_p", prime=prime, page=3)
        f = replay.dump(replay.eye(4))
        f[0][0] = str(prime + 1)
        result = solve(dict(modular, target=base, map=f))
        assert result["conclusion"]["map_rank"] == 2
        assert result["conclusion"]["d_rank"] == 1
        source = result["proof"]["source"]
        assert source["lifts"][0] == [str((prime-1)//2), "1", "0", "0"]
        assert source["d"][0] == ["0", str((prime+1)//2)]
        assert solve(dict(goal("bounded_filtration"), **base, ring="F_p", prime=prime))[
            "conclusion"]["target_dimension"] == 0
        # Square zero only in the selected characteristic.
        square = dict(modular, page=1, filtration=[0, 1, 1, 3],
                      complex=dict(grading="cochain", degrees=[0, 1, 1, 2],
                                   d=[["0","1","1","0"], ["0","0","0","1"],
                                      ["0","0","0",str(prime-1)], ["0"]*4]))
        checked = solve(square)
        assert checked["conclusion"]["d_rank"] == 1
        reject(dict(square, prime=2), checked)
    print("PASS modular d3 lifts, comparison maps and characteristic-dependent squares")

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

    # The cycle tower has a split tail even in the control where the
    # separate whole-plane obstruction was never requested.
    original = goal("boardman_whole")
    missing = solve(original)
    replay.need(missing["conclusion"]["RE_infty_zero"])
    replay.need("W_zero" not in missing["conclusion"])
    replay.same(missing["proof"]["obligations"], ["W", "theorem_8_2"])
    full = dict(original, compute_W=True)
    computed = solve(full)
    replay.need(computed["conclusion"]["W_zero"])
    replay.need(not computed["conclusion"]["boardman_applied"])
    replay.same(computed["proof"]["obligations"], ["theorem_8_2"])
    replay.same(computed["proof"]["whole_plane"]["towers"], [
        dict(level=1, zero_from=2, dimensions=[1, 1]),
        dict(level=2, zero_from=1, dimensions=[1]),
    ])
    reject(original, computed)
    reject(full, missing)
    reject(dict(full, compute_W=1), computed)
    reject(dict(full, filtration=[0, 1, 2]), computed)
    for field, altered in (("dimensions", [1, 0]), ("zero_from", 1), ("level", 2)):
        bad = copy.deepcopy(computed)
        bad["proof"]["whole_plane"]["towers"][0][field] = altered
        reject(full, bad)
    bad = copy.deepcopy(computed)
    bad["proof"]["whole_plane"] = bad["proof"]["cycle_tower"]
    reject(full, bad)
    # Neither nonzero column alone belongs to F^3, but their difference
    # is a boundary there. The level-one local image kills one class.
    mixed = dict(full, filtration=[0, 1, 1, 3], complex=dict(
        grading="cochain", degrees=[0, 0, 1, 1],
        d=[["0", "0", "1", "1"], ["0", "0", "1", "0"],
           ["0"] * 4, ["0"] * 4],
    ))
    towers = solve(mixed)["proof"]["whole_plane"]["towers"]
    replay.same([r["dimensions"] for r in towers], [[1, 1, 1], [1, 1], [1]])
    extremes = solve(dict(full, filtration=[-16, 16, 16]))
    replay.same(extremes["proof"]["whole_plane"]["towers"][0]["dimensions"], [1]*32)
    flat = solve(dict(full, filtration=[0, 0, 0]))
    replay.same(flat["proof"]["whole_plane"]["towers"], [])
    print("PASS whole-plane kernel/image towers, missing W and 8 mutations")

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
    subprocess.run([sys.executable, "-IBS", str(Path(__file__).with_name("test_flag_ranks.py")),
                    "--solver", str(Path(sys.argv[1]).resolve())], check=True)
    subprocess.run([sys.executable, "-IBS", str(Path(__file__).with_name("test_homological_limits.py")),
                    str(Path(sys.argv[1]).resolve())], check=True)
