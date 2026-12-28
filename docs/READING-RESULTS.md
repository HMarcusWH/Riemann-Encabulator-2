# Reading checked results

Start with the exact question, its permitted premises and the result you need. Preserve the tool arguments and the full structured reply before opening a compact view. A valid certificate can establish a negative answer. Whether that fulfils your request depends on the objective.

## One answer, four requests

In [the shared-vector example](../companions/solver/fixtures/examples/02-same-witness.json) the two rows require the same variable to equal both 1 and 0. Independent replay establishes `decided=true` and `member=false` in the finite dictionary. Only the requested conclusion changes.

| Desired conclusion in the case objective | Replay succeeds | A common vector exists | Objective complete |
|---|---|---|---|
| No objective | Yes | No | No |
| `{"decided":true}` | Yes | No | Yes |
| `{"member":true}` | Yes | No | No |
| `{"member":false}` | Yes | No | Yes |

For a single solver call, read `conclusion`, `scope` and `objective_met`. A case can contain several requested nodes. Check `replayed`, each node's `verified_scope` and `outstanding`, then `objectives.complete`. A hint or scheduling dependency carries no inference. Retain the expected ordered parents, objectives and allowed assumptions independently. When exporting a bounded request, pin the same positive integer `max_work` in the independent expectation. The [case CLI](../companions/discovery/CASES.md) checks objective completion during handoff. Pass `check --require-objectives` to enforce it again on review. Ordinary `check` reports replay success even when an objective is unmet.

## Find the right field

Ask `engine_status` for `guide="read:goal_solve"` or any other tool in the active profile. The guide lists field paths, recovery and whether an offline reader is available. It does no proof checking.

- In `solver-composition`, use `guide="read:composition_solve"`. A checked inline solve has `verification.conclusion` and `proof`. An `action="check"` result has top-level `conclusion` and uses the proof in the arguments. For integral Schur elimination, `cancelled` counts eliminated pairs. `image_member` answers the separate original right-hand-side question. Neither count nor membership alone establishes convergence.
- For a parametric result, preserve the formula, variables, exact family, `equivalence` and `obligations`. A failed sufficient condition leaves the instance open. For a causal complex, check the selected objective. Failure of a pivot alone can leave strong convergence unknown.
- For linear tools, request `detail=true` when you need the certificate. `guide="read:linear_check"` lists required names and options by certificate kind. The `linear_certificate` case column supplies ordered inputs for seven kinds. A null entry leaves the certificate on its standalone route. Kernel and Smith certificates stay there. LP has a separate `linear_program` adapter. Keep affine continuation evidence with `linear_check`.
- A recurrence fit covers the supplied sample. Replay the coefficients on a model and keep its initial-state scope. A signed-comb result with `feasible=false` certifies the finite obstruction. A positive PSD budget calculation retains its operator hypotheses.

## Optional offline views

With the matching MCP wheel installed, save the original tool arguments in `arguments.json` and the response's `structuredContent` in `result.json`. Legacy clients can decode the successful JSON text once. Keep both inputs unchanged.

```sh
python -m encabulator_mcp.readings --tool goal_solve \
  --arguments arguments.json --result result.json --view concise
```

The Python entry point is `encabulator_mcp.readings.present(tool, arguments, result, view="concise")`. Use `Reading.model_json_schema()` from the same module for the single-call schema. The separate `encabulator/result-reading-v1` object records execution, evidence state, claim, answer, requested objective, scope, premises, obligations, delivery and formal status. Read `answer_to` with `answer`. For example, a false answer to `zero_gap` records a nonzero gap. Null means the view offers no Boolean verdict. Check `objective.met` separately.

| View | Contents |
|---|---|
| `concise` | Checked claim when available, interpretation and references |
| `full` | Same information plus the original arguments and structured response |
| `reference` | Interpretation and references, with claim and originals omitted |

The reader uses the corresponding checker on inline evidence. It leaves plans, sample proposals, scalar calculations and rejected evidence distinct. Missing offline evidence can supply a digest only. Recover the original certificate with its documented route and run the checker before making a claim. A formal request stays incomplete without the required checker. For a supported formal [composition](COMPOSITION-HANDOFF.md), pass `--lean /absolute/path/to/lean` with the pinned compiler and full proof. The command never retries at a lower proof level.

References are local identities. Keep the actual files yourself. The presentation hashes compact JSON with sorted keys, literal UTF-8 characters and one terminal LF. The original linear certificate digest uses sorted compact UTF-8 JSON **without** a terminal LF. Matrix digests use the linear checker's normalized matrix encoding. Case object digests include a terminal LF. Preserve the receiving checker's own digest convention. A guide, a digest and a presentation record each lack authority as a proof. Always pass the original evidence with independently retained operands to the next verifier.
