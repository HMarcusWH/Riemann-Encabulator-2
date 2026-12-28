# Formal composition for a rational family indexed by the integers

The [filtered-family request](../companions/solver/examples/composition/filtered_family.json) asks for strong convergence to the graded colimit in every integer degree. Both obstruction routes now have a proof from the filtered source through [Boardman Theorem 8.2](BOARDMAN-LEAN.md). The result identifies the target as one rational coordinate in every odd degree and zero in every even degree. There is no common last page.

## Reproduce the qualification

Use a local Lean 4.37.1 installation at compiler revision `6be762c4573d467cf3159beda61a8e74cc269a36`. No Lake packages or hosted services are needed.

```sh
python3 -IB companions/boardman/tests/test_composition_lean.py "$HOME/lean/bin/lean"
```

The [test](../companions/boardman/tests/test_composition_lean.py) checks both routes, round-trips the receipts, runs 17 input and receipt rejection tests and 7 Lean rejection tests. It compares 35 pages in the blocks $n=-8,-2,-1,0,1,2,7$ with the existing finite filtered-complex and indexed-couple checkers. These comparisons check actual lifts, bidegrees, page transitions and differential coefficients. For $n=-8$ the unit differential occurs on page 9. The proof of the universal statement is independent of these finite checks.

Each route audits 219 named declarations including 127 theorems. That includes 106 declarations in the existing Boardman module, 74 in the source translation, 35 in the assembly and 4 in the generated instance. The audit checks transitive axiom reports and permits only `propext`, `Classical.choice` and `Quot.sound`.

## From the source to the four bars

[CompositionData.lean](../companions/boardman/lean/CompositionData.lean) interprets the serialized source over Lean's rational numbers. The ordered basis is $x,y,z$. A degree pair means $a+bn$. A level triple means $a+bn+c|n|$. The three rows of the differential matrix specify the three output coordinates. Consequently $d(x,y,z)=(0,x,0)$ and $d^2=0$. The levels of the three generators are $n,B,n$ with $B=n+|n|+1$. The filtration $F^s$ admits a nonzero coordinate exactly when its level is at least $s$.

For a cycle in $F^s$ take the representative $(y,z)$ if $s>n$ and $(0,z)$ otherwise. For an associated-graded class take $(x,z)$ at $s=n$, $(y,0)$ at $s=B$ and zero elsewhere. The proofs `H_quotient` and `E_quotient` identify equality of representatives with equality modulo actual boundaries and modulo $F^{s+1}$ respectively. Both maps are additive and surjective onto the indicated groups. The proofs `induced_i`, `induced_j` and `induced_k` check inclusion, passage to the associated graded and the connecting map on these representatives. In particular $k$ sends the class of $x$ to the class of $y$ with positive sign.

For each $n$ the two coordinates have inclusive supports $[n+1,B]$ and $(-\infty,n]$. Both are in total degree $2n+1$ on the $A$ side. Splitting $n=k$ and $n=-k-1$ gives the four serialized bars. Their triples mean $a+bk+ck^2$. The theorem `all_bars` proves that decoding these endpoints gives the asserted supports for every integer. The exact couple is constructed from those decoded intervals by `Bars.couple`, which proves all three kernel–image identities.

## Strong convergence and assembly

[Composition.lean](../companions/boardman/lean/Composition.lean) identifies the first nonzero differential in each block. It occurs from $n$ to $B$ on page $|n|+1$, carries coefficient $+1$ and is nonzero modulo page boundaries. The survivor $z$ is permanent and represents zero precisely when its coefficient is zero.

Each block has a zero upper tail. This gives a zero inverse limit, zero first derived inverse limit and the separate cycle condition. The colimit map reads the $z$ coordinate. The induced filtration allows $z$ through level $n$. There are two ways to finish the obstruction proof.

- In the direct route the image from $s+r$ is zero for $s+r>B$. Each double filtration has a zero tail. Its product difference is onto, which kills the outer obstruction.
- In the crossing route every differential from $t\le -1$ to $u\ge2$ vanishes. If $n\ge0$ the source is zero. Otherwise $B=1$ and the destination is zero. Lemma 8.1 gives the vanishing.

The selected proof is passed to `boardman_strong_convergence` with that block's conditional and cycle proofs. To assemble the graded answer, `one_block` shows that every homogeneous vector of total degree $m$ is supported at $n=\lfloor m/2\rfloor$. The proofs check the adjacent degree of the differential and compute boundaries using degree $m-1$. The target quotient and filtration are identified from the global homogeneous cycles. The theorem `assemble` restricts the permanent cycles to homogeneous source representatives and proves completeness, separation, exhaustiveness, decreasing subgroup filtration and the graded comparison in every degree. This avoids applying an ungraded completion result to the infinite direct sum of survivor coordinates.

## Receipt and trust boundary

The [independent checker](../verification/check_composition_formal.py) accepts only this exact source and four-bar presentation, target `colimit`, theorem `8.2`, and obstruction strategy `direct` or `crossing`. The API uses the following calls.

```python
source = checker.source_family()
couple = checker.indexed_couple()
args = (source, couple, "colimit", "8.2", "direct")
checker.validate(*args)
receipt = checker.certify(*args, lean=installed_compiler)
checker.check(*args, receipt, lean=installed_compiler)
```

Validation checks the presentation only. Certification generates literal Lean values for the input and bars, then checks `Verified input bars "colimit" "8.2" .direct` or the corresponding crossing assertion. The exported theorem `RE2.Composition.Instance.strong` quantifies over every integer degree. The receipt includes the generated source, dependencies, compiler identity and declaration reports. Replay reconstructs the application from the independent question and compares the entire receipt. It never interprets submitted evidence as executable code. Compiled dependencies may be reused within one process for identical pinned source bytes and compiler. Each instance is checked afresh.

The mathematical proof covers this rational family. Its serializer, JSON parsing, the solver implementation and other filtered families have separate verification boundaries. The application does not qualify the opposite target direction or a claim about a different basis, coefficient ring, filtration or differential.
