# P21c one-shell classification and regular prefix ledgers

`classify_psd_shell` uses the real rational specialization of the one-shell alternative and witness identities. `regular_shell_ledger` computes the fixed-coordinate specialization of the nested determinant and inertia identities in Paper XXVI §5–6. The implementation uses bounded rational arithmetic on supplied finite matrices. [KernelSafeSchur.lean][kernel] · [SchurNegativeWitness.lean][witness] · [Paper XXVI][paper] · [Lean replay](../../verification/source_audits/p21c/README.md)

## Check the PSD premise

The prepared system binds its verified rank profile to the actual predecessor `A`. The full target is checked entry by entry for the block structure `[A b; bᵀ c]`. A supplied congruence certificate is rechecked against that same predecessor, including original-coordinate reconstruction and rank. A valid certificate with a negative index rejects the PSD premise. A forged PSD certificate is rejected by the congruence checker.

The constructor uses the canonical response API to find either an exact solution in the Euclidean row range or a nonzero coupling with a verified kernel vector. The accepting checker consumes the submitted response or kernel obstruction and recomputes the original equations. It verifies every submitted negative witness by its exact strict quadratic energy on the full target.

## Classification and inertia

| Branch | Checked condition | Successor inertia from predecessor `(r, 0, k)` |
|---|---|---|
| Compatible, positive | `Ax=b`, canonical `x`, `s=c-bᵀx>0` | `(r+1, 0, k)` |
| Compatible, zero | `Ax=b`, canonical `x`, `s=0` | `(r, 0, k+1)` |
| Compatible, negative | `Ax=b`, canonical `x`, `s<0` | `(r, 1, k)` |
| Resonant | `Az=0` and `bᵀz≠0` | `(r+1, 1, k-1)` |

For compatibility, the invertible block triangular change of coordinates `T=[I -x; 0 1]` gives `Tᵀ M T=diag(A,s)`. The regular constructor writes `(-x,1)` with verified energy `s`. A zero shell is positive semidefinite and adds a null direction. A positive shell gives positive definiteness exactly when the predecessor has nullity zero.

For resonance, use predecessor coordinates with its positive subspace and its kernel separated. Eliminating the coupling to the positive block leaves a kernel block with zero quadratic values and a nonzero linear coupling to the shell. One kernel direction paired with the shell gives a two-by-two form of determinant `-(bᵀz)²<0`. The other `k-1` kernel directions have zero shell coupling. The resonant constructor uses `((-1-c)z,2bᵀz)` with verified energy `-4(bᵀz)²`.

For predecessor order `n` and rank `r`, provide output slices of lengths `n,r,n,n+1` for the response, its range coordinates, the obstruction and the negative witness. The workspaces follow the P21a and P21b sizing APIs. A late computational error invalidates the constructor outputs. The checker returns absence for a wrong evidence object and returns errors for failed input premises and unavailable arithmetic or workspace.

## Fixed-order regular ledgers

For the first `i` supplied coordinates, the record contains the Schur scalar, the prefix determinant and the full prefix inertia. The empty prefix has determinant 1 and inertia `(0,0,0)`. The row-wise exact factorization stores $D_j$ on the diagonal and $L_{ij}$ below it. Subtract $\sum_{k<j} L_{ik}D_kL_{jk}$ from the original entry $A_{ij}$. The remainder is $D_j$ when $i=j$ and $L_{ij}D_j$ otherwise. Every previously used pivot is nonzero. The resulting identity `A=L D Lᵀ` holds on every leading principal prefix. The determinant is the product of those pivots and inertia follows by counting their signs. The first zero pivot rejects the ledger, including when a later prefix regains invertibility.

The ledger uses cubic arithmetic work and `n²+n` caller-owned rational entries. Intermediate factors and cumulative determinants must fit the rational profile. The constructor writes no accepted entries on error. The checker recomputes each entry from the supplied matrix and compares it with the whole submitted ledger.

The Schur scalar refers to the supplied frame. In Paper XXVI Proposition 7.1, the physical pivot is the ratio of consecutive frame determinants multiplied by the inverse ratio of consecutive Gram determinants. The exact §11.6 control gives frame ratio −75, Gram determinants 4 and 100, and corrected pivot −3. The ledger records raw coordinate quantities so a physical normalization can retain the actual Gram factors.

The tests cover all 324 scalar-predecessor cases from the build specification with independent principal-minor expectations and full-matrix congruence checks. Larger controls cover canonicality, forged predecessor inertia, exact zero boundaries, rank-deficient compatibility and resonance, an empty predecessor, terminal invertibility with singular prefixes, overflow, and exact Gram correction. [Rust tests](../../tests/p21c.rs)

[kernel]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound3/KernelSafeSchur.lean
[witness]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound3/SchurNegativeWitness.lean
[paper]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Paper_XXVI_Regular_Quartic_Spectral_Flow_Schur_Inertia_FINAL_v1_0.pdf
