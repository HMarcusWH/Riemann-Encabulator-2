# Run the strategy companion

[Discovery](../README.md) · [Common blocks](BLOCKS.md) · [Polynomial systems](POLY.md) · [Observable experiments](../CAMPAIGN.md) · [Historical alpha.2 qualification](QUALIFICATION.md) · [Historical notes](RELEASE-NOTES.md)

From companions/discovery use Python 3.11 or later. The new proposal and admission paths use the Python standard library. The [architecture guide](../../../docs/ARCHITECTURE.md) shows where the Rust core, Node planner and verifier fit. No network is needed for the strategy examples.

## Show one verified composition

~~~text
python -B strategy_cli.py strategy/examples/output-quotient.json --write-knowledge retained-quotient.json
python -B strategy_cli.py strategy/examples/derivative-word.json --mode compose --write-evidence observation.json
python -B strategy_check.py strategy/examples/derivative-word.json observation.json
python -B strategy_cli.py strategy/examples/reused-output.json --knowledge retained-quotient.json
~~~

Both systems have \(f=(x_1^2,x_1,x_2^2)\) with zero-based coordinate indices. The first call finds the two-dimensional \(x_0,x_1\) quotient. The second solves a tangent word with seed output \(x_0\). Its exact value is 20 from the observation \(x_1=5\) as linear data for the tangent vector. The last call uses a *different* seed row for \(x_1\), which the previous certificate preserves. Its value is 5. The anchors in these examples locate where derivatives are evaluated. The observations constrain the vector acted on by their ordered product. They are separate mathematical inputs.

## Other goal types

See [Research methods](RESEARCH-METHODS.md) for verified filter and ordered word examples, retained evidence, aggregate budgeting and paired comparisons.

| kind | Required data in addition to dimension | Claim |
|---|---|---|
| positiveRealHingeV1 | rows, columns, rowMajor, signs | Verified optimum of the finite positive-real hinge problem. |
| orderedWordSumV1 | operators, initial, masks and optional weights | Exact weighted sum under the original slot order. |
| polynomial | vector_field, outputs | Minimum linear output-preserving polynomial quotient. |
| polynomial_blocks | vector_field, metric | Rational metric-orthogonal product sectors or a verified obstruction. |
| block_decomposition | operators, metric | Reducing sectors for all supplied operators, or a scoped rational no-split proof. |
| linear_solve | matrix, rhs. Optional operators and metric | Unique solution, or an exact affine nonuniqueness/inconsistency disposition after ordinary solving. Auxiliary operators and metric inform candidate splits; they do not change the linear equations. |
| tangent_observable | vector_field, points, target, rows, rhs, word | Exact value, ambiguity with a direction, or inconsistent observations. |
| quotient / observable | Existing companion schema | Existing linear results with original compatibility checks. |

Every number in an exact scalar slot is text such as "-2/3" or "1". Dimensions, indices and exponents are ordinary JSON integers. Each polynomial is a list of records with exponent vector exp and coefficient coef. Exponents are in input coordinate order and must be unique. Use an empty list for the zero polynomial. A word [0,1] means the row product \(hJ_f(p_0)J_f(p_1)\). A metric is an actual symmetric positive-definite rational matrix supplied by the problem. It cannot be silently replaced to get a split.

The top-level cap is order 24. Up to 16 anchors, 128 word indices, 3,072 raw polynomial terms, total degree 12 and canonical decimal input components of at most 256 digits are supported by the common front end. Some deep commutant searches and evidence replays have smaller certified caps. Input depends on precise structural prerequisites. Over-cap and unsuccessful results are open or unsupported. The returned “verified” status concerns the reported mathematical disposition, which can be a proof of ambiguity or an obstruction rather than a solution.

Modes direct and classical select direct exact controls or the CLUE-style coefficient-pencil control. Mode structured limits linear search to the supplied structure families. Mode compose requires a sector route or nonlinear-quotient route when offered. Mode fixed supplies a conventional restricted menu. Mode auto conducts the bounded typed search. See [architecture](ARCHITECTURE.md) for precise phase accounting, reserve policy and rechecking behavior.

