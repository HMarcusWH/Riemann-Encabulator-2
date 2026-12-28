# Boardman strong convergence in Lean

[Boardman.lean](../companions/boardman/lean/Boardman.lean) proves the strong convergence conclusion of [Boardman, *Conditionally Convergent Spectral Sequences*](https://www.sas.rochester.edu/mth/sites/doug-ravenel/otherpapers/boardman-SS.pdf), Theorem 8.2, for both target directions in an element presentation of unrolled exact couples of abelian groups. The proof uses the maps of the couple throughout. There is no boundedness, finite generation, uniform stabilization or interval decomposition premise in the whole-plane theorem.

The [integral example and transport proofs](ZETA23-TRANSFER.md#checked-transfers-in-re2) have their own Lean audit. They use the same Boardman definitions and do not extend the executable interval grammar. [Integral compression](INTEGRAL-COMPRESSION.md#run-and-replay) has a separate input format that retains nonunit factors.

## Offline check

Run from the repository root with a local Lean 4.37.1 installation.

```sh
python3 -IB companions/boardman/tests/test_lean.py "$HOME/lean/bin/lean"
```

The [checker](../companions/boardman/tests/test_lean.py) verifies the source hash, compiles in a temporary directory with warnings as errors and checks the transitive axiom report for 106 named declarations, including all 60 theorems. Only Lean's `propext`, `Classical.choice` and `Quot.sound` are permitted. Five negative controls require Lean to reject a vanishing proof about another couple, a truth token in place of a vanishing proof, a certificate about another target, a bound for another couple and a bound valid only on a finite prefix. Positive controls apply the whole-plane certificate in the same context and instantiate the diagonal obstruction with integral coefficients. No Lake project, external libraries, generator or network access are needed.

## What the theorem says

The declarations below are in `RE2.Boardman.Couple`. Lean infers the ambient groups from the couple and target.

```lean
theorem boardman_strong_convergence (target : C.Target T) (cond : C.Conditional target)
    (re : C.REZero) (w : C.WZero) : C.Strong (C.Filtration target)
```

`Group` supplies the subtraction identities of an abelian group. The levels $A^s$ and $E^s$ are subgroups of two ambient groups, indexed by all integers. The maps preserve subtraction and zero. The data include identity, composition, membership and the three image–kernel equalities for consecutive levels. For abstract families one can use ambient products, insert at one coordinate and project before applying a map. The formal theorem takes the resulting data as input.

The element presentations follow §§1 and 5 of the paper. A colimit has compatible structure maps $\eta_s$, every element has a representative and an element represents zero exactly when some earlier transition kills it. A limit has jointly injective compatible projections $\pi_s$, and every coherent thread on every cofinal tail lifts. These are specifications of the target objects. Strong convergence is proved from them.

| Target | Conditional hypothesis | Filtration |
|---|---|---|
| Colimit | The inverse limit and the first derived inverse limit of $A$ vanish | $F^s=\operatorname{im}\eta_s$ |
| Limit | Every element of $A^s$ dies at an earlier level | $F^s=\ker\pi_s$ |

`Strong` gives a decreasing filtration by subgroups, exhaustiveness, Hausdorffness, completeness and a graded comparison at every integer $s$. Completeness means every compatible family of cosets modulo $F^n$ on the cofinal nonnegative levels has a common representative. Hausdorffness gives uniqueness. The graded isomorphism $F^s/F^{s+1}\cong Z_\infty^s/B_\infty^s$ is represented by an additive relation projecting onto both groups of representatives. `Comparison.congruent` proves that two related pairs have equal classes on one side exactly when they have equal classes on the other. The colimit relation pairs $\eta_s a$ with $j_s a$. The limit relation pairs $x\in\ker\pi_s$ with $z$ satisfying $k_s z=\pi_{s+1}x$.

## How the obstructions enter

For countable towers the code uses the product-difference description in §1. Vanishing means that for **every** admissible sequence $y$ there is a **single** solution $b$ with $b_n-f_n(b_{n+1})=y_n$ for every $n$. The formal definitions use this description directly. They do not develop derived functors in an abelian category.

1. `Cycles s r` is $Z_{r+1}^s$, defined by lifting $k_s z$ through $r$ transitions. `REZero` is product-difference surjectivity on this descending tower at every $s$. For an element in the intersection of all images, `liftQ` chooses lifts of increasing depth. Successive differences come from cycles by exactness. Solving the cycle equation corrects the lifts to a common infinitely liftable element one level higher. `threadOfQ` iterates the construction.
2. `Double s r` is $K_\infty A^s\cap\operatorname{Im}^r A^s$. `WZero` expands equation (8.7). Every sequence in this tower becomes a product difference after transport to some earlier $t\le s$. The choice of $t$ may depend on the sequence. Requiring every inner derived limit to vanish would lose this distinction.
3. `colimSeparated` applies that outer vanishing to consecutive differences of representatives of a class lying in every $F^s$. The corrected representatives agree at an earlier level and lie in every image there. The coherent thread from step 1 vanishes by conditional convergence. Separately, `colimComplete` solves the equation on $A$ for lifts of consecutive coset differences.
4. `limitComplete` constructs a compatible thread by diagonal projection. `limitGraded` uses step 1 to lift permanent cycles. In this direction `wholeLimit` proves strong convergence with conditional convergence and $RE_\infty=0$ alone. The extra conclusion about $RA^\infty$ in the paper is outside this theorem.

## Other verified implications

| Declaration | Scope |
|---|---|
| `Tower.mlDifference` | Eventual stabilization of images at each level implies product-difference surjectivity. The proof passes from linear images to affine cosets and constructs a coherent thread. Bounds may depend on the level. |
| `Couple.crossingW` | Lemma 8.1. A rectangle of vanishing actual differentials forces outer vanishing by lifting eventual kernels and stabilizing an earlier double filtration. `DZero` tests a lifted differential modulo page boundaries. |
| `Couple.enteringStrong`, `exitingColimit`, `exitingLimit` | Entering support supplies crossing. Exiting support also supplies cycle vanishing and the derived-limit condition on $A$. |
| `Couple.certificateSound` | Eliminates a typed certificate built from whole-plane, crossing, entering or exiting hypotheses about the same couple and target. |
| `Bars.couple`, `image_iff`, `kernel_iff`, `double_iff` | Construct exact couples for countable direct sums of convex supports with identity transport and a common coefficient group. Optional endpoints allow intervals, either ray and whole lines. A nonzero coordinate in the double filtration requires finite $L\le s$ and $s+r\le R$ when $R$ is finite. |
| `Bars.symmetric_nonzero` | For $[-n,n]$ and a nonzero coefficient, a diagonal sequence survives every earlier transition. Any proposed correction would have infinitely many nonzero coordinates at level zero. This proves $W\ne0$. |
| `recurrence_rectangle`, `Couple.recurrence_crossing_exclusion` | Global zero-preserving window recurrences of orders $d,e$ extend a zero $d\times e$ initial rectangle to the quadrant. The second theorem requires a proof that a zero at $(u,v)$ forces the actual differential from $l-u$ to $h+v$ to vanish. |
| `Couple.gain_exclusion` | An upper bound, an eventual lower bound implied by nonvanishing of $W$, and eventual strict separation imply $W=0$. The obstruction-sensitive lower bound is an independent premise. |
| `Couple.nested_of_nonzero` | If $W\ne0$, every pair of cutoffs admits chains of nonzero crossings of every finite length. |
| `Couple.nested_gain_exclusion` | A uniform cap on the length of these chains forces $W=0$. |
| `Couple.nested_strip_cap` and `Couple.recurrence_nested_bound` | The two strip widths give a cap equal to their maximum. A recurrent zero rectangle certifies the required strips when the differential bridge holds. |
| `Couple.recurrence_gain_strong` | Compose the cap, gain exclusion, conditional target and independently verified cycle hypothesis to infer strong convergence. |

## Tower certificates and graded inputs

Run the [offline audit](../companions/boardman/tests/test_conditions_lean.py) with the pinned compiler. It builds the dependencies and external example in a fresh directory, checks declaration assumptions, then checks generated shear instances and a changed-law rejection.

```sh
python3 -IB companions/boardman/tests/test_conditions_lean.py /absolute/path/to/lean
```

[Stabilization.lean](../companions/boardman/lean/Stabilization.lean) proves `Tower.ml_iff_finiteResidual`. Choose subgroups $S_n$ with integral transition lifts in both directions of the image equality and cover one incoming image at each $n$ by finitely many $S_n$-cosets. This characterizes stabilization. The entry stage may precede the stabilization stage. For finitely generated images, `ml_iff_rank` uses a concrete rank witness. Supply integral generators and a positive multiple of each generator in $S_n$. Taking residues gives the finite cover even in the presence of torsion. An equality of numerical ranks without the transition lifts does not suffice.

`Couple.stableCycles` and `stableDouble` apply the tower theorem to the actual cycle and double-filtration groups. Inner stabilization suffices for $W=0$. The direct outer transition may still kill a surviving inner class. `rankedCrossing` also proves $W=0$ from a bounded natural-valued potential that strictly decreases on actual nested nonzero differentials. A proposed transition graph needs a checked bridge to those differentials.

[Nonperiodic.lean](../companions/boardman/lean/Nonperiodic.lean) proves the shear criterion for any sequence of integral shear coefficients. Cofinal zeros give the horizontal image from the level after a zero. The first square at least $n$ gives absolute source level $\lceil\sqrt n\rceil^2+1$. On an all-one tail, an alternating second-coordinate right hand side forces $3y_k+1$ to be four times its value two steps later, an impossible descent. The [translator](../verification/check_composition_shear.py) binds an explicit polynomial and either square-spaced zeros or a finite list to a theorem about both stabilization and product difference.

[GradedAdapter.lean](../companions/boardman/lean/GradedAdapter.lean) supplies three proof-bearing entry points.

* A filtered cochain complex with degree projections yields `Projections.grading` on its exact couple. The connecting homomorphism sends $[x]$ to $[dx]$ and raises total degree by one.
* An unrolled couple with `Couple.Grading` supplies the exactness lifts in their true degrees. Its `pages` construction checks the differential on representatives modulo boundaries and both transition laws. Page index zero is the first page.
* Direct `Pages` input requires these transition laws and a separate comparison between permanent cycles modulo boundaries and the specified filtration quotients. `Couple.strong_pages` proves agreement with the six fields of `Strong` for the total couple.

`Pages.assemble` handles countable products of shifted degrees with additional proofs of exhaustion and a common boundary stage for each boundary family. Degreewise cutoffs need not be uniform. The separately compiled [external adapter](../companions/boardman/lean/GradedExample.lean) constructs the actual inverse-limit target and proves convergence for arbitrary symmetric integral radii, including $2^n$. This route accepts checked Lean proofs in reviewed modules. It adds no executable callbacks or theorem-name assertions to JSON.

## Causal contractions and targets

[CausalSchur.lean](../companions/boardman/lean/CausalSchur.lean) treats the differential as a matrix of integral operators on streams. The pivot at lag zero supplies an inverse on the current coordinate. Later coefficients use only earlier coordinates. This gives compatible truncations and a filtered contraction on the product. For an explicit admissible pivot the [instance translator](../verification/check_composition_causal.py) reconstructs the coefficient maps and verifies compatibility at every prefix length.

The [product theorem](../companions/boardman/lean/CausalTarget.lean) starts with additional data. The residual must be a matrix $M$ shifted by a single delay $k$. The theorem `strong_product` uses a projection onto the kernel of $M$ to construct the colimit and prove convergence. The theorem `strong_source` transfers the result through a filtered contraction. The benchmark `strong_integral` takes $M=2$ and $k=1$. The first target coordinate is free and the remaining coordinates retain order-two torsion.

[CausalSupport.lean](../companions/boardman/lean/CausalSupport.lean) checks a different target, the direct sum with a finite initial segment. Its `complete_iff` says that both the kernel and cokernel of the repeated coefficient map must vanish for this target to be complete. This test assumes the target model. A proposed change of coordinates still has to preserve finite support.

The [causal composition request](CAUSAL-COMPRESSION.md) distinguishes `compression` from `strong`. A generated Lean receipt covers the former. The generic theorems and their benchmarks are separate from the computational convergence result on a caller's input. The [Schur audit](../companions/boardman/tests/test_schur_lean.py) checks the generic sources and support controls.

## Boundary of formal verification

The original Boardman theorem uses ungraded groups. In particular crossing and half-plane cutoffs are common to the supplied groups. Applying them to a graded model with degree-dependent cutoffs requires the appropriate degreewise decomposition and connecting-map shifts. The Lean interval construction allows arbitrary endpoint functions, including nonuniform lengths, with unsigned maps. The [executable presentations](BOARDMAN-COUPLES.md) also handle signs, different coefficient groups, degree formulas and additional models. The [graded composition instance](COMPOSITION-LEAN.md) now translates one rational source family and its four bars into a checked application. The [integral translator](INTEGRAL-COMPRESSION.md) separately checks filtered equivalence on supported integer inputs. General presentations and arbitrary solver receipts remain outside those translations.

The typed certificate checks the mathematical implication. Computational replay independently checks the finite descriptions and the rules used to establish premises. A matching source digest identifies the theorem source. It does not by itself certify a Rust or Python execution, a global recurrence model, or a proposed bound on an obstruction.
