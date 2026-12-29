# Alpha.11 and MCP 0.9.0

<a id="alpha11-development"></a>

Use the [published downloads](RELEASE_STATUS.md#alpha11-release-evidence) or build the solver, native worker and wheel together from the [alpha.11 tag](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/v2.0.0-alpha.11). A request digest binds the policy, evidence level and resource limits.

The [coverage table](ALPHA11-COVERAGE.md) maps 24 subjects to 31 strategies. Select the mathematical objective before selecting a proof route. In particular, changing the requested target changes the theorem.

The [bounded kernel projection](adr/kernel-projection.md) supplies a small rational reference for the integral projection identities.

## Start with one complex

[The finite example](../companions/solver/tests/alpha11/F2.request.json) uses the differential
\(\begin{pmatrix}1&1\\1&3\end{pmatrix}\). The first coordinate cancels integrally. The remaining differential is multiplication by two, and the original right side has no integral preimage. The complex nevertheless converges strongly to the colimit. A negative image answer and a positive convergence answer belong to different predicates.

From the checkout, set `LEAN` to the absolute path of the pinned 4.37.1 executable. Use a new destination for each solve.

```sh
cargo build --locked --release --manifest-path companions/mcp/native/Cargo.toml
cli="$(cd companions/mcp/native/target/release && pwd)/encabulator-solver"
q=companions/solver/tests/alpha11/F2.request.json
"$cli" compose-plan --request "$q"
python -IB companions/discovery/composition.py solve --request "$q" \
  --solver "$cli" --lean "$LEAN" --out F2
python -IB companions/discovery/composition.py check --request "$q" \
  --proof F2/proof.json --lean "$LEAN"
```

When setting `CARGO_TARGET_DIR`, take both executables from its `release` directory. The native checker reports `requires_lean` for a formal request. The independent coordinator reconstructs the claim, regenerates the source, runs the pinned compiler and audits the declarations.

## Installed workflow

Use `--profile solver-composition`. Point `ENCABULATOR_NATIVE` at the matching native executable for planning and solving. Set `ENCABULATOR_LEAN` for formal review. A reviewer needs the installed checkers and pinned compiler and can leave the native executable unset.

1. Call `engine_status` with `guide="composition:contracted_convergence"`. Inspect `request_actions` for this example and retain the original request.
2. Call `composition_plan`. The five obligations are reduction, couples, target, premises and root. Planning has no verdict.
3. Call `composition_solve`. If a budget stop returns a checkpoint, retain it verbatim. Pass `action="resume"` with the checkpoint and a request that changes only the limits. The solver charges prior work and checks the saved evidence.
4. Send the original request and complete proof to `composition_solve` with `action="check"` on the reviewer. Compare the full verification. Check `formal`, `objective_met`, scope, assumptions and the conclusion separately.
5. For [J06 v2](../companions/solver/tests/alpha11/J06-v2.question.json), use `linked_review` with the question and `proof={"reduction": first_node}`. Retain the stopped receipt as `prefix` when submitting the full proof. The first node alone leaves four obligations.
6. For [J07 v2](../companions/solver/examples/linked/J07.json), verify a signed feasibility program and its portable proof. The positive coordinates precede the negative coordinates. The checker recomputes the signed difference, kernel, label order and pairing one. A nontrivial minimum needs exclusion evidence.

The archived independent J06 and J07 v1 controls remain separate questions. J05 retains quotient comparison, overlap and global vanishing.

## Scope of the examples

| Entry | Checked result | Boundary |
|---|---|---|
| W64 | Degreewise finite cohomology, colimit and filtered transfer. The inverse-limit target is zero and succeeds exactly for acyclic finite sources | The source and reduction must be derived together |
| W65 | Causal products, completions and direct sums in the registered models | Finite support is a separate condition. Product inversion alone cannot justify cancellation on a sum |
| W66 | One integral or rational tensor satisfying every signed panel | Factors, if supplied, fix a pure representative. No general factor search |
| W67 | Finite head and coefficientwise polynomial section on a cyclic tower | Failure of this ansatz leaves general product-difference surjectivity undecided |
| W68 | Signed LP to support with optional minimality | The optimum of the zero-cost program only certifies feasibility |
| W69 | Classes modulo named split relations, or rational vector-space dimension | These two comparisons may differ. No higher K-theory identification |
| W70 | Normalized Barratt–Eccles cells through arity four and degree one, three and two, or two and three | Bounded action only. Page products use rational coefficients |

The [tower lemmas](../companions/boardman/lean/TowerSections.lean) prove the product-difference recursion with varying coordinate groups and the alternating obstruction for multiplication by two. The linear instance translator checks the explicit integer equations after both compilers agree. Rational solutions use a positive common denominator. The generic tower implication is separate from the instance decision.

The indexed compression route also accepts an exceptional head and two polynomial tails. The central weights describe the origin. Head matrices alternate between positive and negative indices of increasing absolute value. Each tail uses the distance from its first point, starting at zero. Coefficientwise nonnegative gaps are a sufficient filtration test. A failed test leaves the general polynomial inequality undecided.

[VariableLag](../companions/boardman/lean/VariableLag.lean) handles group-valued streams by strict predecessor recursion. [StableSweep](../companions/boardman/lean/StableSweep.lean) constructs the contraction from a sequence on complete separated groups when each quotient stabilizes for projection, inclusion and homotopy. The [examples](../companions/boardman/lean/SweepExamples.lean) include a halving recurrence, a false continuation at index 64 and a drifting homotopy. These generic theorems alone do not authorize an arbitrary model in the solver.

## Infinite targets and comparisons

For the supported product and completion models, the all-level delay theorem gives a strong colimit. The [zero-thread comparison](../companions/boardman/lean/ZeroThreadLimit.lean) constructs the inverse limit. Strong convergence to that limit holds exactly when the original colimit vanishes. A positive delay leaves a free head. A nonunit can also leave a nonzero quotient at delay zero. Both witnesses refute a limit claim. Use the same input with a separate request for each target.

| Request | What to check |
|---|---|
| [variable_lag](../companions/solver/examples/composition/variable_lag.json) | Integer streams indexed by natural numbers. The value at zero is diagonal. Later values subtract a linear weight times the coordinate at the integer quotient by a divisor of at least two. The inverse proof uses all earlier coordinates it needs. |
| [countable_sweep](../companions/solver/examples/composition/countable_sweep.json) | For this triangular family, each cutoff has two idempotent residual maps, the chain identity and the two homotopy identities. Both projections vanish modulo each fixed prefix and the correction stabilizes to the inverse. |
| [product_difference](../companions/solver/examples/composition/product_difference.json) | Constant integer transitions. Zero and both signs of one admit all right sides. For absolute value above one the alternating right side has no integral solution. |
| [differential](../companions/solver/examples/conditions/differential.json) | Set `formal=true` to check the degrees, the square of the matrix and the length bound for every path of nonzero entries. A graph alone leaves differential coverage pending. |
| [finite_field_prediction](../companions/solver/examples/composition/finite_field_prediction.json) | The order-eight example concerns the arithmetic prediction for degree three over the field of three elements. The group comparison is an explicit premise. Asking for an unconditional comparison stays open. |
| [strict_augmentation](../companions/solver/examples/composition/strict_augmentation.json) | Integer coefficients represent the degree-zero rational line, or zero and one represent the binary line. The binary constant determines higher powers. Positive-dimensional cells act by zero. No coherent extension of arbitrary input tables is inferred. |

## Changing ranks, torsion and sparse resets

The [three-term example](../companions/boardman/lean/TorsionLag.lean) works in degreewise products of `(Z/2)^(n+1)`. Both adjacent differentials are nonzero. Lean checks the quotient, the strictly earlier correction, the filtered inverse and both changes of basis. The rectangular transition drops the last coordinate. Extending by zero supplies a simultaneous solution for every right side. To run it, obtain the request and `alternate_subject` from `engine_status` with guide `composition:variable_lag`. Replace the entire subject with this object before planning.

```json
{"kind":"variable_lag","ring":"Z","model":"growing_cyclic_v1","rank":"n+1","relation":"2","assembly":"product","diagonal":"1"}
```

The integral equation for a right inverse at the initial quotient is $d x = 1 \pmod{2}$. The formal checker recompiles the five pinned modules and verifies the all-level result. Diagonal `"1"` yields `three_term_elimination`. With diagonal `"0"`, the initial component of every image vanishes. The checker returns `no_right_inverse_at_zero` and an integral separator modulo two. This model fixes the lag, presentation and product support. Other input formats retain their own coefficient rules.

* On `product_difference` use `"transition":{"law":"square_reset","start":64,"between":"2"}`. Transition maps are zero at 64 plus a perfect square, and multiplication by two elsewhere. Every coordinate reaches a reset in finitely many steps. Lean constructs the solution by backward substitution and proves independence of the cutoff. The tower has no section at a reset.
* On `variable_lag` use `"head":["0","-3","4"],"square_sign":true` to override the initial lag weights and negate the entire output at square indices. Level zero has no predecessor. The square twist is an involution. `countable_sweep` accepts an exceptional head with `square_sign=false`.
* In each finite colimit proof, `cycleTower` gives product-difference surjectivity on the actual source cycle tower, at every filtration level. It uses the checked upper bound on the original complex.
* In J05 v2, `tensor_to_split` carries a common integral coefficient into a specified finite split class comparison. A different valid comparison fails the link. `quotient_comparison`, `overlap` and `global_vanishing` remain separate.

## When the first pivot fails

For an automatic product pivot set `cells` to `[[0,2,2]]`. Take the source matrix
$D(z)=\begin{pmatrix}1+17z&1\\1&1\end{pmatrix}$.
The first scalar pivot is a power series unit. Its residual $17z/(1+17z)$ does not fit the single-delay rule. The next pivot at row zero and column one leaves $-17z$, with one free head coordinate and repeated torsion of order 17. The installed test reaches this verdict in six attempts. A one-attempt interruption retains the first reduction. Restart checks that prefix, charges the earlier work and uses the next pivot.

Inspect `trace` for `backtrack` and remaining work. Only the chosen minor belongs to the final inference. A positive prescribed pivot width fixes the source coordinates. Setting `cells` to `[[1,1,1]]` on this example leaves `residual_model` open. [Regression](../companions/solver/tests/alpha11/test_search.py) · [Installed examples](../verification/measurements/alpha11/results/installed.jsonl)

## External Rust client

Download [solver-sdk.zip](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.11/solver-sdk.zip) and [solver-sdk.zip.sha256](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.11/solver-sdk.zip.sha256) to an empty directory. Point `REVIEWER_PYTHON` at a separate environment with the [MCP 0.9.0 wheel](../companions/mcp/README.md#install-the-wheel) installed and `LEAN` at Lean 4.37.1. With the locked Cargo dependencies cached, run the following on Linux.

```sh
sha256sum --check solver-sdk.zip.sha256
unzip solver-sdk.zip -d sdk
cd sdk/application
cargo run --release --locked --offline -- "$REVIEWER_PYTHON" "$LEAN"
```

To build a new archive instead, start at the tagged repository root. The [SDK builder](../verification/measurements/alpha11/sdk.py) packages the [typed client](../companions/solver/src/client.rs), the private solver and its local dependencies with a locked example application. Use the Python executable from a clean installation of the matching MCP 0.9.0 wheel. The SDK stays separate from the twelve registry crates. Cargo needs its third-party dependency cache for offline builds.

```sh
python -IBS verification/measurements/alpha11/sdk.py --out solver-sdk.zip \
  --python "$REVIEWER_PYTHON" --lean "$LEAN" --offline
```

The [consumer](../companions/solver/tests/alpha11/consumer.rs) parses F2, inspects the alternatives and handles an open search separately. Native arithmetic review returns `requires_lean`. The installed reviewer binds the supplied candidate to its exact question, audits the formal proof and replays its receipt without a producer. The application supplies the executable paths. Use `objective_met` to distinguish a positive proof from a verified obstruction.

## Reproduce the gates

[The installed runner](../companions/solver/tests/alpha11/stdio_gate.py) requires two fresh installations of the same wheel. It starts subprocesses outside the checkout, with a producer-free reviewer. `--out` retains the statements, receipts, budgets, candidate and original request. The expected fixed-rule split is nine positive, one negative and two open. The additional IF2-P control refutes convergence by a separate projected cokernel rule. It has the same source as IF2 and a different objective.

```sh
python -IBS companions/solver/tests/alpha11/stdio_gate.py \
  --producer "$PRODUCER_PYTHON" --reviewer "$REVIEWER_PYTHON" \
  --native "$NATIVE" --lean "$LEAN" --out alpha11-evidence
python -IBS companions/solver/tests/alpha11/test_installed.py \
  --producer "$PRODUCER_PYTHON" --reviewer "$REVIEWER_PYTHON" \
  --native "$NATIVE" --lean "$LEAN" --out alpha11-extensions
python -IBS companions/solver/tests/alpha11/test_lean.py "$LEAN"
python -IBS companions/solver/tests/alpha11/test_sources.py "$cli" "$LEAN"
python -IBS companions/solver/tests/alpha11/test_streams.py "$cli" "$LEAN"
python -IBS companions/solver/tests/alpha11/test_extensions.py "$cli" "$LEAN"
python -IBS companions/solver/tests/alpha11/test_search.py "$cli"
python -IBS companions/solver/tests/alpha11/test_lifts.py "$cli" "$LEAN"
python -IBS companions/solver/tests/test_ic_causal.py "$cli"
python -IB companions/solver/tests/test_linked_workflow.py "$cli"
python -IB verification/measurements/pr64/closure.py --mcp
```

The [measurement guide](../verification/measurements/alpha11/README.md) separates historical replay, fresh solves, altered proofs, client trials and timings. The [implementation record](ALPHA11-IMPLEMENTATION.md) maps each package to its tests and limits. The [release record](RELEASE_STATUS.md#alpha11-release-evidence) identifies the published source and successful qualification attempts.
