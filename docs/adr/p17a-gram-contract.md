# Proposed E0 and E1 dossier for the explicit Gram witness

P17a covers the exact rational transverse witness for a supplied signed rank-two block. X01/G01 adds the normalized margin, isolated-block inertia and certificates for a supplied perturbation or background. This dossier records proposed contract decisions and local evidence for review. P17a production work follows qualified P16b.2. X01 also follows P17a and P17b under v1.8 §§7.1, 13.5 G01, 14.4 and 14.6. Source and contract approval remain open.

## Source authority

Marcus Hermansson’s *Explicit Gram Witnesses for Off-Critical Pair Blocks*, v1.2, is A43. The mounted PDF has 409,206 bytes and Git blob `3fd1a9f739d9456335d76648fce18eb0a3e708c4`, matching the pinned archive. Printed pp. 3–6 and 9 were inspected as rendered pages. Lemma 2.4 and Theorem 2.5 supply the contractions and block identity. Corollaries 3.1 and 3.3 supply the margin and inertia. Corollaries 5.1 and 5.2 supply the perturbation and masking statements. Section 9 identifies the formal core and records the paper-only status of the latter corollaries at that source snapshot. [A43 pinned manuscript][a43]

The complete text of `Zeta23/ExceptionalZero/ProbeGramNegativity.lean` matched at each of these pins. GitHub reports blob `ecc4b574a657c3e90331440a18cbfdefe32faa70` at each. Their manifests pin Lean `v4.33.0-rc2` and Mathlib `51e6992efd06126df61a496bebf8f49482a4e129`. [Manuscript pin][paper-lean] · [Historical 1.x research pin][legacy-lean] · [2.0 archive pin][archive-lean]

| Declaration | Statement read at the pin |
| --- | --- |
| `Zeta23.ExceptionalZero.pairBlock` | On a finite index type, for `c : ℝ` and `x y : d → ℂ`, forms the difference of bilinear transpose rank-one matrices scaled by `(c : ℂ)`. |
| `Zeta23.ExceptionalZero.gramDet` | Uses the complex bilinear dot product to form the two-vector Gram determinant. |
| `Zeta23.ExceptionalZero.orthoWitness` | Returns `(x ⬝ᵥ x) • y - (x ⬝ᵥ y) • x`. |
| `Zeta23.ExceptionalZero.dotProduct_orthoWitness_left` | The bilinear left contraction is zero for all complex vectors. |
| `Zeta23.ExceptionalZero.dotProduct_orthoWitness_right` | The bilinear right contraction equals `gramDet x y` for all complex vectors. |
| `Zeta23.ExceptionalZero.dotProduct_pairBlock_orthoWitness` | For conjugation-fixed `x, y` and real `c`, the Hermitian quadratic value at the witness is `-(c : ℂ) * (gramDet x y * gramDet x y)`. |
| `Zeta23.ExceptionalZero.dotProduct_pairBlock_orthoWitness_neg` | With the same realities, `0 < c` and `gramDet x y ≠ 0`, the real part of that quadratic value is strictly negative. |
| `Zeta23.ExceptionalZero.dotProduct_nonneg_of_onLineCombination` and `Zeta23.ExceptionalZero.not_onLineCombination_of_pairBlock` | Supporting finite cone comparison. These declarations concern a finite sum of real rank-one atoms with nonnegative weights. |

Propose `ADAPTED / FORMAL_SOURCE` for the P17a witness and strict documented case, by embedding `ℚ → ℝ → ℂ` componentwise on `Fin n`. The inputs become conjugation-fixed, so the Hermitian test contraction reduces to the real Euclidean transpose contraction. The nonzero Gram premise is equivalent to positive Gram determinant in these rational coordinates. The arbitrary-vector structured energy checker has its explicit local rank-one calculation below. Propose `ADAPTED / PAPER_DERIVATION` for G01, with the finite checker deductions proved below. An independently reviewed local proof may qualify a separately scoped operation under `LOCAL_PROOF`, with the paper attribution retained. [Source proof bodies][archive-lean] · [A43 pinned manuscript][a43]

A39, *Complete Two-Translate Detectors*, is context for X01/G02. Its mounted 705,471 bytes match Git blob `4d9a19bc10145a78072e7b456b922c6137e764ae`. Section 8 distinguishes the complete-population translate method from this local Gram witness. The finite contracts here receive supplied vectors, scalars and matrices. Conclusions about a probe family, the full zero population or a continuous limit require their corresponding source hypotheses and separate evidence. [A39 pinned manuscript][a39]

## Proposed E0 contract for P17a

