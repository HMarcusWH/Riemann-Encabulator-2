# Transfer from entry enclosures to a source lower bound

Let $H$ be the true finite source matrix, $M$ an exact rational midpoint interpreted over $\mathbb{R}$, and $R$ a symmetric radius matrix. The required entry claim is $|H_{ij}-M_{ij}|\le R_{ij}$. Every row sum of $R$ must be at most $\delta$. Then

$$
\left|x^\mathsf{T}(H-M)x\right|
\le \delta \sum_i x_i^2 .
$$

The proof bounds each summand by $R_{ij}(x_i^2+x_j^2)/2$. The row sum bound applies to each of the two squared terms after using radius symmetry. The two Lean declarations are:

| Declaration | Conclusion |
| --- | --- |
| radiusTransfer | The coordinate bound above, for any finite index set and real matrix. |
| lowerTransfer | A strict lower inequality for the midpoint at shift $a+\delta$ gives the strict lower inequality for the source at shift $a$ on every real vector of positive squared norm. |

The pilot reconstructs the rational shifted midpoint and supplies a positive-definiteness certificate for it. To use these theorems, the entry enclosures must refer to the same $H$, $M$, $R$, and order of coordinates. The source identity and analytical remainder bounds establish the entry premise and are separate from this transfer. The pinned Zeta23 theorems decompose the source matrix into pole, Archimedean and prime channels at the stated normalization. They do not model execution of the interval evaluator. The theorem here concerns real quadratic forms in the Euclidean coefficient metric. Casting rational matrix entries, extending to complex vectors, or changing the physical metric requires the corresponding identification. [Canonical source decomposition](https://github.com/HMarcusWH/zeta-23-lean/blob/f6471f0e2027e2aaaca1315e0768826ee01e5840/Zeta23/CCM/CanonicalSourceChannels.lean)

## Replay

The target statements were elaborated with warnings as errors and locally committed by SHA-256 before writing the proofs. The Lean build is pinned to 4.33.0-rc2, compiler revision d8b18978322de05a8f3dba51ef03cf5461676c17, and the same Mathlib dependency graph as the original analytical companion. To run locally with the matching Lean executable, sibling leanchecker and prebuilt Lake package directory, use a fresh destination.

~~~text
python -B replay.py audit
python -B replay.py run PATH_TO_LEAN PATH_TO_LAKE_PACKAGES FRESH_RECEIPT_DIR
python -B replay.py audit FRESH_RECEIPT_DIR
~~~

Both declarations depend on propext, Classical.choice and Quot.sound. The receipt audit checks the retained target, proof, dependency, driver and log digests. The replay run repeats elaboration and uses the stock leanchecker to recheck the compiled module in a separate process. These records verify the theorem under its stated premises. [Targets](Targets.lean) · [Verification receipt](verified/runs.json)
