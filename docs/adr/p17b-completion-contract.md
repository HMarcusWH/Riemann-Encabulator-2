# Proposed E0 and E1 dossier for codimension-one completion

P17b certifies a two-sided coefficient-sum form for a supplied symmetric rational matrix. This proposal covers v1.8 §§7.2 and 14.4. Production work requires qualified P16b.2 and reviewed source and contract evidence.

## Source authority

Marcus Hermansson’s *Scalar-Defect Reduction for Finite Weil–CCM Dictionaries*, A42, has 425,210 bytes and Git blob `c5415765e8a657647fba9b175bad7030ca1d88eb` in the mounted PDF and the pinned archive. Printed pp. 5–6 and 9–10 were inspected as rendered pages. Lemma 3.1 gives the pivoted second difference. Proposition 3.2 gives the completion vector, full entry representation and rank bound. Corollary 3.3 gives the constant-diagonal case. The manuscript attributes the isolated linear algebra as elementary. Sections 4–6 apply it to a particular dictionary by establishing additional analytic premises. [A42 pinned manuscript][a42]

GitHub reports blob `a43c36055ce25fd521c512f7d018fa1b47e5351e` for `Zeta23/CCM/CodimOneMatrixCompletion.lean` at the manuscript pin `317958bb495e2fe603c047480342d24fb0932519`, historical research pin `d649f57310bb05a306d3d488ba019e4ab45b0b20`, and archive pin `24895bed922d8a24ed8937c1cac56547260d4ddf`. Its source was read in full. [Manuscript pin][paper-lean] · [Historical pin][historical-lean] · [Archive pin][archive-lean]

| Declaration | Statement read at the pin |
| --- | --- |
| `Zeta23.CCM.codimOneRealPairing` | Bilinear `uᵀAv` with real vectors embedded in complex coordinates and `A : Matrix ι ι ℂ`. |
| `Zeta23.CCM.codimOneBasisDiff` and `Zeta23.CCM.sum_codimOneBasisDiff` | Defines `d_i = e_i − e_p` and proves its coefficient sum vanishes. |
| `Zeta23.CCM.codimOneRealPairing_basisDiff` | On a finite decidable index type, pairing two pivoted probes gives `A_ij − A_ip − A_pj + A_pp` for any complex matrix. |
| `Zeta23.CCM.codimOne_entry_identity_of_basisDiff` | The vanishing pivot-pair hypothesis forces `A_ij = A_ip + A_pj − A_pp`. |
| `Zeta23.CCM.codimOneCompletionVector` | Returns `i ↦ A_ip − A_pp/2`. |
| `Zeta23.CCM.codimOneMatrixCompletion_of_basisDiff` | Entrywise transpose symmetry and vanishing of every pivot-pair contraction give `A = 1aᵀ + a1ᵀ` with that canonical vector. |
| `Zeta23.CCM.rank_codimOneMatrixCompletion_of_basisDiff_le_two` | The same premises give `A.rank ≤ 2` via factors of widths two. |

Propose `ADAPTED / FORMAL_SOURCE` for the symmetric rational completion. Embed `Fin n` entries of `ℚ` in `ℂ` and the rational probe vectors in `ℝ`. The finite sums, transpose symmetry and half-pivot formula coincide by exact injective field coercions. Propose `ADAPTED / PAPER_DERIVATION` for the constant-diagonal consequence, with the local proof below. The rank bound follows directly from factorization over `ℚ`. Complex Hermitian completion, particular dictionary equalities and inertia of the completed block require separate source and contract review.

## Proposed E0 surface

