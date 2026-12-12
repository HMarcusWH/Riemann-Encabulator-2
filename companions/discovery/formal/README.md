# Exact certificates for linear discovery

The six theorem statements in [Targets.lean](Targets.lean) quantify over vector spaces over an arbitrary field. The discovery companion uses finite rational matrices. The field assumptions allow projection, exact affine differences and extension of a linear map from a subspace. The theorems make no numerical stability claim.

| Lean theorem | Checks and consequence |
|---|---|
| `fibre_criterion` | `D x = D y` forces `C x = C y` exactly when `ker D ≤ ker C`. The latter is equivalent to the existence of a linear decoder `C = L ∘ D`. The decoder is unique on the range of D. |
| `word_sound` | For each operator label i, verify `D ∘ Aᵢ = Rᵢ ∘ D` and also verify `C = L ∘ D`. The output is preserved for every finite sequence of labels, including the empty sequence. |
| `compose_sound` | Given coherent operator labels and exact commuting checks for D and E, `E ∘ D` is a valid intertwiner for the outer pair of systems. The input of E must be the actual codomain of D and its intermediate operator must be R. |
| `minimal_reduction` | Add a checked reconstruction of D x from a specified indexed family of output readouts along words. Then equality under D is exactly equality of all finite-word readouts. Every other linear reduction with the same intertwining and output checks factors D through its own observation map. The implementation uses a finite list, while the statement permits general index types. |
| `evidence_sound` | With a feasible witness `A x = b`, a dual factorization of C through A determines the exact scalar. A direction z with `A z = 0` and `C z ≠ 0` gives the distinct feasible targets `C x` and `C (x + z)`. |
| `inconsistency_sound` | A left witness with `dual ∘ A = 0` and `dual b ≠ 0` rules out every solution to the original equations. |

These are classical linear algebra and observability facts. They support model-aware reuse of exact certificates. In a finite-dimensional implementation, the row span of all target rows and their successive right actions by the input matrices is the least common invariant row space containing the target rows. One way to realize the reconstruction premise of `minimal_reduction` is to retain an independent subset of the generated word rows as D. Reconstruction then selects the corresponding output coordinates. If the rows are replaced by linear combinations during search, track that change when claiming minimality. Closure alone proves correctness but does not prove minimality. For finite dimension, the factorization conclusion also gives the rank inequality by ordinary rank monotonicity of a composite.

The formal result about all words concerns exact finite words of unbounded length. It supplies neither an asymptotic spectral guarantee nor a statement about convergence on infinite trajectories. The proof covers certificate semantics. The search implementation, parsing, resource budget and finite arithmetic are covered by separate software evidence. No claim follows about finding a short route for arbitrary mathematical inputs.

Lean's `evolve` executes transitions on a column state in chronological list order. The Python JSON convention applies right actions to the target row in list order. For an input word `[i,j]`, the row expression is `h Aᵢ Aⱼ x`, so the corresponding Lean word is `[j,i]`. This distinction matters for noncommuting operators. Closure for all words is invariant under reversal.

## Proof dependencies and replay

The successfully elaborated statements were committed before writing the proof bodies. Their digest is `a505c3ba59e32d619d19d6a1a140e3ea2f3747cd12f3c0e621f4df8deb3eefc7`. The commitment is a local content hash.

The proof of the fibre criterion uses Mathlib's kernel quotient, its isomorphism with the range, and linear extension. The proof of word preservation is induction on the list of transitions. Composition uses the two commuting equalities at the same intermediate operator. For minimality, word preservation gives one implication and the supplied reconstruction gives the other. Any sound alternative reduction E therefore has `ker E ≤ ker D`, so the fibre lemma yields a linear decoder for D. The remaining proofs substitute the original equations or add a null vector.

Lean 4.33.0-rc2, commit `d8b18978322de05a8f3dba51ef03cf5461676c17`, compiled the proof in 14.251 s with warnings treated as errors. A separate `leanchecker` process replayed the module in 41.219 s. The exact dependency revisions are in [dependencies.json](dependencies.json). The fibre criterion and minimality depend on `propext`, `Quot.sound` and `Classical.choice`. The other four depend on `propext` and `Quot.sound` only. Before freezing the declarations an initial syntax check caught a reserved token used as a parameter name. It was renamed before the successful statement-only run. The first complete theorem attempt passed.

From this directory, check the archived source, flags, dependency hashes, axiom lists and run statuses with the standard library.

```text
python -B audit.py
```

For a fresh kernel replay, use the actual `lean` inside the pinned toolchain and a prebuilt Lake package directory. The script checks the Git revision of each dependency. It also needs `leanchecker` alongside `lean` and an unused output path.

```text
python -B replay.py PATH_TO_PINNED_LEAN PATH_TO_PREBUILT_LAKE_PACKAGES NEW_RECEIPT_DIR
```

The archived receipts are evidence for the recorded build. Their offline audit verifies integrity. Executing `replay.py` performs a fresh proof check against the prebuilt imports.
The packaging step normalized line endings in the dependency manifest and textual receipt metadata. The receipt preserves the earlier hash alongside the current hash. The dependency values, checked Lean source, proof target and compile and recheck logs retain their original contents.