The default policy screens ordinary shifts when the remaining linear-search budget is tight. It reserves work for an exact conventional route when that route's estimated work fits. Set `--policy comparison` to use the previous route ordering and reserve. The `cheap-first` policy tries coordinate support and displacement before dense commutant work. Use compose mode to request a dense hidden-block search directly.

For polynomial products, `--policy adaptive` inspects monomial support and chooses the fixed prefix or [counterexample-guided refinement](PRODUCT.md#choosing-an-initial-search). It charges the inspection and reserves work for the other strategy when another attempt is available. The product checker still verifies the full original equations.

A separately invoked checker receives the original plus the saved evidence. The proof envelope binds the exact canonical original, not the invocation's diagnostic log. For subsequent reuse the input record should contain problem and evidence exactly as emitted by --write-knowledge. A rejected retained chart may be followed by a fresh search on the current original.

## Experimental observable policies

The qualified policy uses the original direct word evaluation for an observable. To compare it with a checked reduced computation on the same goal, run these commands from the discovery directory. Use new paths for all output files.

~~~text
python -B strategy_cli.py examples/observable-word.json --max-work 600
python -B strategy_cli.py examples/observable-word.json --max-work 600 --policy quotient-auto --write-knowledge action.json --write-evidence answer.json
python -B strategy_check.py examples/observable-word.json answer.json
python -B strategy_cli.py examples/observable-word.json --policy quotient-ordered --knowledge action.json
python -B strategy_study.py --output strategy-orders.json --timings strategy-times.json
~~~

All four experimental policies eliminate the caller's equations before word evaluation. A contradiction returns a left witness immediately. For consistent data the final residual calculation visits only free columns in increasing order. In automatic mode a nonempty word longer than the dimension times the operator count may trigger a quotient attempt. A supplied cache entry also triggers a review. Failed attempts consume the same construction budget. The direct reserve is an estimate based on possible nonzero products and terminal elimination work. A width limit can still stop the reduced calculation or the original verification.

| Policy | Pivot selection | Ordering charge |
|---|---|---|
| `quotient-auto` | First nonzero in current row order | Same elimination accounting as qualified |
| `quotient-span` | Same as `quotient-auto`, with an extra test at the word-length boundary | Same first-pivot accounting |
| `quotient-ordered` | Order exact augmented rows by canonical numerator and denominator pairs, then use first nonzero | One unit per key component, comparison and placement |
| `quotient-growth` | Prefer one, then smaller pivot width, maximum row width, total width and augmented row key | One unit per candidate position and per scored key component |

Row swaps are reversed when building both estimators and contradiction witnesses. Original row indices in `pivot_ids` start at zero. Identical growth scores may preserve input order. The deterministic order trial and the growth trial therefore need separate measurements.

A verified reduced run exposes its independently admitted quotient envelope in `auxiliary`. The main certificate is always replayed on the supplied original goal. Only a run with `auxiliary` writes an observable reuse entry via `--write-knowledge`. For in-process experiments, construct a quotient with `engine.solve(discover.quotient_goal(goal), "auto", cap, bits)`, package its proof with `engine.quotient_knowledge(goal, result["evidence"])` and pass that entry as `knowledge` for another automatic observable solve. The key binds the ordered operators, dimension, seed row and versioned schema. Every use independently checks the proof and widths. The entry may be shared across words and observation systems. The search and admission meters start fresh on each solve.

`strategy_study.py` authenticates and replays the archived v2 cases before running its controls. The deterministic report includes the 600-unit sentinel, 756 discovery route and order combinations, 512 word prefixes and all 252 equation orders for each of the four original policies. Work and width are probed separately at each original order's measured caps. The gate requires every prior completion and all six dense long cases. It reports the worst cost alongside the spread. The optional timing file keeps host-dependent measurements separate from the reproducible report.

### Try a quotient at the word-length boundary

When the word length equals the dimension times the number of operators, `quotient-auto` ordinarily evaluates the original word directly. In automatic mode without retained evidence, `quotient-span` can instead try a quotient for a nonzero target if all three conditions hold.

1. The observation rank is less than half the dimension.
2. The direct action bound exceeds the remaining search budget and three quarters of the dense bound. The estimate counts two operations per nonzero matrix entry for each operator occurrence.
3. There is enough work to normalize the initial row and form its first image under every operator. Normalization costs the dimension plus one. Each pair of nonzero factors costs a multiply and an add, even when the terms cancel.

The `reserve_direct` stage records the estimates when this test runs. An open result at this boundary also includes `budget_estimate` in the CLI and MCP response. It bounds direct actions from above and initial span work from below. Neither figure includes the terminal test or independent replay. Scanning support incurs elapsed time. Only actual rational operations count against the arithmetic meter. Cancellation can make direct evaluation cheaper than its upper bound, and the first images alone cannot guarantee an affordable quotient. Use `--max-total-work` to cap search and admission together.

Run the following from `companions/discovery` to generate a six-dimensional example and check the original target independently.

```sh
out=$(mktemp -d)
python3 -B -c 'from campaign_cases import generate, wire; print(wire(generate((0,2,True,12,32,"original"))[0]).decode())' > "$out/goal.json"
python3 -B strategy_cli.py "$out/goal.json" --policy quotient-span --max-work 600 --write-evidence "$out/proof.json"
python3 -B strategy_check.py "$out/goal.json" "$out/proof.json"
```

In Python call `engine.solve(goal, "auto", 600, 4096, policy="quotient-span")` after `from strategy import engine`. The [paired controls](../CAMPAIGN.md#additional-boundary-comparison) also replay the auxiliary proof and compare charged work.

### Observed v2 controls

Each policy verified all 252 ordered problems with 100,000 construction units and a 4,096-bit cap. The two stop columns below count the 228 other equation orders under each policy's own original-order work and width caps, applied separately. Worst search work is the maximum over the 252 ample runs.

| Policy | Originals verified at 600 | Worst search work | Work stops | Width stops |
|---|---:|---:|---:|---:|
| `qualified` | 12 / 24 | 1,595 | 168 | 172 |
| `quotient-auto` | 18 / 24 | 1,007 | 168 | 172 |
| `quotient-ordered` | 18 / 24 | 1,009 | 0 | 0 |
| `quotient-growth` | 18 / 24 | 1,029 | 108 | 108 |

Each extra completion at 600 came from the dense long family. The six dense medium cases remained open. The 512-bit dense long example needed 524 search units with `quotient-auto`, 1,590 units for the original proof and 247 for the quotient proof. These controls measure a specific set of small matrix structures. They leave the default policy unchanged.

For standalone discovery the optional switches `--pivot ordered`, `--pivot growth`, `--free-columns`, `--prepared-columns` and `--integer-dots` can be tested independently. The default CLI retains the published v2 work counts. The integer trial charges and width-checks each nonzero product and partial sum in order, and uses rational arithmetic as soon as a contributing operand has a nonunit denominator. Prepared columns are immutable tuples local to one evaluation.

## Tests and deeper replay

~~~text
python -B -m unittest discover -s . -p "test_*.py"
python -B -m unittest strategy.test_strategy strategy.test_poly strategy.test_blocks strategy.test_displacement strategy.test_product strategy.test_refinement test_strategy_study
python -B strategy/formal/replay.py audit
python -B strategy/formal/coefficient_replay.py audit
~~~

Read the formal README for a fresh Lean build and separate kernel replay. The evidence archive contains the lab plan, original freeze, held results, separate mathematical oracles and harness commands. The strategy code remains usable without the evaluator and has no access to its planted references. Installation and policy details for the optional Rust proof verifier are documented in [rust-evidence](rust-evidence/README.md).

The standalone contract-registry.json mirrors the adopted numerical discovery rules and the previously catalogued 202 contracts. ARCHITECTURE.md, RESEARCH.md, POLY.md, BLOCKS.md, PRODUCT.md and DISPLACEMENT.md describe the supporting mathematics. The qualification report separates confirmatory results, exploratory counterexamples and scope limits.
