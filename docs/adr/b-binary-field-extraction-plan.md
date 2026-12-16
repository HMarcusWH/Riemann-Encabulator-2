# B-series proposal: factor-free modular algebra from the binary-field DLP preprint

[Design decisions](README.md) · [Extraction map](../RESEARCH_EXTRACTION_MAP.md) · [Architecture](../ARCHITECTURE.md) · [Theorems](../../THEOREMS.md)

Status: **proposal**. No contract is implemented. This record states what to
extract from the binary-field discrete-logarithm preprint, where each piece
binds in the bounded core, and which machinery entries each one requires.
The identifier series `B01`–`B04` is proposed, not assigned.

## Source

| Field | Value |
| --- | --- |
| Paper | *A deterministic polynomial-time algorithm for discrete logarithms in binary fields*, Kaiyi Zhang, preprint v1.3, 16 December 2026 |
| Repository | `HMarcusWH/math-kzoacn` (fork of `kzoacn/math`) |
| Commit | `2497f9b3a12b89fcedf0568245486fd770fc0ed3` |
| Paper licence | CC BY 4.0 |
| Code and Lean licence | MIT, © 2026 Kaiyi Zhang |
| Review status | **Awaiting peer review; the paper states it is primarily AI-generated** |

MIT permits incorporation into this Apache-2.0 repository provided the notice
is retained. Record it in [`NOTICE`](../../NOTICE) before any source lands.

The review status is itself a contract obligation. Every binding below must
carry a `rationale` in [`theorem_map.json`](../../verification/theorem_map.json)
stating that mathematical authority rests on an unreviewed preprint, and that
the Lean declaration — not the paper prose — is the anchor. This repository
already separates mathematical authority from implementation correctness and
independent qualification; this source exercises that separation hard.

## Verdict on the four-part proposal

The governing instinct is right: **take the algebraic engines, leave the
characteristic-2 elliptic curve front end.** The named target crates all exist,
and the exclusion of the $(2,2)$-quadric embedding and Artin–Schreier
arithmetic is correct — the core has no finite-field arithmetic of any kind,
so that front end would be a new subsystem, not an extraction.

Four corrections follow from reading the source against this checkout.

### 1. The target is right; the stated mechanism is backwards

The proposal describes replacing modular solving "with Gaussian/Hermite
reduction". The core already *has* Hermite and Smith reduction:
`construct_hermite`, `construct_smith`, `verify_hermite` in
[`profiles/integer-lattice/src/construct.rs`](../../profiles/integer-lattice/src/construct.rs).

The actual gain is the opposite. `profiles/integer-lattice/src/modular.rs:1`
opens with

```rust
use crate::{gcd, require_modulus, IntegerMatrix, LatticeError, VerifiedSmith};
```

and `ModularSolve` is documented as "Outcome of solving congruences in the
verified Smith coordinates." Modular solving in this checkout **requires a
Smith normal form certificate first**. §6.1 needs no normal form at all: it
maintains a solution-module basis incrementally, one row at a time, with
unimodular $2\times2$ column operations from the extended Euclidean algorithm.
The upgrade is *elimination of the normal-form prerequisite*, not a new
reduction.

Second, `verify_modular_obstruction` currently demands a `divisor` as **input**
(`modulus % divisor != 0` → reject). §6.1's generator selection *produces* such
splittings, from `gcd(m, b^⌈log₂L⌉)`, without being handed a factor. So the
paper upgrades both the solve path and the obstruction path, and closes a real
gap: today a caller must already know a nonunit factor to state an obstruction.

### 2. Rank-one pinning is aimed at the wrong module