| Operation | Domain and result |
| --- | --- |
| `check_zero_sum_restriction(A,p)` | For a nonempty square rational `A=Aᵀ` and `0 ≤ p < n`, evaluate each exact second difference `D_ij = A_ij − A_ip − A_pj + A_pp`. Report a match exactly if every checked difference is zero. A verified nonzero difference identifies nonmatching mathematical data. |
| `completion_vector_into(A,p,out)` | Validate the same domain and output length `n`. Verify the restriction, then compute `a_i = A_ip − A_pp/2` and check every original entry against `a_i+a_j`. A successful result carries the unique exact completion vector and its rank-at-most-two conclusion. |
| `check_completion(A,a)` | Validate a symmetric nonempty square matrix and candidate length `n`. Independently verify all entries, including the diagonal, against `a_i+a_j`. A mismatch rejects that candidate. |
| Structured quadratic, proposed supporting operation | Given a verified completion and exact rational `x` of length `n`, evaluate `2(Σ x_i)(aᵀx)` with checked arithmetic. This has a separate public scope and resource review if exported. |

The empty matrix has no valid pivot. At `n=1, p=0` the zero-sum subspace is trivial, with completion `a_0=A_00/2`. A constant diagonal `δ` after successful completion gives `A=δJ` with `J=11ᵀ`. The rank is zero if `δ=0` and one if `δ≠0`.

Validate shape, symmetry, pivot, output length and scratch before writing the output. Report an established failed equality separately from invalid domain and typed arithmetic/workspace failure. A later error invalidates any partially filled output and emits no accepted witness state. Nested scans use O(n²) scalar operations, an n-entry output vector, and scalar scratch from the qualified P16b.2 backend. The structured quadratic uses O(n) scalar operations. Record evaluation order and exact storage/temporary/output bounds before qualification. For example, compute the second difference as the difference of two column differences. Pivot-index rows and columns vanish algebraically.

## E1 finite proof

For `d_i=e_i−e_p`, expand `d_iᵀA d_j` to obtain the stated four entries. For a sum-zero vector `x`, its pivot coordinate equals `−Σ_{i≠p}x_i`, giving `x=Σ_{i≠p}x_i d_i`. Bilinearity then gives that the entire sum-zero restriction vanishes exactly when all pivot pairings vanish. Choosing a different pivot leaves this property unchanged.

A zero second difference yields `A_ij=A_ip+A_pj−A_pp`. By symmetry, `A_pj=A_jp`, giving `A_ij=a_i+a_j` after splitting the last term in half. Conversely, substituting `A_ij=a_i+a_j` makes every second difference zero. The diagonal yields `a_i=A_ii/2`, proving uniqueness and independence of the pivot. It also gives the independent criterion `2A_ij=A_ii+A_jj`. These identities use an exact field with an invertible `2`, as in the proposed rational representation.

Factor `A=[1 a] [aᵀ; 1ᵀ]` through two rational coordinates, giving rank at most two. If the diagonal is constant, every `a_i=δ/2`, giving the all-ones matrix factorization and rank at most one. For arbitrary `u,v`, expansion gives `uᵀAv=(Σu_i)(aᵀv)+(aᵀu)(Σv_i)`, which yields the structured quadratic formula.

## Proposed reference and control fixtures

Use unbounded rational arithmetic to form the pivoted basis vectors and contract them against the actual matrix by a dense double sum. Independently recover the candidate from `A_ii/2`, reconstruct every matrix entry, and use rational row reduction to verify rank in fixture results. The primary constructor retains its pivot-based formula.

