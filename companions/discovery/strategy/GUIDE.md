# Run the strategy companion

From companions/discovery use Python 3.11 or later. The new proposal and admission paths use the Python standard library. The old Rust core, JavaScript proof runtime and standalone Rust verifier remain available in their existing locations. No network is needed for the strategy examples.

## Show one verified composition

~~~text
python -B strategy_cli.py strategy/examples/output-quotient.json --write-knowledge retained-quotient.json
python -B strategy_cli.py strategy/examples/derivative-word.json --mode compose --write-evidence observation.json
python -B strategy_check.py strategy/examples/derivative-word.json observation.json
python -B strategy_cli.py strategy/examples/reused-output.json --knowledge retained-quotient.json
~~~

Both systems have \(f=(x_1^2,x_1,x_2^2)\) with zero-based coordinate indices. The first call finds the two-dimensional \(x_0,x_1\) quotient. The second solves a tangent word with seed output \(x_0\). Its exact value is 20 from the observation \(x_1=5\) as linear data for the tangent vector. The last call uses a *different* seed row for \(x_1\), which the previous certificate preserves. Its value is 5. The anchors in these examples locate where derivatives are evaluated. The observations constrain the vector acted on by their ordered product. They are separate mathematical inputs.

## Other goal types

| kind | Required data in addition to dimension | Claim |
|---|---|---|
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

For polynomial products, --policy adaptive inspects support, meters its work, and chooses a fixed or counterexample-guided coefficient policy. It preserves work for the alternate policy if its first search leaves the target open. The product checker still verifies the full original equations. The 12 calibration fields measured a modest decrease in search work and an increase in replay work. The selection heuristic has no general performance guarantee.

A separately invoked checker receives the original plus the saved evidence. The proof envelope binds the exact canonical original, not the invocation's diagnostic log. For subsequent reuse the input record should contain problem and evidence exactly as emitted by --write-knowledge. A rejected retained chart may be followed by a fresh search on the current original.

## Tests and deeper replay

~~~text
python -B -m unittest discover -s . -p "test_*.py"
python -B -m unittest strategy.test_strategy strategy.test_poly strategy.test_blocks strategy.test_displacement
python -B strategy/formal/replay.py audit
python -B strategy/formal/coefficient_replay.py audit
~~~

Read the formal README for a fresh Lean build and separate kernel replay. The evidence archive contains the lab plan, original freeze, held results, separate mathematical oracles and harness commands. The strategy code remains usable without the evaluator and has no access to its planted references. Installation and policy details for the optional Rust proof verifier are documented in [rust-evidence](rust-evidence/README.md).

The standalone contract-registry.json mirrors the adopted numerical discovery rules and the previously catalogued 202 contracts. ARCHITECTURE.md, RESEARCH.md, POLY.md, BLOCKS.md, PRODUCT.md and DISPLACEMENT.md describe the supporting mathematics. The qualification report separates confirmatory results, exploratory counterexamples and scope limits.