`gram_witness` and `gram` are signed-integer inertia and positivity over
$\mathbb{Z}$ — `BlockInertia`, `Margin`, `verify_positive_factor`,
`verify_nonpositive_witness`. `schur_classify` is Schur complements and germs.
The paper's §5 pinning has no positivity, no inertia and no Schur complement in
it. Proposition 5.1 is **annihilator arithmetic**: lift to $\widehat{R}$, use
that the weighted pairing of two error terms vanishes because the errors are
multiples of $L$, and conclude from "the annihilator of $L$ in this ring is
exactly $L\widehat{R}$" that $d_a d'_{a'} = d_{a'} d'_a$.

Grafting that into `gram_witness` is a category error. What transfers is the
*shape* of `RankOneWitness`, not the module. Its correct home is beside
primitive 1 in `integer-lattice`, because it is precisely the soundness
certificate for primitive 1's output: §5.8 is what proves the projected
solution module is **free cyclic of rank one**, which is what entitles the
caller to treat one extracted generator as *the* answer up to a unit.

`analytic-core` and `discovery` are not involved. Neither is the diagonal
tangent weight $W$ a reuse of `gram::weighted_inner_product`: that is
`&[i64]` over $\mathbb{Z}$, and this pairing lives in $\mathbb{Z}/L^2\mathbb{Z}$.

### 3. The named condenser is randomized and does not fit

"Affine-line signed sums" is §13.3. Lemma 13.3 bounds
$\mathbb{E}[r - \dim PV] \le 10ar(r/N_0)^{1/(a-1)}$ and Corollary 13.4 gives a
**random** matrix succeeding with probability $1 - O(q^{-6})$, consuming
$\mathrm{poly}(l)$ random bits. The core is `no_std`, `forbid(unsafe_code)`,
deterministic, and has no RNG. An expectation bound is not a certificate.

The deterministic condenser is §20.1 and §20.3, and it is better:

* **§20.1, folded Wronskian.** $V_{ij} = \theta^{ij}$ in blocks $V_l$ of $2h$
  rows. Lemma 20.2: if $T$ has order $c$ and rank $r \le h$, **some**
  $V_l T V_l^{\mathsf T}$ has rank at least $r/2$. A guaranteed floor on a
  two-sided compression, with the loss bounded by a determinant degree
  argument — not a tail probability.
* **§20.3, the lift that makes it matrix-free.** Using
  $ij = \binom{i+j}{2} - \binom{i}{2} - \binom{j}{2}$,
  $V_{ij} = \theta^{\binom{i+j}{2}}\cdot\theta^{-\binom{i}{2}}\cdot\theta^{-\binom{j}{2}}$,
  so $V$ factors as *diagonal · Hankel · diagonal*. That admits quasi-linear
  multiplication by convolution **over every auxiliary residue ring, with no
  order condition and without invertibility of the lifted coefficients**. The
  paper calls this particular lift essential, and it is: it is what turns the
  condenser from a dense $O(q^3)$ object into a structured operator.

Also, `src/hankel.rs` is not an approximant-basis module. It is
`check_hankel_decomposition` with `ProductCutoffs`, `ProductKernelLedger` and
`CompensatedPolynomialEnergy` — product kernels and polynomial alias energy.
"Block Hankel approximant bases" would be substantially new code, not an
extension of it. The honest reuse is `structured_minors::diagonal_cauchy_binet`
for the minor expansion.

### 4. Valuation interpolation ports only as a skeleton

The target crates are right, but the port must be split. §2's interpolation
runs over $J = \mathbb{F}_{q^d}$: it solves a linear system over that field,
then reads multiplicities of $A$ and $D$ at the Frobenius orbit factors
$f_i = 1+\beta_i Y$ and $g_i = 1+\beta_i^s T$. **There is no finite-field
arithmetic anywhere in this checkout.** The field layer cannot be extracted
without building $\mathbb{F}_{2^n}$ first, which is the excluded front end.

What does port is the integer and valuation skeleton, which is field-agnostic:

* multiplicity vectors $(\nu_i)$, $(\mu_i)$ at prescribed factors as
  **valuation coordinates**;
