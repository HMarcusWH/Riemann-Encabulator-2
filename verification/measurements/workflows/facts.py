"""Count independent certifications on the five projections of a stored 8.2 case."""
from copy import deepcopy
from contextlib import nullcontext
import json
from pathlib import Path
import runpy
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
data = json.loads((ROOT / "companions/solver/examples/boardman/convergence_boardman.json").read_bytes())["data"]
api = runpy.run_path(str(ROOT / "verification/check_solver_boardman.py"))
couples = api["load"]("check_boardman_couples")
original = api["load"]


def observe(shared):
    a = data["couple"]
    tasks = [("exact_couple_verify", a),
             ("convergence_conditional", dict(couple=a, target=data["target"])),
             ("convergence_re_infinity", a),
             ("convergence_whole_obstruction", a),
             ("convergence_boardman", data)]
    def load(name):
        return couples if name == "check_boardman_couples" else original(name)
    with patch.dict(api["evaluate"].__globals__, load=load), \
         patch.object(couples, "certify", wraps=couples.certify) as checker:
        with api["phase"]() if shared else nullcontext():
            results = [api["evaluate"](method, deepcopy(body)) for method, body in tasks]
            count = checker.call_count
            if count != (1 if shared else 5):
                raise ValueError(f"{count} certifications")
            if shared:
                # A caller cannot poison the next projection by mutating its own result.
                facts = api["evaluate"]("exact_couple_verify", a)[1]
                facts.clear()
                if api["evaluate"]("exact_couple_verify", a) != results[0]:
                    raise ValueError("aliased projection")
                # A new target can use the basic facts but requires a fresh theorem application.
                alternate = dict(couple=a, target="limit")
                other = api["evaluate"]("convergence_conditional", alternate)
                if other == results[1] or checker.call_count != 1:
                    raise ValueError("unscoped target")
                changed = dict(a, bars=list(reversed(a["bars"])))
                api["evaluate"]("exact_couple_verify", changed)
                if checker.call_count != 2:
                    raise ValueError("changed summand order used cached facts")
        with api["phase"]():
            again = api["evaluate"]("exact_couple_verify", a)
            if again != results[0] or checker.call_count != count + 1 + int(shared):
                raise ValueError("fresh checker did not reconstruct its subject")
    return count, results


if __name__ == "__main__":
    cold, baseline = observe(False)
    shared, actual = observe(True)
    if baseline != actual:
        raise ValueError("different results")
    print(json.dumps(dict(cold=cold, shared=shared, identical=len(actual), digest=api["digest"](actual))))
