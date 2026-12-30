"""Emit one row per authorized strategy with explicit evidence boundaries."""
from pathlib import Path
import argparse
import json

ROOT=Path(__file__).resolve().parents[3]
DATA = ROOT/"companions/solver/data"
# This table describes the pre-calculus rows. The live registry must retain
# every contract and rule, including the complete strategy and role metadata.
REG = json.loads((DATA/"composition-alpha12.json").read_bytes())
LIVE = json.loads((DATA/"composition.json").read_bytes())
assert len(REG["contracts"]) == 24 and len(REG["rules"]) == 31
assert all(LIVE["contracts"].get(key) == row for key,row in REG["contracts"].items())
assert all(LIVE["rules"].count(rule) == 1 for rule in REG["rules"])
assert len(LIVE["contracts"]) == 42 and len(LIVE["rules"]) == 49
# Assembly, target, Lean-positive scope, Lean-negative scope, remaining obligation.
ROWS={
    "rational_panels":("finite","joint vector","—","—","rational image or separator"),
    "k_calculation":("bounded integral and rational","coordinate calculation","Smith, split, elementary, symbol and flag identities","tame residue","higher comparison excluded"),
    "graded_adapter":("direct sum","limit","registered symmetric bars","diagonal W nonzero","integral exponential or diagonal radius"),
    "indexed_couple":("bars, folds","both","—","—","symbolic towers and outer maps"),
    "filtered_family":("registered family","colimit","registered comparison","—","exact family only"),
    "filtered_pages":("finite pages","page target","—","—","tuple replay"),
    "model_orbit":("indexed recurrence","tail","—","—","registered recurrence"),
    "weil_export":("finite","positivity","—","—","exported finite problem"),
    "dual_sequence":("finite","additive relation","—","—","registered dual"),
    "dual_action":("finite","page product","—","—","bounded action"),
    "integral_schur":("finite, sum, product, completion","compression","filtered maps and transport","—","graded target requires source route"),
    "presented_map":("finite cyclic","map objective","—","—","presentation replay"),
    "causal_complex":("sum, product, completion","compression or strength","chosen product or completion pivot","—","source proof requires derived route"),
    "integral_tower":("periodic","limit and derived limit","—","—","product-difference route for rank one"),
    "parametric":("sum, product","specified condition","shift, shear, differential","specialized shift or shear","graph alone lacks coverage"),
    "contracted_convergence":("finite, causal product and completion, supported sum","both except sum colimit only","finite and scalar delayed","nonzero colimit or incomplete sum","basis, degree, support and target bound to request"),
    "joint_tensor_lift":("finite cyclic","shared lift","equations","inconsistent equations","supplied factors for purity"),
    "tower_section":("finite head, polynomial tail","section","equations","no section of that degree","surjectivity is separate"),
    "k0_comparison":("split rational","class equality","relation system","separator","dimension and named relations differ"),
    "variable_lag":("product","filtered inverse","strict earlier recursion","zeroth coordinate","integer streams with divisor at least two or growing (Z/2)^(n+1) with extension lag"),
    "countable_sweep":("product","two-term contraction","stable cutoffs","no filtered inverse","strict earlier scalar recursion"),
    "product_difference":("integer tower","all right sides","recursion or identity","alternating sequence","constant rank-one transition"),
    "finite_field_prediction":("prime power","conditional order","order equality","order mismatch","comparison remains external"),
    "strict_augmentation":("filtered degree-zero line","positive arities","scalar composition","inconsistent powers","normalized augmentation only"),
}
assert set(REG["contracts"])==set(ROWS)


def emit():
    yield "# Composition coverage"
    yield ""
    yield ("These 24 subjects and 31 strategies predate Alpha 13. See the [complete composition guide]"
           "(SOLVER_COMPOSITION.md) for all 42 subjects and 49 strategies, including the new calculus routes.")
    yield ""
    yield ("The installed `solver-composition` profile exposes all rows for planning, construction and "
           "independent arithmetic review. The planner needs its provider. Review can run without the producer. "
           "A formal request also needs the pinned Lean compiler and an applicable translator. "
           "A dash means no instance claim at that level. Unsupported formal requests stay open or report an unavailable provider.")
    yield ""
    yield "| Subject and predicate | Rule and strategy | Producer | Assembly | Target | Lean positive | Lean negative | Scope |"
    yield "|---|---|---|---|---|---|---|---|"
    for r in REG["rules"]:
        k=r["kind"]
        details=ROWS[k]
        if r["strategy"]=="projected_refutation":
            details=("direct sum","colimit","—","projected incompleteness","no contraction claimed")
        yield "| "+" | ".join([f"`{k}` · `{r['predicate']}`",f"`{r['rule']}` · {r['strategy']}",
                               r["engine"],*details])+" |"
    yield ""
    yield ("Check available actions with `engine_status` and guide `composition:<subject>`. "
           "Use `review:<subject>` for a portable computational example. The example alone does not qualify "
           "an instance theorem. See [the source proof examples](ALPHA11.md) and [handoff semantics](COMPOSITION-HANDOFF.md).")
    yield ""
    yield "Regenerate with `python -IBS verification/measurements/alpha11/coverage.py`."


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--check",action="store_true")
    args=p.parse_args()
    file=ROOT/"docs/ALPHA11-COVERAGE.md"
    data=("\n".join(emit())+"\n").encode()
    if args.check:
        assert file.read_bytes()==data
    else:
        file.write_bytes(data)
    print(len(ROWS),"subjects",len(REG["rules"]),"strategies")
