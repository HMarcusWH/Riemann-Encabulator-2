# Composition evidence and handoff

Keep the original question independently. A completed [composition](SOLVER_COMPOSITION.md) preserves the full `encabulator/composition-proof-v1` proof. Its `handoff.json` binds that proof to the selected strategy, the mathematics requested and the reviewer's receipts. The manifest alone proves nothing.

## Review a result without the producer

Start in the repository root with a request the reviewer controls. This example fixes the rational joint strategy in advance and exports an existing proof. The same command accepts a full composition proof recovered from an MCP answer. Use the proof object itself, without the surrounding reply. The receiver needs no native solver.

```sh
tool=companions/discovery/composition.py
req=companions/solver/examples/composition.json
work=$(mktemp -d)
python3 -IB "$tool" contracts > "$work/routes.json"
python3 -IB "$tool" expect --request "$req" --rule same_coefficients_v1 \
  --strategy joint > "$work/expected.json"
python3 -IB "$tool" handoff --request "$req" --proof /path/to/proof.json \
  --out "$work/delivery"
python3 -IB "$tool" check --request "$req" --proof "$work/delivery/proof.json" \
  --expect "$work/expected.json" --handoff "$work/delivery/handoff.json"
```

A successful offline `solve` or `resume` already writes the handoff files alongside the proof. A checked negative result can leave `objective_met` false. A budget stop has no proof to hand off. Use its independent resume receipt with the saved checkpoint. Old deliveries remain readable through `check --request ... --proof ...` without a manifest.

For a formal request pass `--lean /absolute/path/to/lean` to both `handoff` and `check`. The checker reconstructs the formal application and verifies it with the pinned compiler. Without that compiler the request stays unresolved. A computational replay or an underlying case projection cannot substitute for that verification.

## Read the evidence contract

`contracts` derives the route index from the [installed registry](../companions/solver/data/composition.json). Each route lists the input kind, objective and ordered quantifiers, allowed hypotheses, producer, independent verifier, slots and parents, scope, limits, fallback and eligibility for a case projection. Formal availability still depends on the specified source and objective. For example, the formal causal route checks filtered contraction and transport. A claim of strong convergence needs its own evidence.

The [handoff checker](../verification/check_composition_handoff.py) independently verifies the original request and proof, regenerates the selected plan, reconstructs the ordered inference parents and compares every handoff document. It reads no filenames from the proof. It compares the following records.

| Document | What is bound |
| --- | --- |
| `expectation.json` | Request, subject, registry, checker, strategy, plan and goal digests. Use `--expect` with an independently retained expectation to require a particular allowed strategy. |
| `verification.json` | Original proof identity, checked conclusion, scope, assumptions, formal status and objective outcome. |
| `handoff.json` | Route contract, target and degree convention where given, source and subject digests, original proof, checker and receipt identities, per-node evidence and ordered parents, and any formal declaration and scope. |
| `case-request.json` and `case-expected.json` | Optional reconstruction of the underlying research-case goals and ordered bridges. Their identities are also bound by the manifest. |

The manifest separates the requested limits from measured canonical request and proof bytes, node count, graph depth and structural review cost. Provider construction counters in a solver trace are diagnostics. They are unavailable from a proof alone. Preferred strategies are hints. A schedule constrains execution order. Only an independently checked inference transfers a mathematical premise.

## Which results can also become research cases?

All 19 registered strategies retain the original proof. Six positive routes have a complete [v1 case projection](../companions/discovery/CASES.md#check-an-automatically-selected-derivation).

| Original subject | Strategies with a projection | What the case establishes |
| --- | --- | --- |
| Rational panels | `direct`, `joint` | Positive membership for the complete system, including identical shared coefficients where required. |
| Indexed couple | `crossing`, `direct` | The four ordered premises and the 8.2 conclusion on that couple and target. |
| Filtered family | `crossing`, `direct` | The underlying 8.2 application. The original proof retains the filtered source translation and any Lean result. |

The other 13 strategies use composition replay. This includes the inverse-limit-only theorem, parametric conditions and the finite Weil calculation. The latter keeps the analytical source and bracket as ancestors of the exported matrix. Checking a matrix in isolation establishes only its finite statement. No new case inference is authorized by the handoff.

Run the [round-trip audit](../companions/solver/tests/test_composition_handoff.py) with the matching solver, installed dependencies and Lean compiler.

```sh
python3 -IB companions/solver/tests/test_composition_handoff.py \
  /absolute/path/to/encabulator-solver /absolute/path/to/lean
```
