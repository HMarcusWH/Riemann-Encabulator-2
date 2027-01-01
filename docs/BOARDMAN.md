# RE2 specification for Boardman convergence

For automatic selection of 6.1, 7.1 or 8.2, see [composition](SOLVER_COMPOSITION.md). The [nonuniform example](COMPOSITION-LEAN.md) works through degreewise assembly and two alternative proofs of vanishing of the whole-plane obstruction. The formal application targets the graded colimit.

[Integral compression](INTEGRAL-COMPRESSION.md) constructs filtered maps, transport on both target directions and isomorphisms of the obstruction groups. The [Zeta-23 transfer audit](ZETA23-TRANSFER.md#checked-transfers-in-re2) includes an integral contraction, a nonsplit parity transition and vanishing transport under retractions of exact couples.

For interactions between periods use [causal compression](CAUSAL-COMPRESSION.md). The [delayed product theorem](BOARDMAN-LEAN.md#causal-contractions-and-targets) constructs the target under additional hypotheses. The [cyclic tower example](BOARDMAN-TOWERS.md#a-cyclic-tower-through-the-composition-planner) explains what a standalone derived-limit calculation can establish.

The goal is to take a mathematical presentation, determine which convergence criteria apply, return the actual proof obligations, and let another process reproduce the result with construction disabled. The reference is J. Michael Boardman, [*Conditionally Convergent Spectral Sequences*](https://www.sas.rochester.edu/mth/sites/doug-ravenel/otherpapers/boardman-SS.pdf). The [rule registry](../companions/boardman/data/boardman-claims.json) binds the orientation and the hypotheses of each supported route.

## Components and ownership

| Boundary | Responsibility |
|---|---|
| [Core](../src/chain_map.rs) and [arbitrary precision](../profiles/arbitrary-precision/src/linear/mod.rs) | Exact finite identities. For rational diagram homology the RE2 adapter checks the zero composite in the core. It tries the exactness minors, then obtains and rechecks a gap certificate if the minors are inconclusive. |
| [enc-boardman](../companions/boardman) | Standalone Rust library. It owns the indexed presentations, product difference, stabilization, cycle and obstruction computations, theorem selection and certificate checking. No dependency on RE2, MCP, Python or an executable. |
| [RE2 solver](../companions/solver/src/boardman.rs) | Owns typed subject and objective checks, resources, finite cross-checks, portable result envelope and dispatch. The older finite and translated providers remain callable. |
| [Native CLI](../companions/mcp/native/src/bin/encabulator-solver.rs) and [MCP](../companions/mcp/src/encabulator_mcp/solver.py) | Same constructor. Save a separate expectation before construction. MCP adds independent replay, size limits and a portable reproduction recipe. |
| [Research cases](../verification/check_case_contract.py) | Bind the complete tuple of four premises to a single theorem application. Check the original subject, target and inference edges. |
| [Python reviewer](../verification/check_solver_boardman.py) | Reconstruct the math from the question. Uses independent [tower](../verification/check_boardman_towers.py) and [couple](../verification/check_boardman_couples.py) implementations without the producer. |
| [Lean](../companions/boardman/lean/Boardman.lean) | Prove abstract implications, including both target directions and a typed certificate rule. Check the actual pinned source offline. The JSON interpreter and the complete extraction of its premises are outside this proof. |

### Integration decisions I00–I05

The original 37 methods remain in the catalogue. The change adds 15 providers across 12 new kinds and `convergence.strong`. The two finite flag methods brought the solver adapter count to 41. The 16 [calculus families](SOLVER_CALCULUS.md) bring it to 57, alongside 43 other case adapters. MCP 0.12.0 lists 157 default tools and nine in the solver profile. Both profiles include [finite shtuka replay](ALPHA12.md). Use `case_adapters` for the installed inventory, `goal_plan` for the candidate and prerequisites, `goal_solve` to construct evidence and `case_replay` for independent verification. `case_propose` retains its own finite discovery adapters.

The standalone package is below the solver. RE2-specific reuse happens at the adapter, avoiding a dependency cycle or an unpublished path dependency in the standalone package. The old column-based complexes keep their convention. Diagrams for the new tower family use **target rows and source columns** in the stated basis order. The [integration test](../companions/solver/tests/test_boardman.py) reconstructs the rows from columns and compares both exactness and a gap. It rejects a nonzero composite. The existing kernel constructor returns a rank certificate, so its replay API is `linear::check_rank`. Minor checks live under `linear::exactness`. Projecting the kernel of $[U,-V]$ to $Ux=Vy$ gives an intersection. The parameter kernel itself can contain extra copies of $\ker U$ and $\ker V$.

## Public method contract

Every row has a [worked goal](../companions/solver/examples/boardman) named after its method and a [checked objective](../companions/solver/data/expected.json). A goal carries `format`, `kind`, `method` and `data`. The existing [solver request](SOLVER.md) supplies the mode, objective and limits.

| Goal | Methods | Meaning |
|---|---|---|
| `tower.limit`, `tower.colimit` | `tower_limit`, `tower_colimit` | Decide the zero predicate on the named target where supported. |
| `tower.derived`, `tower.mittag_leffler` | `tower_lim1`, `tower_mittag_leffler` | Test the product difference cokernel and eventual image condition separately. |
| `couple.unrolled` | `exact_couple_verify`, `spectral_derive` | Construct from the presentation, verify the indexed exactness rule and evaluate requested page probes. |
| `spectral.infinity` | `spectral_infinity` | Identify permanent classes and eventual boundaries in the symbolic family. |
| `filtration.complete` | `filtration_verify` | Return exhaustion, separation, completion, graded comparison and the direct strong test. |
| `convergence.conditional` | `convergence_conditional` | Check the target-specific opposite limit obligations. |
| `convergence.re_infinity` | `convergence_re_infinity` | Check the actual cycle tower. |
| `convergence.whole_obstruction` | `convergence_whole_obstruction` | Compute the outer colimit of the derived limits of the double filtration. |
| `convergence.crossing` | `convergence_crossing` | Check the support or recurrence criterion for vanishing across the crossing region. |
| `convergence.strong` | `convergence_boardman`, `convergence_explain` | Apply or explain the selected criterion, preserving unmet obligations. The three older providers retain their own scopes. |
| `convergence.compare` | `convergence_compare` | Verify a comparison by permutation or a checked projection and inclusion on common survivors. |

## Mathematical coverage B00–B16

- **B00–B04.** Use $i:A^{s+1}\to A^s$, $j:A^s\to E^s$ and $k:E^s\to A^{s+1}$ of total degrees $0,0,1$. Indexed summands, [recurrence grids and the completed fold](BOARDMAN-COUPLES.md) determine the maps for all indices. The definition of a family supplies the tails. A probe cannot define them.
- **B05–B08.** [Presented towers](BOARDMAN-TOWERS.md) include scalar, matrix and diagram models, periodic and nonperiodic examples, and simultaneous sections. The colimit target needs $\lim A=\lim^1 A=0$. The limit target needs $\operatorname{colim} A=0$. A proof about an arbitrary supplied tower cannot substitute for either condition on a couple.
- **B09–B12.** Track the target filtration, derived cycle obstruction and $W$ independently. A row can have nonzero derived limit while its image vanishes in the outer colimit. A product completion can satisfy conditional convergence and have $RE_\infty=0$ while $W\ne0$. Both are executable controls.
- **B13–B14.** The [theorem table](BOARDMAN-THEOREMS.md) separates sufficient conditions, necessity and comparison. See the [Lean audit](BOARDMAN-LEAN.md) for what the kernel checks and the [boundary of the implementation](BOARDMAN-LIMITATIONS.md) for unresolved cases.
- **B15–B16.** Use the [case protocol](BOARDMAN-CERTIFICATES.md) and [workflow](../.github/workflows/solver.yml). The installed producer and the producer-free reviewer use the same schema. Release of a package and independent production review are separate decisions.

## Which combinations earn a theorem?

| Programme | Computation and test | Limit on the conclusion |
|---|---|---|
| R00–R01 | The simultaneous section family solves every product-difference right side by an explicit right inverse. | Independent finite lifts do not give this section. |
| R02–R04 | Two commuting recurrences define a grid over a prime field. The model puts an interval at each nonzero coefficient, fixing its differential. A shifted zero rectangle propagates to the quadrant. The crossing test yields $W=0$. | For an unrelated spectral sequence the all-index identification of these coefficients is still required. Fitting observed values supplies no such identification. |
| R05 | Cofinal periodic products and exact stable images test Mittag-Leffler. | A rank plateau on a finite prefix is inconclusive. Equal rational rank can conceal shrinking integral lattices. |
| R06 | The existing finite filtered-complex calculation independently computes $K_\infty\cap\operatorname{Im}^r$ for translated blocks. The indexed engine computes actual outer transitions for its supported models. | A nested moment kernel needs a checked identification with this double filtration before it can serve as evidence. |
| R07 | Two-step elimination in the simultaneous family reconstructs solutions in the original coordinates. | The provider requires the appropriate invertible diagonal blocks. Arbitrary singular Schur elimination is unsupported. |
| R08 | Lean proves that nonzero $W$ forces arbitrarily long [nested crossings](BOARDMAN-COUPLES.md#quantitative-test-using-nested-crossings). A zero rectangle with orders $d,e$ caps their length at $\max(d,e)$. Both implementations check this cap. | No general lower bound linking an existing Zeta energy to nonzero $W$ is assumed. |
| R09–R10 | Deterministic theorem selection uses actual support and the requested target. Portable cases retain proof dependencies and independent expectations. | No general cost optimum or automatic transfer of a proof between different subjects is promised. |
| R11 | Check the algebra in Python, replay altered cases and check the Lean source and dependencies. | Identification of an external problem with a supported presentation remains a separate theorem. |

### How a combination becomes a solver result

1. **Identify the object.** A recurrence guessed from a few page probes is a candidate. An indexed grid defines every differential from its recurrences, seed, prime and degree. The latter is a valid solver input.
2. **Discharge one obligation at a time.** On the [example grid](BOARDMAN-CERTIFICATES.md), the recurrence implies a zero rectangle, the rectangle supplies a cap of two nested crossings and the cap forces $W=0$. The cycle tower and the target are still separate questions.
3. **Check the strongest permitted conclusion.** Transposing this grid leaves the cap intact while $RE_\infty$ becomes nonzero. The limit-direction 8.2 request then reports a missing cycle premise. With both axes persistent, the model has a nonzero diagonal class in $W$. None of these changes can be detected by inspecting the terminal page alone.
4. **Keep the evidence reusable.** A five-node case binds exactness, target, cycles and obstruction to the same presentation. A new basis, target, grading or recurrence requires checking the affected premises again. The [installed tests](../companions/solver/tests/test_boardman.py) exercise both directions, the transposed example, changed bounds and unrelated parent proofs.

A useful next application begins with a filtered complex representing a specific K-theory presentation. Check its pages and identify the target filtration. After additive convergence the extension data, the comparison to a named K-group and any multiplicative structure require separate evidence. The bounded operad and K-theory tests exercise portions of that workflow. They do not prove Beilinson–Soulé vanishing.
