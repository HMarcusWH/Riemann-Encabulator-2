# Automatic mathematical composition

For alpha.12, start with [construction and review](ALPHA12.md). The earlier [source proof](ALPHA11.md) and [coverage by rule](ALPHA11-COVERAGE.md) document the inherited composition routes.

Start here when the question fixes a mathematical object and several results must fit together. A [composition request](../companions/solver/examples/composition.json) fixes the object, the quantifiers in order, the allowed operations, any required rule, and the budget. The planner selects a proof within the [installed rules](../companions/solver/data/composition.json). The reviewer uses the original question and the full proof. The two parties can work on different machines.

For independent integer cochains, the [integral workflow](INTEGRAL-COMPRESSION.md) checks the filtered contraction and transports the actual obstruction groups. The [Zeta-23 transfer audit](ZETA23-TRANSFER.md) identifies the quotient results used in this proof. For interacting periods, presented abelian groups or cyclic towers, start with the [three integral examples](#compare-three-integral-questions) and the [causal compression guide](CAUSAL-COMPRESSION.md).

Build the [matching wheel and native worker](../companions/mcp/README.md#install-from-source) together. MCP 0.10.0 exposes 157 default tools and nine tools in `solver`. The twelve-tool `solver-composition` profile adds `composition_plan`, `composition_solve` and `linked_review`. [Check the installation](GETTING_STARTED.md#check-a-composed-answer) or [connect an MCP client](END_TO_END.md#check-a-solver-connection).

## One witness for two panels

The question is whether a single rational vector solves $u+v=1$ and $v=1$. The first independent solves give $(1,0)$ and $(0,1)$. Both answers are valid in isolation. Their mismatch triggers a new binding. The complete system yields $(0,1)$, which the solver checks against each panel before joining them. The selected graph contains two local proofs and one joint proof. The initial mismatch stays in the trace.

Change the second row to $u+v=2$ and both panels remain solvable. This time the full system supplies a separator. With the direct route permitted, the separator has a verified negative conclusion and `objective_met=false`. With `required_rule="same_coefficients_v1"`, a separator cannot complete the required positive tuple. The attempt stays open.

## Run it offline

From the repository root, use locked Cargo sources and Python 3.12. Choose fresh output locations. The example uses an independent expectation for the joint route.

```sh
export CARGO_TARGET_DIR="$PWD/target"
cargo build --locked --release --manifest-path companions/mcp/native/Cargo.toml
solver="$CARGO_TARGET_DIR/release/encabulator-solver"
tool=companions/discovery/composition.py
req=companions/solver/examples/composition.json
work=$(mktemp -d)

"$solver" compose-plan --request "$req"
python3 -IB "$tool" expect --request "$req" --rule same_coefficients_v1 \
  --strategy joint > "$work/expected.json"
python3 -IB "$tool" solve --request "$req" --solver "$solver" --out "$work/result"
python3 -IB "$tool" check --request "$req" --proof "$work/result/proof.json" \
  --expect "$work/expected.json"
```

Keep the original request independently of the output. `check` needs no native solver. Its optional `--expect` additionally pins the selected rule, strategy and derived questions. A producer's copy alone cannot express the reviewer's choice. The installed coordinator is also available as `python3 -IB -m encabulator_mcp._engine.companions.discovery.composition`.

The [Rust API](../companions/solver/src/composition/mod.rs) exposes `Composer::plan`, `Composer::solve` and `Composer::check`. On the file interface, `compose-solve` returns a candidate for a native derivation. `compose-check` takes `{"request":…, "candidate":…}`. Use the Python coordinator for full independent acceptance and the Python providers. Rust returns `python_provider` for those tuples. The native checker reports `requires_lean` separately when a formal proof is requested.

### Review a formal instance

The following commands target the rational `filtered_family` example. For cochains over the integers choose [independent blocks](INTEGRAL-COMPRESSION.md#run-and-replay) or a [causal product or completion](CAUSAL-COMPRESSION.md). Each integral receipt checks a contraction and its induced transport. The causal receipt requires a successful explicit pivot and the subject objective `compression`. A strong convergence question requires different evidence.

```sh
family=companions/solver/examples/composition/filtered_family.json
lean="$HOME/lean/bin/lean"
python3 -IB "$tool" solve --request "$family" --solver "$solver" \
  --lean "$lean" --out "$work/family"
python3 -IB "$tool" check --request "$family" --proof "$work/family/proof.json" \
  --lean "$lean"
```

The [formal translation](COMPOSITION-LEAN.md) checks one rational filtered family over all integer degrees, with the colimit as target. It builds the four bars and proves the identification, the page differential, the surviving coordinate, the target and the assembly of the degreewise argument. Both routes through Theorem 8.2 work. Add `"preferred_strategies":["direct"]` to the policy to try the direct obstruction proof first. The default tries crossing first. Each application uses a trusted local Lean 4.37.1 installation and checks 219 named declarations including 127 theorems across the four modules. The verifier regenerates the source from the original question. It never evaluates code from a receipt.

Without `--lean`, the formal request reports `formal_checker`. A separately requested computational check with `formal=false` has a narrower guarantee. An indexed presentation alone establishes no identification with a particular filtered source. No claim is made for arbitrary filtered complexes, general K-groups, unrestricted operations, RH or Beilinson–Soulé vanishing.

## Registered questions

The registry lists 24 subject kinds and 31 rule and strategy entries. Each request names a single closed subject. A rule can expand to several premises that must all succeed together. All current rules require empty inherited assumptions.

| Subject and example | Authorized conclusion and evidence | A reason to stop |
|---|---|---|
| [Parametric family](CONDITION-DISCOVERY.md) | `derive_conditions_v1` checks cycle clauses, eventual determinant tests, shear stabilization, integral lifts or graph potentials. | A sufficient condition does not decide the complement. |
| [Integral compression](../companions/solver/examples/composition/integral_schur.json) | `integral_schur_v1` checks the original Smith form, contraction, both filtration rays and induced isomorphisms. Formal mode generates the corresponding Lean instance. | A nonunit or a unit that changes weight cannot be discarded by itself. |
| [Presented map](../companions/solver/examples/composition/presented_map.json) | `presented_map_v1` checks descent through the relations, the image, the kernel, the cokernel and the requested membership, primitivity or section test. | A surjective map can lack an integral section. |
| [Cyclic tower](../companions/solver/examples/composition/integral_tower.json) | `integral_tower_v1` computes the period product, checks the image chain and decides vanishing of the first derived inverse limit. | The ordinary limit can vanish while the derived limit is nonzero. |
| [Causal complex](../companions/solver/examples/composition/causal_complex.json) | `causal_complex_v1` checks a scalar or block pivot, a delayed target up to reversible shears, or a one-way incompleteness witness. | An inverse with infinite support can leave the direct sum. A more general residual can leave convergence unknown. |
| [Rational panels](../companions/solver/examples/composition.json) | `same_coefficients_v1` requires an identical vector on the original ordered union. `q_sparse` decides the full system directly. | A different valid local vector breaks the join. |
| [Indexed couple](../companions/solver/examples/composition/indexed_couple.json) | `boardman_whole_limit_v1` uses the actual inverse-limit premises. `boardman_6_1_v1` uses exiting support and the target. `boardman_7_1_v1` uses entering support, the target and cycles. `boardman_8_2_v1` checks exactness, target, cycles and the obstruction. | An unrelated tower, opposite target or failed support cannot supply a premise. |
| [Filtered family](../companions/solver/examples/composition/filtered_family.json) | 8.2 on the typed four bars. Formal mode also requires the source translation. | Different levels, basis, differential or target invalidate the instance. |
| [Filtered pages](../companions/solver/examples/composition/filtered_pages.json) | `page_target_v1` identifies adjacent page representatives and a separately computed stable target. | Equal dimensions alone cannot identify the maps. |
| [Model orbit](../companions/solver/examples/composition/model_orbit.json) | `orbit_tail_v1` specializes a global monic law and checks a full zero window on one orbit. | A nonzero window or fitted sample cannot establish the tail. |
| [Weil export](../companions/solver/examples/composition/weil_export.json) | `finite_weil_v1` reconstructs the source, bracket and shifted finite matrix at aperture $49/4$ with slack $10^{-33}$. | A stand-alone positive matrix proof omits the upstream bridge. |
| [Dual sequence](../companions/solver/examples/composition/dual_sequence.json) | `k0_relation_v1` checks the specified split triple, field coordinates and corresponding presentation row. | A calculation on an unrelated presentation cannot transfer the relation. |
| [Dual action](../companions/solver/examples/composition/dual_action.json) | `page_product_v1` compares the bounded action and the product on the same representatives. | Changed signs or a different page prevent transfer. |

See the [pilot input restrictions and additional examples](COMPOSITION-PILOTS.md) and [Boardman conditions](BOARDMAN-THEOREMS.md). For 8.2 the operations `whole_w_crossing_v1` and `whole_w_direct_v1` control the two obstruction proofs independently. Remove either to force the other. Remove both to retain the missing obligation. A missing proof of vanishing does not establish a nonzero obstruction.

## Compare three integral questions

Use the `solver`, `tool` and `work` variables from [Run it offline](#run-it-offline). The three requests use the same planner, but the mathematical questions are different. Each run must use a fresh output directory.

```sh
for kind in presented_map integral_tower causal_complex; do
  req="companions/solver/examples/composition/$kind.json"
  python3 -IB "$tool" solve --request "$req" --solver "$solver" --out "$work/$kind"
  python3 -IB "$tool" check --request "$req" --proof "$work/$kind/proof.json"
done
```

For each control below, copy the original request, change the indicated field in `objects.subject` and solve the new question from scratch. Preserve both originals for independent review.

| Subject | Original result | Change and expected control |
| --- | --- | --- |
| `presented_map` | The supplied vector lifts, even though the image has index two. | Change `objective` to `"primitive"`. The order-two cokernel obstructs primitivity. |
| `integral_tower` | On the cyclic group of order 12 the image stabilizes after two periods. The limit has order three and the derived limit vanishes. | Set `modulus` to `"0"` for the integers. The same period gives a nonzero derived-limit class. |
| `causal_complex` | The completion reduces to twice the right shift. The delayed target has a free initial coordinate and order-two torsion at each later position. | Set `assembly` to `"direct_sum"`. The selected inverse has infinite support. The projection onto twice the shift proves incompleteness. Its `projected_target` belongs to the quotient. Setting `bands[1][1][0]` to `"0"` removes this projection and leaves the strong claim unknown. |

Read `conclusion.status` on the check result or `verification.conclusion.status` on a checked inline solve. For these three subjects `certified` meets the objective. Both `obstructed` and `unknown` leave `objective_met=false`. The first provides evidence against the requested property. The second leaves it undecided. A checked unknown carries evidence of what could be determined. A top-level `open` search has no complete proof.

## Choose the search policy

Use `policy.version=2` for completion-first planning. Keep `version=1` to prioritize the earlier
checkpoint order. The new policy weighs distinct uncached attempts, construction and review work,
the portable proof envelope and possible local witness replacements. It retains a checked direct
answer when the authorized joint route runs out of budget. Estimates are lower bounds.
If the derivation itself matters, set `objective.required_rule="same_coefficients_v1"` before
pinning the request. An explicit joint request never falls back to direct membership.

The [separate completion campaign](../companions/solver/tests/completion_campaign.py) compares
both policies, direct-first and a bounded reference on 21 inputs. Under identical limits, v1 checked
seven positive and four negative answers. Version 2 checked ten positive and six negative answers,
matching the reference, with two open, two withheld and one invalid. These are distinct from the
[48 original questions](CAUSAL-CLOSURE.md). Neither panel demonstrates global optimality.

[Evidence contracts and handoff](COMPOSITION-HANDOFF.md) covers the original 19 strategies. Only six
complete tuples have a v1 research-case bridge. Keep the original proof and formal level for every route.

## What gets checked

1. The [Rust planner](../companions/solver/src/composition/types.rs) expands the installed signatures backwards from the objective. It rejects unbound references, cycles and surplus slots. Eligibility depends on the subject, required rule, allowed methods and graph limits. Estimates report minimum attempts, input bytes and a lower bound on replay work. For a fixed Python tuple the byte estimate is the shared source size.
2. [Search](../companions/solver/src/composition/search.rs) uses a deterministic order. In version 1 fewer missing conditions come first, followed by any strategy preferences. Within the default policy, a composed route precedes the direct fallback. Cost estimates and stable rule names break ties. Checked leaves may be reused within one request after fresh replay. Tentative bindings are local to the branch. Failed work is charged. The search makes no global optimality claim.
3. The [coordinator](../companions/discovery/composition.py) compares the native plan with an independent expansion. It runs only registered local constructors. Each node binds the canonical goal, method, evidence and ordered inference parents. Each parent digest covers its own witnesses and predecessors. The selected proof excludes trial branches. The trace records failed alternatives, reuse and rebinding.
4. The [independent checker](../verification/check_composition.py) reconstructs the selected questions, policy and graph. It verifies each mathematical certificate and the complete ordered tuple. Rehashing an incompatible witness, changing an inference to a hint or attaching an extra node fails. The formal receipt, when required, is checked separately. No verdict is inferred from a search log or a checksum.

Offline output includes `request.json`, `trace.json` and `result.json`. A checked result adds `proof.json`, `expectation.json` and `verification.json`. For rational systems and 8.2 the underlying v1 case can also be inspected through [case replay and handoff](../companions/discovery/CASES.md#check-an-automatically-selected-derivation). The remaining compositions use the dedicated proof and expectation format. The legacy case reader and its original edge roles are unchanged.

### Recovery and history

Set `max_attempts` to 1 in a copy of the rational example. Use a second file with the same question and policy and a larger budget. Save the first command's standard output independently. With `small` and `larger` naming these inputs, run

```sh
python3 -IB "$tool" solve --request "$small" --solver "$solver" \
  --out "$work/partial" > "$work/stop.json"
python3 -IB "$tool" resume --case "$work/partial" --receipt "$work/stop.json" \
  --request "$larger" --solver "$solver" --out "$work/resumed"
python3 -IB "$tool" history --request "$larger" --proof "$work/resumed/proof.json"
```

A native checkpoint contains the spent ledger and reusable leaf evidence. The retained receipt pins the old question, checker and checkpoint. Resume accepts a resource change only, checks every restored leaf it uses, and constructs the dependent records again. Fixed Python tuples reserve construction and replay together and have no partial checkpoint. `history` independently checks a successful precedent and returns just a strategy preference. Apply it only to a compatible new request. The method is a hint and cannot supply any premise.

### Limits and delivery

The [opt-in MCP profile](../companions/mcp/README.md#compose-several-checked-steps) publishes its registry at `encabulator://composition/v1`. Use `composition_plan` to inspect alternatives. Use `composition_solve` to construct and independently verify, or pass `action="check"` with the original request and proof to replay with native tools disabled. Supported formal instances require the pinned Lean compiler on the reviewer. An offline delivery summary contains identifiers and recovery instructions. Verification requires the full proof.

| Budget | MCP | Offline |
|---|---:|---:|
| Nodes and graph depth | 16 and 16 | 256 and 64 |
| Attempts | 32 | 256 |
| Construction and replay units | 10,000,000 and 100,000 | 1,000,000,000 each |
| Arithmetic bits | 65,536 | 131,072 |
| Request and result | 256 KiB and 512 KiB, including transport envelopes | 64 MiB per object and 64 MiB total for an exported directory |

Provider bounds still apply, including a 4,096-bit arithmetic ceiling for `integral_schur`, 131,072 compact bytes per Boardman data object, 64 rational rows and 512 variables. For `presented_map` allocate at least 65,536 bits in `limits.max_bits`. For `integral_tower` and `causal_complex` allocate at least 4,096. Input coefficients have their own smaller bounds.

The native search shares construction and replay ledgers across alternatives. Python checks have a separate replay allocation, including structural cost. Fixed providers use conservative reservations and report measured leaf replay where available. These units do not measure every arithmetic instruction or operating-system allocation. A missing checker, a malformed proof, an open obligation and a checked negative result have different meanings. Inspect `status`, `objective_met`, `missing` and the checked scope before using a result.

## Reproducible comparisons

The [renewed campaign](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/pr64/README.md) compares four strategies on the original fixtures and checks 48 generated inputs across three integral families. It distinguishes a checked negative result from an unknown. All 48 original requests have a decided result and a [replayable proof](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/pr64/README.md#replay-the-48-proofs). A change of basis or a different proposed block starts a new question unless the checker also verifies the transport.

Run the following checks with the matching wheel installed. The [dual baseline](../companions/solver/tests/composition_baselines/README.md) preserves the 37-method and 52-method inventories, their adapter manifests, six packed and inline case outcomes and the page and target checks. Use `--require-history` with both Git commits present to include the archived implementations.

```sh
export ENCABULATOR_NATIVE="$CARGO_TARGET_DIR/release/encabulator-mcp-native"
tests=companions/solver/tests
python3 -IB "$tests/test_composition_baselines.py"
cargo test --release --locked --manifest-path companions/solver/Cargo.toml --test composition
python3 -IB "$tests/test_composition_grids.py" "$solver"
python3 -IB "$tests/test_composition_boardman.py" "$solver"
python3 -IB "$tests/test_composition_pilots.py" "$solver"
python3 -IB companions/boardman/tests/test_composition_lean.py "$lean"
python3 -IB "$tests/test_composition.py" "$solver" "$lean"
python3 -IB "$tests/test_schur_composition.py" "$solver"
python3 -IB "$tests/test_schur_formal.py" "$solver" "$lean"

python3 -IB "$tests/composition_campaign.py" "$solver" > "$work/comparison.json"
python3 -IB -m encabulator_mcp --profile solver-composition --check-available
```

The [integer-minor oracle](../companions/solver/tests/composition.rs) covers every two-equation, two-variable rational system whose six entries come from $\{-1,0,1\}$. It compares the default, direct-first and mandatory joint policies. Of 729 systems, 529 have solutions and 200 are inconsistent. The mandatory positive tuple remains open on the latter.

The [finite-state oracle](../companions/solver/tests/test_composition_grids.py) enumerates transient and periodic supports of both axes. It covers all binary grids of orders one and two, ternary orders $(1,1),(1,2),(2,1)$, and order $(1,1)$ over $\mathbb F_5$. All 966 ask for 8.2 in the limit direction. Of these, 352 pass, 169 have a cycle obstruction with zero whole-plane obstruction and 445 have a persistent diagonal. The nesting bound is attained in 119 cases. The census measures agreement on this finite family.

The [campaign](../companions/solver/tests/composition_campaign.py) runs direct, hand-built, automatic and history-guided strategies on two positive and two negative questions. All use the same resource ceilings. Direct calls check the complete provider question. Hand-built and automated proofs also bind the parent graph when selected. The history arm learns only the ordering from a separate verified subject. All arms share provider and checker implementations. Timings include native process startup for each call and exclude Python worker startup. Cold means the first call, warm the median of the next three. The report includes independent replay time, attempts, reuse, proof bytes and peak process memory. Host load affects short timings.
