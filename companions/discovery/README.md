# Encabulator 2.0 discovery companion

[Documentation](../../docs/README.md) · [Rust library](rust/README.md) · [Strategy guide](strategy/GUIDE.md) · [Research protocols](../../research/PROTOCOLS.md) · [Historical alpha.2 notes](RELEASE-CANDIDATE.md)

Choose the tool by the mathematical object you have and the result you need.

| Starting point | Tool | Result |
| --- | --- | --- |
| One integer matrix and one output row | [Rust discovery library](rust/README.md) | The smallest linear summary for that output across all initial states |
| Samples and a specified linear model | [Recurrence proof and memory guide](../../docs/MATHEMATICAL_COMPANIONS.md) | A law checked for one trajectory, with an example of saving and reusing it |
| A checked source law and a new integer orbit | [Recurrence planner](../mcp/PLANNER.md) | Compare transfer with direct fitting and check minimality on the new orbit |
| A sequence whose next term depends on the index | [Factorial example](../../docs/RESEARCH_METHODS.md#try-a-factorial-prefix) | A first-order polynomial ratio from the separate research worker, checked against a supplied law |
| Several rational operators, a word or incomplete observations | [Python commands below](#run-a-raw-problem) | A proposed quotient or a specific answer with evidence for a separate checker |
| Linked claims, assumptions or a result to hand to a reviewer | [Portable research cases](#portable-research-cases) | Replay each claim against the retained goal and identify missing premises |
| Interval matrices, partial rank information or a finite spectral problem | [Analytical companion](analysis/README.md) | Certificates for the supported analytical operations |

The [recurrence solver guide](../../docs/RECURRENCE_SOLVERS.md) compares ordinary scalar Hankel search, discovery across all starting states and fitting on known coefficient positions. It includes cases where a short prefix admits two different next values.

The Python and Node commands below use their standard libraries and the bundled source. The optional helper in `native/` builds with Rust 1.100.1. The separate Rust library in `rust/` has no external dependencies. To try it from this directory, run `cargo +1.100.1 test --manifest-path rust/Cargo.toml --locked --offline`.

## Run a raw problem

Use Python 3.11 or newer from this directory. The first command constructs a common quotient. The second checks the evidence against its own copy of the input.

~~~sh
python -B discover.py examples/common-quotient.json --write-evidence quotient-evidence.json
python -B verify.py examples/common-quotient.json quotient-evidence.json
~~~

Starting with four-dimensional operators and a single output, the constructor discovers a two-dimensional invariant row space. The example uses noncommuting maps. A single operator on its own can miss a necessary direction.

The next example certifies **5,952**. It evaluates a particular composition of operators and then replays the result.

~~~sh
python -B discover.py examples/observable-word.json --route quotient > observable-report.json
python -B replay.py examples/observable-word.json observable-report.json
~~~

On Windows use PowerShell 7 or another shell that writes redirection as UTF-8. On any platform use `--write-evidence` with `verify.py` for direct, separate evidence output. A CLI proposal still needs replay. The terminal checker evaluates the original word independently. For a quotient-assisted report it also reconstructs the quotient subgoal and checks the certificate's original output and operators.

The word `[0, 1]` requests `h A0 A1 x`. For column states, that applies `A1` and then `A0` in chronological order. Zero observations, a zero output space, an empty operator alphabet, singular operators and nontrivial invisible spaces are valid under the input schema.

The [v3 experiment guide](CAMPAIGN.md) covers the optional checked quotient routes, reproducible batches, recovery and independent replay.

## Bound the search

| Flag | Effect |
|---|---|
| --max-work N | At most N counted normalized binary rational operations for the Python proposal. Default 1,000,000, hard upper bound 10,000,000. |
| --max-bits M | Check width of each normalized input and Python arithmetic result. Default and upper bound 16,384. |
| --route direct | For consistent observations, evaluate the target word in ambient coordinates. |
| --route quotient | For a nonempty word, construct and use the exact common closure even when no dimension is saved. |
| --route auto | Try closure on longer words, use it when the basis is smaller, and otherwise evaluate the original word. The attempt consumes work. |
| --reuse FILE | Replay a previously reviewed quotient for the exact same operators and initial target. Changed word or observation data are allowed. A stale quotient is rejected and the ordinary route runs. |
| --native-helper EXECUTABLE | Try the checked P20a/P20b solver for the coefficient systems after closure. Use conventional rational coordinates on native refusal. |

Example build and integration:

~~~text
cargo build --manifest-path native/Cargo.toml --release --locked --offline
python -B discover.py examples/common-quotient.json --native-helper native/target/release/encabulator-discovery-native
~~~

Append .exe on Windows. The helper prepares the shared minor once per bounded batch and checks each right-hand side. Every candidate still goes to the outer verifier, which checks all original coordinates. Its own bounded rank and input validation, five-second launch cap and timing are separate from the Python scalar operation counter. Internal implementation limb widths and Python GCD cost are unmeasured.

For observational goals, exact feasibility is checked after validating the entire input. An inconsistent system gets a left-null witness without expanding the target word. The same factor can then process the target when the observations are consistent.

The schema is closed, with square rational operators of order 1 through 24, at most six operators, 24 observations or output rows, and at most 128 word indices. Rational input is exact canonical reduced text. Immutable inputs and evidence have byte caps. Absolute time savings depend on arithmetic widths and replay, including rereading the ambient word. This implementation may still do more work than a conventional direct solution. An open route identifies unfinished work. A rejected or exhausted candidate gives no mathematical negation. See [VERIFICATION.md](VERIFICATION.md).

## Use the existing proof runtime

The linear inconsistency adapter checks the caller's exact system using the stock proof-v1 admission policy:

~~~text
python -B discover.py examples/inconsistent.json --write-evidence inconsistent-evidence.json
python -B verify.py examples/inconsistent.json inconsistent-evidence.json
node portable.mjs examples/inconsistent.json inconsistent-evidence.json inconsistent-proof.json
~~~

The portable proof concerns inconsistency of that observation system. Native proof-v1 receives no new theorem rule. Quotients and terminal observation witnesses use the separate verifier in this directory.

The [spectral companion](SPECTRAL.md) exposes a different route. It selects a core from the raw symmetric form, checks the entire complement and attempts the stock P22c proof. It can also run direct exact LDL. Its guarantee and budgets differ from those of the linear system companion:

~~~text
node spectral.mjs examples/spectral.json
node --test spectral.test.mjs
~~~

## Portable research cases

For a [single solver objective](../../docs/SOLVER.md) keep the original question, independent expectations and case directory together for review. For a [joint proof](../../docs/SOLVER_COMPOSITION.md) use [composition.py](composition.py) with the original request and the full proof. The latter checker reconstructs the inference and all shared bindings. Follow the [MCP guide](../../docs/END_TO_END.md#check-a-solver-connection) for the corresponding client calls.

The [three integral controls](../../docs/SOLVER_COMPOSITION.md#compare-three-integral-questions) show how changing just the objective, coefficient group or assembly can change the conclusion. For [interacting periods](../../docs/CAUSAL-COMPRESSION.md) a checked result can certify compression and still leave convergence unknown. Compare the conclusion to the requested objective before reusing the proof.

From this directory, try the [three transfer problems](../../docs/tensor-transfer.md#run-the-three-cases). Use a new directory name for `--out`. Keep the [expected claims](../../qa/integration/tensor-transfer/expected.json) separate from the generated evidence.

~~~sh
python3 -IB research_case.py pack --plan ../../qa/integration/tensor-transfer/plan.json --out transfer-case
python3 -IB research_case.py check --case transfer-case --expect ../../qa/integration/tensor-transfer/expected.json
python3 -IB research_case.py next --case transfer-case --expect ../../qa/integration/tensor-transfer/expected.json
~~~

Expect `lifts` under `established`. The gain bound depends on the cap implication and the flag filling depends on the supplied geometric identifications. `next` lists both missing premises. This fixture checks replay and leaves all three objectives `unspecified`.

For a new study, [set the objective before searching](CASES.md#decide-what-the-calculation-must-establish) and use `check --require-objectives`. The same guide covers [MCP replay](CASES.md#replay-through-mcp), [moving a case](CASES.md#hand-off-a-case-and-the-next-experiment) and [resuming interrupted work](CASES.md#recover-incomplete-work).

## Laws, observations, conflicts and affine families

- **Conflicts.** [CONFLICTS.md](CONFLICTS.md) describes `linear_conflict.py`: an inclusion-minimal inconsistent row set in the original labels, and the allowed one-edit repairs.
- **Simplest laws and next measurements.** [LAWS-AND-OBSERVATIONS.md](LAWS-AND-OBSERVATIONS.md) describes `law_support.py` and `distinguish_models.py`: the fewest-term law with its exclusions, and the next observation that best separates surviving candidates.
- **Affine families.** [AFFINE.md](analysis/AFFINE.md) describes `analysis/affine_family.py`: positive definiteness over a whole parameter box, keeping shared parameters.

## Qualification and extension

Read the [mathematical foundations](METHOD.md) and [verification guide](VERIFICATION.md) for the original-coordinate checks. The [v3 campaign](CAMPAIGN.md) compares strategies under equal work limits. The [ablation study](ABLATION.md) measures how much of the coverage change comes from direct arithmetic and how much comes from routing through a quotient.

The [source correspondence](RECONSTRUCTION.md), [literature](LITERATURE.md), [original priorities](FOLLOWUP-RESEARCH.md) and [alpha.2 qualification](QUALIFICATION.md) record the early experiments. The strategy companion now implements [polynomial lumping](strategy/POLY.md), [displacement discovery](strategy/DISPLACEMENT.md) and [common reducing blocks](strategy/BLOCKS.md) for the input classes described in those guides. The optional [Lean audit](formal/README.md) fixes the theorem types and only imports Mathlib. The original source pins are in sources.json. The 202-row predecessor register is carried in contracts-alpha1.csv.

A future route should state its source and target predicates, its exact domain and resource envelope, a witness for every bridge, and the check that closes the original obligation. Heuristics may order proposals. They cannot change admissible evidence. The current controller constructs one common quotient, evaluates an observation word and tries a finite set of supported strategies. Its internals do not enumerate arbitrary mathematical conjectures, polynomial bases, symbolic cases, infinite-dimensional operators or noisy observations. Those are further research and planning tasks.

Run the included tests from this directory:

~~~text
python -B -m unittest discover -s . -p "test_*.py"
python -B formal/audit.py
node --test spectral.test.mjs
cargo test --manifest-path native/Cargo.toml --release --locked --offline
~~~


For fixed public integer and planted wide-observable qualification, see [synthetic qualification](SYNTHETIC-CRYPTO-QUALIFICATION.md). These tests distinguish input width from cryptographic security strength.
