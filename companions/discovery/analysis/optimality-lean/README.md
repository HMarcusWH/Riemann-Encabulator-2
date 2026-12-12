# Real scalar optimization and dual certificates for hidden rank

The [aggregate-rank companion](../minrank.py) solves a constrained energy problem. Two separately frozen sets of statements address the scalar mathematics used in search and replay. [Targets.lean](Targets.lean) and [dual/Targets.lean](dual/Targets.lean) were independently elaborated under warnings-as-errors and hashed locally before writing their respective proofs. Each replay driver pins the expected SHA-256 of its target. These are local commitments.

## Search

For real capacities $r,p>0$, a total $T\ge 0$ and cap $a\ge 0$, write

$$C(y)=y^2/r+(T-y)^2/p,\qquad x=\min\{a,Tr/(r+p)\}.$$

The four Lean declarations in [the first module](verified/Proof.lean) establish the following results.

| Declaration | Guarantee |
|---|---|
| feasible | $0\le x\le T$ and $x\le a$. |
| strong_gap | For all real $T,a$ and $y\le a$, the scaled excess cost $rp(C(y)-C(x))$ is at least $(r+p)(y-x)^2$. |
| clipped_minimum | $C(x)\le C(y)$ for every $0\le y\le T$ with $y\le a$ under the original input hypotheses. |
| unique_minimum | For real $T,a$ and $y\le a$, equality of costs holds exactly at $y=x$. |

The proof separates the interior stationary point from the clipped endpoint. After clearing positive denominators, the difference between the two sides of the gap inequality is $2(y-x)((r+p)x-Tr)$. It vanishes in the interior case. At the cap both factors are nonpositive. This gives a quantitative check on the effect of moving away from the minimizer.

## Independent lower-bound witness

The [second set of statements](dual/Targets.lean) works with nonnegative real capacities $r,p$ and nonnegative block energies $e,f$. Assume squared traces obey $x^2\le re$ and $z^2\le pf$, with $x\le a$ and $T\le x+z$. Then for all slopes $0\le u\le v$,

$$2(vT-(v-u)a)-ru^2-pv^2\ \le\ e+f.$$

The slope_bound lemma derives $2ux-ru^2\le e$ by completing a square for positive $r$. For $r=0$ the trace must vanish. The aggregate_dual lemma applies this argument to both blocks and uses the cap and total inequalities. This replay route covers zero capacities, avoids division and tolerates signed traces. A strict excess over an independently verified energy ceiling excludes the declared capacities.

## Evidence and boundaries

The Lean results concern scalar inequalities. Reduction from arbitrary admissible matrices to block trace-square bounds, the exact construction of attaining matrices, monotonicity used for search, certificate encoding and Python refinement carry their own proof obligations. The scalar work uses classical constrained quadratic minimization and completion of squares.

The two builds use Lean 4.33.0-rc2 at revision d8b18978322de05a8f3dba51ef03cf5461676c17 and the [same pinned dependencies](dependencies.json). Each run compiles its separate target and the full module with fatal warnings and then uses stock leanchecker in a new process. Each theorem is audited against exactly propext, Classical.choice and Quot.sound. The two local replay scripts adapt the strategy companion audit procedure. For a fresh run, use the pinned Lean executable with the matching checker in the same directory and prebuilt Lake packages at the specified revisions. Each new receipt directory must be absent.

~~~text
python -B replay.py audit
python -B dual/replay.py audit
python -B replay.py run PATH_TO_LEAN PATH_TO_LAKE_PACKAGES NEW_SEARCH_RECEIPTS
python -B dual/replay.py run PATH_TO_LEAN PATH_TO_LAKE_PACKAGES NEW_DUAL_RECEIPTS
~~~

The offline audits check source, run and log consistency. Full runs repeat local module compilation and replay against the caller's prebuilt dependencies. The checker's process is separate while the Lean kernel implementation and imported dependencies are shared.