* the anti-carry shift $H = \sum_i (s\,u_i + v_i)q^i$ with
  $u_i = (c_{\text{hi}} - \nu_i) \bmod s$, $v_i = (c_{\text{lo}} + \mu_i + 1) \bmod s$;
* the exact second pass: digits $a_i = \nu_i - 1$, $b_i = s - \mu_i$, the
  canonical-range rejection $0 \le a_i < s_{\text{hi}}$, $0 \le b_i < s_{\text{lo}}$,
  and the saturation checks $\sum \nu_i = \deg D$, $\sum \mu_i = \deg A$
  ("the second pair has extra factors");
* recovery up to an unknown common nonzero multiplier, with the final
  all-samples verification that makes the result a certificate.

Note also that `profiles/multivariate/src/residue.rs` already has
`verify_root_multiplicities` and `MultiplicityBound` — but keyed to
`PrimePower`. That is the *same factor-knowledge assumption* primitive 1
removes from `integer-lattice`. The two halves of this extraction tell one
story: **the core currently assumes the modulus is factored, in both the
lattice and the multivariate profile, and this source removes that assumption.**

### Out of scope in the proposal's claims

The "concrete gains" name `zeta-23-lean`, `norrell-stabilizer-rank` and
`PermanssonLean`. Only `Riemann-Encabulator-2` and `math-kzoacn` are in this
session's scope. Those are downstream speculation and should not appear in a
contract rationale.

## What to extract

Ranked by return and ordered by dependency. Lean anchors are at commit
`2497f9b3a12b89fcedf0568245486fd770fc0ed3`.

### Tier 1 — B01: composite-modulus solution-module elimination

The one to do first. Smallest, most general, strongest anchor, and it unblocks
B02.

| | |
| --- | --- |
| Paper | §6.1, first half |
| Reference | `experiments/binary-dlog/reference/kernel.py` (blob `5298c666…`), class `Kernel` |
| Lean anchor | `BinaryLog.Linear.kernel_iff` in `lean/binary-dlog/formal/BinaryLog/LinearKernel.lean` (blob `99e46804…`) |
| Target | `profiles/integer-lattice/src/` — new module beside `modular.rs` |
| Relation | `DIRECT` |

The anchor is exact and unusually strong:

```lean
theorem kernel_iff [NeZero m] (R : J → Vec m I)
    (hr : ∀ j, j ∈ rows) (hc : ∀ i, i ∈ cols) (x : Vec m I) :
    x ∈ space (kernel R cols rows) ↔ ∀ j, R j ⬝ᵥ x = 0
```

Over `ZMod m` with **only `[NeZero m]`** — no primality, no factorization, no
normal form. Soundness *and* completeness of the maintained span against the
row kernel, machine-checked. `PivotSpec.sound`, `PivotSpec.image` and
`PivotSpec.complete` in the same file carry the per-row update.

Proposed API, in the established idiom:

```rust
pub fn module_elimination_workspace_size(cols: usize) -> Result<usize, LatticeError>;
pub struct SolutionModule<'a> { /* borrows caller scratch */ }
pub fn push_row(&mut self, row: &[i128]) -> Result<u128, LatticeError>;   // returns the drop index
pub fn check_row(&self, row: &[i128]) -> Result<bool, LatticeError>;      // independent verification
```

Representation note: `kernel.py` is sparse (dicts). A `no_std`, no-alloc port
must be dense over caller scratch of $c^2$ residues, or take a caller-provided
sparse arena. Dense is the right first cut — it matches `IntegerMatrix` and
keeps the workspace preflight honest. State the $O(c^2)$ storage and the
per-row $O(c^2)$ residue operations in `resources`.

### Tier 1 — B02: unit-ideal generator extraction and CRT recombination

The modulus-splitting engine. Same module as B01; it consumes B01's output.

