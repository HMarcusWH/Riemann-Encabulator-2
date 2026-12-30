# Alpha 13 · Certified calculus and shared proofs

Start with the question you need to answer. Each example records a mathematical claim, the evidence for that claim and a separate decision about your objective.

| Question | Start here | Read the result |
| --- | --- | --- |
| Can six measurements determine an infinite sum? | [Reproduce the two extrema](#recover-the-sharp-sum) | Both endpoints are attainable. Six moments leave a nonzero interval. |
| Can I use the same window for two inequalities? | [Level 307](#what-level-307-establishes) · [Common-window example](../companions/solver/examples/composition/common_window.json) | The full energy and the positive-part energy serve different inequalities. A finite matrix action leaves a positivity question open. |
| Which operation takes my input? | [62 operations](SOLVER_CALCULUS.md#operation-index) · [70 solver methods](../companions/solver/data/catalogue.json) | Check the domain, evidence fields, error bounds and open obligations. |
| Can I combine an earlier certificate with a new one? | [18 compositions](SOLVER_COMPOSITION.md#calculus-compositions) · [Moving earlier calculations](SOLVER_CALCULUS.md#move-an-earlier-calculation) | The reviewer reconstructs the inputs, shared object and order of quantifiers. |
| How do I compare implementation costs? | [Measured results](../verification/measurements/alpha13/RESULTS.md) · [Raw samples](../verification/measurements/alpha13/samples.json) · [Comparison methodology](../research/alpha13-comparisons/DESIGN.md) | Match questions, precision, evidence scope and replay work before comparing elapsed times. |

## Select the source

During review, use an exact candidate commit from the pull request or the protected branch. After publication, select `v2.0.0-alpha.13` and compare the tag, commit and tree with the [release record](RELEASE_STATUS.md#alpha13-release-evidence). Older experiments identify their own revisions.

```sh
git clone https://github.com/HMarcusWH/Riemann-Encabulator-2.git
cd Riemann-Encabulator-2
git fetch origin --tags
git checkout --detach "$REVISION"
git rev-parse HEAD HEAD^{tree}
python3 -B verification/replay_profile_packages.py --check-manifest
```

Set `REVISION` to the selected SHA or published tag before running these commands. Use Python 3.12 and Rust 1.100.1 with a C linker. From the repository root, build the private native worker and solver together. Fetching the locked dependencies requires registry access on a fresh machine.

```sh
export CARGO_TARGET_DIR="$PWD/target"
manifest=companions/mcp/native/Cargo.toml
cargo +1.100.1 fetch --locked --manifest-path "$manifest"
cargo +1.100.1 build --locked --offline --release --manifest-path "$manifest"
solver="$CARGO_TARGET_DIR/release/encabulator-solver"
"$solver" capabilities
```

For an installed client, follow the [MCP guide](../companions/mcp/README.md#install-from-source). For Rust only, choose a [public package](API.md#rust-packages-and-entry-points). The solver, profiles and proof verifier have separate entry points.

## Compatible components

| Component | Version | Purpose |
| --- | --- | --- |
| [Twelve public crates](../verification/release-packages-alpha13.json) | `2.0.0-alpha.13` | Finite core, profiles, mathematical companions and portable verifier |
| [MCP](../companions/mcp/README.md) | `0.11.0` | Python wheel and client-facing tools |
| [Native worker](../companions/mcp/native/Cargo.toml) | `0.5.0` | Private Rust dispatcher and matching executables |
| [Solver](../companions/solver/README.md) | `0.2.0` | Private planner, arithmetic and witness construction |
| [Proof SDK](../companions/python-sdk/README.md) | `2.0.0a3` | Independent review against an explicitly chosen installation |
| [Node proof runtime](../companions/proof-runtime/package.json) | `0.2.0` | Private module with explicit exports and exact vector and matrix dimensions |

Run `python3 -IBS verification/alpha13_compatibility.py --solver "$solver"` to check the [compatibility manifest](../qa/calculus/versions.json) and fingerprint the executable. The capability response binds four SHA-256 values for the route catalogue, calculus definitions, composition registry and typed roles. Two installations can agree on the counts and disagree on the mathematics. A mismatched solver or worker makes the corresponding runtime unavailable. Reinstall the matching components together and repeat the capability check before constructing new cases.

Keep the original question, review policy, evidence bytes, registry identity and matching reviewer for every archived case. Only the limits may change when resuming an open request. Keep the matching [standalone receipt](SOLVER.md#resume-an-open-request) or [composition checkpoint](SOLVER_COMPOSITION.md#recovery-and-history). Start a fresh run from the original question after a registry or version change. Editing hashes in an old proof changes the record. The [Alpha 12 evidence](RELEASE_STATUS.md#alpha12-release-evidence) and [previous construction guide](ALPHA12.md) remain available for historical replay.

## Recover the sharp sum

Let `m_n` be the moments of a nonnegative measure supported on [0,5]. The six known moments are 4, 9, 25, 81, 289 and 1089. Summing the geometric series gives a kernel `8/(8−x)`. The support makes the exchange with integration valid and gives a tail after the first 32 terms of at most `4(5/8)^32/(1−5/8)`.

Run the following after building the solver above. The first command constructs the proof, exercises altered inputs and writes the result. The second runs the independent checker with the [original question](../qa/calculus/sharp_sum_01.json), without site packages or a solver command.

```sh
work=$(mktemp -d)
python3 -IB companions/solver/tests/sharp_sum.py "$solver" --out "$work/sharp.json"
python3 -IBS verification/check_sharp_sum.py qa/calculus/sharp_sum_01.json "$work/sharp.json"
```

The result is **[122/21, 215/37]**, with width **1/777**. Here is why the endpoints are sharp.

1. For the lower bound the contact polynomial is `((x−1)(x−2)(x−4))²`. It is nonnegative on the whole interval. Masses 1, 2 and 1 at those three nodes give the six required moments and next moment 4225.
2. The upper contact polynomial is `x(x−5)(4x²−21x+23)²`. It is nonpositive on the interval. Its four contacts yield next moment 4243. The checker verifies the second realization through its metric, support constraints and multiplication operator, so no rounding of irrational contacts is needed.
3. For each polynomial `P`, the degree-five polynomial `8(1−P(x)/P(8))/(8−x)` integrates using only the supplied moments. The two signs prove the bounds. Contact at the support makes each bound an equality. Convex mixtures preserve all six measured moments and attain every value between the endpoints.

An inferred recurrence through the samples alone cannot select one endpoint. Supplying the seventh moment 4225 or 4243 selects the corresponding endpoint in this test. The [checker](../verification/check_sharp_sum.py) also tests the full basis of each recurrence, both support inequalities and three independently replayed lower-witness links. A signed measure or a larger support changes the question.

## What level 307 establishes

Use [the selection and work table](SOLVER_COMPOSITION.md#choose-a-green-method) to plan C06. A progression now includes the method range in its first-hit test. The shared layout is necessary for Bernoulli levels 354–400 under the current replay limit. The [operator boundary checks](../companions/solver/tests/calculus_window_domains.py) cover the full centered basis.

The same scale gives `Y = 94,249`, `X = 28,934,443` and cutoff `K = 17,211`. The arithmetic proof uses 1,787,533 cells. Its outward intervals strictly separate the positive-part energy (about 0.000308108) from the full energy (about 0.000453855). The finite Bernoulli construction gives a Green quotient upper bound below `97/500`. With exponent `1/16`, even `1+97/500` passes the receiver comparison.

The centered direct-source action has 34,423 coordinates. The [independent review](../verification/check_weil_action.py) regenerates the source and recomputes the action. The combined check uses the same scale, cutoff and positive energy for C1, and the same full energy for S5. C1 still needs strict positivity on **both complete physical slices**, of dimensions 17,211 and 17,209. The canonical result reports `complete_physical_slices` as open. A passing small synthetic pair, an isolated eigenvalue or one successful vector action cannot supply this condition.

The [integrated Bernoulli comparison](SOLVER_COMPOSITION.md#choose-a-green-method) runs the arithmetic bound as C03 and through both C06 layouts. In the latter pair the source is synthetic. The common bound is approximately 0.193981175713 and the synthetic proof keeps `canonical_source` open.

See the [reproduction commands](../verification/measurements/alpha13/README.md#level-307) for the two different objectives. Keep the finite action, the arithmetic inequalities, and any proposed global theorem separate.

## Review a result across sessions

In `solver-composition`, ask `engine_status` for `composition:common_window`. Keep the original request when you call `composition_plan` and `composition_solve`. Follow W76 for the complete proof or J09 to inspect a partial derivation. Replay the saved result in a fresh session with `linked_review`. The supplied original question and the checked prefix determine which steps remain open.

The [workflow directory](workflows/RE2_workflows.html) also covers the strip transfer and pole obstruction journeys. For the earlier research features, see [finite shtukas and conditional evidence](INTEGRATED-48.md), [causal compression](CAUSAL-COMPRESSION.md) and [Lean source coverage](LEAN_CHECKS.md). The [release checklist](ALPHA13_RELEASE_CHECKLIST.md) distinguishes local measurements, hosted tests, review and distribution.
