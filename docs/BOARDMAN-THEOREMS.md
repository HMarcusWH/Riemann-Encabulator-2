# Boardman theorem selection

[Specification](BOARDMAN.md) · [Boardman, original paper](https://www.sas.rochester.edu/mth/sites/doug-ravenel/otherpapers/boardman-SS.pdf) · [Theorem implementation](../companions/boardman/src/theorems.rs) · [Independent replay](../verification/check_solver_boardman.py)

The reference numbering below follows the paper. Write $G_c=A^{-\infty}=\operatorname{colim}_s A^s$ and $G_l=A^\infty=\lim_s A^s$. Write $R$ for the first derived inverse limit. Exactness and the direction of every transition are prerequisites throughout. The filtration on $G_c$ is the image of $A^s$, while the filtration on $G_l$ is the kernel of projection to $A^s$.

## Supported inferences

| Rule | Required evidence | Output |
|---|---|---|
| Definition 5.10 | For $G_c$, both $G_l=0$ and $RA^\infty=0$. For $G_l$, $G_c=0$. | Conditional convergence to that target. |
| 6.1 | No terms in columns $s>0$ and zero opposite target. Exiting support implies derived vanishing on the inverse tail. | Strong convergence. |
| 7.1 | No terms in $s<0$, conditional convergence and $RE_\infty=0$. | Strong convergence. |
| 7.3 | Entering support, conditional convergence to $G_c$, $RE_\infty=0$. | Strong convergence to $G_c$. This route uses the forward implication. |
| 7.4 | Entering support and zero colimit, hence $A^s=0$ for $s\le0$, and $RE_\infty=0$. | Strong convergence to $G_l$ and $RA^\infty=0$. |
| Lemma 8.1 | For each source total degree, a justified quadrant where every crossing differential vanishes. | $W=0$. An unsupported crossing argument leaves the direct route available. |
| 8.2 | Conditional convergence to either target, $RE_\infty=0$ and $W=0$. | Strong convergence to the selected target in every degree of the presentation. |
| 8.3 | Two conditional couples with the same target direction. A morphism inducing isomorphisms on $E_\infty$, $RE_\infty$ and $W$. | A strict filtered isomorphism. The executable maps are permutations or projections and inclusions on matching survivors. |
| 8.10 | With conditional convergence to $G_c$, strong convergence is equivalent to joint vanishing of the two obstructions. | A direct nonzero obstruction can disprove strong convergence in this case. |
| 8.13 | With $G_c=0$, joint vanishing implies **both** strong convergence to $G_l$ and $RA^\infty=0$. | A nonzero obstruction alone cannot distinguish which conjunct fails. |
| `whole_limit` | Exact couple, genuine inverse limit $G_l$, zero colimit and $RE_\infty=0$. | Strong convergence to $G_l$ alone by `Couple.wholeLimit`. |

Use `theorem="auto"` to try the support tests in order 6.1, 7.1, then the whole-plane route 8.2. The support checks use column zero as origin. Normalize a different origin in the mathematical input, preserving all indices. Direct finite convergence remains a separate provider.

With both `theorem` and `obstruction` set to `"auto"`, the inverse-limit route falls back to `whole_limit` when 8.2 lacks $W=0$ and all the other premises hold. The solver recomputes the exact couple and target filtration for the same graded presentation and checks the direct comparison. The proof retains the $W$ and $RA^\infty$ diagnostics. For example, the family of integral intervals $[-n,n]$ has both obstructions nonzero and still converges strongly to the inverse limit. Forced 8.2 and 8.13 remain inconclusive there. This is theorem selection, not discovery of a new condition.

To request the weaker result explicitly, use `theorem="whole_limit"` or allow `boardman_whole_limit_v1` in a composition on an `indexed_couple` with `target="limit"`. Its three inference parents certify exactness, conditional convergence to that limit and derived cycle vanishing. Its obstruction route is `not_required`. It never adds an $RA^\infty=0$ conclusion.

For rules requiring $W$, use `obstruction="auto"`, `"crossing"`, `"direct"` or `"omit"`. Automatic selection prefers a certified crossing bound. Direct evaluation constructs the inner obstruction and checks its transitions into the colimit. Omitting the certificate deliberately leaves these rules unresolved. It never sets $W$ to zero.

In the fold example on pp. 26–27, completion changes the inverse-limit hypotheses without changing the differentials. The completed example has $RE_\infty=0$ and $W\ne0$. Its target has a nonzero intersection of all filtration terms. The [regression test](../companions/boardman/tests/theorems.rs) exercises both completions and the limit-direction countercontrol.

See the [formal inventory](BOARDMAN-LEAN.md) before citing a rule as kernel-checked. In particular, checking the numerical or symbolic hypotheses of a published rule is distinct from formalizing that rule.
