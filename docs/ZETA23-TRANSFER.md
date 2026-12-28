# Zeta-23 transfer inventory

The best candidates for integral compression are the two quotient lemmas, the finite spanning argument and the determinant-preserving recombination lemma. Their ring hypotheses allow specialization to $\mathbb Z$. The complex orthogonal response and valuation-based pivot selection need different hypotheses.

## Source and evidence

This audit covers [Zeta-23 commit `c60de92b`](https://github.com/HMarcusWH/zeta-23-lean/tree/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad), tree `b85e60d623a9e3172e33091a1738de678e2677da`. The Git blob IDs and direct import lists of all 18 files match the committed [research graph](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/research/RHRC/graph/README.md). This audit reran both finite control suites below without rebuilding the Zeta-23 Lean modules.

The graph contains **2,719 local modules** and **34,420 source declarations** labelled `SOURCE_DISCOVERY_ONLY`. The 18 files account for 187 of those source entries. Their joint import closure has 1,509 local modules including the 18. None of the 18 is reached from [`Zeta23.lean`](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/Zeta23.lean) by following `IMPORTS` edges. A default root build alone cannot qualify this set.

The 40 compiler records in this selection concern only the two Round 3 Schur modules and the finite parity tower. In the table, **source** counts [indexed declarations](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/research/RHRC/graph/generated/lean_source_declarations.jsonl). **Dependencies** counts distinct *other local modules* reachable through the graph’s `GIT_EXACT` import edges. **Records** counts [compiler dependency records](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/research/RHRC/graph/generated/lean_declarations.jsonl) for the module. These include generated helpers. A zero means the module has no declaration in that particular extract. It says nothing about separate compiler runs.

| Pinned source | Source | Dependencies | Records | Reusable result and necessary conditions |
|---|---:|---:|---:|---|
| [QuotientImageFiltration](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/Zeta23/Step4Compression/Common/QuotientImageFiltration.lean#L22) | 1 | 0 | 0 | `quotient_image_filtration` over any commutative ring, assuming $f(K)\subseteq N$. The source layers live inside ambient quotients. |
| [TruncatedImageFiltration](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/Zeta23/Step4Compression/Common/TruncatedImageFiltration.lean#L13) | 1 | 0 | 0 | For $a\le j$, multiplication by $p^{j-a}$ sends $B+p^a A$ into $B+p^j A$. No splitting or uniformizer is required. |
| [ValuationQuotientPivots](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/Zeta23/Step4Compression/Common/ValuationQuotientPivots.lean#L101) | 4 | 1 | 0 | `integral_span_recombination_matrix` extends a clearing matrix on a subfamily spanning modulo $N$ to the full family with the **same determinant**. This ring-general step assumes a supplied clearing matrix. |
| [ValuationQuotientCompatibility](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/Zeta23/Step4Compression/Common/ValuationQuotientCompatibility.lean#L20) | 3 | 2 | 0 | `exists_irredundant_span_modulo` deletes redundant generators over a commutative ring. Field independence needs the ordered valuation comparison and integral-ratio hypotheses. The third result reorders the pivot conclusion. |
| [PhysicalIndexObstruction](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/Zeta23/Step4Compression/Common/PhysicalIndexObstruction.lean#L54) | 4 | 10 | 0 | The identity satisfies `HasType 2 L 1 id 0` for $L=\mathbb Z\cdot1\subset\mathbb Q$. The separate $\mathbb Z$-linear map $x\mapsto x/2$ fails unit-index containment since $1/2\notin L$. |
| [M48PhysicalQuotientFiltration](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/Zeta23Arithmetic/Research/Step4Compression/Continuation/M48PhysicalQuotientFiltration.lean#L31) | 1 | 1,154 | 0 | Imports `QuotientImageFiltration` and `M48PhysicalIndexTransfer`. For a nonsplit prime, full mark and fixed rational scale it sums actual translates on a finite product before quantifying over the allowed twists. |
| [KernelSafeSchur](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/Zeta23/OPICARound3/KernelSafeSchur.lean#L65) | 15 | 1 | 19 | A finite complex inner-product space and $b\in\operatorname{im}A$ give a unique preimage perpendicular to $\ker A$. The projection criterion needs symmetry. The negative alternative assumes a symmetric successor, PSD predecessor, one-dimensional shell, nonzero shell generator and negative direction. |
| [SchurNegativeWitness](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/Zeta23/OPICARound3/SchurNegativeWitness.lean#L19) | 7 | 2 | 11 | Imports `KernelSafeSchur`. The regular witness has energy equal to the Schur scalar. With nonzero kernel projection the resonant witness has energy $-1$. |
| [QuotientCovolume](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/Zeta23Arithmetic/Research/Step4Compression/S4Q/QuotientCovolume.lean#L7) | 4 | 0 | 0 | Complex block determinant with invertible prefix. The Gram result requires invertible $Y^*Y$ and gives an orthogonal projector, PSD residual and determinant identity. No integral inverse follows. |
| [M25SchurPrice](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/Zeta23Arithmetic/Research/Step4Compression/Continuation/M25SchurPrice.lean#L24) | 2 | 796 | 0 | Through `ActualCovolume`, bounds the Schur determinant at each embedding by $e^{k\beta}$ given a nonsingular prefix and the specified complement norm bounds. Its header says uncompiled. |
| [ColumnLattices](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/Zeta23Arithmetic/Lib/General/LinearAlgebra/ColumnLattices.lean#L31) | 25 | 7 | 0 | `IsValuationPair.smith_normal_form` factors a square matrix over an ambient ring using integral invertible factors and an ambient diagonal. This does not supply a general integer Smith algorithm. |
| [LatticeComplement](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/Zeta23Arithmetic/Lib/General/Algebra/LatticeComplement.lean#L84) | 9 | 58 | 0 | Lattice complements, indices and a discriminant formula under the stated adelic, topology and rank conditions. |
| [M34SmithWord](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/Zeta23Arithmetic/Research/Step4Compression/Continuation/M34SmithWord.lean#L176) | 13 | 48 | 0 | Uses the column lattice result through local-letter imports. A local general linear group at a finite place has a uniformizer-power decomposition and word. The source requests elaboration. |
| [CokernelKillers](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/Zeta23Arithmetic/New/Lift/CokernelKillers.lean#L200) | 23 | 119 | 0 | `killsCokernel_of_isUnramified` uses the Kummer-chart lift ideal, a jump bound, unramifiedness and $p\ge5$. |
| [ParityKernelTower](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/Zeta23/CCM/ParityKernelTower.lean#L69) | 4 | 192 | 10 | A given zero plateau supplies a nonzero seed whose centered extensions remain in the kernel for $n\le m\le N$. The interval is finite. |
| [ParityMomentBridge](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/Zeta23/OPICARound5/ParityMomentBridge.lean#L322) | 28 | 562 | 0 | `fixedMomentParityShortExact` needs $K\ge4$ over $\mathbb C$. The physical charts require positive aperture and are nonunitary. Exactness alone transfers no energy sign. |
| [SchurErrorTransport](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/Zeta23/OPICARound4/SchurErrorTransport.lean#L155) | 16 | 488 | 0 | On the same `Step123NativeOutput` packet, the absolute discrepancy between the finite loss and smooth main term is bounded by the source error budget. |
| [QuarticErrorReduction](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/Zeta23/OPICARound4/QuarticErrorReduction.lean#L376) | 27 | 489 | 0 | Imports `SchurErrorTransport`. The quartic envelope times $e^{ML}$ tends to zero for fixed $M$. Applying the uniform error threshold requires $\delta>0$, $\beta>0$ and sufficiently large prescribed aperture. |

## What survives a quotient

For $f:V\to W$, $A,K\subseteq V$, $N\subseteq W$ and $f(K)\subseteq N$, write $L=K+\ker f+bA$, $T=N+b f(A)$. With quotient maps $q_L,q_T$, the induced $g$ satisfies

$$
g q_L=q_T f,\qquad
\ker g=q_L(f^{-1}T),\qquad
\operatorname{im}g=q_T(\operatorname{im}f),\qquad
g(q_L(aA))=q_T(a f(A)).
$$

There is no assumption $L\subseteq A$. Surjectivity onto the stated image leaves a possible kernel. For M48 the map is $F((x_i))=\sum_i f_i(x_i)$. A tuple can be in $\ker F$ through cancellation even when no individual summand vanishes. Check the assembled map and retain the actual kernel. The truncated-image lemma has a separate consumer, `M48MarkedIntermediate`.

For RE2, a determinant bound or equality of layer dimensions cannot certify an integral filtered contraction. Specify the integral maps, homotopy, filtration and commuting transition maps. Transport the cycle towers and both indices of the kernel-image diagram before asserting preservation of $RE_\infty$ or $W$. No percentage of completion follows from the file or declaration counts.

## Qualification and attribution

* The [R2 handoff](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/verification/step4-pr333/r2-b051-b052/README.md) and [R3 handoff](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/verification/step4-pr333/r3-b051-b052/README.md) mark their candidates uncompiled. Running [R2 controls](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/verification/step4-pr333/r2-b051-b052/controls.py) here passed 11 exact finite, one numerical and three static controls. [R3 controls](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/verification/step4-pr333/r3-b051-b052/finite_controls.py) passed 81 quotient, 30 truncation, 1,792 affine and three special kernel or direction cases plus four parameter checks. Both reports set `proof_acceptance=false`.
* The [Lean 4.35.0 diagnostic](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/verification/s4-m48-generic/receipts/final-stock-diagnostic/scope-summary.json) includes a matching source hash for `ValuationQuotientPivots` among nine compiled theorem bodies. Its consumer, axiom and fresh/alternate kernel checks were incomplete. The [compatibility module](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/verification/s4-s34plus-integration/README.md) was added separately. The [original Gram checks](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/verification/step4-pr333/s4q-review-20261209/HANDBACK.md#5-original-obligations-and-epoch-routing) target Lean 4.33.0-rc2. The [M25 receipt](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/verification/step4-pr333/m25_receipt.json) labels its 39,237 checks synthetic finite controls.
* The three modules `ColumnLattices`, `LatticeComplement` and `CokernelKillers` match the SHA-256 values in the [arithmetic port manifest](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/verification/opica-native-terminal/PORT_MANIFEST.json). Preserve the [port notice](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/Zeta23Arithmetic/PORT_NOTICE.md), [attribution](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/Zeta23Arithmetic/ATTRIBUTION.md) and [Apache-2.0 license](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/Zeta23Arithmetic/LICENSE) for Levent Alpöge, Claude and Anthropic’s [upstream arithmetic](https://github.com/lsernau/grh-lean/tree/72fead102f663d5c7a407964a13dc0cf9d977207). The M25, M34, M48 and physical-index supplements also identify their inherited inputs. This arithmetic lineage is distinct from the [base Zeta-23 fork](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/UPSTREAM_BASELINE.json).
* The [parity candidate gate](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/.github/workflows/rhrc_post299_parity_candidate.yml) specifies a build and axiom checks. The [Paper XXI source map](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/docs/RESULTS_AND_FORMALIZATION.md#a08) describes a lower-obstruction transfer. Neither a workflow definition nor another endpoint’s receipt qualifies a new RE2 implementation.

## Checked transfers in RE2

All 18 reviewed source files are byte-identical on Zeta-23 main at `c60de92b` and the [reviewed PR #346 head](https://github.com/HMarcusWH/zeta-23-lean/tree/0edfc51d70ac5873c35b46bb1721d469bc357e93). PR #346 has a separate tensor proof and replay scope. Nothing in that scope confers a new certificate on these files. The following developments compile against RE2's local Lean 4.37.1 foundation. They use no Mathlib imports.

| RE2 development | What the kernel checks | Scope boundary |
|---|---|---|
| [Quotient layers](../companions/boardman/lean/QuotientLayers.lean) | The representative construction above descends to an additive quotient map with the computed kernel, range and layer image. The truncated-image implication takes $a\le j$ and stability of $B$ under $p$. | RE2 uses subtractive abelian groups and additive actions commuting with $f$. A module and scalar action specialize this statement. The conclusion `Linear` in RE2 means preservation of zero and subtraction. |
| [Filtered unit elimination](../companions/boardman/lean/IntegralSchur.lean) | Integral basis inverses, diagonalization, reconstruction, filtration constraints, a nonsolvable instance, and the cokernel with its additive law. | The stated two-by-two matrix, including a proof that a different flag makes the reduction impossible. |
| [Transport](../companions/boardman/lean/ObstructionTransport.lean) | A retraction of exact couples transports vanishing of the cycle and whole-plane obstructions, ordinary limits, derived limits and colimits. With retractions in both directions the vanishing criteria are equivalent. | The maps are additive at every level. They commute with $i,j,k$, respect the connecting shift and split on the represented subgroups. The result concerns vanishing. It does not construct an isomorphism of the obstruction groups. |
| [Integral exact couple](../companions/boardman/lean/IntegralCouple.lean) | The original filtered representatives, parity transition, target, delayed differential and strong convergence by 8.2 for each integer block. | One compatible family of two-term complexes. The proof does not justify eliminating an arbitrary infinite sequence of blocks. |

For the transport theorem, lift an entire sequence through the section. A witness for vanishing on the larger couple gives a coboundary. Project it back using the splitting identity. In the case of $W$, the level $t\le s$ can depend on the sequence. Naturality of $i$ gives the required equation at that same $t$. Separate levelwise choices do not establish this property. The test suite constructs morphisms in both directions between two couples with different $W$ vanishing behavior, ruling out that weaker hypothesis.

### The unit-pivot example

Use target rows for the following displayed matrices. The existing `based_homology` interface serializes **columns**. Set

$$
D=\begin{pmatrix}1&1\\1&3\end{pmatrix},\qquad
P=\begin{pmatrix}1&-1\\0&1\end{pmatrix},\qquad
Q=\begin{pmatrix}1&0\\1&1\end{pmatrix}.
$$

Then $Q^{-1}DP=\operatorname{diag}(1,2)$. The surviving map is multiplication by two. With $p_0(x,y)=y$, $p_1(u,v)=v-u$, $i_0(a)=(-a,a)$, $i_1(b)=(0,b)$ and $h(u,v)=(u,0)$, the identities are $pi=1$ and $ip=1-dh-hd$. The response to $(u,v)$ exists integrally exactly when $v-u$ is even. The obstruction for $(0,1)$ has order two. Over the rationals the same complex is acyclic.

For decreasing coordinate weights $(a,b)\to(c,d)$, the exact condition for these maps and homotopy is $b\le a=c\le d$. The differential alone preserves the flag $(0,0)\to(1,0)$, but at level one the original source and the retained target vanish while the original target is nonzero. Even changing the retraction cannot repair that reduction with retained weight zero.

For $n\in\mathbb Z$ assign source weights $(n,n)$ and target weights $(n,U)$ with $U=n+|n|+1$. The filtered cokernel is

$$
H^1(F^s)=
\begin{cases}
\mathbb Z/2 & s\le n,\\
\mathbb Z & n<s\le U,\\
0 & U<s.
\end{cases}
$$

The map from level $n+1$ to $n$ is reduction modulo two. It has no additive section. This is the reason a free bar and a separate cyclic bar with signed unit transitions would give the wrong calculation. The page differential from $n$ to $U$ is multiplication by two. `no_uniform_page` proves there is no common last page. `integral_benchmark` applies the colimit criterion at every $n$. The nonzero colimit excludes the conditional limit direction. A single completed infinite totalization would need its own assembly and support proof.

### Reproduce the checks

Use the trusted Lean executable directly, with the [solver built from the same checkout](SOLVER_COMPOSITION.md#run-it-offline).

```sh
python3 -IB companions/boardman/tests/test_schur_lean.py "$HOME/lean/bin/lean"
python3 -IB companions/solver/tests/test_integral_schur.py "$solver"
```

The four new Lean modules contribute 140 named declarations including 83 theorems. The audit also checks the 106 existing Boardman declarations and six test declarations, with only `propext`, `Classical.choice` and `Quot.sound` permitted. The finite cross-check exercises Rust construction and independent Python replay of four homology and 196 membership computations on $D$ and the residual, over $\mathbb Z$ and $\mathbb Q$.

### SC00–SC12 implementation

See [integral compression](INTEGRAL-COMPRESSION.md) for the example, accepted grammar, qualification commands and proof inventory. The original four-module benchmark above remains a separate convergence result. Six additional modules extend it.

| Development | Result |
|---|---|
| [FilteredContraction](../companions/boardman/lean/FilteredContraction.lean) | Builds exact couples from a filtered differential, projects and reconstructs actual classes, and keeps both target directions and the target filtration. |
| [CompressionLayers](../companions/boardman/lean/CompressionLayers.lean) | Applies both transferred quotient statements. For the split projection the full source kernel is removed, with an explicit inverse on the quotient and the prescribed marked layer. |
| [ObstructionIso](../companions/boardman/lean/ObstructionIso.lean) | Constructs additive isomorphisms of finite pages, the permanent page, derived limits of cycles, both indices of the kernel-image diagram and its outer colimit. |
| [IndexedCompression](../companions/boardman/lean/IndexedCompression.lean) and [Completion](../companions/boardman/lean/Completion.lean) | Assemble a family of checked contractions on sums, products and restricted products. Eventual vanishing of the filtration on each block identifies the last model with the inverse limit of finite-support quotients. |
| [IntegralCoordinates](../companions/boardman/lean/IntegralCoordinates.lean) | Supplies finite free coordinate groups and checks level comparisons on both integer rays for the generated source instance. |

The [existing matrix tower provider](../companions/boardman/src/towers/matrix.rs) also has its own periodic block section and two-step reconstruction. Those solve the specified product-difference equations. They provide no automatic filtered homotopy or convergence transfer for another input.

### Beyond independent blocks

The [three additional integral checks](SOLVER_COMPOSITION.md#compare-three-integral-questions) draw on the distinction between ambient and quotient data. For a presented map the solver tests whether a column lies in the span of the others **modulo the target relations**. Its [independent verifier](../verification/check_ic_presented.py) checks the retained generators and descent through the source relations. This works over the integers using Smith identities and integral lifts, without assuming the valuation hypotheses of the upstream selection lemmas.

For [causal compression](CAUSAL-COMPRESSION.md) the [new Lean argument](BOARDMAN-LEAN.md#causal-contractions-and-targets) reconstructs the inverse on every prefix. The convergence theorem has additional conditions on the residual. These constructions and the [cyclic tower calculation](BOARDMAN-TOWERS.md#a-cyclic-tower-through-the-composition-planner) are implemented in RE2. The upstream source counts above are unchanged.
