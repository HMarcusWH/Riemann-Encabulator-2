# B-series proposal: factor-free modular algebra from the binary-field DLP preprint

[Design decisions](README.md) · [Extraction map](../RESEARCH_EXTRACTION_MAP.md) · [Architecture](../ARCHITECTURE.md) · [Theorems](../../THEOREMS.md)

Status: **accepted, phase 1 in progress**. Revised 16 December 2026 after an
independent review of the first draft; corrections are marked inline as block
quotes so the original error stays visible alongside the fix. This record
states what to extract
from the binary-field discrete-logarithm preprint, where each piece binds in
the bounded core, and which machinery entries each one requires.

## Accepted decisions

| Decision | Resolution |
| --- | --- |
| `SOURCE_PIN` | Leave [`check_graph.py`](../../verification/check_graph.py) as legacy-replay only. Do not touch qualification infrastructure. Register `math-kzoacn` directly in [`theorem_map.json`](../../verification/theorem_map.json). **The last sentence was wrong and is reversed below** ([Phase 8](#phase-8-outcome)): the sources live in [`profile_sources.json`](../../verification/profile_sources.json). |
| Modulus width | `u128` for B01 and B02, with wide intermediate multiplication so a modulus above $2^{64}$ — up to $2^{128}-1$ — never overflows. |
| Identifier series | `B01`–`B04`, assigned. |
| Red gates | Marked legacy. See [Do not gate on the legacy-replay tooling](#do-not-gate-on-the-legacy-replay-tooling). |

## Phase 1 outcome

Shipped in `profiles/integer-lattice`: `module_elimination.rs`
(`SolutionModule`, `module_elimination_workspace_size`,
`MAX_ELIMINATION_COLUMNS`), the shared `residue_arithmetic.rs`, the public
`multiply_residues`, `verification/b01_reference.py`, three fixtures, the
replay test `profiles/integer-lattice/tests/b01_reference.rs`, and
`verification/profile_evidence/b01-integer-lattice.json`.

Three implementation decisions worth recording, all of which *reduced* scope:

1. **No unit-pivot fast path.** `kernel.py` special-cases a unit entry, clearing
   the other columns through its inverse and deleting the pivot column. That
   branch is unnecessary: scaling the pivot column by
   $\operatorname{modulus}/\gcd(r,\operatorname{modulus})$ already yields the
   zero column exactly when $r$ is a unit. One code path instead of two, and
   — more importantly — it **shortens the bridge obligation**, since the
   divergence from the Lean construction reduces to "a column scaled to zero is
   retained rather than removed from the list".
2. **`check_row_soundness` needs no workspace.** Pairing a row with one column
   at a time avoids materialising $w = \text{row}\cdot B$, so the check is
   `&self` and allocation-free. Workspace stays $c^2 + c$, the $c$ being for
   `push_row` alone.
3. **No `theorem_map.json` binding.** `bindings` are kept one-to-one with core
   `module_contracts.json` entries; `verify_indexes` compares the two lengths.
   B01's `relation`, `anchors` and `bridge_obligations` therefore live in the
   profile evidence record's `contracts[]`, referencing the phase 0 source IDs.
   Adding a binding without a matching core contract would introduce a new
   inconsistency for no benefit.

**How completeness is actually established.** The reference counts solutions by
exhaustive enumeration of $(\mathbb{Z}/m\mathbb{Z})^c$ and publishes both the
module order and the per-row drop indices. It shares no step with the
production method — no basis, no column operation, no Euclidean algorithm, no
normal form. The replay then enumerates the span of the stored basis and checks
three things: the drops match, the span order matches, and
$m^c = \left(\prod \text{drops}\right)\cdot\text{order}$. That last identity is
the useful one, because it ties the returned drop sequence to the subgroup
filtration independently. All twenty systems agree, across composite,
prime-power and prime moduli, in debug and release.

This is what closes the `check_row_soundness` gap in practice: the API witness
is soundness-only by design, and completeness is carried by the replay rather
than claimed by the checker. `soundness_witness_does_not_establish_completeness`
pins that limitation as an executable test.

### Self-review findings, before the plan moved on

Four things turned up re-examining B01 against its own claims. Three were
fixed; the fourth is a standing property of the code that a reader should know
about.

**The elimination never ran above a 64-bit modulus.** `wide_residue.tsv` tested
modular multiplication on its own, and every elimination case ran at a modulus
of at most twelve. So a fault confined to the overflow-free double-and-add
fallback would have been invisible to every elimination case. Confirmed by
mutation: breaking only the fallback leaves
`shared_b01_module_elimination_cases` green.

`wide_elimination.tsv` closes this with eleven systems at moduli from
$2^{64}-59$ to $2^{128}-159$, driven through the whole reduction. Enumerating
$(\mathbb{Z}/m\mathbb{Z})^c$ is impossible at those widths, so the expected
orders come from closed forms over two restricted families — rows with pairwise
disjoint supports, and rows sharing a single coordinate — each resting on the
one fact that $x \mapsto r\cdot x$ maps onto the ideal generated by
$g=\gcd(m,r_1,\dots,r_c)$, giving order $g\,m^{c-1}$ and drop $m/g$. A
closed form is only as good as its derivation, so `self_check_closed_forms`
validates both formulas against the enumerator on ten small systems before
either is used.

What the wide cases check is narrower than what the small ones check, and the
split is deliberate: **structure is verified at small moduli, wide arithmetic at
large ones.** At width the replay checks drop indices, row soundness, and that
the basis has not collapsed to the zero submodule — not completeness, which
needs the span. Any system outside the two families is rejected by
`closed_form_orders` rather than guessed at.

**An invented justification.** The `MAX_ELIMINATION_COLUMNS` comment read:

> The square basis at this bound occupies 256 MiB of residues, which is the
> documented ceiling of the bounded profile.

The arithmetic is right ($4096^2 \times 16$ bytes is 256 MiB exactly) but
**the repository documents no such ceiling.** Nothing in
`docs/OPTIONAL_PROFILE_PACKAGES.md`, `docs/LIMITATIONS.md` or
`profiles/integer-lattice/CRATE.md` sets a capacity bound, and the only
comparable constants anywhere are `MAX_WINDOW`/`MAX_BYTES` in
`profiles/validated-real/src/literal_ramp.rs`. The bound is a choice made for
this operation; it now says so, and the evidence record's `resources` field
says so too.

**Missing zero-shape coverage.** `smith.rs` and `transform_log.rs` both
establish the convention that zero shapes and exact workspace limits get an
explicit test. B01 had none. `zero_shapes_exact_limits_and_shape_preflight`
adds it: $c=0$ needs no workspace and accepts the empty row, the preflight
figure is exact to the residue, a larger workspace is accepted, and the ceiling
is reportable without being allocatable. The replay also now uses `checked_pow`
and `checked_mul`, so a future case whose residue space exceeds `u128` cannot
wrap in release or panic in debug.

**Standing property: canonicality is load-bearing and unenforced in release.**
`add_mod`, `sub_mod` and `multiply_mod` assume canonical inputs and say so with
`debug_assert!`, which compiles out in release. A violation would make
`modulus - b` wrap silently rather than fail. Every call site was traced —
`pair`, `combine`, `extended_cofactors`, the scaling loop and `new` — and the
invariant does hold, because every residue entering the module is reduced on
read and every operation returns a canonical result. But it holds by argument,
not by construction: the types do not carry it. Making it structural would mean
a residue newtype, which is a larger change than B01 and would touch
`modular.rs` as well. Recorded here rather than silently relied upon.

One further nit, not worth a change on its own: in `extended_cofactors`,
`canonical(quotient, modulus)` and `canonical(1, modulus)` are both no-ops at
every call site, since $\text{quotient} \le r_0 \le \text{left} < m$ always
and $m \ge 2$. Harmless defensive work.

> **Corrected in phase 2.** That nit was wrong to generalise from B01's call
> sites. The bound $\text{quotient} < m$ needs `left` *and* `right` below the
> modulus, and B02's `crt_idempotent` calls `extended_cofactors(cofactor,
> split, order)` where `split` may equal `order`. The quotient then reaches
> `order` and its reduction is load-bearing. The call was right to be there.



**What the snapshot pin does and does not catch.** `check_profile_snapshot`
reads the pinned blobs with `git cat-file` at the recorded commit, explicitly
"independently of the worktree". It therefore verifies that the record's hashes
describe that commit — but it cannot notice that the worktree has moved past
it. Keeping `code_snapshot` current after each commit is a discipline, not an
enforced gate; the same is true of `s12` and `s13`.

## Phase 2 outcome

Shipped in `profiles/integer-lattice`: `primitive.rs` (`unitary_split`,
`check_primitive_certificate`, `obstruction_divisor`, and
`SolutionModule::extract_primitive_into`), `power_mod` in
`residue_arithmetic.rs`, `verification/b02_reference.py`, three fixtures, the
replay test `profiles/integer-lattice/tests/b02_reference.rs`, and
`verification/profile_evidence/b02-integer-lattice.json`.

**A better anchor than the one planned.** The plan named
`BinaryKummer.Presentation.Primitive` as the contract predicate, which is the
quantified definition — *every scalar annihilating the projection is a multiple
of $L$*. The same file also proves

```lean
theorem primitive_iff_local (p : I → ZMod L) :
    Primitive p ↔ ∀ ℓ : ℕ, ℓ.Prime → ∀ h : ℓ ∣ L,
      ∃ i, ZMod.castHom h (ZMod ℓ) (p i) ≠ 0
```

and that prime-wise form is *literally* the criterion
`check_primitive_certificate` decides: $\gcd(L, p_i) = 1$ holds exactly when no
prime of $L$ divides every projected entry. So the certificate is a `DIRECT`
port of `primitive_iff_local`, not of `Primitive`, and the binding says so.
Registered as `src:BDLOG-PRIMITIVE-LOCAL` (same blob as the predicate source,
different declaration), appended — never sorted — per the phase 0 trap.

**The success condition is exact, and that is what makes the greedy scan
sound.** A prime $p$ survives in the chain only while every entry scanned so far
is divisible by $p$, so after the whole projection is scanned, $m = 1$ iff for
every prime $p \mid L$ some projected entry is a unit mod $p$. Independently,
every module element is a combination of the stored columns, so if every
projected entry vanishes mod $p$ then so does every element's projection.
The two conditions coincide: **extraction succeeds precisely when a primitive
projection exists**, and visiting order cannot cost anything. This is why the
reference is allowed to answer a different question — it enumerates the whole
module and asks whether *any* member is primitive — and still be an oracle for
the implementation's return value.

**What the moduli invariant is for.** The CRT idempotent for a saved modulus
$d$ needs $\gcd(d, L/d) = 1$, which holds only when $d$ is a *unitary* divisor
of $L$, a product of full prime powers. That is an invariant of the chain:
$m = L$ is unitary, and both parts of a split keep the whole exponent of every
prime they retain. Rather than assume it, `crt_idempotent` computes the
idempotent from a Bézout identity and returns `None` when the gcd is not one,
and the replay asserts coprimality of the two parts on all fifty published
split cases. This is the same discipline the phase 1 review asked for after the
`debug_assert!` finding: the invariant is checked where it is used, not trusted.

**Mutation-tested rather than assumed green.** All six B02 tests passed on the
first run, which is not evidence. Three mutations confirm the fixtures have
teeth: a truncated exponent (`1` in place of the bit length) fails the split
and obstruction cases; the coefficient one in place of the CRT idempotent fails
the primitive cases, so the recombination is genuinely load-bearing in the
fixture set; and seeding the certificate's gcd with zero fails the empty-
projection case.

The paper's own hard case is covered explicitly: modulus 6 with the row
$(2, 3)$, where neither coordinate is a unit on every component — 3 is a unit
mod 2, 2 is a unit mod 3 — yet the projection onto both coordinates is
primitive once the components are recombined. The reference confirms
$(3, 2)$ is in the module and has $\gcd(6, 3, 2) = 1$. Single-coordinate
projections of the same system are both non-primitive, and those cases are in
the fixture too.

### Self-review findings, before the plan moved on

Two gaps, both found by asking the question phase 1 taught: *which mutation
would these tests fail to catch?*

**`obstruction_divisor` had no coverage at all for the thing it exists to do.**
Mutating it to `Ok(Some(modulus))` unconditionally — discarding the split
entirely — passed all six tests. Every assertion in the wiring test was about
properties the modulus itself satisfies: it divides itself, it is at least two,
and the pairing is nonzero modulo it. Nothing asked for a *proper* divisor, so
the sharpening that is the function's whole justification was untested.

Closed with `obstruction_divisor.tsv`: twenty-three cases whose expected
divisor is read off a declared prime factorization, twelve of them proper
divisors of the modulus. The replay pins the returned value and asserts at
least ten proper ones, and the wiring test now requires at least one
obstruction localised below its modulus end to end. The mutation now fails
both.

**The extraction never ran above modulus 12.** Exactly the phase 1 gap,
repeated: `unitary_split.tsv` reached $2^{127}$, but every
`primitive_extraction.tsv` case used a modulus in $\{4,6,7,8,9,10,12\}$, so the
CRT accumulation, `crt_idempotent` and the wide multiply fallback were never
exercised inside the extraction. Confirmed by mutation: breaking only the
double-and-add fallback failed the split cases and left
`shared_b02_primitive_extraction_cases` green.

Closed with `wide_primitive.tsv`: thirteen cases from $2^{62}$ to $2^{127}$,
including two-step CRT recombination across $(2^{61}-1)(2^{31}-1)$ and a
prime-power case $(2^{89}-1)\cdot 3^2$ that distinguishes a *full* prime power
being covered from a partial one. Enumeration is impossible there, so expected
answers come from a closed form for single-support systems — coordinate $i$
constrained by entry $a$ ranges over multiples of $L/\gcd(a,L)$, an
unconstrained coordinate contributes $1$, and the least gcd any member attains
on a projection is the gcd of those values with $L$ — validated against the
enumerator on fourteen small projections before use. As in phase 1 the wide
cases check less than the small ones: certificate and row soundness, not span
membership, which needs the enumeration.

Both mutations now fail, and the second fails in
`shared_b02_wide_primitive_cases`, the test that previously missed it.

### Review findings, phase 2

Two edge cases raised in review. The first was already covered by fixture rows
and is now pinned explicitly; the second found a wrong claim in a doc comment.

**Empty projections.** `extract_primitive_into` starts the chain at the modulus
and runs the scan zero times, so it cannot reach one, and
`check_primitive_certificate` fails an empty projection because every scalar
annihilates it. Both answers were already exercised by `REF-B02-PRIM-24` and
`REF-B02-WPRIM-05`, but the *agreement* between them — the extraction and its
own certificate must not disagree about the degenerate case — deserved a named
test. `empty_projection_is_never_primitive` now checks it across seven moduli,
on the identity basis where a non-empty projection succeeds and after a row has
reduced the module.

**`obstruction_divisor` is not the minimal divisor, and the doc comment said it
was.** The original read:

> ~~The sharpest divisor of `modulus` on which a pairing is already nonzero.~~

With $L = p^3$ and a pairing of $p$, every prime of $L$ divides the pairing, so
the unitary part is trivial and $L$ itself comes back — although $p^2$ would
serve. The returned value is valid, since the pairing is nonzero modulo it, but
"sharpest" was false.

The claim is corrected rather than the algorithm, for two reasons that are now
in the doc comment and in a bridge obligation. A minimal divisor is always a
prime power $p^{v+1}$, where $v$ is the exponent of $p$ in the pairing, so
naming one means naming a prime of the modulus — exactly what this module
refuses to do. And the obvious gcd substitute is unsound:
$L/\gcd(L, \text{pairing})$ *divides* the pairing for $L = 12$ with pairing
$6$, and where it is valid it need not be minimal, giving $8$ for $L = 16$ with
pairing $2$ where $4$ serves. Substituting it fails the divisor fixture, the
end-to-end wiring test and `the_sharpened_divisor_is_not_the_minimal_one`,
which makes the limit executable instead of merely documented. Seven repeated
prime-power cases were added to the fixture to pin the fallback.

**Sources and gates.** 242 → 243 registered sources (written to `theorem_map.json`
at the time, moved to `profile_sources.json` in phase 8); profile suite 32 →
40 tests; core suite unchanged at 377. `residue_arithmetic.rs` and `lib.rs`
changed, which staled B01's `code_snapshot` — the pin that
`check_profile_snapshot` cannot detect, as phase 1 recorded. Both records were
repinned in the same commit that carries the change.

## Phase 3 outcome

`B03-RANK-ONE-PINNING` is implemented in
`profiles/integer-lattice/src/rank_one.rs`, replayed by
`profiles/integer-lattice/tests/b03_reference.rs` against
`verification/b03_reference.py`, and recorded in
`verification/profile_evidence/b03-integer-lattice.json`.

### The port target is `Gram.compare`, not `Gram.controls`

The plan named `Gram.controls`. Reading the anchor showed that `controls` is
not the statement to port:

```
theorem controls (hL : 1 < remaining n q) (j : Bool) (g : ℕ) (hg : 0 < g)
    (hb : g ≤ 2*q) (hn : ∀ i, index (-i) = -index i) (w H : Y → Z) …
    (norm : ((q:Z)+1) * weighted w H H =
      2 * (g:Z) * ((q:Z)-P.lift.u.val^2) * ((q:Z)-(P.lift.u⁻¹).val^2)) …
  exact compare hL (exact_norm P hg hb norm) orthogonal swap …
```

Its body is one `exact` applying `compare`. What `controls` adds is
`exact_norm`, which *derives* the scaled norm from the quadric geometry and so
needs `P : Square n a q d`, `P.lift.u` and the genus `g`, plus the
`Data.Solves`/`index` plumbing. None of that is data a checker can be handed.

`compare` is the statement whose every hypothesis is data:

```
theorem compare [NeZero L] [Neg I] {w H : Y → O} {M : I → Matrix Y X O}
    (hL : 1 < L) (hn : ∃ v : O, IsUnit v ∧ weighted w H H = (L:O)*v)
    (hk : ∀ i x, against w (M i) H x = 0)
    (he : ∀ i j, i ≠ j → i ≠ -j → ∀ x y, entry w (M i) (M j) x y = entry w (M j) (M i) x y)
    (ha : ∀ i, a (-i) = a i) (hb : ∀ i, b (-i) = b i)
    (hp : ∀ i, (M i).map (reduce L) *ᵥ p = a i • (reduce L ∘ H))
    (hr : ∀ i, (M i).map (reduce L) *ᵥ r = b i • (reduce L ∘ H)) :
    OddPairing.Cross a b
```

So the five conditions map one-to-one onto `hn`, `hk`, `he`, `ha`/`hb` and
`hp`/`hr`, with `hL` enforced by the constructor. `src:BDLOG-GRAM-COMPARE` is
registered for it; `Gram.controls` stays an anchor as the geometric wrapper,
which is what the bridge obligation is about.

**A labelling trap worth recording.** `hn` is the scaled-norm existential in
`compare` and in `minor`, but in `controls` `hn` is
`∀ i, index (-i) = -index i` — the index-negation compatibility — and the norm
arrives as `norm`. The tier-2 section below used the `controls` names while
describing `compare`'s premises; it is corrected there.

### What the module does and does not establish

The five conditions are checked, never derived. Whether the arrays are really
the incidence data of a circle system is the caller's premise, exactly as for
`check_inherited_first_jet`. The implication from conditions to conclusion is
carried by `Gram.compare` and is not proved in Rust; the module verifies the
conclusion independently afterwards and reports `Inconsistent` on
disagreement.

That branch deserves a note, because it is the one place where the usual
discipline does not reach. `Inconsistent` is unreachable if both the theorem
and this transcription are right, so no fixture can exercise it and mutation
testing cannot cover it — a mutation that stops reporting it survives every
test, correctly. What covers it is the reference's exhaustive sweep of the
whole $L = 2$ configuration space: 262144 array and negation pairs — every
self-map of the index set, not only the involutions — of which 736 satisfy the
array conditions, giving 7168 full configurations meeting every condition, and
the minors vanish in all of them. The replay asserts only that
the branch is never taken. The division of labour is worth stating plainly:
**the replay tests that two implementations agree about which conditions hold;
the sweep tests that the conditions suffice.**

### The negated-pair exemption was load-bearing and untested

The swap condition is quantified over distinct, *nonopposite* positions —
`i ≠ j → i ≠ -j` in the Lean statement. Mutation testing caught that dropping
the `i ≠ -j` exemption changed no test result: every fixture carried the
identity negation, under which the exemption is vacuous. Three cases did carry
a genuine involution, but in none of them did the swap condition actually fail,
so the exemption still did no work.

`ACCEPT-NEGATED` now covers it, and is a minimal pair with `REJECT-SWAP`: the
same arrays, for which the mixed products are *not* symmetric, with only the
negation changed. Under the involution the two indices fall in one orbit,
evenness forces both scalar assignments constant across the pair, and the
minors vanish regardless — so the criterion accepts, and dropping the exemption
would reject a configuration it accepts. The exemption is therefore not a
convenience; removing it makes the checker incomplete.

### Mutation results

Nine mutations, eight caught:

| Mutation | Outcome |
| --- | --- |
| Drop the swap condition | caught |
| Drop the evenness condition | caught |
| Drop the row-action condition | caught |
| Drop the orthogonality condition | caught |
| Drop the negated-pair exemption | caught, **only after `ACCEPT-NEGATED` was added** |
| Weaken the scaled norm to mere divisibility | caught |
| Evaluate orthogonality modulo $L$, not $L^2$ | caught |
| Evaluate the swap products modulo $L$, not $L^2$ | caught |
| Stop reporting `Inconsistent` | survives, by construction — see above |

### Representation limit

The conditions live modulo $L^2$, so the constructor requires
`modulus.checked_mul(modulus)` and the path stops below $2^{64}$. This is a
limit of the `u128` representation, not of the criterion, which Lean states
over an arbitrary commutative ring. B01 and B02 remain full-width.

Checking modulo $L^2$ rather than over $\mathbb{Z}$ is deliberately the weaker
requirement: the theorem holds over any commutative ring, $\mathbb{Z}/L^2\mathbb{Z}$
included, so a configuration satisfying the conditions only after reduction is
still pinned, and callers whose arrays live over $\mathbb{Z}$ lose nothing by
reducing first.

### Still not claimed

`Data.Solves.equivalence` needs *both* this criterion and B02's primitivity to
produce the rank-one module isomorphism. Neither contract delivers it alone,
and the evidence record does not claim it. The `Surjective index` side
condition of `Controls.full` is likewise still undischarged: this module
checks `compare`, which does not mention it.

## Phase 4 outcome

`B04-STRUCTURED-LIFT` is implemented in
`profiles/integer-lattice/src/folded_lift.rs`, replayed by
`profiles/integer-lattice/tests/b04_reference.rs` against
`verification/b04_reference.py`, and recorded in
`verification/profile_evidence/b04-integer-lattice.json`.

This is B04.1 only — the §20.3 lift, alone, as the Tier 3 entry said to do.
B04.2 is untouched.

### `folded_det` is not the anchor, and there is no anchor

The table below named `Adaptive.Condenser.folded_det`. Reading it shows a
different object:

```lean
theorem folded_det (θ : F) (f : Fin r → F[X]) (d : Fin r → ℕ) (g : Fin r → F[X])
    (factor : ∀ j, f j = X^(d j)*g j) (hg : ∀ j, eval 0 (g j) = 1)
    (inj : Function.Injective fun j => θ^(d j)) :
    (folded θ f).det ≠ 0
```

Its entries are **polynomials** `(f j).comp (C (θ^i) * X)` over a **field**
`F`, and the proof factors `X^(d j)` out of column `j`, evaluates at zero, and
lands on a transposed Vandermonde determinant on the distinct `θ^(d j)`. The
§20.3 lift factors a matrix of **scalars** over `Z/D`. The two share the
geometric progression and nothing else. Citing `folded_det` here would have
claimed Lean cover for a statement Lean does not make, so the evidence record
cites `src:BDLOG-PREPRINT` and nothing else.

Searching the Lean tree for the factorization found nothing. `Nat.choose`
appears only in `BinaryHermite/Lucas.lean` and `BinaryLog/ReadCoefficients.lean`,
both about the *parity* of binomial coefficients, which is unrelated.
`Hankel` appears nowhere. `Vandermonde` appears only as the Mathlib import in
`Condenser.lean` that `folded_det` uses.

**B04.1 therefore has no Lean anchor at all.** That is acceptable here, and
only here, because the content is a single identity between integers that the
reference checks directly rather than assuming:

$$\binom{i+j}{2}-\binom{i}{2}-\binom{j}{2}
  = \frac{(i+j)(i+j-1) - i(i-1) - j(j-1)}{2} = \frac{2ij}{2} = ij$$

verified over Python integers, with no modulus, on all 65536 index pairs below
256. An identity between integers survives reduction, so the modular
factorization follows with no separate argument. The status stays `PROPOSED`
and the record states the absence of an anchor as a bridge obligation rather
than leaving it to be noticed.

### What `V` actually is

§20.1 fixes it verbatim: "Let $V$ have $2hJ \le 10c$ rows and $c$ columns with
entries $V_{ij} = \theta^{ij}$, $i, j \ge 0$." So $V$ is the Vandermonde matrix
at a geometric progression, $V_{ij} = (\theta^i)^j$, and §20.3 says that matrix
factors as diagonal · Hankel · diagonal. The band is indexed by the index
*sum*, which is exactly what makes the middle factor Hankel.

### Target: `integer-lattice`, decided

The table said "undecided — not `finite-combinatorics`". The audit decided it,
and the reason is the ring, not the subject matter:

| Candidate | Why not |
| --- | --- |
| `finite-combinatorics` | Holds only `mobius.rs` and `sphere.rs`; its `threshold_determinant(x: &[Rational128], …)` works over rationals. |
| core `src/hankel.rs` | Despite the name: product masks and signed alias decomposition over `Rational128`. |
| `arbitrary-precision` | Big integers, but no modular inverse and no residue layer. |

The lift needs modular powers of $\theta$ **and of $\theta^{-1}$** in
$\mathbb{Z}/D$. That is precisely what `residue_arithmetic` already provides
for B01–B03, so B04.1 sits beside them and reuses `extended_cofactors` for the
inverse and the overflow-free multiplication for every product. Unlike B03,
nothing here squares the modulus, so B04.1 is **not** capped below $2^{64}$;
two fixture cases run above it.

### What is stored, and what is not delivered

`folded_lift_workspace_size` is `rows + cols + (rows + cols - 1)` against the
`rows * cols` of the matrix itself, and any entry comes back from
`folded_lift_entry` with two multiplications. That storage reduction is the
claim.

The paper's *reason* for wanting the shape is not the claim. §20.3 folds $V$ so
that applying it becomes a Hankel multiplication and so costs a convolution
rather than a dense product. The quasi-linear multiplication is not
implemented, and the record makes no claim about the cost of applying the
matrix.

### The precondition, confirmed

The earlier correction to this record was right. §20.3 says to "take integer
representatives of the three corresponding powers of $\theta$ separately,
**using its inverse for the two minus signs**", so $\theta$ must be a unit in
$\mathbb{Z}/D$. `construct_folded_lift` returns `Ok(false)` when it is not —
the lift does not exist, an answer about the input rather than a failure. The
paper's remark that neither the order condition nor invertibility is needed
applies to the lifted coefficients once reduced into the **auxiliary**
convolution moduli, which this module does not constrain and does not touch.

### How it is tested

The reference builds each matrix by `pow(theta, i*j, modulus)` and compares it
against the factorization it publishes, so the cross-check never routes through
the identity under test; `check_folded_lift` likewise advances a power of
`theta` per row rather than applying the identity. Twenty-two cases cover
square and rectangular shapes, composite and prime moduli, a `theta` of order
two, `theta = 1`, both degenerate shapes, three non-unit `theta`s and two
moduli above $2^{64}$. Sixteen controls each shift a single stored entry by one
unit and must all be refused — those test the checker, not the constructor.

The controls deliberately cover all three arrays, eight on the band and four on
each scaling. A band-only fixture, which is what this started as, leaves a hole
worth recording: a checker that rebuilt the scalings from `θ` instead of reading
the ones it was handed still rejects every band-corrupted lift and still accepts
every correct one. Simulating that mutation over the fixture shows it accepting
all eight scaling controls and rejecting all eight band controls, so the
scaling controls are precisely what catch it, and the eight-control version
would have let it through.

All eleven mutations were caught, including the four that matter most: storing
`θ^k` instead of `θ^C(k,2)` in the band, indexing the band by the product
instead of the sum, scaling by `θ` instead of `θ⁻¹`, and the recomputation
above.

## Phase 5 outcome

`B04-RANK-FLOOR` is implemented in
`profiles/integer-lattice/src/rank_floor.rs`, replayed by
`profiles/integer-lattice/tests/b04_reference.rs` against
`verification/b04_reference.py`, and recorded as the second contract of
`verification/profile_evidence/b04-integer-lattice.json`.

This is B04.2. The audit that preceded it is under *Phase 0 audit results*;
what follows is what the implementation settled.

### The contract is about integers, and that is the whole point

Both anchors reach their matrices only through ranks, so the module takes the
ranks and never sees a matrix. `check_rank_floor` is handed the rank of `T`,
its order, the window, and one one-sided rank per measurement on each side;
`frobenius_floor` and `check_two_sided` work on four numbers. Nothing here
constructs a matrix, computes a rank, or needs a field, a modulus or a
workspace.

That is also the boundary. **It cannot confirm that the numbers are the ranks
they claim to be** — the caller's premise, exactly as the incidence arrays are
in B03. Ranks that carry their own certificates come from the core's
`rank_with_certificate` and `check_rank_certificate` over `Rational128Matrix`;
this contract describes that composition and does not perform it.

### Realizability is checked here and is not in the anchor

Two conditions hold by construction in Lean and must be enforced here:
a one-sided rank cannot exceed `rank(T)`, and `rank(T)` cannot exceed the
order `c`. Without the first the certificate is fabricable — set both one-sided
ranks to `t + 5` and the floor is reached trivially while both loss bounds pass
on truncated subtraction. It is a soundness guard, not part of the floor
argument, which is why no configuration can miss the floor by violating it
alone.

### Which conditions carry weight

The sweep counts configurations that miss the floor while violating exactly one
condition:

| Condition | Isolating configurations | Reading |
| --- | ---: | --- |
| `window` — `4(c-1) < J·k` | 72,035 | The condition that does the work |
| `leftloss` | 505 | Isolable, so the fixture controls it |
| `rightloss` | 505 | Isolable, so the fixture controls it |
| `positive` — `0 < rank(T)` | 0 | Vacuous at rank zero; kept to mirror the anchor |
| `realizable` | 0 | A soundness guard; violating it only *helps* the floor |

All 3,290 premise-satisfying configurations reach the floor. That sweep, not
the replay, is what tests the implication; the replay establishes only that the
two implementations agree about which conditions hold.

### Declaring the answer caught two wrong fixtures

`floor_cases` declares the violation set it expects and, for accepted cases,
which measurement reaches the floor; `floor_rows` fails on disagreement. The
first draft had **five "accepted" cases that silently violated realizability**
by putting the rank above the order, and one that claimed the last measurement
reached when the second did. Both would have produced a fixture that passed
against a correct implementation while testing almost nothing.

The case where only the *last* measurement reaches is tight and its parameters
are not free. With `J-1` measurements missing, the summed loss must exceed
`(J-1)(t/2 + 1)` while each side's bound holds it under `t(c-1)/k` and the
counting condition holds `k` above `4(c-1)/J`. At rank 8 over four
measurements that is infeasible, which is why the case runs at rank 12 over
five measurements with order 51 and window 41.

### Mutation testing

Seventeen mutations, sixteen caught. The survivor stops reporting
`Inconsistent`, which is correct: that branch is unreachable unless the theorem
or this transcription is wrong, so no fixture can exercise it and the sweep is
what covers it. The same division of labour as B03.

### Still not claimed

Section 20.2's use of the lemma — that a positive update removes at least half
the current rank, so only `O(log 2c)` of them occur on a continuing path — is
not claimed. That needs the residual identity `TZ = 0` and the splitting
machinery, and the stopping test it justifies reasons modulo prime powers
through `Condenser.primary_zero`. None of that is extracted. Neither is
`window_loss`. The deterministic search for a `θ` of order at least `12c` was
the third §20 fragment and is now B04.3 — see *Phase 6 outcome*, which also says
which part of it is still not claimed.

## Phase 6 outcome

`B04-RATIO-SEARCH` is implemented in
`profiles/integer-lattice/src/ratio_search.rs`, replayed by
`profiles/integer-lattice/tests/b04_reference.rs` against
`verification/b04_reference.py`, and recorded as the third contract of
`verification/profile_evidence/b04-integer-lattice.json`.

This is B04.3, the last §20 fragment. The audit that preceded it is under
*Phase 0 audit results*; what follows is what the implementation settled.

### The criterion was checked against the definition, not against itself

The reference does the one thing the library must never do: it factors the
modulus. For every modulus below 300, every unit below it and every exponent to
40 at which the unit reaches one, it computes the order in each residue field
and compares that with the gcd criterion. 2,437 uniform, 46,855 smaller and
29,738 split outcomes, no disagreement. The merge is checked the same way —
15,026 merges of residues with uniform orders, every one having the least common
multiple as its order in **every** residue field, 5,101 of them at least
doubling — and the rule of (8.4) on 7,550 nonzero nonunit witnesses.

That sweep is also what caught the audit's own mistake. A first draft read an
intermediate gcd as localizing the loss of order to a proper subset of the prime
divisors of the modulus. It does not: at $D = 12$, $g = 7$, $e = 2$ the gcd is
$\gcd(6, 12) = 6$ while $7 \equiv 1$ modulo both $2$ and $3$, so the order is
one in both residue fields. The gcd sees prime powers, not primes. The claim
that survives is the only one the algorithm needs — the value is a nonzero
nonunit — and the module says exactly that and no more.

### The scan order is a decision, and two fixtures pin it

When the order has several primes, more than one can fail. The implementation
scans them in increasing order and returns on the first gcd that is not one, so
the verdict is a function of the input alone. Two fixture cases pin that in
opposite directions: at modulus 8 with base 5 and order 6 the least prime splits
while 3 would report a smaller order, and at modulus 9 with base 4 and order 6
the least prime reports a smaller order while 3 would split. A third, at modulus
9 with base 2, requires the scan to pass over a prime whose gcd is one and keep
going. Reversing the scan, or preferring one verdict over the other, flips one
of the three.

### What the costs turned out to be

Only the successive-power order computation has a cost that grows with an
argument, and `ratio_search_cost` states it exactly as that argument. The
measurement agrees: 21,374 ns for 2,730 modular multiplications at a 12-bit
modulus. Everything else is bounded by a constant, and the constant is small
because of two tight facts about a `u32` — a `u32` with no prime factor below
its square root is prime, so 65,535 trial divisions always suffice, and
$2 \cdot 3 \cdots 23 < 2^{32} < 2 \cdot 3 \cdots 23 \cdot 29$, so nine
entries always hold the prime list. The list is therefore a local array and the
contract needs no caller workspace, unlike every other B-series contract.

### Mutation testing

Thirty mutations, twenty-nine caught. The survivor passes the witness rather
than its gcd with the modulus to the unitary complement. That is an equivalence
and not a gap: the primes of $\gcd(D, z)$ are exactly the primes of $D$
dividing $z$, so both give the same complement — verified on 69,762 nonunit
witnesses below modulus 600 with no disagreement, and recorded in the module.
The gcd is taken first because (8.4) names it as the first part, not because the
complement needs it.

### Still not claimed

The scan. Section 20.1 iterates $a = 2, \dots, 12c$ down a split tree, each
branch re-entering at a smaller modulus; its termination needs that tree, and
the guarantee that some $a$ below $12c$ works needs the preprint's counting over
residue fields. Neither is extracted, and no claim is made that $12c$ is the
right bound. With that, every §20 fragment this plan identified is either
extracted or explicitly out of scope, and the §2 valuation skeleton — the last
sequencing row — is phase 7 below.

## Phase 7 outcome

`B05-VALUATION-SHIFT` is implemented in
`profiles/integer-lattice/src/valuation_shift.rs`, replayed by
`profiles/integer-lattice/tests/b05_reference.rs` against
`verification/b05_reference.py`, and recorded in
`verification/profile_evidence/b05-integer-lattice.json`.

This is the last sequencing row, and it is the only one whose anchor states the
thing being checked. The audit that preceded it is under *Phase 0 audit
results*; what follows is what the implementation settled.

### Being anchored changed what the reference had to do

For B04.1 and B04.3 the reference was carrying the statement: no Lean
declaration said what the code claimed, so the sweep was the evidence that the
claim was true at all. Here `BinaryTwo.Carry.bounds` already says it, over the
natural numbers, on the axiom receipt, with no `sorry`. So the reference is not
establishing the mathematics. Its whole job is to establish that the Rust is the
*same statement* — which is a narrower and more suspicious task, because the
failure mode is a transcription that quietly means something else.

That shaped three choices. The reference reads `Approximate`, `Central` and
`movement` off the Lean definitions and evaluates them as written, including the
reductions modulo the split that look redundant. Every replay case is checked
twice, once against the published digits and once against packed integer
arithmetic computed in the test file rather than by the profile. And the window
claim is reduced to a finite check and then exhausted: writing a multiplicity as
the digit plus a shortfall and the other as minus the digit minus one plus an
excess, the shifted halves depend only on the shortfall, the excess and the two
carries, so all 2,768,896 combinations at split 64 can be and are enumerated,
with no violation.

### The non-canonical zero is the interesting case

Modulo $(s^2)^d - 1$ the all-maximal digit vector and the zero vector are the
same residue, and `Radix.wrap_eq` is exactly the statement that the end-around
carry identifies them. This is the one place where a plausible implementation —
ripple the carry back into the units digit and stop — is wrong, because the
result can have every digit at its maximum. The exhaustive carry check at split
4 and two positions is what pins it: all 65,536 additions, 32,896 of them
wrapping, agree with exact integer arithmetic modulo $(s^2)^d - 1$, and
subtraction inverts every one. Three fixture cases land on the all-maximal
vector — two quietly and one through the end-around ripple — so dropping the
rule on either branch is caught.

The figure was 65,280 until phase 9, and the missing 256 pairs were where the
defect lived; see [phase 9](#phase-9-outcome--eight-findings-from-review).

### One mutation was an equivalence and one was a real gap

Thirty-eight mutations, thirty-seven caught. Two earlier survivors were resolved
rather than accepted, and they resolved in opposite directions.

The first was dropping the reduction of the multiplicity before the subtraction.
It survived because it is not a change: $(s/2 + s\cdot(\nu/s + 1) - \nu) \bmod s$
and $(s/2 + s - \nu \bmod s) \bmod s$ are both $(s/2 - \nu) \bmod s$, and they
agreed on every input tried. The reduction is there to stop a `u64` subtraction
underflowing, not to fix the value, and the module now says so. The mutation was
replaced by one that genuinely underflows, which is caught.

The second was accepting every digit as centred, and that was a real coverage
gap. Nothing routed through the shift can leave the window — that is the
theorem — so the central predicate had no inputs that tested it. The fixture
`central_window.tsv` was added to supply fourteen direct controls, one step
either side of each of the four bounds, and the mutation is now caught. A
passing suite was not evidence that the predicate was right; it was evidence
that the predicate was never asked.

The remaining survivor stops reporting `Escaped`. That is correct and expected:
the branch is unreachable unless the theorem or this transcription is wrong, and
no fixture can exercise it. It is the same survivor as B03's and B04.2's
`Inconsistent`.

### Width is the only cost, and it is measured at width

Every operation here is linear in the number of positions and nothing else, so
benchmarking at the two to four positions the narrow fixtures use would have
measured only fixed overhead. `wide_shift.tsv` carries four shapes at the
admissibility boundary, where the split is exactly thirty-two per position,
including 256 positions at split 8192 — a modulus of over six thousand bits,
where no packed route exists and the digits are the only representation. The
measured round trip is 775 ns at 16 positions, 2,249 ns at 64 and 8,519 ns at
256, which is linear within the noise this repository's timings carry.

### Still not claimed

The two interpolations. `BinaryTwo.Fits` is the affine interpolation problem
that produces the multiplicity vectors, and it is the only part of §2 that needs
a field and a polynomial ring. Nothing here derives a multiplicity, and nothing
here establishes that an approximating pair exists — that is
`BinaryTwo.Multiplicity.approximate_of_fits`. A caller handed arbitrary vectors
gets `NotApproximate`, which refutes the pair rather than reporting a failure.
Deciding the shift and producing its input are separate obligations and only the
first is performed, the same premise pattern as the incidence arrays of B03 and
the bare ranks of B04.2.

## Phase 8 outcome

Phase 8 was not planned. It exists because opening the pull request ran the P24
rehearsal, which refused the candidate twice, and both refusals were this
branch's own phase 0 work.

### A gate the audit did not read

The phase 0 `SOURCE_PIN` audit concluded that registering `math-kzoacn` in
[`theorem_map.json`](../../verification/theorem_map.json) "changes nothing that
is currently green", on the evidence that `check_graph.py validate` was already
failing for an unrelated reason. That evidence was about one tool.
[`production_scope.py`](../../verification/production_scope.py) reads the same
registry, regenerates it from the reviewed base plus the selected scope
fragments, and compares the bytes; it accepts a new `sources` row only when a
selected *core* contract anchors it. The B-series contracts are deliberately
absent from `module_contracts.json`, so no such anchor can exist, and item 3 of
the phase 1 section had already said so. The two statements contradicted each
other for seven phases and nothing surfaced it, because no pull request was open
and the rehearsal runs on pull requests.

[`docs/BUILD_PLAN.md`](../BUILD_PLAN.md) states the rule in prose as well:
"Every source row must be referenced by at least one binding; no unbound source
gives coverage." It is a frozen file. The audit had the answer available in the
schema it was auditing.

The eighteen rows now live in
[`profile_sources.json`](../../verification/profile_sources.json). The move is
not a workaround: `check_profile_anchors` requires every anchor of a profile
evidence record to resolve against that registry and runs inside all five
`b0*_reference.py --check` replays, and six controls in `test_evidence.py` keep
the two registries disjoint and every registered row cited. Breaking an anchor
and deleting a row were both tried; both refuse. The rows had no gate at all
while they sat in the core registry, because the only tool that would have
checked them was the one the audit had written off.

### Restoring the file undid damage nobody had seen

`theorem_map.json` is single-line canonical JSON written with
`ensure_ascii=False`. The phase 0 appends used `json.dumps` with its default,
which escaped the non-ASCII characters in 232 inherited rows — `ᵀ`, `−`, `Δ` and
the rest became `\uXXXX`. The rows still parsed to the same values, so every
test passed, and no checker compared the bytes. The P24 registry comparison is a
byte comparison, which is why it is the thing that noticed. Returning the file
to blob `d9eae86` reverses it.

### The attribution was in the wrong notice

The same phase 0 commit wrote the `math-kzoacn` attribution into the root
`NOTICE`. That file is the bounded core's, the P24 scope freezes its exact
bytes, and [`PROVENANCE.md`](../PROVENANCE.md) says it is "retained
byte-for-byte". The derived material is entirely in the integer-lattice profile,
so the paragraph belongs in that package's `NOTICE`, which Cargo ships inside
its archive; the root file and the Python SDK's byte-for-byte copy are restored.
A licence notice is the one thing in this plan that has to be right for a reason
that is not mathematical, and it was filed against the wrong package for seven
phases.

### What this says about the audits

The phase 0 audits were worth doing — they changed the plan twice, and the B03
one caught a missing hypothesis. But both read the tools they expected to be
affected. The P24 rehearsal, the alpha staging replays and the wheel delivery
shard each read some of the same files for different reasons, and three of the
four problems this branch had were found by one of them rather than by any test.
A passing suite is not evidence; neither is an audit that chose its own scope.

### Still not claimed

Nothing in phase 8 touches the mathematics. The nine contracts, their
verdicts, their fixtures and their bridge obligations are unchanged; so are
`profiles/integer-lattice/src/*.rs` and every fixture byte. What changed is
where three records live and which gate reads them. Phase 9 below does change
three of those modules, and one fixture gains a row.

## Phase 9 outcome — eight findings from review

Phase 8 closed with the statement above that `profiles/integer-lattice/src/*.rs`
was untouched. That held for phase 8 and stopped holding immediately
afterwards: an automated reviewer reading the open pull request raised eight
findings against the new modules across two passes, every one was checked
against the code before anything was changed, and seven were real. Three of them
are the first defects in this branch that the dual-implementation cross-check
could not have caught, for three different reasons.

### Two cost preflights that were not bounds

`rank_one_pinning_cost` omitted the `2·indices²` multiplications of the
conclusion's minors, so a shape could clear `MAX_PINNING_WORK` and then exceed
it. Checking that finding turned up a second one the report did not name: the
row-action term was proportional to `cols`, and each of the two row actions
performs `cols + 1` multiplications per index and per row, so a `cols = 0`
certificate was charged 256 multiplications for work that reaches 65,792. The
action term is now the exact `2·indices·rows·(cols + 1)`; only the swap term
is still loose, because the pairs it skips depend on the negation map rather
than on the shape, and the function is documented as an upper bound.

`folded_lift_cost` charged a flat 32 multiplications per row for the stride
exponentiation. The stride of row `r` is `θ^r`, and `power_mod` performs
exactly `r.count_ones() + r.ilog2()` multiplications, so the true figure summed
to the dimension ceiling is 65,538 rather than 131,072. That overcharge only
ever refused work that fits, so the correction widens what is accepted and
narrows nothing.

Neither defect was reachable through the cross-check. The Python references do
not model the cost preflights at all — they state the mathematics, and a budget
is not mathematics — so no fixture could disagree. The missing test was a
preflight-versus-performance test, and both functions now have one: a mirror of
the actual loop, counted.

### A contract the module stated and did not keep

`add_end_around` normalized the all-maximal digit vector to zero only when the
top carry was zero. The end-around ripple reaches it too, at the single sum
where both operands are the modulus — `box + box − (box + 1) + 1 = box` — and
`subtract_end_around` reaches it when it takes zero from the modulus. Both
returned the non-canonical zero that the module's own doc comment says they
normalize.

This one is the interesting failure. `verification/b05_reference.py` had the
defect in the same place, so the reference agreed with the Rust and the
cross-check passed. Two implementations written from one specification do not
catch a misreading of that specification; they catch transcription slips. What
should have caught it was the exhaustive sweep, and the sweep excluded exactly
the pair that fails: it ran `for left in range(modulus)`, which stops one short
of the all-maximal vector, against a right operand that did include it. 65,280
pairs, one hole. The sweep now runs `range(modulus + 1)` — 65,536 pairs — and
`REF-B05-CARRY-DOUBLE` pins the case in the fixture.

The lesson is narrower than "write more tests". An exhaustive check whose
bounds are written by hand is exhaustive over the range its author chose, and
the off-by-one that excludes the degenerate representative is the one most
likely to matter, because the degenerate representative is where the two
representations of zero diverge.

### A refusal that had already written

`subtract_end_around` validated each position inside the loop that rewrote it,
so a late out-of-range digit returned `DimensionMismatch` with earlier digits
already rippled. The addition had always validated in a separate pass. The
crate's standing convention is that an error means nothing was written and the
caller can retry; the subtraction broke it, in the one place where the two
operations were written independently rather than one delegating to the other.
Both now share `digits_in_range`, and a test asserts the operands are
byte-identical after each refusal — for the accumulator and for the subtrahend,
at the last position in each.

### A second pass, after the first four were fixed

Four more arrived against the corrected tree. Three were real.

**A consistency check that did not refute impossible data.** `check_two_sided`
compared a claimed `rank(V T Vᵀ)` against the Frobenius floor of
`Adaptive.Condenser.two_sided` and nothing else, so `(1, 1, 1, 2)` passed as
consistent although `rank(V T Vᵀ) ≤ rank(V T) = 1` forbids it. The ceiling is
not in the cited theorem, which is why it was missing: `V T Vᵀ = (V T) Vᵀ` and
`V T Vᵀ = (V Tᵀ Vᵀ)ᵀ`, and a product cannot out-rank either factor. Transcribing
an anchor faithfully is not the same as discharging the contract written above
the function, which says a `false` refutes the data. The window is never empty,
because `left` and `right` are each at most `rank`, so adding the ceiling
refuses strictly more impossible data and accepts everything realizable.

**A constructor that refused what its own checker accepts.**
`construct_folded_lift` returned `Ok(false)` — "the lift does not exist" — for
any non-unit `θ`. But the inverse appears only in the two scalings, as `θ`
raised to `C(i,2)`, and that coefficient is zero at `i = 0` and `i = 1`. Within
two rows and two columns no inverse is needed, the lift exists for every base,
and `check_folded_lift` accepted it. A third pass found the same asymmetry at
the other end of the range — an empty shape writes nothing, so it needs no
inverse either, and `(0, 3)` at a non-unit base was still refused while the
checker accepted it vacuously. That one was reproduced before changing anything
and is fixed the same way.

Two findings being the same defect at two ends of one boundary is a pattern,
not a coincidence, and the second fix was narrower than the boundary for the
same reason the first was: both were written from the case reported. The
response is not another fixture. `the_constructor_and_the_checker_agree_on_every_small_shape_and_base`
sweeps every shape to four rows and four columns against every base below five
moduli and asserts the agreement itself, with the refusal condition restated
from the mathematics rather than read off the implementation and the gcd
recomputed by subtraction rather than through the crate's own cofactors. Both
historical defects fail it, and so does an over-correction that never refuses.
A sampled fixture cannot close a boundary; a statement of the property can. A constructor and a checker for one object
disagreeing about whether that object exists is the worst shape a defect in
this pair can take, and `verification/b04_reference.py` tied existence to the
unit in the same way, so again the cross-check agreed with itself. The
`NOINVERSE` fixtures now pin four such shapes and the first shape above them.

**A validator that accepted an unsupported kind.** `profile_sources` checked
the declaration field by eliminating `lean_declaration` rather than by checking
`kind` against the three values `docs/BUILD_PLAN.md` fixes, so a misspelled kind
with a null declaration passed. Checking that one also showed the validator did
not reject duplicate source *identities* under distinct IDs, which the same
page requires; both are enforced now.

**One was not reproducible.** The fourth said the B01–B05 replays fail in a
checkout holding the candidate and its ancestors, because the pinned commits
are unreachable. All five pins are ancestors of the branch head, verified with
`git merge-base --is-ancestor`, so the replays pass in any full checkout of the
branch. The finding does name a real constraint on the *merge*, though: a
squash or rebase merge discards those commits and every replay then fails on
`main`. That is now step 2 of the alpha.6 checklist.

### What the seven have in common

None of them is a mathematical error, and none changes a verdict or a bridge
obligation. They are contract errors, every one: a bound that does not bound, a
normalization that does not normalize on every path, a refusal that is not
atomic, a refutation that does not refute, a constructor that contradicts its
checker, a validator that validates by elimination. The dual implementation
checks the mathematics and checked it correctly throughout. What it does not
check is the surrounding contract the API documents, and that is where every
defect on this branch after phase 0 has been.

Three of the seven were invisible to the cross-check for three distinct
reasons, and the distinction matters more than the count. The cost preflights
have no counterpart in the reference at all, because a budget is not
mathematics. The ripple normalization and the lift's existence rule were
*transcribed the same way twice*: two implementations from one specification
catch slips, not a shared misreading. And the two-sided ceiling was absent from
both because it is absent from the anchor — faithful transcription reproduced a
contract weaker than the one the function advertises. Only the first of those
three is fixed by writing more tests.

## Phase 10 outcome — an optimization audit

A second reviewer read the branch at `29c94c2` and proposed nine optimizations
in three tiers, with a recommended implementation order. Every claim was checked
against the source and, where it concerned cost, measured before anything was
changed. Four were correct and are implemented; one was correct and is **not**
worth taking; two add API surface for problems that are already documented or
already absent; and the three architectural proposals expand the mathematical
claims of a deliberately bounded profile, which the reviewer themself advised
against for this release.

The audit also found two things the report did not name, and they matter more
than anything in it.

### The report's largest claim understated the saving by four times

The report asked for the weighted incidence products of the rank-one pinning
check to be cached, `W[i][t][x] = w_t · M[i][t][x]`, so that the swap condition
costs one multiplication a term rather than two. That is arithmetically right
and worth about 2×.

Underneath it sat a larger and cheaper saving. `entry(i, j, x, y)` and
`entry(j, i, y, x)` are the same sum with the two factors of each term written
the other way round, so they are equal for every input; the equality the
criterion asks for at `(i, j, x, y)` is therefore the equality it asks for at
`(j, i, x, y)` and at `(i, j, y, x)`, and at `x = y` it is trivially true. The
ordered sweep checked each real equality `4·cols/(cols−1)` times over — about
4.5 times at a useful width — on the condition that dominates the whole check.
Deduplicating it needs no workspace and no new entry point.

Measured separately, back to back on one host: **deduplication 4.0× to 5.2×**
over five shapes and three moduli, **caching a further 2×** on top, for 6.7× to
9.4× together. The deduplication is in this release. The caching is deferred,
and the reason is worth stating: it needs a `check_with_workspace` entry point
beside the allocation-free `check`, which is purely *additive*. Adding it in a
later release breaks nothing. The deduplication changes `rank_one_pinning_cost`,
which is a published contract figure, and a contract figure is exactly what
should not move after users have adopted an alpha. Where a change has to land is
decided by what it entrenches, not by how large it is.

The exemption is what makes the deduplication delicate, and it is the one place
a careless version goes wrong. An index pair is skipped only when **both**
orientations are exempt, because no law is imposed on the negation map: under a
map that is not an involution `(i, j)` can be exempt while `(j, i)` is not, and
the ordered sweep asked for that equality through the orientation that is not
exempt. Skipping as soon as this orientation is exempt, and skipping as soon as
either is, both look right and both drop equalities the criterion asks for. Both
fail the new sweep, which compares against an ordered sweep transcribed from the
criterion's own words over 5,760 configurations including a successor map that
is not an involution.

### Three evidence records described code that had already been corrected

This is the finding that should worry a reader most, and no reviewer raised it.

The `resources` field of `b03-integer-lattice.json` stated the pinning cost as
an exact count, with the row-action term `4·indices·rows·cols` and no term at
all for the minors of the conclusion. The `resources` field of
`b04-integer-lattice.json` stated the folded lift as `3·rows·cols + 32·rows`.
Both describe the code as it was **before** the two corrections that landed
earlier in this same release — the corrections whose own CHANGELOG entries sit a
few lines above. The same file called the rank-floor and ratio-search figures
exact when both are upper bounds.

The replay could not see any of it. An evidence record pins source **blobs** at a
commit; `--check` reads the pinned blob at the pinned commit and compares its
digest. Nothing in the harness compares the record's prose against the code it
describes, so a narrative can go stale under a passing gate indefinitely. The
same shape of hole was found in phase 8 from the other direction, where a pin
that had not been refreshed kept passing because the old blob still matched at
the old commit. The lesson is the same one twice: **what a gate pins is not what
a reader relies on.** Repinning is already discipline rather than an enforced
step; re-reading the prose beside it now has to be as well.

### What was rejected, with the numbers

**Caching the normalized row in the solution-module elimination.** The claim is
correct as stated: `SolutionModule::pair` canonicalizes every coefficient of the
incoming row once per basis column, so one row insertion performs about `c²`
reductions where `c` would do. It is not worth taking.

* Measured on `push_row`: **1.02× to 1.17×**, run-to-run noise of the same
  order. `combine` performs `4·c²` modular multiplications against `pair`'s
  `c²`, so the reductions removed are a sixth of the work at best.
* It would **pessimize** `check_row_soundness`, which short-circuits at the
  first non-zero pairing. Normalizing all `c` coordinates up front is wasted
  whenever the answer is `false`, and measured 0.86× to 0.88× on an
  identity-basis row where the scan stops at the first column.
* It costs a change to `module_elimination_workspace_size`, from `c² + c` to
  `c² + 2c`. That is a published preflight: a caller who sized exactly to it
  starts getting `DimensionMismatch`.

A few per cent, a regression on an early-exit path, and a breaking change to a
sizing contract is the wrong trade. The transposed loop that would avoid the
extra workspace is worse still — the basis is column-major, so accumulating
across columns for a fixed coordinate strides by `c` through up to 256 MiB.

**A deduplicated projection path.** `extract_primitive_into` already documents
that repeats in the projection are "permitted and merely repeat work", and
`check_primitive_certificate` short-circuits as soon as the running gcd reaches
one. Deduplicating needs allocation, a caller-supplied scratch, or an `O(k²)`
scan, and buys nothing a caller cannot have by not repeating a coordinate. The
honest documentation is the fix.

**An outcome enum for the end-around carry.** The report is right that the
return value is wrong as documented — see below — but an enum is the wrong
remedy. The two paths it would distinguish differ only in whether the result is
the modulus or above it, which a caller can see in the result, and the predicate
the shift needs is whether a reduction happened. Correcting the sentence is the
whole fix, and it is now pinned by a test rather than described.

**The three architectural proposals** — composing primitive extraction with
rank-one pinning, completing the B04.3 search and split tree, and feeding
verified rank certificates into the floor — are all sound as future work and all
out of scope here. Each would widen what the profile claims mathematically,
which is the one thing this extraction has refused to do at every phase.

### The four that were right

| Claim | Verified as | Landed |
| --- | --- | --- |
| Pinning: cache the weighted incidence | Correct, and 4.5× more was available underneath | Deduplication now; caching deferred as additive |
| Folded lift: no work on an empty matrix | Correct — 65,538 charged multiplications and 370,889 ns at `(4096, 0)` | Early return, and the charge is now zero |
| Ratio search: drop the final multiplication | Correct, and worth one multiplication in a million | Guard after the equality test; cost now `limit − 1` |
| `rank_floor_cost` and `ratio_search_cost` are not exact | Correct in the code, `docs/API.md` and the README | Both now documented as upper bounds |

And two smaller ones the report listed and was right about: the module header
said six conditions and listed five, and `add_end_around` returned `true` on a
path where no cyclic carry fired. What the end-around operations return is
whether the ripple *reduced* — true exactly when the exact integer result
reaches or exceeds the modulus, which covers the cyclic carry and the sum that
lands on the all-maximal vector alike.

### What the audit says about the review process

Phase 9 found that every defect after phase 0 was a contract error rather than a
mathematical one. Phase 10 does not contradict that and sharpens it. Of the four
real items here, three are about a published figure disagreeing with the work
performed, and the two findings no reviewer raised are both about prose
disagreeing with code under a gate that was never looking. The mathematics has
been checked twice over by two implementations from the start. **What nothing
checks is the sentence next to it**, and that is now where every defect on this
branch has been found.

### Four more findings on the audit commits

The same reviewer read the audit commits and raised four further items. Three
are real and are fixed; the fourth is the merge constraint, raised a second
time and already answered.

The first is a genuine soundness hole rather than a contract error, and the
only one of its kind found on this branch. `unpack_digits` took the lowest `d`
radix-`s²` digits of whatever integer it was given and divided the rest away,
so a value above `digit_box` came back as that value modulo the box, dressed as
a well-formed answer and reported as success. At two positions and split 64,
`16_777_216` unpacked to every digit zero — indistinguishable from unpacking
zero. Every other digit-taking entry point in the module validates its input
against the shape and refuses as `DimensionMismatch`; this was the one that did
not, and `verification/b05_reference.py` had the same reduction in its own
`unpack`, guarded at one call site rather than in the function, which is why
the cross-check could not see it. Both now refuse at the boundary and the
boundary is swept from both sides: exhaustively at a small radix in the
reference, and at three shapes, the widest box and a strided sweep of the
narrowest in the replay.

The second is the benchmark's outcome classification. `lattice_benchmark`
decided whether a row was a refusal by testing its reported verdict for the
prefix `PremiseUnmet`, which is how the pinning and rank-floor checks refuse
but not how the centring shift does, so `digit_shift_refuse` was counted among
the accepted rows. The example now names every refusal spelling its cases can
report, settles the question once from the preflight answer instead of per
iteration inside the timed region, and closes with a `SUMMARY` line computed
from the fixture's own answers and asserted against the figures
[`docs/PERFORMANCE.md`](../PERFORMANCE.md) quotes. One judgement call is
recorded in the code and repeated here: the three non-`Uniform` order verdicts
stay on the accepted side, because they answer what a residue's order is rather
than report a premise unmet, which is why `b04_reference.rs` counts the four of
them separately rather than as accepted against refused.

The third is the merge constraint again, this time as a claim that the B01–B05
pins are unreachable from a candidate commit `f39ccdd`. That commit is not in
this repository, and all five pins are ancestors of the branch head with blobs
matching the worktree. One correction to the diagnosis is worth recording,
because it changes what the remedy has to achieve: `check_profile_snapshot`
calls `git cat-file`, which needs the object to be **present**, not to be an
ancestor — demonstrated with a commit created by `git commit-tree` that no ref
points at, whose blobs read back fine. A merge commit keeps the five reachable
from `main`; a squash or rebase leaves no ref reaching them, and a fresh clone
then fails every replay. Repinning to the merged commit, which the finding
proposed, is not possible before that commit exists. The constraint was already
step 2 of the alpha.6 checklist.

The fourth is a second defect inside a Phase 9 fix, and the most interesting of
the four. `profile_sources` was corrected in Phase 9 to check `kind` against the
three values `docs/BUILD_PLAN.md` fixes rather than to decide it by elimination.
What that fix left in place was the coercion beside it: the declaration test
read `str(row["declaration"]).strip()`, and `str(None)` is the nonempty string
`"None"`, so a formal source row with a JSON null declaration passed the
missing-declaration check and a contract anchored to it was accepted. Numbers
and booleans passed it too. For a list or an object it did not refuse at all —
the row reached the source-identity tuple unhashable and raised `TypeError`, a
crash where a refusal belongs. Every field of the row is now required to be the
string the schema says it is, swept by a control over all eleven JSON shapes
against all eight fields.

Neither of the first two is a counterexample to the paragraph above, and the
first is a qualification of it. The silent reduction was not prose disagreeing
with code: the documentation said `unpack_digits` was the inverse of
`pack_digits` *on the canonical range*, which is true, and said nothing about
what happens off it. An accurate sentence that stops short of the boundary
leaves the same hole as an inaccurate one.

The fourth is a different thing again, and it does qualify the Phase 9 finding
rather than illustrate it. It is not prose disagreeing with code and not a
boundary left unstated: it is a validator accepting what its own specification
forbids, in the same function and the same release as the fix meant to close
that class. Checking a value's shape is not checking its type, and in a
dynamically typed validator the two read alike.

## Phase 0 audit results

Two audits were required before implementation. Both changed the plan.

### B03: the two-identity reduction was wrong

**Finding: the two identities do not suffice. Five premises are load-bearing.**

The machine-checked sufficient criterion is `BinaryCircle.Gram.controls`
(`formal/BinaryCircle/Gram.lean`, blob `5478aeed…`), described in-source as
"a sufficient criterion expressed entirely in terms of finite incidence arrays,
column products and the scaled norm" — which is exactly the shape a Rust
checker wants. But it requires all of:

| Premise | Content | My earlier claim |
| --- | --- | --- |
| `norm` | $(q+1)\cdot\langle H,H\rangle_w = 2g(q-u^2)(q-u^{-2})$ over $\mathbb{Z}/L^2\mathbb{Z}$ | covered — but the right-hand side is *explicit*, not merely "$L$ times a unit" |
| `orthogonal` | $\forall i,x$, `against w (M i) H x = 0` | covered |
| **`swap`** | $\forall i \ne k,\ i \ne -k$: `entry w (M i) (M k) x y = entry w (M k) (M i) x y` | **missed — this is the §5.6 symmetry, and it is an explicit hypothesis** |
| **`hn`** | $\forall i$, `index (-i) = -index i` | **missed — the negation-compatible indexing, i.e. the $a=2r$ / $d_{-a}=d_a$ structure** |
| `row` | $\forall v,p$ solving: `(M i).map reduce *ᵥ p j = v (index i) • (reduce ∘ H)` | missed |

The `swap` exclusions `i ≠ k` and `i ≠ -k` are precisely §5.7's carve-out
("For $r'=\pm r$ the conclusion holds by symmetry"). So a B03 contract must
verify **five** conditions, not two. That roughly triples its surface but makes
it *better specified*, since every premise is a finite array identity.

The conclusion chain to bind against:

```
Gram.controls → Controls.full (needs Surjective index) → Data.Crosses
  → Solves.equivalence : ZMod L ≃ₗ[ZMod L] B.projected   (freeness)
  → Solves.projected_card : Nat.card B.projected = L
```

Useful by-product: `Primitive` is defined (`BinaryKummer/Presentation.lean:67`,
blob `55f5b38e…`) as `∀ r : ℕ, (∀ i, p i * r = 0) → L ∣ r` — "no annihilator
except zero" — with `primitive_iff_surjective` giving the equivalent surjective
form. That is directly checkable and is a cleaner contract predicate than
"entries generate the unit ideal". **Use it in B02.**

### B04.2: the dependency footprint is much lighter than assumed

**Finding: my §17–19 coupling inference was wrong.**

Lemma 20.2 cites "the multiplicity bound of Section 18.4". Reading §18.4
directly, that bound is its self-contained *first paragraph*: an excess corank
of $e$ at a point makes any nonzero maximal generic minor vanish to order at
least $e$, so among $J$ distinct points the smallest excess corank is at most
$Nd'/J$. The paper states the arbitrary-field proof is in `extra/RankLoss.lean`.

Confirmed: `extra/RankLoss.lean` (blob `481d074d…`, namespace
`Adaptive.RankLoss`) imports **only Mathlib** and proves `multiplicity`,
`degree`, `sum_roots`, `loss_sum` and `best_point`. `extra/Condenser.lean`
(blob `952155f5…`) imports **only** `RankLoss` plus two Mathlib files.

The rest of §18.4 — the balanced binary tree, right Krylov corank, bound
(18.4), polynomial matrix doubling — is the *adaptive cost schedule*, which
Lemma 20.2's correctness does not use.

So the rank-floor **certificate** is self-contained and light. What stays heavy
is the full adaptive *algorithm* that consumes it. Extract the certificate, not
the schedule. B04.2 is therefore a viable contract and no longer needs to be
last on dependency grounds, though it stays last on priority grounds.

#### Second audit, before phase 5: `best_point` is the dependency, not the statement

The finding above is right about the footprint and wrong about the target, in
the same way the B04.1 entry was. `RankLoss.best_point` is the §18.4
multiplicity bound:

```lean
theorem best_point (A : Matrix ι ι F[X]) (d : ℕ) (h : ∀ i j, (A i j).natDegree ≤ d)
    (S : Finset F) (pos : S.Nonempty) {r : ℕ} (rows cols : Fin r → ι)
    (minor : (A.submatrix rows cols).det ≠ 0) :
    ∃ a ∈ S, r - (specialize A a).rank ≤ r*d/S.card
```

It mentions no `θ`, no two-sided product and no `r/2`. Lemma 20.2's conclusion
— "some $V_l T V_l^T$ has rank at least $r/2$" — is
**`Adaptive.Condenser.half`**, which this plan never named:

```lean
theorem half (T : Matrix (Fin c) (Fin c) F) (V : Fin J → Matrix (Fin w) (Fin c) F)
    (pos : 0 < T.rank) (many : 4*(c-1) < J*k)
    (left : (∑ i, (T.rank - (V i*T).rank))*k ≤ T.rank*(c-1))
    (right : (∑ i, (T.rank - (V i*Tᵀ).rank))*k ≤ T.rank*(c-1)) :
    ∃ i, T.rank ≤ 2*(V i*T*(V i)ᵀ).rank
```

The chain is four links and only the last is portable:

| Link | Declaration | Why it does not port |
| --- | --- | --- |
| multiplicity bound | `RankLoss.loss_sum`, `best_point` | Polynomial matrices over a field; needs rank normal form and root counting |
| folded nonvanishing | `Condenser.folded_det` | Needs distinct $\theta^{d_j}$, so the order condition |
| one-sided loss | `Condenser.window_loss` | Combines the two above; still polynomial |
| **rank arithmetic** | **`Condenser.two_sided`, `Condenser.half`** | **Ports: the matrices enter only through their ranks** |

`two_sided` is **unconditional** — no hypotheses at all:

```lean
theorem two_sided (T : Matrix (Fin c) (Fin c) F) (V : Matrix (Fin w) (Fin c) F) :
    (V*T).rank + (V*Tᵀ).rank ≤ T.rank + (V*T*Vᵀ).rank
```

Rearranged it is a *lower bound*: $\operatorname{rank}(VTV^T) \ge
\operatorname{rank}(VT) + \operatorname{rank}(VT^T) - \operatorname{rank}(T)$.

**The conclusion is checkable in a strictly stronger form.** `half` concludes
about the true two-sided ranks, which the premise data does not determine. But
its proof uses only `two_sided`, so the same contradiction already yields
$\exists i,\ t \le 2f_i$ for the *Frobenius floor*
$f_i = \max(0, a_i + b_i - t)$, which **is** a function of the premise data.
Assuming $2f_i < t$ for every $i$ gives $(t-a_i)+(t-b_i) > t/2$ for every $i$,
hence $tJk \le 4t(c-1)$, contradicting `many` while $t > 0$. Searching all
small parameters found 71,258 premise-satisfying configurations and **no**
counterexample. Since $f_i \le s_i$, verifying the floor version implies the
Lean conclusion.

**Which premises carry weight.** Counting configurations that miss the floor
while violating exactly one premise: `many` 121,861, `left` 5,814, `right`
5,814 — each isolable, so each gets a control. `pos` and realizability are
**0**, for opposite reasons. At $t = 0$ the conclusion is vacuous, so `pos`
cannot be isolated by a floor-missing control; it is kept anyway, to mirror the
anchor, and refusing it loses nothing. Realizability — $a_i \le t$ and
$b_i \le t$ — is not in the Lean statement, because for genuine ranks it holds
automatically. A checker handed bare integers **must** enforce it: with
$a_i = b_i = t+5$ the floor is reached trivially while `left` and `right` pass
on truncated subtraction, so without that guard the certificate is fabricable.
It is a soundness guard, not a floor condition, and the record says so.

**$\mathbb{Q}$ cannot instantiate the paper's route.** In $\mathbb{Q}^\times$
the only finite orders are 1 and 2, so "multiplicative order of $\theta$ at
least $12c$" is unsatisfiable over $\mathbb{Q}$ for $c \ge 1$. `half` never
mentions $\theta$, so it holds over any field; but a caller over
$\mathbb{Q}$ must obtain the loss bounds elsewhere. The paper's $F$ is a
residue field of $\mathbb{Z}/D$.

**Target: `integer-lattice`, with no new dependency.** Since the matrices enter
only through their ranks, the contract's data is non-negative integers. It
needs neither `Rational128` nor the core's rank machinery, and
`integer-lattice` has an empty `[dependencies]` table, which B01–B04.1 rely on.
Hosting it there keeps both §20 fragments together. Verified ranks to feed it
would come from the core's `rank_with_certificate` and `check_rank_certificate`
over `Rational128Matrix`; that composition is described by the contract and
**not performed** by it.

### The ratio search: no Lean statement of the combination step

**Finding: the one step the search turns on is unformalized, and everything
near it is over a field.**

Section 20.1's "Choosing the ratio" paragraph, read verbatim, is a scan. Put
$m = 12c$. Maintain an element of the *same known order* $e < m$ in every
remaining residue field, starting from $1$ of order one. For $a = 2, \dots, m$:
skip $a$ if $a^e = 1$; otherwise compute its order by successive powers up to
$m-1$, applying the split rule of (8.4) whenever a difference from one is a
nonzero nonunit; if no tested power is one, take $a$ as $\theta$; otherwise
replace the maintained element by one of order $\operatorname{lcm}(e, e')$, by
assigning each prime power of the lcm to one of the two orders containing it,
powering both down to coprime orders and multiplying. Return when the order
reaches $m$. Each replacement at least doubles the order, and the paper notes
that trial-factoring the small $e, e'$ suffices and that **the search does not
factor the working modulus**.

The combination step — from $x$ of order $e$ and $y$ of order $e'$, produce a
single element of order $\operatorname{lcm}(e, e')$ — is the step the whole
paragraph rests on. Searching `lean/binary-dlog` for it:

| Declaration | Blob | What it actually says |
| --- | --- | --- |
| `BinaryHermite.Smooth.split_order` | `7cfe24b3…` | `(hc : u.Coprime v) (hx : x^(u*v)=1) : orderOf (x^v) * orderOf (x^u) = orderOf x` — the *splitting* direction, over `[Field K]` |
| `BinaryHermite.Smooth.faithful` | `7cfe24b3…` | `Faithful (pair x y) ((orderOf x).lcm (orderOf y))` — a property of the **pair**, not of one element |
| `BinaryLog.PrimePower.Faithful` | `f6e01c4b…` | `∀ r, (∀ i, A i ^ r = 1) → M ∣ r` — minimal common annihilator of a family |
| `BinaryHermite.Period.merge_correct` | `794b7671…` | Pohlig–Hellman *report* combination: periods multiplied, answers joined by `Nat.chineseRemainder` |
| `BinaryHermite.Square.joint_eq` | `7cfe24b3…` | `s.joint x y = (orderOf x).lcm (orderOf y)` — computes the lcm, over `[Field K]` |

So the lcm of two orders is everywhere in the Lean tree, but **always as a
joint exponent of a pair that is kept as a pair**. `Faithful` is defined on a
family `A : I → K`; `faithful` instantiates it at the two-element family
`pair x y`. The formalization deliberately never merges two elements into one,
because for its purpose — decoding against a known smooth order — carrying the
pair is enough. The paper's prose merges them, because its purpose is a single
$\theta$ to raise to powers. **No declaration states the merge.** This is the
same posture as B04.1: the contract rests on the preprint plus an argument the
reference verifies directly, and the status stays `PROPOSED`.

`split_order` is the nearest thing, and it is the merge's *converse*. It is
also the merge's engine: the construction powers $x$ down to order $E$ and $y$
down to order $E'$ with $\gcd(E, E') = 1$ and $E E' = \operatorname{lcm}$, and
in any abelian group coprime orders multiply. That argument needs no field —
but `split_order`'s statement has `[Field K]`, so citing it would be citing a
statement the contract does not instantiate.

**The paper's invariant is stronger than "order $e$ modulo $D$", and the
difference is checkable without factoring $D$.** Order in $\mathbb{Z}/D$ does
not imply order $e$ in every residue field: $4$ has order $2$ modulo $15$ but
order $1$ modulo $3$. The uniform statement is what the split rule maintains,
and it has an exact finite certificate. For $g$ with $g^e \equiv 1$:

> $g$ has order exactly $e$ in **every** residue field of $D$ if and only if
> $\gcd(g^{e/p} - 1,\ D) = 1$ for every prime $p \mid e$.

Proof of the direction that matters: let $q$ be any prime divisor of $D$. From
$g^e \equiv 1$, $\operatorname{ord}_q(g) \mid e$. If it were proper it would
divide $e/p$ for some prime $p \mid e$, so $q \mid g^{e/p} - 1$ and $q$ would
divide that gcd. Brute force over every $(D, g, e)$ with $D < 300$, $g$ a unit
and $e < 40$ satisfying $g^e \equiv 1$ — 74,249 triples — found the
equivalence exact.

The three outcomes of the test are the three outcomes of the paragraph:

| Outcome | Meaning | Count in the sweep |
| --- | --- | --- |
| every gcd is $1$ | order exactly $e$ in every residue field | 2,389 |
| some gcd is $D$ | $g^{e/p} \equiv 1$ modulo $D$, so the order divides $e/p$ everywhere | 59,100 |
| some gcd is strictly between | $g^{e/p} - 1$ is a nonzero nonunit: a valid (8.4) input | 12,760 |

**One thing the intermediate gcd does not mean.** An earlier draft of this
section said it localizes the loss of order to a proper subset of the prime
divisors of $D$. That is false, and the sweep found it: at $D = 12$, $g = 7$,
$e = 2$ the gcd is $\gcd(6, 12) = 6$, strictly intermediate, yet $7 \equiv 1$
modulo both $2$ and $3$, so the order is $1$ in *both* residue fields. The gcd
is intermediate because $12$ carries $2^2$ and $7 - 1$ carries only $2^1$ —
prime *powers*, not primes, are what it sees. What survives, and all the
algorithm needs, is that the value is a nonzero nonunit and hence a legitimate
(8.4) input. The implementation must claim no more than that.

None of the three outcomes factors $D$. Only $e$ is factored, by trial
division, and $e < m$ is small.

**(8.4) already composes out of B02.** Given a nonzero nonunit $z$ at modulus
$D$, the rule sets $D_1 = \gcd(D, z)$ and
$D_2 = D / \gcd(D, g^{\lceil \log_2 D \rceil})$ with $g = D_1$, discarding
$D_2$ if it is $1$. Here $D_1$ is one gcd and $D_2$ is exactly
`unitary_split(D, gcd(D, z), D).split`. No new function is needed; the
composition is documented rather than wrapped. Note $D_1$ is *not* the
`retained` output of `unitary_split`.

**What is checkable, and what is not.** Three things are exact, finite and
bounded, and they are the contract:

1. the least exponent below a stated limit at which a residue becomes one —
   the paragraph's order computation, $O(\text{limit})$ multiplications, no
   factoring of $D$;
2. the uniform-order certificate above, with its `Split` outcome carrying the
   (8.4) divisor;
3. the coprime prime-power assignment and the merged element, with the
   doubling bound $\operatorname{lcm}(e, e') \ge 2e$ whenever $e' \nmid e$.

The scan itself is **not** claimed. It is a procedure with a split tree, each
branch re-entering at a smaller modulus; its termination argument needs the
tree, and the guarantee that some $a \le 12c$ works needs the paper's counting
over residue fields. The pieces are supplied and the loop is the caller's. Nor
is any claim made that $m = 12c$ is the right bound.

**Target: `integer-lattice`, no new dependency.** The work is modular
exponentiation, gcd and trial division of a `u32`, all of which
`residue_arithmetic` already provides (`power_mod` takes a `u32` exponent,
which is what bounds the order), and `unitary_split` is in the same crate. A
`u32` has at most nine distinct prime divisors, since
$2 \cdot 3 \cdots 23 = 223{,}092{,}870 < 2^{32} < 223{,}092{,}870 \cdot 29$, so
the prime list is a fixed-size local array and needs no caller workspace.


### The valuation skeleton: this one *is* anchored, and the plan never said so

**Finding: the whole skeleton is machine-checked over $\mathbb{N}$, in a file
this plan never named.**

B04.1 and B04.3 had no Lean anchor. This one has a complete one.
`BinaryTwo.Carry` (`lean/binary-dlog/formal/BinaryTwo/Carry.lean`, blob
`5f2fe978…`) imports `BinaryTwo.Basic`, `BinaryLog.Radix` and
`Mathlib.Data.Nat.ModEq` and **mentions no field, no polynomial and no
multiplicity of anything** — it is arithmetic on natural-number digits from
beginning to end. Its headline is exactly the §2.3 claim:

```lean
theorem bounds (p : Size d s) (hx : x < (s*s)^d - 1)
    (ν μ : Fin d → ℕ) (hap : Approximate s d x ν μ) :
    Central s d ((x + movement s ν μ) % ((s*s)^d-1))
```

with, from `BinaryTwo.Basic` (blob `14baa53e…`),

```lean
structure Size (d s : ℕ) : Prop where
  hd : 2 ≤ d ;  hs : 32*d ≤ s ;  spow : ∃ k : ℕ, s = 2^k
def high (s d x : ℕ) (i : Fin d) : ℕ := unpack (s*s) d x i / s
def low  (s d x : ℕ) (i : Fin d) : ℕ := unpack (s*s) d x i % s
def Approximate (s d x : ℕ) (ν μ : Fin d → ℕ) : Prop :=
  ∀ i, (ν i + s - high s d x i) % s ≤ 4*d+4 ∧ (μ i + low s d x i + 1) % s ≤ 4*d+4
def Central (s d x : ℕ) : Prop :=
  ∀ i, s/2-(4*d+4) ≤ high s d x i ∧ high s d x i ≤ s/2+1 ∧
       s/2 ≤ low s d x i ∧ low s d x i ≤ s/2+(4*d+4)+1
def movement (s : ℕ) (ν μ : Fin d → ℕ) : ℕ :=
  pack (s*s) (fun i => s*((s/2+s-ν i%s)%s) + ((s/2+μ i+1)%s))
```

`Approximate` is (2.7), `Central` is (2.9), `movement` is the shift
$H = \sum_i (s u_i + v_i) q^i$, and `Size` is $d \ge 2$, $s \ge 32d$, $s$ a
power of two. `BinaryTwo.Carry.bounds` carries a `#print axioms` receipt in
`formal/AuditTwo.lean`, and neither it nor `Radix.lean` contains a `sorry`.

The supporting statements are all portable too, and all over $\mathbb{N}$:

| Declaration | Blob | Content |
| --- | --- | --- |
| `Carry.digit_lt` | `5f2fe978…` | each shift digit $s u_i + v_i$ is below $s^2$ |
| `Carry.movement_lt` | `5f2fe978…` | $H < q^d$, so $H \le N$ |
| `Carry.split_carries` | `5f2fe978…` | each half-digit receives a carry of 0 or 1, on **both** halves |
| `Carry.high_exact` | `5f2fe978…` | $(a + u_i + c) \bmod s = s/2 - [\nu_i + s - a]_s + c$ |
| `Carry.low_exact` | `5f2fe978…` | $(b + v_i + c) \bmod s = s/2 + [\mu_i + b + 1]_s + c$ |
| **`Carry.bounds`** | `5f2fe978…` | **(2.7) $\Rightarrow$ (2.9) after the shift** |
| **`Carry.undo`** | `5f2fe978…` | $(((x+H) \bmod N) + N - H) \bmod N = x$ |
| `Radix.wrap_eq` | `32c18a69…` | end-around carry: $(x+y+[\,Q-1 \le x+y\,]) \bmod Q = (x+y) \bmod (Q-1)$ |
| `Radix.quotient_carry` | `32c18a69…` | a carry of two summands and one carry bit is still one bit |
| `Radix.carry_bit`, `carry_bound` | `32c18a69…` | the digit-level consequences |
| `Radix.pack_unpacked`, `unpack_pack`, `pack_injective`, `pack_lt`, `pack_complement` | `32c18a69…` | the radix representation itself |

`BinaryTwo.reassemble` (blob `3b6f2253…`) is the exact second pass,
`pack (s*s) (fun i => s*(ν_i - 1) + (s - μ_i))`, i.e. the paper's
$a_i = \nu_i - 1$, $b_i = s - \mu_i$. What does **not** port is everything
around it: `probe`, `Orders.readSpan`, `Cached.fit` and `recover_correct`
need `[Field K] [CharP K 2]`, polynomials and the interpolation itself.
`second_spec`'s conclusion `reassemble s (readSpan …) = x` is a field
statement; only the digit assembly inside it is arithmetic.

**Two corrections to this plan's own description of the skeleton.** The
proposal item above writes the shift as $u_i = (c_{\text{hi}} - \nu_i) \bmod s$,
$v_i = (c_{\text{lo}} + \mu_i + 1) \bmod s$ with $c_{\text{hi}}$ and
$c_{\text{lo}}$ left undefined, and the canonical range as
$0 \le a_i < s_{\text{hi}}$, $0 \le b_i < s_{\text{lo}}$. There are no two
centres and no two ranges: §2.3 and `movement` both use $s/2$ for each half and
$[0,s)$ for each digit. The generality was invented in the writing of this plan
and is dropped. What the plan got right is the rest — the digits
$a_i = \nu_i - 1$, $b_i = s - \mu_i$, and the saturation identities
$\sum_i \nu_i = \deg D$ and $\sum_i \mu_i = \deg A$, which follow because every
$f_i$ and $g_i$ is linear.

**Target: `integer-lattice`, and not `multivariate`.** The plan said
`profiles/multivariate/src/residue.rs` "already has
`verify_root_multiplicities` and `MultiplicityBound`, which a valuation
skeleton would build on." Reading them, the fit is weaker than that claim:
`verify_root_multiplicities(coefficients, roots, multiplicity, modulus,
scratch, work_budget)` takes **one** multiplicity applied to every root and
returns a `MultiplicityBound { polynomial_degree, total_multiplicity,
quotient_len }`. It does not produce the per-root vector $(\nu_i)$ this
skeleton consumes, and it additionally requires the root differences to be
units, which the skeleton does not need because it is handed the
multiplicities as integers. So it is not the producer, and nothing is built on
it.

The deciding argument is the dependency direction. `multivariate` depends on
both the core and `integer-lattice`; `integer-lattice` depends on nothing. A
skeleton in `integer-lattice` is reachable from `multivariate` if a producer
ever appears there; one in `multivariate` is reachable from neither. It also
keeps the whole B series in one crate with an empty `[dependencies]` table,
which B01–B04 already rely on.

**What is checkable, and what is not.** The skeleton is checkable in full, and
with no field anywhere: the shape predicate, the margin $e_0 = 4d+4$, the shift
digits, end-around carry addition and subtraction modulo $q^d-1$, the two
window predicates, the exact digit reassembly, and the round trip. The
implication `Approximate ⟹ Central` is the one thing worth verifying rather
than asserting, and because both sides are decidable on bare digits it can be
**swept exhaustively** at small admissible shapes, not merely sampled.

What is not here is the whole reason the skeleton exists: the two
interpolations, which run over $J = \mathbb{F}_{q^d}$. There is still no
finite-field arithmetic anywhere in this checkout, so nothing produces the
$(\nu_i)$ and $(\mu_i)$ that this contract consumes, and nothing consumes the
exponent it recovers. It is an input-preparation and output-assembly layer with
no caller, extracted because its guarantee is exact and machine-checked, and the
record says so.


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
is retained. Record it in the `NOTICE` of the package that carries the derived
material before any source lands. That is
[`profiles/integer-lattice/NOTICE`](../../profiles/integer-lattice/NOTICE), not
the root [`NOTICE`](../../NOTICE): the root file is the bounded core's, the P24
scope freezes its exact bytes, and
[`PROVENANCE.md`](../PROVENANCE.md) states that it is retained byte-for-byte.
This plan first wrote the paragraph into the root file and the P24 rehearsal
refused the candidate for it.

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
extension of it.

**Crate boundary — reopened.** An earlier revision targeted
`finite-combinatorics` and named `structured_minors::diagonal_cauchy_binet` as
the honest reuse. Neither survives inspection.
`profiles/finite-combinatorics/Cargo.toml` depends on the core crate alone, and
both it and `diagonal_cauchy_binet` work over `Rational128` — characteristic
zero rationals, not $\mathbb{Z}/D\mathbb{Z}$ convolution. A structured modular
condenser has no home there. The realistic options are a new module in
`integer-lattice` beside B01/B02, where the `u128` modular arithmetic already
lives, or a profile of its own. **Decide at phase 4, not now.**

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
`verify_root_multiplicities` and `MultiplicityBound`, which a valuation
skeleton would build on.

> **Correction, review of 16 December 2026.** An earlier revision of this
> record claimed `verify_root_multiplicities` is keyed to `PrimePower`, and
> drew a unifying story in which the core assumes a factored modulus in both
> the lattice and the multivariate profile. That was **wrong**.
> `verify_root_multiplicities` and `verify_root_quotient` take `modulus: u64`
> directly, call `require_modulus`, and check pairwise unit differences with
> `is_residue_unit`; they already work over an arbitrary composite `u64`
> modulus. `PrimePower` is confined to `factorial_unit`, `FactorialUnits` and
> `normalized_monomial_weight`. The factor-knowledge assumption this extraction
> removes is therefore **specific to `integer-lattice`'s Smith prerequisite**,
> and claims no multivariate counterpart.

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
pub fn push_row(&mut self, row: &[u128]) -> Result<u128, LatticeError>;   // returns the drop index
pub fn check_row_soundness(&self, row: &[u128]) -> Result<bool, LatticeError>;
```

#### `check_row` is soundness-only — name it that way

A plain `check_row` that tests `row · B ≡ 0 (mod m)` is **not** a certificate
check. `kernel.py`'s `Kernel.check` tests exactly that, and **the zero matrix
`B = 0` passes it for every row.** It establishes that the stored columns lie
in the row kernel (soundness) and says nothing about them spanning it
(completeness). Since `integer-lattice`'s existing idiom is construct-and-check
(`construct_smith` / `verify_smith` / `verify_smith_log`), shipping a bare
`check_row` would break the convention the crate advertises.

Two acceptable resolutions, and the contract must pick one explicitly:

* **Scope it.** Name the method `check_row_soundness`, and state in `claim`
  that it witnesses containment only. Completeness then rests on the
  construction, not on an independent check. Cheapest, and honest.
* **Log it.** Record a replayable transform log — the per-row unimodular
  column operations and the final `L/gcd(r, L)` scaling — mirroring
  `verify_smith_log` / `ElementaryTransform` / `TransformStep` in
  `transform_log.rs`. An independent checker replays the log from the identity
  and confirms both containment and that the span was never over-reduced.
  More work, but it is the crate's own established answer to exactly this
  problem.

**Recommendation: ship `check_row_soundness` in phase 1 and the log in phase 2**,
since B02's generator extraction needs the same replay data anyway.

#### Workspace is $c^2 + O(c)$, not $c^2$

`module_elimination_workspace_size(cols)` must budget $c^2$ residues for $B$
**plus** at least $c$ for the transformed row $w = \text{row}\cdot B$, and
whatever the column-update step needs to avoid aliasing. Return
`Err(LatticeError::Capacity)` when $c^2 + O(c)$, or its byte size, exceeds the
profile ceiling.

#### Row input width

`push_row` takes `&[u128]` canonical residues, not `&[i128]`. `IntegerMatrix`
in this crate is `&[i128]`, so B01 deliberately does not reuse it: with moduli
up to $2^{128}-1$ a pre-reduced residue $\ge 2^{127}$ is unrepresentable as
`i128`. If a caller wants to feed a signed integer matrix, it reduces first.
State this divergence from `IntegerMatrix` in `representation`; it is the one
place B01 breaks the crate's prevailing convention, and it is deliberate.

#### Bridge obligation: the Lean object is not this algorithm

`kernel_iff` is a `DIRECT` anchor for the **specification**, not for the
implementation. `BinaryLog.Linear.kernel` is defined by recursion over the row
list, and `kernel_length` proves the stored column list grows by exactly one
per row: `(kernel R cols rows).length = cols.length + rows.length`. It never
drops a column. `kernel.py`, by contrast, keeps $c$ columns in place and has a
unit-pivot fast path that *deletes* the pivot column, since its new parameter
is constrained to zero.

Both compute the same submodule — that is what `kernel_iff` characterises — but
they are different algorithms. The binding must therefore record a bridge
obligation: *the in-place representation with unit-pivot dropping realises the
same span as the append-only Lean construction.* Without that sentence the
`DIRECT` relation overstates what is proved. This is the single most likely
place for a reviewer to object, and the unit-pivot path is where a bug would
hide, so it needs dedicated fixtures.

Representation note: `kernel.py` is sparse (dicts). A `no_std`, no-alloc port
must be dense over caller scratch of $c^2$ residues, or take a caller-provided
sparse arena. Dense is the right first cut — it matches `IntegerMatrix` and
keeps the workspace preflight honest. State the $O(c^2)$ storage and the
per-row $O(c^2)$ residue operations in `resources`.

#### Overflow and workspace guardrails

The accepted modulus width is `u128`, so the contract admits any
$2 \le m \le 2^{128}-1$. Two guardrails are mandatory.

* **Wide modular arithmetic.** A product of two residues below $2^{128}$ does
  not fit `u128`, so no `as` narrowing may appear on a product path, and entry
  and exit values stay canonical in $[0, m)$. The Bézout cofactors cannot be
  carried in signed `i128` at this width.
* **Explicit ceiling.** `module_elimination_workspace_size(cols)` returns
  `Err(LatticeError::Capacity)` rather than wrapping when the column square, or
  the byte size of that storage, exceeds the profile ceiling. Shape and
  capacity preflight precede every write, per the existing `IntegerMatrix`
  contract.

> **Resolved in phase 1, more cheaply than planned.** This record originally
> specified a new schoolbook 64-bit-limb multiply with shift-subtract
> reduction. None was needed: `profiles/integer-lattice/src/modular.rs` already
> carried an overflow-safe `multiply_mod` — a `checked_mul` fast path falling
> back to double-and-add over an overflow-free `add_mod` — correct at every
> modulus width up to `u128::MAX`. Phase 1 promoted it to a shared
> `residue_arithmetic` module, deleted the duplicate, and added `sub_mod` and
> `extended_cofactors`, which carry the Bézout cofactors **reduced modulo m**
> rather than signed. That is sound because every use of a cofactor is modular,
> while the magnitudes driving the Euclidean steps stay exact. Writing new
> limb arithmetic would have added risk for no gain.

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

#### Driving `verify_modular_obstruction` — the required transpose

B01 must be run on the **transpose**. `verify_modular_obstruction(matrix, rhs,
modulus, witness, divisor)` requires `witness.len() == matrix.rows` and checks
`witness · column ≡ 0 (mod divisor)` for every column together with
`witness · rhs ≢ 0`. That is a **left**-kernel row witness $y$ for an
inhomogeneous system $Ax \equiv b \pmod L$. B01 produces a **right**-kernel
column basis $B$ with $AB \equiv 0 \pmod L$. The two are not interchangeable.

So the phase 2 reduction is: run B01 on $A^{\mathsf T}$ to obtain left-kernel
generators, then apply B02's splitting to the coordinate paired with $b$ to
produce $(y, d)$ with $d \mid L$ nonunit. Specify and test this reduction
before writing B02; it is the only part of the wiring that is not mechanical.

One edge case to carry over: `kernel.py` uses `L.bit_length()` for the
exponent in `gcd(m, b**L.bit_length() % m)`. In Rust that is
`u128::BITS - L.leading_zeros()`, and the `L = 1` and `L = 0` cases must be
excluded by the modulus precondition rather than reached.

> ~~This is the piece that makes `verify_modular_obstruction` self-sufficient:
> it manufactures the `divisor` that function currently requires as input.~~

**Withdrawn in phase 2; the claim was overstated.** `divisor = modulus` is
always legal — `verify_modular_obstruction` only requires `divisor >= 2`,
`modulus % divisor == 0` and a nonvanishing pairing — and a left-kernel witness
produced by B01 satisfies `y A = 0` modulo $L$, hence modulo any divisor of
$L$. So B01 plus a scan of its stored columns already drives the obstruction
path end to end from an unfactored modulus; no splitting is needed to
manufacture anything.

The mathematics behind "a witness always exists when the system is unsolvable"
is that $\mathbb{Z}/L\mathbb{Z}$ is self-injective, so a submodule not
containing $b$ admits a functional killing the submodule but not $b$; and
because the pairing is linear, if any element of the span has nonzero pairing
then some stored column does. Checked over 4000 random small systems before
anything was written: 2483 unsolvable, none requiring a proper divisor, and no
solvable system admitting an obstruction.

What the splitting does buy is a **sharper** certificate: a proper unitary
divisor $d \mid L$ localises the obstruction to specific primes, and admits
witnesses that are only left-kernel vectors modulo $d$ rather than modulo $L$.
That is worth shipping — as `obstruction_divisor` — but it is an improvement to
an already-working path, not the thing that makes it work.

### Tier 2 — B03: rank-one pinning certificate modulo $L^2$

The soundness witness for B01/B02. Depends on both.

| | |
| --- | --- |
| Paper | §5.1, §5.6, §5.7, §5.8 |
| Lean anchors | `BinaryCircle.Gram.compare` (blob `5478aeed…`) — the port target; `Gram.controls` (same blob) as the geometric wrapper; `Controls.full`, `BinaryCircle.Data.Solves.equivalence` (blob `a137b7d2…`), `Data.Crosses` (blob `1c341f52…`) |
| Target | `profiles/integer-lattice/src/` |
| Relation | `DIRECT` on the criterion — bridge obligations required |

**Scope revised by the phase 0 audit, then again in phase 3.** The checker
verifies the five premises of `Gram.compare`, not two, and not those of
`Gram.controls`. Each is a finite array identity over
$\mathbb{Z}/L^2\mathbb{Z}$, so all five are checkable; `swap` and the
scaled norm are hypotheses the caller must supply data for, not consequences.
(Phase 3: `hn` names the norm in `compare` but the index-negation in
`controls`; the premise meant here is `compare`'s `hn`.)

In the paper's numbering the three pairing identities are **(5.8)**
($M_r^{\mathsf T} W \Psi = 0$, which kills the mixed terms), **(5.9)** (the
scaled norm, giving "$L$ times a unit"), and **(5.10)**
$$M_r^{\mathsf T} W M_{r'} = M_{r'}^{\mathsf T} W M_r \pmod {L^2}, \qquad r' \ne \pm r,$$
which is what makes $\langle M_r p_b, M_{r'} p'_b\rangle_W$ cancel when $r$ and
$r'$ are interchanged and subtracted. §5.7 uses all three. (5.10) is the
`swap` premise above; §5.6 is its *proof*, not its statement — an earlier
revision of this record called it "the §5.6 symmetry", which obscured that it
is a numbered hypothesis the checker must verify.

**Not an anchor:** `formal/BinaryCircle/PlaneUnits.lean` is local projective
coordinates over `PowerSeries` for a field (`Mathlib.RingTheory.PowerSeries.Inverse`,
namespace `BinaryCircle.PlaneSection`). It is not the $\mathbb{Z}/L^2\mathbb{Z}$
annihilator argument and must not be cited for B03.

Bridge obligation to state explicitly: the paper derives these premises from
tangent planes on a quadric and the incidence identities of §5.2–5.6. A caller
supplying $W$, $H$, $M_i$ and `index` directly is asserting them, not proving
them. The contract must say the checker verifies the *identities*, and that
their geometric provenance is the caller's premise — the pattern already used
for `check_inherited_first_jet`. The `Surjective index` side condition of
`Controls.full` must be either checked or declared.

This is what tightens obstruction certificates: pinning at $L^2$ stops a valid
obstruction from leaking into a spurious nullspace, so a generator extracted by
B02 is unique up to a unit rather than one of many candidates.

> **Correction, review of 16 December 2026.** An earlier revision added that
> this makes "hidden-rank evidence smaller and sharper". That conflated two
> unrelated subsystems. The hidden-rank certificates
> (`qa/analysis/samples/29-hidden-rank.*`, replayed through `analytic-core`)
> are positive-semidefinite eigenvalue, trace and Frobenius-norm arguments over
> rationals. They have no connection to $\mathbb{Z}/L^2\mathbb{Z}$ annihilator
> pinning, and B03 makes no claim about them.

### Tier 3 — B04: folded-Wronskian two-sided condenser

Largest and most speculative. Independent of B01–B03; schedule last.

| | |
| --- | --- |
| Paper | §20.1 (Lemma 20.2 and "Choosing the ratio"), §20.3 (the binomial lift), §8.4 (the split rule) |
| Lean anchor | **B04.1: none.** The plan named `Adaptive.Condenser.folded_det` (`lean/binary-dlog/extra/Condenser.lean`, blob `952155f5…`); the phase 4 audit found it is a different statement and it is not cited. B04.2: `Adaptive.Condenser.half` and `Adaptive.Condenser.two_sided` (blob `952155f5…`), not `RankLoss.best_point` as this plan first said — see the second audit. **B04.3: none.** The third audit found the least common multiple of two orders in four places in the tree and never as the order of a single element, with everything nearby over a field. |
| Target | `integer-lattice`, decided in phase 4 — the lift needs modular powers of $\theta$ and $\theta^{-1}$, which is `residue_arithmetic`'s job; every other candidate works over `Rational128`. B04.2 needs only integers and B04.3 needs the same residue arithmetic plus `unitary_split`, so all three sit together. |
| Relation | `ADAPTED` |

`folded_det` is machine-checked, but see *Phase 4 outcome* — it is about a
matrix of polynomials over a field, not about the §20.3 scalar factorization,
and it is **not** the anchor for B04.1:

```lean
theorem folded_det (θ : F) (f : Fin r → F[X]) (d : Fin r → ℕ) (g : Fin r → F[X])
    (factor : ∀ j, f j = X^(d j)*g j) (hg : ∀ j, eval 0 (g j) = 1)
    (inj : Function.Injective fun j => θ^(d j)) :
    (folded θ f).det ≠ 0
```

Two separable deliverables, and they should be separate contracts:

1. **The structured lift** (§20.3). Pure algebraic identity: $V$ as
   diagonal · Hankel · diagonal via $\binom{i+j}{2}-\binom{i}{2}-\binom{j}{2}$.
   Small, exactly checkable, useful on its own. **Do this one first and alone.**
   **Done** — see *Phase 4 outcome*.

   *Precondition, stated precisely.* An earlier revision of this record said
   "valid over any residue ring, no order condition, no invertibility". That
   conflated two different moduli. §20.3 forms the three powers of $\theta$
   separately, "using its inverse for the two minus signs", so **$\theta$ must
   be a unit in the working ring $\mathbb{Z}/D\mathbb{Z}$** for
   $\theta^{-\binom{i}{2}}$ and $\theta^{-\binom{j}{2}}$ to exist. What the
   paper then says needs neither the order condition nor invertibility is the
   *lifted integer coefficients*, once reduced into the **auxiliary**
   convolution moduli. The contract must require $\theta \in (\mathbb{Z}/D)^\times$
   and say that the auxiliary moduli are unconstrained.
2. **The rank floor** (§20.1). The $r/2$ two-sided guarantee. The port target
   is `Adaptive.Condenser.half`, with `Adaptive.Condenser.two_sided` as its
   engine, **not** `Adaptive.RankLoss.best_point` as an earlier revision of this
   record said: `best_point` is the §18.4 multiplicity bound that
   `Condenser.window_loss` uses to supply `half`'s hypotheses, and it states
   nothing about a two-sided product or about $r/2$. See the second audit above.
   Neither declaration pulls in the §17–19 adaptive machinery — only the cost
   schedule does, and that is not being extracted.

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

The §2 valuation skeleton (proposal item 4) was **deferred, not rejected**, and
is now built as B05 — see *Phase 7 outcome*. Two things in the reasoning above
turned out to be wrong. Its consumer is not `multivariate`'s prime-power
multiplicity path: `verify_root_multiplicities` takes one multiplicity per root
and returns a single bound, so it never produces the per-position vector the
shift consumes, and `multivariate` already depends on `integer-lattice` rather
than the reverse, which is where the skeleton went. And it is not unanchored:
`BinaryTwo.Carry` states the whole thing over the natural numbers, which this
plan did not know when it wrote the row.

## How each contract integrates into the machinery

Dropping a `.rs` file somewhere is not integration. **But which checklist
applies depends on which crate the contract lands in, and B01–B03 land in a
profile, not the core.**

> **Correction, review of 16 December 2026.** An earlier revision of this
> record applied the core crate's registration machinery —
> `module_contracts.json`, `api_inventory.json`, `verification/scope_fragments/`,
> root `tests/*.rs` — to contracts targeted at `profiles/integer-lattice`.
> That was wrong. Verified on this checkout: every `rust_symbol` in
> `module_contracts.json` has root `riemann_encabulator`; `api_inventory.json`
> has **zero** files and **zero** items outside `src/`; no scope fragment
> mentions `profiles/`; and `reconcile_evidence.py` constrains targets with
> `target_pattern = r"tests/[a-z_]+\.rs"`. The core registries track the
> bounded core crate only.

### Profile path — applies to B01, B02, B03

Modelled on `S12` (multivariate) and `S13` (finite-combinatorics), the only two
profiles with evidence files today.

1. **Spec statement** of proposition, domain, arithmetic and storage limits and
   error behaviour. Profiles carry this in the module's own rustdoc plus this
   ADR, not in `verification/soundness/`.
2. **Independent Python reference** at `verification/b01_reference.py`,
   following `verification/s13_reference.py`. Non-negotiable and the single
   easiest thing to get wrong: `kernel.py` is the *upstream source*, not the
   reference. Transliterating it into both Rust and Python would make the
   cross-check circular and worthless. Write the reference from the spec.
3. **Fixtures** at `profiles/integer-lattice/tests/fixtures/*.tsv`, each
   recorded in the evidence file with `path`, `case_count` and `sha256`.
4. **Fixture replay test** at
   `profiles/integer-lattice/tests/b01_reference.rs`, named in the evidence
   file's `fixture_replay_test`.
5. **Profile evidence** at `verification/profile_evidence/b01-integer-lattice.json`
   with `schema_version`, `status`, `package`, `profile`, `code_snapshot`
   (`commit` plus per-source `path`/`sha256`/`blob_sha1`), `reference`,
   `fixture_replay_test`, `fixtures` and `contracts`.
6. **Negative controls** as rejection cases inside the fixtures and reference,
   not in the core's `counterexamples.json`. For B01 that means composite
   moduli where a naive unit-pivot shortcut is wrong, plus the `u128`
   boundary cases for the wide arithmetic.
7. **Packaging.** `profiles/integer-lattice/CRATE.md` install pin and example,
   the external consumer in `docs/OPTIONAL_PROFILE_PACKAGES.md`, and
   `verification/profile_package_consumer.rs`. The package itself is already
   listed in `release-packages-alpha6.json` as `packages[1]`
   (`riemann-encabulator-2-integer-lattice`, `embedded: true`), so shipping
   needs no new package entry.

Do **not** add B01–B03 to `module_contracts.json`, `api_inventory.json` or
`verification/scope_fragments/` unless the owner decides to move the
implementation into `src/` — which would be a different, larger decision.

### Shared provenance — applies to every B-series contract

8. **Theorem map** ([`theorem_map.json`](../../verification/theorem_map.json)):
   a `bindings` entry with `relation` (`DIRECT`/`ADAPTED`/`SUPPORT`),
   `anchors`, `bridge_obligations` and `rationale`; plus a `sources` entry
   carrying `repo`, `commit`, `path`, `blob_sha1`, `declaration`, `locator`,
   `kind`. `kind` must be `lean_declaration`, `paper` or `research_record`;
   for the latter two, `declaration` must be `null`.

   The data model already accommodates a second upstream: before phase 0 the
   file held 232 sources across two repositories and fourteen distinct commits.
   Adding `math-kzoacn` is a data addition, not a schema change.

   > **Corrected in phase 8.** The schema accommodates the rows; the *core
   > registry* does not accept them. A `sources` row of `theorem_map.json`
   > needs a `bindings` row, and item 3 of the B01 section above already said
   > no B-series contract can have one. The rows therefore belong in
   > [`profile_sources.json`](../../verification/profile_sources.json), which
   > phase 8 created. The `bindings` half of this item never applied.

   > **Trap, found while doing it.** `verification/test_docs.py` replays the
   > inherited 1.x catalogue by truncating to the **first 31 sources and first
   > 63 bindings in list order** (`registry[key][:n]`) and comparing against
   > `LEAN_LINES` and `docs/MATHEMATICAL_FOUNDATIONS.md`. The live list is
   > **not** sorted by `id`. Appending is safe; **re-sorting the list is not**
   > — it pulls new entries into the replay window and fails
   > `verify_indexes` with "Lean location inventory mismatch". Append only, and
   > never normalise the order. Write the file with
   > `json.dumps(..., sort_keys=True, ensure_ascii=False, separators=(",", ":"))`
   > plus a trailing newline, matching `check_graph.canonical`.

9. **Documentation and reachability.** This ADR, a row in
   `RESEARCH_EXTRACTION_MAP.md`, and the relevant profile guide. Every page
   must be reachable from the README — `check_markdown_links.py` enforces it.
   **This file must be linked from [`docs/adr/README.md`](README.md) or the
   link check fails.**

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

**This conclusion was wrong, and phase 8 records how.** It is true of
`check_graph.py` and false of the repository. Two other things read the same
rows. `verification/production_scope.py` regenerates `theorem_map.json` from
the reviewed base plus the selected scope fragments and compares the bytes, and
it admits a new source row only when a *selected core contract* anchors it
(`new_authorities.keys() <= selected_sources`). `docs/BUILD_PLAN.md` states the
same rule in prose: "Every source row must be referenced by at least one
binding; no unbound source gives coverage." The P24 rehearsal is a check on
every pull request, and it was green on the base. The audit looked at the one
tool that was already red and stopped.

So adding `math-kzoacn` sources changes nothing that is currently green. But if
the owner intends to re-green this validator against this tree, `UPSTREAM`/`PIN`
must first become a *set* of permitted (repo, commit) pairs. That is a
qualification-infrastructure change: `reconcile_evidence.py` lists
`verification/check_graph.py` among the mandatory tracked paths. **Raise it as a
decision before phase 0, not during phase 1.**

## Sequencing

| Phase | Contents | Gate |
| --- | --- | --- |
| 0 | **Done.** `profiles/integer-lattice/NOTICE` attribution; `SOURCE_PIN` decided; `profile_sources.json` entries; the B03 and §18.4 audits; this ADR linked from the ADR index | Link and docs checks |
| 1 | **Done.** B01 elimination over caller scratch, `u128` moduli, `check_row_soundness`, independent Python reference, fixtures and profile evidence | 30/30 profile tests debug and release; core unchanged at 377 |
| 2 | **Done.** B02 generator extraction and CRT, using the `Primitive` predicate; wire into `verify_modular_obstruction` so it no longer needs a supplied factor | As phase 1, plus negative controls on composite moduli |
| 3 | **Done.** B03 rank-one pinning mod $L^2$ — **five** premises per the audit, bridge obligation written before the code | As phase 2 |
| 4 | **Done.** B04.1 the §20.3 structured lift alone, in `folded_lift.rs`; target decided as `integer-lattice`; no Lean anchor, the identity checked over the integers instead | As phase 1 |
| 5 | **B04.2 done.** Rank floor against `Condenser.half`, not `RankLoss` — see the second audit | As phase 1 |
| 6 | **B04.3 done.** The §20.1 ratio search, in `ratio_search.rs`; no Lean anchor, the uniform-order criterion checked against orders computed in the residue fields instead | As phase 1 |
| 7 | **B05 done.** The §2 valuation and digit skeleton, in `valuation_shift.rs`; the only contract here with a complete Lean anchor, so the reference checks transcription rather than mathematics. Last row: nothing in the plan remains unbuilt | As phase 1 |
| 8 | **Unplanned, done.** The P24 rehearsal refused the candidate on phase 0's own work. The `src:BDLOG-*` rows moved from the core theorem map to `profile_sources.json` with a gate; the core registry returned to its reviewed bytes; the attribution moved to the profile's `NOTICE` | P24 rehearsal and scope draft replay green; six new controls in `test_evidence.py` |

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
* **Modulus width — decided.** `u128`, up to $2^{128}-1$, with 256-bit
  intermediates. This is enough for every existing profile consumer and the
  Lean anchor is `ZMod m` for arbitrary `m`, so nothing in the mathematics
  forces `Integer2048`. The paper's own `L` up to $2^n-1$ exceeds this; the
  contract must say plainly that it does not cover the paper's parameters.
* **Reference independence.** See the profile path, item 2. The strongest temptation
  here is to transliterate `kernel.py` into both Rust and the Python reference.
  That would defeat the cross-check and should be called out in review.
* **Unreviewed source.** The paper awaits peer review and is self-described as
  primarily AI-generated. The Lean anchors are the mitigation and are why
  B01/B02 rank first: `kernel_iff` is a complete machine-checked statement. The
  phase 0 audit found Lean cover for B03 and B04.2 as well — the former refined
  in phase 3 from `Gram.controls` to `Gram.compare`, the latter `RankLoss`.
  **B04.1 is the exception and does rest on paper prose**: the phase 4 audit
  found no Lean declaration stating the §20.3 factorization, and `folded_det`
  is a different statement. The mitigation there is that the content is a
  single identity between integers, which the reference verifies directly
  rather than assuming; the evidence record carries the absence as a bridge
  obligation. No other B-series contract rests on prose alone.
* **Pre-existing red gates.** Five verification scripts already fail on a clean
  tree (table above). None is caused by this proposal and none should block it,
  but anyone reviewing a B-series change will run into them and may mistake
  them for regressions. Worth fixing or explicitly marking legacy, independently
  of this work.
* **Naming — decided.** `B01`–`B04` assigned. Existing series `P`, `S`, `X`,
  `D`, `R` all belong to the Zeta-23/RHRC programme; this is a distinct source
  and takes its own letter.
* **Wide-arithmetic correctness.** The 256-bit multiply and reduce written for
  B01 is new primitive arithmetic under `forbid(unsafe_code)`, and a silent
  narrowing there would corrupt every result downstream while still passing a
  shape check. It needs its own negative controls at the `u128` boundary —
  moduli just below $2^{128}$, products that straddle the limb split, and
  Bézout cofactors at full width — independently of the elimination tests.