| | |
| --- | --- |
| Paper | §6.1, second half |
| Reference | `Kernel.primitive` in `kernel.py` |
| Lean anchor | `BinaryHermite.Primitive.input_certificate`, `triple_primitive` in `formal/BinaryHermite/Primitive.lean` (blob `32d031a6…`) |
| Target | same module as B01 |
| Relation | `DIRECT` |

Start at $m = L$; for a projected entry $b$ take
$m' = \gcd(m, b^{\lceil \log_2 L\rceil} \bmod m)$, which retains in $m'$ exactly
the full prime-power factors of $m$ at primes dividing $b$. On $m/m'$ the entry
is a unit, so that column generates there. Save it on that modulus, continue
with $m = m'$, recombine by CRT on the coprime moduli. Terminates because no
prime of $L$ divides every entry of every projected column. **No primality test
and no factorization.**

This is the piece that makes `verify_modular_obstruction` self-sufficient: it
manufactures the `divisor` that function currently requires as input. Wire it
so the obstruction path can be driven end to end from an unfactored modulus.

### Tier 2 — B03: rank-one pinning certificate modulo $L^2$

The soundness witness for B01/B02. Depends on both.

| | |
| --- | --- |
| Paper | §5.1, §5.7, §5.8 |
| Lean anchor | `formal/BinaryCircle/Projected.lean`, `PlaneUnits.lean` (resolve exact declaration during implementation) |
| Target | `profiles/integer-lattice/src/` |
| Relation | `ADAPTED` — bridge obligation required |

The checkable content, stripped of the curve: given a pairing $W$, a vector
$\Psi$ and rows $M_r$ over $\mathbb{Z}/L^2\mathbb{Z}$ with

$$\Psi^{\mathsf T} W \Psi = L\cdot u \quad (u \text{ a unit}), \qquad M_r^{\mathsf T} W \Psi = 0,$$

every solution's projection is a unit multiple of one generator. The verifier
checks the two identities and the unit condition on $u$; the conclusion is that
the projected module is free cyclic of rank one.

Bridge obligation to state explicitly: the paper derives the hypotheses from
tangent planes on a quadric and the incidence identity of §5.2–5.6. A caller
supplying $W$, $\Psi$, $M_r$ directly is asserting those hypotheses, not
proving them. The contract must say the checker verifies the *identities*, and
that their geometric provenance is the caller's premise — exactly the pattern
already used for `check_inherited_first_jet`.

This is what tightens obstruction certificates: pinning at $L^2$ stops a valid
obstruction from leaking into a spurious nullspace, so the resulting
hidden-rank evidence is smaller and sharper.

### Tier 3 — B04: folded-Wronskian two-sided condenser

Largest and most speculative. Independent of B01–B03; schedule last.

| | |
| --- | --- |
| Paper | §20.1 (Lemma 20.2), §20.3 (the binomial lift) |
| Lean anchor | `Adaptive.Condenser.folded_det` in `lean/binary-dlog/extra/Condenser.lean` (blob `952155f5…`) |
| Target | `finite-combinatorics`, with `structured_minors` for the minor expansion |
| Relation | `ADAPTED` |

`folded_det` is machine-checked:

```lean
theorem folded_det (θ : F) (f : Fin r → F[X]) (d : Fin r → ℕ) (g : Fin r → F[X])
    (factor : ∀ j, f j = X^(d j)*g j) (hg : ∀ j, eval 0 (g j) = 1)
    (inj : Function.Injective fun j => θ^(d j)) :
    (folded θ f).det ≠ 0
```

Two separable deliverables, and they should be separate contracts:

1. **The structured lift** (§20.3). Pure algebraic identity: $V$ as
   diagonal · Hankel · diagonal via $\binom{i+j}{2}-\binom{i}{2}-\binom{j}{2}$,
   valid over any residue ring, no order condition, no invertibility. Small,
   exactly checkable, and useful on its own. **Do this one first and alone.**
2. **The rank floor** (§20.1). The $r/2$ two-sided guarantee. Needs the
   multiplicity bound of §18.4, which pulls in the §17–19 adaptive machinery.

