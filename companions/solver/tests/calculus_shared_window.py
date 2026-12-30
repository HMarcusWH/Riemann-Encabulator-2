"""An explicit compact C06 layout must agree with the expanded calculation."""
from copy import deepcopy
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from calculus_composition import ROOT, api, v, read, object_of, expect_error, repin


def main():
    native = api.backend(Path(sys.argv[1]).resolve(strict=True))
    examples = ROOT / "companions/solver/examples"
    compact = read(examples / "inline/common_window.json")
    expanded = read(examples / "composition/common_window.json")
    for shift, rho, epsilon, method in [("1","0","1/4","projected_cells"),
                                         ("-1","2","1/4","projected_cells"),
                                         ("0","1","1/8","direct_cells")]:
        for q in (compact, expanded):
            object_of(q)["data"].update(shift=shift, rank_one=rho, epsilon=epsilon, method=method)
        if method == "direct_cells":
            expect_error(OverflowError, api.solve, compact, native)
            compact["limits"]["replay_work"] = 1000000  # full offline comparison
        small, large = [api.solve(q, native) for q in (compact, expanded)]
        assert small["status"] == large["status"] == "checked", (small["missing"], large["missing"])
        assert small["work"]["nodes"] == 16 and large["work"]["nodes"] == 32
        assert small["work"]["replay"] + small["work"]["structural_replay"] <= compact["limits"]["replay_work"]
        assert small["objective_met"] is large["objective_met"]
        if shift == "-1":
            assert not small["objective_met"]
        a, b = [v.check(q, result["proof"]) for q, result in zip((compact,expanded), (small,large))]
        assert v.raw(a["conclusion"]) == v.raw(b["conclusion"])
        for i in (2,3,4):
            one = small["proof"]["candidate"]["nodes"][i]["evidence"]["conclusion"]
            two = large["proof"]["candidate"]["nodes"][i]["evidence"]["proof"]["candidate"]["nodes"][-1]
            assert v.raw(one) == v.raw(two["evidence"]), (one,two)
        for key in ("max_nodes","max_attempts","max_depth","replay_work","construct_work"):
            under = deepcopy(compact)
            cap = dict(max_nodes=16, max_attempts=16, max_depth=10,
                       replay_work=small["work"]["replay"]+small["work"]["structural_replay"],
                       construct_work=small["work"]["construct"])
            under["limits"][key] = cap[key]-1
            try:
                limited = api.solve(under,native)
            except OverflowError as exc:
                assert any(x in str(exc) for x in ("allocation","budget","work","reservation","insufficient")), exc
                continue
            assert limited["status"] == "open" and not limited["objective_met"]
        expect_error(ValueError, v.check, compact, large["proof"])
        for index, name in [(2,"moment"),(3,"pair"),(4,"local")]:
            for mutation in ("remove", "level", "inference", "witness"):
                bad = deepcopy(small["proof"])
                x = bad["candidate"]["nodes"][index]["evidence"]
                if mutation == "remove":
                    del x["applications"][name]
                elif mutation == "level":
                    x["subject"]["data"]["level"] += 1
                elif mutation == "inference":
                    x["conclusion"]["level"] += 1
                else:
                    x["applications"][name]["evidence"]["result"]["proof"]["witness"].clear()
                repin(compact,bad)
                expect_error(ValueError,v.check,compact,bad)
        print("PASS",shift,rho,method,small["objective_met"],small["work"],large["work"], flush=True)


if __name__ == "__main__":
    main()
