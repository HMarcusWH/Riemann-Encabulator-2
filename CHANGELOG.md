# Changelog

The [published 2.0.0-alpha.1](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.1) includes eight separately named Rust packages. The [release records](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases) identify the exact revision and verified public package downloads. The original repository published `1.0.0-rc.1` on crates.io. Earlier entries record development milestones. [1.x publication and external consumer check](https://github.com/HMarcusWH/Riemann-Encabulator/actions/runs/47130984469)

## 2.0.0-alpha.6 · Factor-free modular algebra

The first release in this line to add library code rather than documentation.
Nine contracts across five scope records are recorded as `PROPOSED` in
`verification/profile_evidence/`, each with an independent Python reference
replayed against checked-in fixtures and a source snapshot pinned at the
commit it was measured on. `PROPOSED` is
the evidence status, not a release gate: the operations are implemented,
tested in both modes and benchmarked, and the status says that no independent
reviewer has yet signed off on the scope record.

All of it lands in the optional `integer-lattice` profile, which has an empty
dependency table, so nothing here reaches the bounded core: the core is
unchanged at 390 passes and its contract and API registries are untouched.

- Add composite-modulus solution-module elimination to the integer-lattice profile. `SolutionModule` imposes linear conditions over `Z/LZ` and returns the order each row divided the index by, with no normal form and no factorization. Workspace is `cols² + cols` cells of `u128` and the modulus range is the full width. [Contracts](docs/API.md#factor-free-modular-algebra-in-alpha6)
- Add unit-ideal generator extraction by factor-free splitting. `unitary_split` separates a modulus into coprime parts by raising an entry to the bit length of the order and taking a gcd, naming no factor. `extract_primitive_into` reports `Ok(false)` rather than failing when a projection admits no generator, and `check_primitive_certificate` lets a second party check a supplied generator.
- Add `obstruction_divisor` to localize a modular obstruction for `verify_modular_obstruction`. It sharpens an obstruction rather than enabling one, since the modulus itself is always a legal divisor, and the divisor it returns is not minimal.
- Add the rank-one pinning criterion over `Z/L²Z`. `RankOnePinning::check` decides five data conditions and names the one that failed, then verifies the conclusion independently. The criterion is checked and not derived: the geometric provenance of the arrays is the caller's premise. This path requires a modulus below 2⁶⁴ because its conditions live modulo the square; elimination and extraction stay full width.
- Add the structured lift of the geometric evaluation matrix `V[i][j] = θ^(i·j)` over `Z/DZ`. The integer identity `i·j = C(i+j,2) − C(i,2) − C(j,2)` factors `V` into two scalings and a Hankel band, so storage falls from `rows · cols` residues to `rows + cols + (rows + cols − 1)` and any entry is recovered with two multiplications. `θ` must be a unit, because the two minus signs need its inverse; a `θ` that is not yields `Ok(false)` rather than an error. Nothing here squares the modulus, so this path runs at the full `u128` width. This contract has **no Lean anchor** — no declaration states the factorization — and rests on the preprint plus an identity the independent reference verifies over the integers.
- Add the deterministic ratio search. `check_uniform_order` certifies that a residue has a claimed multiplicative order in **every residue field** of a composite modulus, **without factoring that modulus**, and otherwise names the prime that refutes it or the proper divisor to split the modulus on; `split_moduli` applies that split. `least_unit_exponent` computes an order by successive powers, `combine_orders` builds a residue of the least common multiple order out of two certified ones, and `order_growth` reports the doubling bound. The scan these steps serve is **not** supplied: its loop, its split tree and the guarantee that some candidate below `12c` works are the caller's. Only the order is trial-divided. [Contracts](docs/API.md#factor-free-modular-algebra-in-alpha6)
- Add the two-sided rank floor. `frobenius_floor` reports the lower bound on `rank(V T Vᵀ)` that Frobenius' inequality gives from the three other ranks, `check_two_sided` refutes a claimed two-sided rank inconsistent with it, and `check_rank_floor` decides five conditions over a list of measurements and names one guaranteed to reach half the rank. It takes **integers, never matrices**, so it cannot confirm they are the ranks they claim to be; two of its conditions are absent from the criterion it ports, because matrices supply them there, and without one of them the certificate could be fabricated. [Contracts](docs/API.md#factor-free-modular-algebra-in-alpha6)
- Add the section 2 valuation and digit skeleton. `apply_centre_shift` adds the movement built from two multiplicity estimates and certifies that every digit of the result lands in the central window, naming the position that refuted the premise otherwise; `centre_shift`, `check_approximate`, `check_central`, `add_end_around`, `subtract_end_around` and `recover_digits` expose the pieces. The exponent is carried as two digits per position, not as an integer, because at the admissibility boundary the modulus passes any machine integer within a few positions. The two interpolations that produce the estimates need a field and are **not** supplied: the estimates are a premise, and arbitrary vectors yield `NotApproximate` rather than a failure. Unlike the other contracts in this group this one has a **complete Lean anchor** — `BinaryTwo.Carry.bounds` is stated over the natural numbers throughout — so the independent reference checks that the Rust is the same statement rather than that the statement is true. [Contracts](docs/API.md#factor-free-modular-algebra-in-alpha6)
- Add a `lattice_benchmark` example covering the fifteen new operations, five of them above the 64-bit boundary and three at digit widths no machine integer reaches, with every expected answer taken from the reference fixtures or, for the recovered lift entry, from direct modular exponentiation rather than the factorization measured. [Timings](docs/PERFORMANCE.md#factor-free-modular-algebra)
- Withdraw the claim that `unitary_split` tracks its squaring count almost exactly. It came from a single run; five runs put the ratio between 17.6 and 29.7 against a squaring count of 30.7, because the cheap narrow case does not repeat to better than 1.7× on a shared host. The timing table now reports a median of five runs and the run-to-run spread beside each case.
- Refute a two-sided rank above either one-sided rank. `check_two_sided` compared a claimed `rank(V T Vᵀ)` against the Frobenius floor of `Adaptive.Condenser.two_sided` and nothing else, so `(1, 1, 1, 2)` passed as consistent although `rank(V T Vᵀ) ≤ rank(V T) = 1` forbids it. The ceiling is not in the cited theorem — `V T Vᵀ = (V T) Vᵀ` and `V T Vᵀ = (V Tᵀ Vᵀ)ᵀ`, and a product cannot out-rank either factor — so faithful transcription reproduced a contract weaker than the one the function advertises, which says a `false` refutes the data. The window is never empty, because `left` and `right` are each at most `rank`, so the ceiling refuses strictly more impossible data and accepts everything realizable; four `TWO-CEIL` fixtures pin it. Reported by an automated reviewer.
- Build the folded lift for any base when the shape needs no inverse. `construct_folded_lift` reported `Ok(false)` — the lift does not exist — for every non-unit `θ`, but the inverse appears only in the two scalings as `θ` raised to `C(i,2)`, which is zero at `i = 0` and `i = 1`. Within two rows and two columns the lift exists for any base, and an empty shape writes nothing at all, so both ends of the range exist for any base — and `check_folded_lift` accepted them: a constructor and its checker disagreeing about whether an object exists. `verification/b04_reference.py` tied existence to the unit the same way, so the cross-check agreed with itself; five `NOINVERSE` fixtures now pin four such shapes and the first shape above them, and three `EMPTY-NONUNIT` fixtures pin the degenerate end. A sweep over every shape to four rows and four columns against every base below five moduli now states the constructor/checker agreement outright instead of sampling it, with the refusal condition restated from the mathematics and the gcd recomputed by subtraction, so neither end of that boundary can go untested again. Reported by an automated reviewer.
- Reject an unsupported profile source kind and a repeated source identity. `profile_sources` checked the declaration field by eliminating `lean_declaration` instead of checking `kind` against the three values `docs/BUILD_PLAN.md` fixes, so a misspelled kind with a null declaration passed; the same page defines source identity as a tuple and requires duplicates to be rejected under distinct IDs, which was also unenforced. Both are gated now, with two new controls. The first was reported by an automated reviewer; the second came out of checking it.
- Record in the [alpha.6 checklist](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ALPHA6_RELEASE_CHECKLIST.md) that the branch must be merged with a merge commit. The five profile evidence records name the commits their sources were hashed at and `check_profile_snapshot` resolves those blobs with `git cat-file`; a squash or rebase merge discards them and every `b0*_reference.py --check` replay then fails on `main`.
- Normalize the all-maximal digit vector on every branch of the end-around ripple, and validate `subtract_end_around` before it writes. `add_end_around` normalized only when the top carry was zero, but the end-around ripple lands on the all-maximal vector too — at the single sum where both operands are the modulus, `box + box − (box + 1) + 1 = box` — and so did subtraction when it took zero from the modulus, so both returned the non-canonical zero the module's own contract says they normalize. `verification/b05_reference.py` had the same defect, which is why the cross-check could not see it, and its exhaustive sweep excluded the all-maximal left operand: the sweep now runs 65,536 pairs instead of 65,280 and `REF-B05-CARRY-DOUBLE` pins the case. `subtract_end_around` also validated each position inside the loop that rewrote it, so a late out-of-range digit left the caller's vectors half-updated; both operations now check every position first, as the addition always did, and a refusal is retryable. Both reported by an automated reviewer.
- Correct `folded_lift_cost`, which charged a flat 32 multiplications per row for the stride exponentiation. The stride of row `r` is `θ^r`, so the exponent is the row index and `power_mod` performs exactly `r.count_ones() + r.ilog2()` multiplications; summed to the dimension ceiling that is 65,538, not 131,072. The overcharge refused shapes whose work fits, the widest being five columns of a 4,096-row check: `(4096, 1355)` performs 16,715,778 multiplications against a ceiling of 16,777,216 and was refused at a reported 16,781,312. The term is now summed exactly, which only widens what is accepted, and a test recomputes it from a mirror of `power_mod`'s loop for every row count up to the ceiling. Reported by an automated reviewer.
- Correct `rank_one_pinning_cost`, which both overstated and understated the work a pinning check performs. It omitted the `2·indices²` multiplications of the conclusion's minors, so a shape could clear `MAX_PINNING_WORK` and then exceed it — at `(17, 4, 124)` the other terms sum to 16,767,066 and the complete check reaches 16,797,818. Its row-action term was also proportional to `cols`, which reported no work at all for a `cols = 0` certificate although the expected value is still computed once per index and row: `(128, 0, 128)` was charged 256 multiplications and performed 65,792. The row action is now the exact `2·indices·rows·(cols+1)`, the minors are counted, and the figure is documented as an upper bound whose only loose term is the swap, because the pairs it skips depend on the negation map rather than the shape. The first defect was reported by an automated reviewer; the second came out of checking it.
- Decide the pinning swap condition over unordered pairs. `RankOnePinning::check` visited every ordered index pair and every ordered column pair, but the mixed product at `(i, j, x, y)` and the one at `(j, i, y, x)` are the same sum with the two factors of each term written the other way round, so the equality the criterion asks for at `(i, j, x, y)` is the one it asks for at `(j, i, x, y)` and at `(i, j, y, x)`, and at `x = y` it is trivial. Each real equality was checked `4·cols/(cols−1)` times over, on the condition that dominates the whole check: measured 4.0× to 5.2× faster over five shapes and three moduli. An index pair is skipped only when **both** orientations are exempt, because the negation map carries no law and need not be an involution. The swap term of `rank_one_pinning_cost` falls from `4·indices²·cols²·rows` to `rows·indices·(indices−1)·cols·(cols−1)`, so shapes the old figure refused against `MAX_PINNING_WORK` are now accepted: `(17, 4, 124)` was charged 16,797,818 and performs 3,180,138. [Contracts](docs/API.md#factor-free-modular-algebra-in-alpha6)
- Register the nine contracts' mathematical sources in `verification/profile_sources.json` instead of the core theorem map. A `sources` row of `verification/theorem_map.json` requires a `bindings` row, `bindings` are one-to-one with the core contracts these deliberately are not, and `docs/BUILD_PLAN.md` states that an unbound row gives no coverage; the P24 rehearsal enforces it by regenerating the registry and comparing bytes. `check_profile_anchors` now requires every anchor of a profile evidence record to resolve against the new registry inside each `b0*_reference.py --check` replay, and six controls in `verification/test_evidence.py` keep the two registries disjoint and every registered row cited. The core theorem map returns to its reviewed bytes, which also reverses an unnoticed re-encoding of 232 inherited rows.
- Move the `math-kzoacn` attribution from the root `NOTICE` to `profiles/integer-lattice/NOTICE`, the package that carries the derived material and ships its notice inside its archive. The root file is the bounded core's, the production scope freezes its exact bytes and `docs/PROVENANCE.md` states it is retained byte-for-byte; `companions/python-sdk/NOTICE` follows it, because the wheel replay compares the two byte-for-byte.
- Re-measure the twenty-three `lattice_benchmark` cases after the four corrections, and withdraw the page's claim that alpha.6 adds no library code. All twenty-three rows came back 7 to 21 per cent faster than the previous revision, mostly about 15, although three of them now do strictly more work — and those three fell the least, by 8 to 9 per cent, which is the only reading the comparison supports. [Timings](docs/PERFORMANCE.md#factor-free-modular-algebra)
- Correct the recorded build and qualification counts, which had drifted from the measured values across several commits. [Build and test](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/INTEGRATED-BUILD.md#test-all-twelve-rust-packages)

## 2.0.0-alpha.5 · Crate documentation

- Give each of the twelve packages a versioned registry page with an exact dependency, a tested Rust example and direct API links. See the [core page](https://crates.io/crates/riemann-encabulator-2/2.0.0-alpha.6) and [package table](docs/API.md#rust-packages-and-entry-points).
- Check the README selected by each Cargo manifest against the packaged bytes. Run its program as a separate consumer before publication.
- Separate library benchmarks from repository experiments and preserve the original source revisions for earlier measurements.
- Keep the alpha.4 mathematical implementations, Rust signatures and minimum Rust version.

## 2.0.0-alpha.4 - Research methods and independent replay (2026-12-16)

- Add [four Rust entry points](docs/API.md#native-research-apis-in-alpha6) within the existing twelve crates. Use caller-owned buffers for signed Möbius cells, metered rationals for index-dependent ratios and checked `i128` for saved-law screening with Hankel fallback. The root crate and memory snapshot format stay unchanged.
- Add `optimum_policy()` and `optimum-policy` in the native and WASI verifier interfaces. Refresh the verifier and launcher identities while retaining all nine prior goals, proofs and work counts. The default policy still excludes the filter rules.
- Run the 107-case ratio bank against isolated Cargo consumers in debug and release. Predict 48 terms per case from a 32-term prefix and reject any mismatch.

- Add a [solver guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/f6e04aaf2274a5f5327752594462f57672f61c5b/docs/RECURRENCE_SOLVERS.md) with [matched timing tables](docs/PERFORMANCE.md#recurrence-solvers-on-matched-inputs), inputs, audit scripts and counterexamples. The research job rechecks the records without a speed threshold.
- Refresh the twelve Rust entry points and add executable examples to the ten profile and mathematical library guides. Run them against the staged crates. Check packaged links before host builds.
- Add [screened recurrence search](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/dc1c65393cf2e6f25d27aaace2162cd1d4782001/docs/RESEARCH_METHODS.md#screened-recurrence-search) for the accumulation research worker. Skip nonminimal saved laws, retry mathematical misses with full native Hankel search, and replay all 50 archived models in the finite research job.
- Recover rational weights across tied filter constraints, try both orientations with optional LP discovery, and export accepted analysis results to portable proof-v1.
- Recover nonflat dual witnesses. Add an opt-in interval rule with rational contact lower bounds and Bernstein positivity. The 63 arithmetic cases yielded 40 exact values and 23 strict intervals. The default policy remains at 28 rules. Refresh source and registry pins for the new verifier.
- Support finite-state weights and streamed dense tables in the Python and Node ordered-word checks. Replay three different million-word examples, including arbitrary signed weights with a caller-supplied file.
- Prove the slot, state and dense identities in Lean. Cover flat cancellation, rational contacts, singular Toeplitz lower bounds and interval certificates for finite filters.
- Replay the numerical panel against installed consumers in CI and handle the system Bash on macOS.
- Retry extreme numerical scales with a common power of two and replay against the original matrix. Reuse parsed rationals and speed up exact integer streams without changing work charges.
- Share one signed Möbius sieve across ratios and keep prefix sums only at cell endpoints. Reuse validated coefficients during independent filter replay and repeated signed weights during Node stream replay.
- Align oversized native and WASI indices. Allow wide computed word coordinates and check large grouped unit totals by slot summation. Preserve the L1 proof when exporting large contact certificates.
- Bind the generation and consumer reports for all 63 arithmetic matrices to staged release evidence. Reuse the SDK batch worker during replay.
- Retain all twelve Rust packages and the existing core contract set. See [research methods](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/f6e04aaf2274a5f5327752594462f57672f61c5b/docs/RESEARCH_METHODS.md) for the new host interfaces, their finite scope and the opt-in proof extension.
- Require the manual integration receipt for the exact staged packages before registry upload and before tagging. Reconcile workflow attempts, artifact digests, case coverage and candidate identities with the [release checklist](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ALPHA4_RELEASE_CHECKLIST.md).
- [Published all twelve crates](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49690945892/attempts/1) from [`b2b979a`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/b2b979a2404fc66a3c281906887bddf491bec16a). See the [tag and package checksums](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.4) and [upgrade guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/f6e04aaf2274a5f5327752594462f57672f61c5b/docs/RELEASE_STATUS.md#upgrading-a-rust-application).

## 2.0.0-alpha.3 - Proof verifier dependency update

- Update the verifier's exact `serde_json` pin from `1.0.145` to `1.0.157`; the lockfile replaces `ryu` with `zmij` ([PR #29](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/29)). The change addresses the three reported RustSec advisories in the previous verifier lockfile.
- Synchronize all twelve Rust packages at `2.0.0-alpha.3`, retaining package names and public imports. Rebuild consumers that pin `verifierSourceSha256`; the dependency and source-identity digest changes. No mathematical claim is widened.
- [Published all twelve crates](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49441175481) from [the alpha.3 tag](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.3).

## 2.0.0-alpha.2 - Analytical checks and reusable recurrence laws

To reproduce the twelve Rust packages at `2.0.0-alpha.2`, use the [tagged source](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/v2.0.0-alpha.2). The eight existing imports stay the same. The [migration guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/f6e04aaf2274a5f5327752594462f57672f61c5b/docs/RELEASE_STATUS.md#moving-from-alpha1-to-alpha2) covers the two commands and the separately versioned SDK. [Alpha.2 was published on December 13, 2026](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.2), with twelve reviewed package checksums.

### Rust libraries and commands

- Add the dependency-free `riemann-encabulator-2-analytic-core` crate. Its `analytic_core` library and `analytic-core` command decide finite signed-comb feasibility, compute the minimum rank compatible with aggregate data and check two scalar inequalities.
- Add three [mathematical companions](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/f6e04aaf2274a5f5327752594462f57672f61c5b/docs/MATHEMATICAL_COMPANIONS.md). `riemann-encabulator-2-discovery` reduces linear models to their observable coordinates. `riemann-encabulator-2-theorems` proposes integer recurrences and verifies them against a supplied model. `riemann-encabulator-2-accumulation` lets an application save, recheck and reuse those laws. Each library uses checked `i128` arithmetic and has no external dependencies.
- Fuse bounded Gram accumulations while preserving checked intermediates, shape errors and elimination order. Compare [alpha.1 and alpha.2 on the same inputs](docs/PERFORMANCE.md#alpha1-and-alpha2-on-the-same-inputs).
- Move the proof verifier to the Serde 1.0.230 family. The installed command remains `encabulator-proof-verifier`.

### Analysis and proof tools

- Replay 19 analytical request types, including exact hidden-rank optima, interval inertia, delayed Laplace jets and bounded arithmetic-source energies. Replay proof graphs with typed edges, source checks, inherited assumptions and verified reuse. Inspect individual claims and dependencies with `proof_graph.py scope`.
- Decide supported finite Fourier gaps and report degree obstructions and finite prime-window coverage. Accept optional factor spans and eigenvalue multiplicities.
- Certify interval matrices using positive diagonal weights or an exhaustive sign test. Reconstruct the canonical Weil matrix at aperture 49/4, tighten its spectral bracket and export a separately checkable weighted rational certificate.
- Extend the literal ramp to 125. Add robust Laplace primal and dual witnesses, adaptive coefficient search and a spectral fallback that preserves the target.
- Reduce proportional columns in linear programs and lift certificates to the original coordinates. Add bounded rational-square suggestions and counterexample-guided coefficient selection for polynomial system decomposition. Retain the full proof-v1 checks.
- Add optional scored refinement, dyadic Laplace search and modular spectral proposals. Compare ordered motifs and measure the direct and quotient contributions separately.
- Isolate repeated WebAssembly verifier calls on Node.js 22 to prevent the host from crashing during batch replay. Compare all 88 Zeta-23 receipts against native Rust and check both missing and oversized input errors.

### Examples and release checks

- Update current documentation links and source-installation commands to the integrated `main`, retaining pinned research and release evidence. Add an alpha.2 checklist alongside the historical 1.x record. Keep legacy verification tests on their exact inherited scope and provide temporary proof fixtures for ordinary test discovery; add both paths to CI without changing the validators or publication gates.
- Add a [two-run Rust example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/f6e04aaf2274a5f5327752594462f57672f61c5b/docs/MATHEMATICAL_COMPANIONS.md#build-your-own-rust-application) that saves a doubling rule to disk, reloads it and proves a recurrence for the sum of two exponential sequences. The replay rejects a truncated snapshot.
- Reproduce the generation-seven to generation-eight transfer and refit the resulting pattern on a held-out problem. Separately, verify all 50 supplied reference laws and reject 50 changed laws. [Discovery versus replay](docs/PERFORMANCE.md#discovery-versus-replay)

- Show how [Zeta-23](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ZETA23_CASE_STUDY.md) used the Node planner and independent goals to test 88 exact rational linear programs. The new offline regression compares the research goals and proof bytes and adds native Rust replay of the finite certificates. The spectral arguments remain separate paper proofs.
- Record 11 checked general Lean statements for the analytical and optimization work in the [integrated build](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/f6e04aaf2274a5f5327752594462f57672f61c5b/INTEGRATED-BUILD.md).
- Exercise both installed commands and an external Rust consumer. Add a [local archive audit and three-host rehearsal](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/f6e04aaf2274a5f5327752594462f57672f61c5b/docs/RUST_CRATE_PREPARATION.md) for all twelve crates and update the manual publisher to check the hosted rehearsal.

## 2.0.0-alpha.1 - Finite core preview

- Give the successor its own crates.io package names under `riemann-encabulator-2`. Keep the Rust library imports, `encabulator-proof-verifier` executable and proof formats compatible. [Package names and imports](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/f6e04aaf2274a5f5327752594462f57672f61c5b/docs/RELEASE_STATUS.md#rust-packages)
- Add checked i128 rational arithmetic, an explicit fixed-capacity 2,048-bit determinant,
  and caller-owned workspaces.
- Construct and check Gram witnesses, completions, finite transfer budgets, centered
  projections, and normalized repeated-node interpolation.
- Construct and verify exact rank certificates, complete nullspaces, left-kernel obstructions,
  canonical symmetric responses, and Schur witnesses.
- Add six optional Rust profiles, including compact integer-lattice transformation logs and source-specific validated-real adapters. [Profile guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/f6e04aaf2274a5f5327752594462f57672f61c5b/docs/OPTIONAL_PROFILE_PACKAGES.md)
- Add portable proof construction, independently supplied goals, offline Rust and WebAssembly verification, and an installable Python SDK. Conditional spectral receipts identify the assumptions used by the conclusion. [End-to-end guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/f6e04aaf2274a5f5327752594462f57672f61c5b/docs/END_TO_END.md)
- Record source audits from `zeta-23-lean`, kernel-replayed proof instances and soundness theorems for all 13 closed terminal cases. The registry identifies the scope of each result. [Lean evidence](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/LEAN_CHECKS.md)

## 1.0.0-rc.1 — Release candidate preparation

- Freeze the 14 core files, six examples, eight integration-test targets, fixtures, mathematical arguments and source/API/control registries: 63 contracts, 279 mapped reference cases, 65 negative-control records and 31 pinned source records.
- Add exact host/profile replay records, adversarial evidence controls, archive-level review, compiler-derived API inspection, external package consumer and clean technical reproduction. These procedures require actual exact-candidate CI results.
- Introduce a task-oriented user guide, cookbook, public declaration index, updated research bibliography and pinned Lean proof navigation. Add checked documentation recipes and an explicit consumer package inventory.
- Separate current consumer documentation from historical development and qualification records. No mathematical implementation or dependency change.
- Independent review and publication authorization remain outstanding.
- Final 1.0 usability polish: align the local and Git acquisition routes with a documentation-complete historical baseline, extend existing executable recipes with caller storage and overflow examples, clarify certificate and secret-processing boundaries, and add offline onboarding regression controls. Mathematical source, API inventory and version unchanged; qualification of the resulting candidate remains separate.

## 0.9.0 — Performance and usability preparation

- Add the 161-entry source-authored API census and reviewed-byte binding, ordinary examples, crate doctest, and ten supplementary benchmark workloads with exact reference answers.
- Add current-run contract and global-gate review inventories. Measurements and job context do not grant independent admission.

## 0.7.0 — Finite trees

- Add static rooted binary topology validation, finite scalar recurrence and cover/high-path predicates over Rational costs with caller-owned workspaces.

## 0.6.0 — Block matrices and Schur identities

- Add compatible block assembly, extraction and checking of supplied exact response/complement equations, including rank-deficient cases. No solver or canonical response generation.

## 0.5.0 — Polynomials and coordinates

- Add exact coefficient arithmetic, evaluation, differentiation, distinct-node interpolation, supplied derivative constraints and induced coefficient-space metric.

## 0.4.0 — Rational certificates

- Add exact rational shifted-factor and nonpositive-witness checkers for strict positive definiteness; retain error and inconclusive distinctions.

## 0.3.0 — Extended finite algebra

- Add rational dot products, borrowed matrix/transpose views, caller-buffer matrix products, quadratic forms, weighted Gram identities and finite signed energy expansion.

## 0.2.0 — Rational and interval foundation

- Add reduced bounded fractions, exact ordering, closed rational intervals and explicit domain/overflow checks. Add the REKG-Lite structural traceability and reviewed reference/control framework.

## 0.1.0 — Bootstrap

- Add checked integer arithmetic, borrowed matrices, finite weighted Gram/energy operations and exact-data strict-positive-definiteness certificates.

The [historical changelog](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/CHANGELOG.md) preserves the incremental record from the original repository.