A third fragment is worth noting even though it is not a condenser: §20.1's
deterministic $\theta$ search maintains an element of known order in every
remaining residue field of $\mathbb{Z}/D$, splitting the modulus whenever a
difference from one is a nonzero nonunit, and the paper notes it "does not
factor the working modulus". It pairs naturally with B02 and may be the
cheaper way to deliver value from §20 than the full rank floor.

### Excluded

| Excluded | Why |
| --- | --- |
| Characteristic-2 elliptic curve front end, $(2,2)$-quadric, Artin–Schreier (§3, §4, §27) | No finite-field arithmetic in the core; this is a new subsystem, not an extraction. Confirms the proposal's own exclusion. |
| §13.3–13.4 randomized signed sums | Expectation bounds and $O(q^{-6})$ failure probability; needs an RNG. Incompatible with a deterministic `no_std` certificate core. |
| §2 field layer (the two interpolations themselves) | Requires $\mathbb{F}_{q^d}$. Only the valuation/digit skeleton ports; see B04 note below. |
| §17–19 adaptive Krylov scheduling | Exists to reach the $n^{9.662}$ exponent. Heavy, tightly coupled to the paper's bookkeeping, little general-purpose value. |
| §28 opaque-label query lower bound | A lower bound, not an operation. |

The §2 valuation skeleton (proposal item 4) is **deferred, not rejected**. It is
coherent and deterministic, but with no field layer its only consumer would be
`multivariate`'s prime-power multiplicity path, and it should not be built
before B01–B02 have removed the factorization assumption underneath it.
Revisit after B02 lands.

## How each contract integrates into the machinery