- Accept equal-length rational column vectors `x, y ∈ ℚⁿ` in Euclidean coordinates and rational weight `c`. Propose a valid algebraic empty case with zero Gram entries and empty output. A zero length or dimension one cannot support a transverse certificate. For the constructor the output vector has exactly `n` entries.
- Compute `a = xᵀx`, `b = yᵀy`, `g = xᵀy`, `Δ = ab − g²`, and `w = ay − gx`. The signed block is `B = c(xxᵀ − yyᵀ)`. The proposed strict-negative branch reports `wᵀBw = −cΔ² < 0` exactly when `c > 0` and `Δ > 0`. Return the algebraic witness and a non-certifying outcome for the other cases. In particular `x = 0` can yield a zero transverse witness even when `B` has a negative rank-one direction, and `c = 0` can leave a nonzero transverse vector with zero energy.
- `signed_rank_two_energy(x,y,c,v)` accepts any exact rational vector `v` of the same length and returns `c((xᵀv)² − (yᵀv)²)`. A block checker takes the supplied `x,y,c` with the claimed scalars and witness. Check each scalar and canonical coordinate equality. Check contractions and the structured energy against the claimed strict conclusion. The contractions alone leave freedom in dimensions above two. A generic full-target quadratic check takes the actual symmetric matrix.
- Check shapes and backend scratch requirements before output writes. A later arithmetic or resource error invalidates any partially written vector and returns no accepted witness token. A mismatch in candidate evidence rejects that candidate. An unrepresentable temporary/result or short workspace has a distinct computational outcome. The simple formulas use O(n) scalar work, n output coordinates and a constant number of scalar temporaries. Size arithmetic and scalar workspace follow the qualified P16b.2 representation. Dense independent checking costs O(n²). Exact behavior and resource bounds require qualification on actual profiles.

### Local proof

The two dot-product expansions give `xᵀw = ag − ga = 0` and `yᵀw = ab − g² = Δ`. For any `v`, the outer-product definition gives `vᵀBv = c((xᵀv)² − (yᵀv)²)`. Consequently `wᵀBw = −cΔ²`. Expand the unordered pair sum `Σ_{i<j}(x_i y_j − x_j y_i)² = ab − g²` to see nonnegativity in rational Euclidean coordinates. If `Δ > 0`, then `yᵀw = Δ` forces `w ≠ 0`. If `Δ = 0` and `a > 0`, the squared norm identity below forces `w = 0`. If `a = 0`, every `x_i = 0` and the formula gives `w = 0` directly. This proves completeness of the claimed branch within its exact representation and workspace envelope.

## Proposed E0 contract for the small G01 certificate

Require `c > 0`, `a > 0`, and `Δ > 0` before using the normalized margin. They imply `n ≥ 2`. Report unnormalized rational vectors `w` and `u = bx − gy`, exact norm square `aΔ`, and rational margin `m = cΔ/a > 0`. Return the isolated-block inertia `(1,1,n−2)` in positive/negative/zero order. Computation of the rational Rayleigh ratio avoids constructing a unit vector.

For a supplied symmetric rational `E` of shape `n × n`, the following independently checkable conclusions concern the same `w`. Check symmetry before claiming a symmetric target certificate. Derive scalars from the exact supplied matrix or explicitly verified defining representation.

| Test | Acceptance and outcome |
| --- | --- |
| Squared Frobenius bound | Certify negative energy of `B + E` along `w` when `Σ E_ij² < m²`. Include both orientations of off-diagonal entries in the sum. Equality or larger values return inconclusive for this bound. |
| Exact background contraction | Compute `q_E = wᵀEw`. Certify negativity exactly when `q_E < cΔ²`. At equality the direction has zero energy. Above equality its energy is positive. Both outcomes concern the supplied direction. |
| PSD-background interpretation | Apply the same exact contraction to a supplied `P`. Corollary 5.2 presents the case `P ⪰ 0`. A PSD claim requires its own established premise. The signed symmetric background form of the test follows by the local additive identity. |

### Local proof

Expanding the square gives `wᵀw = a²b − 2ag² + ag² = aΔ`. Thus `−wᵀBw/(wᵀw) = cΔ/a`. For `u`, the contractions are `xᵀu = Δ` and `yᵀu = 0`, so `uᵀBu = cΔ²`. Also `uᵀBw = 0` by these contractions. The two directions span `span(x,y)` because their change-of-basis determinant has magnitude `Δ > 0`. The orthogonal complement of this two-dimensional span lies in the kernel of `B`. In a basis with `u,w` followed by a basis of that kernel, the congruence diagonal has one positive and one negative entry and `n−2` zeros. This obtains the inertia by the finite law of inertia without computing eigenvalues.

Apply the entrywise Cauchy–Schwarz inequality to `E` and `wwᵀ`. It gives `(wᵀEw)² ≤ (Σ E_ij²)(wᵀw)²`. Since `m > 0` and `wᵀw > 0`, the strict squared bound implies `wᵀEw < m(wᵀw) = cΔ²`. The direct test follows from `wᵀ(B+E)w = −cΔ² + wᵀEw`. The Frobenius operation and dense contraction each take O(n²) scalar operations. Propose checked dimension arithmetic, a read-only matrix view and explicit arithmetic scratch requirements.

## Proposed reference and control fixtures