| Fixture | Expected result |
| --- | --- |
| Fractional, all pivots | `a=(1/2,−3/2,2/3)` gives rows `(1,−1,7/6)`, `(−1,−3,−5/6)`, `(7/6,−5/6,4/3)`. For every pivot recover the same vector and rank two. For `x=(2,−1,3)`, both dense and structured quadratic give `36`. |
| Singleton and capacity | `A=[1]` gives `a=(1/2)` at pivot zero. With `A=[1/(2⁶³−1)]`, the restriction holds and the exact completion denominator `2(2⁶³−1)` exceeds signed-64-bit storage. Profile-dependent capacity is separate from the exact property. |
| Constant diagonals | `−(3/2)J_3` completes to `(−3/4,−3/4,−3/4)` with rank one. The zero matrix completes to the zero vector with rank zero. For `I_3` the second difference at `(1,1)` with pivot zero is `2`, exposing the need to check the restriction even with constant diagonal. |
| Asymmetric input | `A=[[0,1],[0,1]]` has all zero pivot second differences. Reject on symmetry before construction. |
| Symmetric false input | Add `1/10` to entries `(1,2)` and `(2,1)` of the fractional fixture. With pivot zero the associated second difference is `1/10`. Diagonals and pivot column alone accept an incorrect reconstruction. |
| Candidate substitution | For `A=J_2`, candidate `a=(0,1)` agrees in both off-diagonal entries but fails diagonal reconstruction. The correct vector is `(1/2,1/2)`. |
| Shape and workspace | Exercise empty and rectangular matrices, out-of-range pivots, mismatched candidate/output lengths and insufficient scratch. Validate state after failure and distinguish those outcomes from an exact `D_ij≠0`. |

Exact scratch calculations confirmed these arithmetic reference values. The finite sweep checked 2,244 matrix/pivot pairs for dimensions 1–3 with symmetric entries in `{−1,0,1}`. All dense-probe and diagonal-criterion results agreed, including 40 completion pairs. Independent rational row reduction verified their rank. Fixture IDs, candidate checks and qualification receipts remain open.

## Lean replay and approval status

The module immediately imports `Zeta23.CCM.DictionaryAnalysis` and `Mathlib.LinearAlgebra.Matrix.Rank`. A fresh source replay compiled the original module and its pinned project closure in topological order, 24 modules in total. The sparse checkout was archive commit `24895bed922d8a24ed8937c1cac56547260d4ddf` and tree `8ede84c302a7e312f4dc4d6f4de965b57c5ed7e2`. It used Lean `v4.33.0-rc2` compiler commit `d8b18978322de05a8f3dba51ef03cf5461676c17` and Mathlib `51e6992efd06126df61a496bebf8f49482a4e129` with its corresponding cache.

A separate `lean --trust=0 Audit.lean` run imported the original module and checked five exact declaration types and their transitive axioms. The basis pairing, entry identity, completion vector, completion theorem and rank theorem each reported `propext`, `Classical.choice`, and `Quot.sound`. The command exited successfully. Historical A42 describes successful validation at its own source revision. The fresh audit concerns the selected 2.0 archive revision. [A42 formal correspondence][a42]

[Pinned compiler replay](../../verification/source_audits/p17b/README.md)

This evidence is ready for source review. Approval of the finite specialization, exact operation IDs, implementation and independent qualification remain separate milestones.

[a42]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Scalar_Defect_Reduction_Finite_Weil_CCM_Dictionaries_2026-08-30_v0_1_PROOFREAD.pdf
[paper-lean]: https://github.com/HMarcusWH/zeta-23-lean/blob/317958bb495e2fe603c047480342d24fb0932519/Zeta23/CCM/CodimOneMatrixCompletion.lean
[historical-lean]: https://github.com/HMarcusWH/zeta-23-lean/blob/d649f57310bb05a306d3d488ba019e4ab45b0b20/Zeta23/CCM/CodimOneMatrixCompletion.lean
[archive-lean]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/CCM/CodimOneMatrixCompletion.lean

## Experimental Rust replay

The standalone prototype checks all basis-difference entries, stages the
canonical vector in caller scratch, and verifies the full reconstruction before
writing the caller's output. The independent replay covers 2,254 exact cases
and five targeted Rust controls, including arithmetic failure after partial
scratch work. Both Rust 1.85.0 and 1.85.1 passed debug and release. Production
capacity and contract admission remain open.
[Replay guide](../../verification/p17b/README.md)

```sh
python3 -B verification/p17b/verify.py
```