Dropping a `.rs` file in `src/` is not integration. Each contract above needs
all of the following, derived from
[`module_contracts.json`](../../verification/module_contracts.json),
[`api_inventory.json`](../../verification/api_inventory.json) and
[CONTRIBUTING](../../CONTRIBUTING.md#change-a-mathematical-contract).

1. **Spec fragment.** Statement, input domain, arithmetic and storage limits,
   error behaviour, in `verification/soundness/`, addressed by a
   `spec_locator` of the form `module / CONTRACT-ID`.
2. **Contract entry** in `module_contracts.json`: `id`, `module_id`, `claim`,
   `domain`, `errors`, `representation`, `resources`, `mutation`,
   `required_gates`, `rust_symbol`, `spec_path`, `release_scope`, `state`.
   New `module_id`s join the current 77.
3. **Python reference** at `verification/<name>_reference.py`. Non-negotiable:
   every contract in this repository is cross-checked against an independent
   Python implementation. `kernel.py` is *not* that reference — it is the
   upstream source. The reference must be written against the spec, or the
   cross-check is circular.
4. **Fixtures** in `tests/fixtures/` or `tests/data/`, with each
   `reference_case` listing `id`, `expected`, `fixture_paths`,
   `reference_path`, `rust_test_name`, `rust_test_path`.
5. **Rust tests** at the declared `rust_test_path`, named as declared.
6. **Negative controls** in `verification/counterexamples.json` — gate
   `RUST-NEGATIVE-CONTROLS` requires rejection cases, and for B01/B02 that
   means composite moduli where a naive unit-pivot shortcut is wrong.
7. **API inventory** ([`api_inventory.json`](../../verification/api_inventory.json)):
   file entry with `blob_sha1` + `module_id`, and one `items` entry per public
   symbol with `contract_id`, `kind`, `path`, `symbol`. See the note on
   `check_api.py` below — the inventory entry is still required, but the bare
   script is not the gate that checks it on this tree.
8. **Theorem map**: a `bindings` entry with `relation`
   (`DIRECT`/`ADAPTED`/`SUPPORT`), `anchors`, `bridge_obligations` and
   `rationale`; plus a `sources` entry carrying `repo`, `commit`, `path`,
   `blob_sha1`, `declaration`, `locator`, `kind`. The SHAs above are ready to
   paste. `kind` must be one of `lean_declaration`, `paper` or
   `research_record`; for the latter two, `declaration` must be `null`. So the
   preprint itself registers as `kind: paper` and each Lean anchor as
   `kind: lean_declaration`.

   The data model already accommodates a second upstream: the live file holds
   232 sources across **two** repositories (`zeta-23-lean` and
   `Riemann-Encabulator-2`) and **fourteen** distinct commits. Adding
   `math-kzoacn` is therefore a data addition, not a schema change. But see the
   `SOURCE_PIN` decision below.
9. **Scope fragment** in `verification/scope_fragments/`, following
   `s01-metric-residual-iteration.json`: `package_id`, `algorithm_ids`,
   `prerequisites`, `package_additions`, `protected_paths` with
   `old_blob`/`new_blob` and a per-path `rationale`. B01 is a prerequisite of
   B02 and B03; declare that here.
10. **Documentation and reachability.** `docs/API.md`, `docs/SPEC.md`,
    `CAPABILITIES.md`, `THEOREMS.md`, this ADR, and a row in
    `RESEARCH_EXTRACTION_MAP.md`. Every page must be reachable from the README
    — `check_markdown_links.py` enforces it. **This file must be linked from
    [`docs/adr/README.md`](README.md) or the link check fails.**

Profile crates add: `CRATE.md` install pin and example, the external profile
consumer (`docs/OPTIONAL_PROFILE_PACKAGES.md`), and
`release-packages-alpha5.json` if it ships.

### Gate commands

The Rust core is green on this checkout — 377 tests, 0 failures, toolchain
1.85.1.

```bash
cargo +1.85.1 fmt --all -- --check
```

```bash
cargo +1.85.1 clippy --offline --locked --all-targets -- -D warnings
```

```bash
cargo +1.85.1 test --offline --locked --all-targets
```

```bash
cargo +1.85.1 test --manifest-path profiles/integer-lattice/Cargo.toml --locked --offline --all-targets
```

These verification gates pass on this checkout and must stay green:

```bash
python3 -B verification/check_markdown_links.py
```

```bash
python3 -B verification/check_policy.py links
```

```bash
python3 -B verification/test_docs.py && python3 -B verification/test_markdown_links.py && python3 -B verification/test_lean_registry.py
```

### Do not gate on the legacy-replay tooling

Verified on a clean worktree at `0887421`, before any change in this proposal:

| Command | State on a clean tree | Why |
| --- | --- | --- |
| `verification/check_api.py` | **fails** | Rejects `pub(crate) fn` and `impl From<…>` forms present in current `src/`. The reported file varies per run — it is a set-iteration artefact, so the failure is broad, not one symbol. |
| `verification/check_docs.py` | **fails** | `unexpected guide inventory`: the hardcoded `GUIDE_PATHS` no longer matches tracked `docs/guide/`. |
| `verification/check_policy.py source` / `package` | **fails** | Same stale guide inventory. |
| `verification/check_graph.py validate` | **fails** | `SOURCE_PIN`; see below. |
| `verification/qualification_inventory.py` | **fails** | Requires a clean checkout, then hits the same `SOURCE_PIN`. |

These four scripts are **historical replay tools for the predecessor
repository**, not gates on this tree. `ci.yml` has a single job,
`legacy-replay`, which checks out `HMarcusWH/Riemann-Encabulator` at
`LEGACY_COMMIT`, asserts the tree hash, and runs `check_graph.py validate`,
`check_api.py`, `check_docs.py` and `reference.py` **there**. This tree's own
gates live in the other fifteen workflows.

Do not spend B-series effort turning them green, and do not cite them as
evidence that a B-series contract is integrated. Do still write the
`api_inventory.json` and `theorem_map.json` entries — the data is consumed by
`production_review.py`, `reconcile_evidence.py` and `lean_registry.py`, which
use `check_api.validate` and `check_api.scan` rather than the bare script.

### The `SOURCE_PIN` decision

[`check_graph.py:24`](../../verification/check_graph.py) hard-codes

```python
UPSTREAM = "HMarcusWH/zeta-23-lean"
PIN = "d649f57310bb05a306d3d488ba019e4ab45b0b20"
```

and `validate_sources` requires every source to match both. The live
`theorem_map.json` already violates this at 14 commits and 2 repositories, which
is why the validator only passes against the pinned 1.x tree.

So adding `math-kzoacn` sources changes nothing that is currently green. But if
the owner intends to re-green this validator against this tree, `UPSTREAM`/`PIN`
must first become a *set* of permitted (repo, commit) pairs. That is a
qualification-infrastructure change: `reconcile_evidence.py` lists
`verification/check_graph.py` among the mandatory tracked paths. **Raise it as a
decision before phase 0, not during phase 1.**

## Sequencing

| Phase | Contents | Gate |
| --- | --- | --- |
| 0 | `NOTICE` attribution; the `SOURCE_PIN` decision; `theorem_map.json` `sources` entries for the four blobs; this ADR linked from the ADR index | Link and docs checks (done for this ADR) |
| 1 | **B01** elimination, dense over caller scratch, with `check_row` | Full core gates + profile consumer |
| 2 | **B02** generator extraction and CRT; wire into `verify_modular_obstruction` so it no longer needs a supplied factor | As phase 1, plus negative controls on composite moduli |
| 3 | **B03** rank-one pinning mod $L^2$, with its bridge obligation written before the code | As phase 2 |
| 4 | **B04.1** the §20.3 structured lift alone | As phase 1 |
| 5 | **B04.2** rank floor, and the §2 valuation skeleton — only if phases 1–4 pay off | Re-scope first |

Phases 1 and 2 are the whole value proposition and are independently
shippable. Nothing after phase 3 should start before they are qualified.

## Risks and open decisions

* **Capacity model.** The core is fixed-capacity (`i128`, `Integer2048`). §6.1
  maintains a $c\times c$ matrix of residues modulo $L$; at the paper's own
  parameters $c$ is astronomical (its README notes $n=31$ already needs
  8,796,090,932,078 columns). As a *general-purpose* engine with caller-owned
  storage this is fine — $c$ is the caller's bound — but the contract must say
  so plainly and must not imply the paper's asymptotics are reachable here.
  The paper itself disclaims practical efficiency at large sizes.
* **Modulus width.** `L` up to $2^n-1$ exceeds `u128` for the paper's $n$.
  Decide early whether B01/B02 target `u128` moduli (simple, immediately
  useful, and enough for every existing profile consumer) or `Integer2048`
  (faithful, much more work). **Recommendation: `u128` first.** The Lean
  anchor is `ZMod m` for arbitrary `m` and does not force the choice.
* **Reference independence.** See machinery item 3. The strongest temptation
  here is to transliterate `kernel.py` into both Rust and the Python reference.
  That would defeat the cross-check and should be called out in review.
* **Unreviewed source.** The paper awaits peer review and is self-described as
  primarily AI-generated. The Lean anchors are the mitigation and are why
  B01/B02 rank first: `kernel_iff` is a complete machine-checked statement,
  whereas B04's rank floor leans on prose in §18.4.
* **Pre-existing red gates.** Five verification scripts already fail on a clean
  tree (table above). None is caused by this proposal and none should block it,
  but anyone reviewing a B-series change will run into them and may mistake
  them for regressions. Worth fixing or explicitly marking legacy, independently
  of this work.
* **Naming.** The `B` prefix and `B01`–`B04` numbering are a proposal. Existing
  series are `P`, `S`, `X`, `D`, `R`, all from the Zeta-23/RHRC programme; this
  is a distinct source and arguably warrants its own letter. Owner's call.