Use unbounded `Fraction` as the reference. Form `B_ij = c(x_i x_j − y_i y_j)` densely, contract by the full double sum, and independently compare `Δ` to the unordered minor sum. Independently contract the actual entries of any `B + E`. Keep output comparisons exact even when the candidate arithmetic reports a capacity error.

| Fixture | Exact expected facts |
| --- | --- |
| Transverse | `x=(1,0), y=(1,2), c=1`. Here `(a,b,g,Δ)=(1,5,1,4)`, `w=(0,2)`, `u=(4,−2)`, `wᵀBw=−16`, `uᵀBu=16`, `wᵀw=4`, `m=4`, inertia `(1,1,0)`. |
| Fractional | `x=(1/2,1/3), y=(1/3,1/2), c=3/2`. Here `Δ=25/1296`, `w=(−5/108,5/72)`, `wᵀBw=−625/1119744`, `m=25/312`. |
| Nearly collinear | `x=(1,1), y=(1,1001/1000), c=1`. Here `Δ=1/10⁶`, `w=(−1/1000,1/1000)`, `wᵀBw=−1/10¹²`, `m=1/2000000`. |
| Degenerate and weight cases | Empty vectors, one coordinate, proportional and opposite proportional vectors, and either zero vector give `Δ=0`. At `x=0, y=(0,1), c=1`, the actual block has a negative direction while `w=0`. The transverse fixture with `c=0` or `c=−1` has energy `0` or `16`, respectively. |
| Candidate substitution | Embed the transverse inputs into three coordinates by appending zero. The canonical output is `(0,2,0)`. A mutated output `(0,2,1)` preserves the two contractions and block energy but must fail canonical-witness checking. |
| Resource and shape | Unequal lengths, wrong output length, insufficient scratch and nonsymmetric `E` are rejection controls. For `x=(2⁶³−1,0), y=(0,1), c=1`, the exact invariant `a=Δ=(2⁶³−1)²` exceeds legacy stored components. Record the computational result according to the profile. |

The following background rows use the transverse fixture with `m² = 16`.

| Background | Frobenius square | Exact `wᵀ(B+E)w` | Bound and direct outcomes |
| --- | ---: | ---: | --- |
| `I` | 2 | −12 | Both certify. |
| `diag(4,0)` | 16 | −16 | Bound inconclusive at equality. Direct test certifies. |
| `diag(0,4)` | 16 | 0 | Bound inconclusive. Direct direction has zero energy. |
| `5I` | 50 | 4 | Bound inconclusive. Direct direction is masked. |
| `−5I` | 50 | −36 | Bound inconclusive. Direct signed-symmetric test certifies. |

An exact scratch calculation verified these values and 2,460 additional dense/minor cases over dimensions 0–3, vector entries `{−1,0,2/3}` and weights `{−2,0,3/2}`. These calculations establish the reference values for review. Fixture IDs, candidate checks and qualification receipts remain to be assigned and produced.

## Lean replay and review status

The audited source directly imports `Zeta23.ZeroSide` and `Zeta23.ExceptionalZero.Defs`. Lean v4.33.0-rc2 compiled all 15 exact Zeta23 source files in the local closure against the pinned mathlib cache. The three defining operations, both contractions and both energy theorems have the axiom set `propext`, `Classical.choice` and `Quot.sound` in the fresh compiler output. The `--trust=0` replay produced identical output and pinned the 4,637-module source import closure. The cited cone lemmas remain supporting context for this proposal. Source-admission disposition of the finite specialization and subsequent Rust qualification remain open. [Pinned compiler replay](../../verification/source_audits/p17a/README.md)

[a43]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Explicit_Gram_Witnesses_Off_Critical_Pair_Blocks_2026-08-25_v1_2_PROOFREAD.pdf
[a39]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Complete_Two_Translate_Detectors_Theorem_Core_v0_3_PROOFREAD.pdf
[paper-lean]: https://github.com/HMarcusWH/zeta-23-lean/blob/a47095149377aeec01a0335945fcdcde311f0444/Zeta23/ExceptionalZero/ProbeGramNegativity.lean
[legacy-lean]: https://github.com/HMarcusWH/zeta-23-lean/blob/d649f57310bb05a306d3d488ba019e4ab45b0b20/Zeta23/ExceptionalZero/ProbeGramNegativity.lean
[archive-lean]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/ExceptionalZero/ProbeGramNegativity.lean

## Experimental Rust replay

The standalone Rust prototype uses the existing checked rational arithmetic
and caller-owned output and scratch. It replays 2,472 independent `Fraction`
fixtures in debug and release. Controls cover canonical-witness substitution,
strict Frobenius equality, actual masking energy, and bounded overflow.
For the signed rank-two energy, multiplying by the weight before the second
projection product can preserve an exact result when its unweighted square
would overflow. The direct background contraction also has a separate path
that avoids calculating the full Frobenius norm. Production capacity and
contract admission remain open. [Replay driver](../../verification/p17a/replay.py)

```sh
python3 -B verification/p17a/replay.py
```
